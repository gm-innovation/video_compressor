"""067 — Fase 4 (T026-T036): prova do ciclo bordo<->terra NO FIO (HTTP real).

Não é teste unitário: sobe o servidor real da trilha (`rotas.py`) apontando para a
trilha de TERRA e faz o bordo sincronizar, reparar e se agendar contra ele.

Percorre:
  1. terra tem 12 eventos; bordo está vazio            → verificar_atraso: atrasado
  2. bordo baixa por GET /api/trilha/sincronizar em lotes (T027) paginados (T028)
     e mescla com sincronizar() (T030)                 → hashes do bordo == terra (T034)
  3. bordo deixa de estar atrasado                     → verificar_atraso: em dia
  4. cada sincronização virou evento na trilha        → trilha.sincronizada (T032)
  5. evento do meio apagado no bordo                   → validar_integridade acusa
     → reparar()                                      → íntegra de novo (T029/T033)
     → reparo registrado na trilha                    → trilha.reparada (T032)
  6. conflito: linha do bordo com o id da linha de terra, conteúdo adulterado
     → sincronizar()                                  → terra vence (T035)
  7. agendador de 2 s no bordo atrasado                → sincroniza sozinho (T031/T036)

Uso:  python audit/probe-ciclo-bordo-terra-fase4.py
"""

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ)

from trilha import (  # noqa: E402
    EVENTO_REPARO,
    EVENTO_SINCRONIZACAO,
    _conectar,
    agendar_sincronizacao,
    contar,
    obter,
    reparar,
    sincronizar,
    ultimo_hash,
    validar_integridade,
    verificar_atraso,
)
from audit.cadeia_datas import inserir_com_data  # noqa: E402

PORTA = 8100
BASE = f'http://127.0.0.1:{PORTA}'
TERRA = os.path.join(AQUI, 'ciclo-terra.db')
BORDO = os.path.join(AQUI, 'ciclo-bordo.db')
BORDO2 = os.path.join(AQUI, 'ciclo-bordo2.db')
T0 = datetime(2026, 12, 17, 8, 0, 0, tzinfo=timezone.utc)
LOTE = 5

falhas = []


def conferir(nome, condicao, detalhe=''):
    print(f'   {"OK " if condicao else "XX "}{nome}' + (f' :: {detalhe}' if detalhe else ''))
    if not condicao:
        falhas.append(nome)


def limpar(caminho):
    for extra in ('', '-wal', '-shm'):
        try:
            os.unlink(caminho + extra)
        except OSError:
            pass


def semear_terra():
    con = _conectar(TERRA)
    try:
        for i in range(12):
            tipo = ('ordem.' if i % 3 == 0 else 'transmissao.') + f'ev.{i}'
            origem = 'bordo' if i % 2 else 'terra'
            inserir_com_data(con, tipo, origem, T0 + timedelta(seconds=i * 30),
                             sessao=f'S-{i // 4}')
        con.commit()
    finally:
        con.close()


def quebrar_cadeia(caminho, offset=3):
    """Apaga um evento do MEIO (o desenho impede deleção legítima)."""
    con = _conectar(caminho)
    try:
        meio = con.execute(
            'SELECT id FROM eventos_auditoria ORDER BY rowid LIMIT 1 OFFSET ?',
            (offset,)).fetchone()['id']
        con.execute('DROP TRIGGER IF EXISTS trg_eventos_auditoria_no_delete')
        con.execute('DELETE FROM eventos_auditoria WHERE id = ?', (meio,))
        con.execute("""CREATE TRIGGER trg_eventos_auditoria_no_delete
                       BEFORE DELETE ON eventos_auditoria
                       BEGIN SELECT RAISE(ABORT, 'eventos_auditoria e append-only'); END""")
        con.commit()
    finally:
        con.close()
    return meio


def pedir(caminho):
    with urllib.request.urlopen(BASE + caminho, timeout=10) as r:
        return json.loads(r.read().decode('utf-8'))


def puxar(ultimo, limite=LOTE):
    """Um lote de fragmentos do terra, pela rota real."""
    dados = pedir(f'/api/trilha/sincronizar?ultimo_hash={ultimo}&limite={limite}')
    return dados['fragmentos'], dados['ha_mais']


def buscar_fragmentos(ultimo):
    """Closure que o agendador usa (mesma rota real)."""
    fragmentos, ha_mais = puxar(ultimo, limite=1000)
    return fragmentos


def main():
    for caminho in (TERRA, BORDO, BORDO2):
        limpar(caminho)
    semear_terra()

    servidor = subprocess.Popen(
        [sys.executable, 'rotas.py', os.path.relpath(TERRA, RAIZ), str(PORTA)],
        cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    try:
        pronto = False
        for _ in range(60):
            try:
                pedir('/api/trilha?limite=1')
                pronto = True
                break
            except Exception:
                time.sleep(0.5)
        conferir('servidor de terra no ar', pronto, BASE)
        if not pronto:
            raise SystemExit(1)

        total_terra = contar(db_path=TERRA)
        hash_terra = ultimo_hash(db_path=TERRA)
        print(f'1. terra semeado: {total_terra} eventos · ultimo hash {hash_terra[:16]}...')

        # -- 2. bordo vazio está atrasado ------------------------------------
        antes = verificar_atraso(db_path_bordo=BORDO, db_path_terra=TERRA)
        conferir('bordo vazio aparece atrasado', antes['atrasado'] is True,
                 f"bordo={antes['ultimo_hash_bordo']} terra={antes['ultimo_hash_terra'][:12]}...")

        # -- 3. sincronização paginada pela rota real ------------------------
        ultimo = 'GENESIS'
        lotes = 0
        inserido = 0
        conflito = 0
        while True:
            fragmentos, ha_mais = puxar(ultimo)
            if not fragmentos:
                break
            resultado = sincronizar(ultimo, fragmentos, db_path=BORDO)
            conferir(f'sincronizou lote {lotes + 1}', resultado['sincronizado'] is True,
                     f"{len(fragmentos)} fragmentos · inserido={resultado['total_inserido']}")
            if not resultado['sincronizado']:
                break
            inserido += resultado['total_inserido']
            conflito += resultado.get('total_conflito', 0)
            ultimo = ultimo_hash(db_path=BORDO)
            lotes += 1
            if not ha_mais:
                break

        conferir('baixou tudo em mais de um lote', lotes > 1, f'{lotes} lotes')
        conferir('todos os eventos de terra entraram no bordo', inserido == total_terra,
                 f'inserido={inserido} terra={total_terra}')

        integra_bordo, falhas_bordo = validar_integridade(db_path=BORDO)
        conferir('cadeia do bordo ficou INTEGRA depois da mesclagem', integra_bordo is True,
                 falhas_bordo)
        conferir('ultimo hash do bordo == ultimo hash de terra',
                 ultimo_hash(db_path=BORDO) == hash_terra,
                 f"{ultimo_hash(db_path=BORDO)[:16]}... vs {hash_terra[:16]}...")

        depois = verificar_atraso(db_path_bordo=BORDO, db_path_terra=TERRA)
        conferir('bordo deixou de estar atrasado', depois['atrasado'] is False,
                 f"bordo={depois['total_bordo']} terra={depois['total_terra']}")

        marcadores = obter(tipo=EVENTO_SINCRONIZACAO, db_path=BORDO)
        conferir('cada sincronizacao virou evento na trilha (T032)',
                 len(marcadores) == lotes, f'{len(marcadores)} marcos para {lotes} lotes')
        conferir('contagem do bordo = terra + marcos',
                 contar(db_path=BORDO) == total_terra + lotes,
                 f"{contar(db_path=BORDO)} = {total_terra} + {lotes}")

        # -- 4. reparo -------------------------------------------------------
        id_removido = quebrar_cadeia(BORDO, offset=3)
        ok_antes, falhas_antes = validar_integridade(db_path=BORDO)
        conferir('quebra introduzida no bordo e detectada', ok_antes is False and falhas_antes,
                 f"{len(falhas_antes)} quebra(s) · removido {id_removido[:8]}")

        reparo = reparar(db_path=BORDO)
        conferir('reparar() reconstruiu a cadeia', reparo['reparado'] is True,
                 f"recalculadas={reparo['total_reparado']} quebras_originais={len(reparo.get('quebras_originais', []))}")
        integra_pos, falhas_pos = validar_integridade(db_path=BORDO)
        conferir('cadeia INTEGRA depois do reparo (T033)', integra_pos is True, falhas_pos)
        conferir('reparo registrado na trilha (T032)',
                 len(obter(tipo=EVENTO_REPARO, db_path=BORDO)) >= 1)

        # -- 5. conflito: terra vence ---------------------------------------
        linha_terra = obter(db_path=TERRA, limite=1, desc=False)[0]
        con = _conectar(BORDO)
        try:
            con.execute(
                """INSERT OR REPLACE INTO eventos_auditoria
                   (id, seq, criado_em, hora_local, desvio_utc, empresa, embarcacao, camera,
                    usuario, sessao, origem, tipo, motivo, versao, detalhes,
                    hash_anterior, hash)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (linha_terra['id'], linha_terra['seq'], linha_terra['criado_em'],
                 linha_terra['hora_local'], linha_terra['desvio_utc'], linha_terra['empresa'],
                 linha_terra['embarcacao'], linha_terra['camera'], linha_terra['usuario'],
                 linha_terra['sessao'], linha_terra['origem'], linha_terra['tipo'],
                 linha_terra['motivo'], linha_terra['versao'],
                 json.dumps({'adulterado_no_bordo': True}),
                 linha_terra['hash_anterior'], linha_terra['hash']))
            con.commit()
        finally:
            con.close()

        adulterada = obter(tipo=linha_terra['tipo'], db_path=BORDO, limite=1, desc=False)[0]
        conferir('linha do bordo ficou com conteudo adulterado',
                 'adulterado_no_bordo' in adulterada['detalhes'])

        fragmentos, _ = puxar('GENESIS', limite=1000)
        conflito = sincronizar('GENESIS', fragmentos, db_path=BORDO)
        conferir('mesclagem contou o conflito (T035)',
                 conflito.get('total_conflito', 0) >= 1,
                 f"conflito={conflito.get('total_conflito')}")
        vencedora = [e for e in obter(db_path=BORDO, limite=1000, desc=False)
                     if e['id'] == linha_terra['id']][0]
        conferir('terra venceu: a linha do bordo agora e a de terra',
                 'adulterado_no_bordo' not in vencedora['detalhes']
                 and vencedora['hash'] == linha_terra['hash'],
                 vencedora['detalhes'][:60])

        # -- 6. agendador ----------------------------------------------------
        ag = agendar_sincronizacao(BORDO2, buscar_fragmentos, intervalo=2)
        conferir('agendador iniciou', ag.rodando is True)
        sincronizou_sozinho = False
        for _ in range(40):
            if ultimo_hash(db_path=BORDO2) == hash_terra:
                sincronizou_sozinho = True
                break
            time.sleep(0.5)
        conferir('agendador sincronizou o bordo sozinho (T031/T036)', sincronizou_sozinho,
                 f"ultimo hash do bordo2 {ultimo_hash(db_path=BORDO2)[:16]}...")
        conferir('cadeia do bordo2 integra', validar_integridade(db_path=BORDO2)[0] is True)
        ag.parar()
        conferir('agendador parou', ag.rodando is False)

        print(f'RESULTADO: {len(falhas)} falha(s)' + ('' if not falhas else ' -> ' + '; '.join(falhas)))
    finally:
        servidor.terminate()
        try:
            servidor.wait(timeout=10)
        except Exception:
            servidor.kill()

    return 1 if falhas else 0


if __name__ == '__main__':
    sys.exit(main())
