"""067 — Fase 5 (T037-T041): prova de que o SISTEMA REAL alimenta a trilha.

Não usa tabelas de mentira: importa o `ground/api.py` de verdade, manda ele criar
o banco do zero (`inicializar` roda db/schema.sql + os schema-das-fases + as
migrações, como no boot do bordo), chama as FUNÇÕES REAIS do sistema e lê a trilha.

Cobre uma operação de cada família:
  T037 transmissoes     → fechar_transmissao + flag do bordo (no_ar)
  T038 gravacoes        → registrar_gravacao_comecou / registrar_gravacao_pronta
  T039 ordens_do_bordo  → enfileirar_ordem + guardar_estado_real (atendida)
  T040 desejo_camera    → _desejo_das_cameras
  T041 config_bordo     → publicar_config

Uso:  python audit/probe-hooks-api-real-fase5.py
"""

import os
import sqlite3
import sys
import tempfile
from pathlib import Path

AQUI = os.path.dirname(os.path.abspath(__file__))
PACOTE = os.path.dirname(AQUI)
RAIZ = os.path.dirname(os.path.dirname(PACOTE))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, 'ground'))   # o api.py do sistema (ele mesmo poe o ground/ no path)
sys.path.insert(0, PACOTE)

import trilha  # noqa: E402

falhas = []
passos = []


def conferir(nome, condicao, detalhe=''):
    print(f'   {"OK " if condicao else "XX "}{nome}' + (f' :: {detalhe}' if detalhe else ''))
    if not condicao:
        falhas.append(nome)


def passo(nome, funcao):
    try:
        r = funcao()
        if isinstance(r, dict) and r.get('erro'):
            print(f'   !! {nome}: recusado pelo sistema -> {r["erro"]}')
        passos.append((nome, 'ok'))
    except Exception as exc:                                   # noqa: BLE001
        passos.append((nome, f'{type(exc).__name__}: {exc}'))
        print(f'   !! {nome}: {type(exc).__name__}: {exc}')


def main():
    tmp = tempfile.mktemp(suffix='.db')
    os.environ['LECSOR_BANCO'] = tmp
    os.environ.setdefault('LECSOR_EMBARCACAO_BORDO', 'BARCO-01')

    print(f'banco de prova: {tmp}')
    import api  # noqa: E402  (o sistema de verdade)
    api.BANCO = Path(tmp)          # o api.py espera Path (BANCO.parent.mkdir no boot)

    api.inicializar(semear_demo=False)
    conferir('banco do sistema criado pelo proprio api.py', os.path.exists(tmp))

    con = sqlite3.connect(tmp)
    tem = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                      "AND name='eventos_auditoria'").fetchone()
    con.close()
    conferir('api.py criou a tabela da trilha no banco do sistema', tem is not None)

    # T039 — ordem que nasce no terra
    passo('T039 enfileirar_ordem', lambda: api.enfileirar_ordem(
        'BARCO-01', 'cam-1', 'fx-1', 'iniciar', 'prova 067'))

    # cliente / embarcacao / camera precisam EXISTIR (em producao existem): sem isso o sistema
    # recusa a publicacao de config ("embarcacao inexistente"). Toda conexao fecha no finally.
    def cadastrar_contexto():
        con = sqlite3.connect(tmp, timeout=30)
        try:
            for tabela, campos in (
                ('clientes', {'id': 'cli-1', 'nome': 'Cliente de prova 067'}),
                ('embarcacoes', {'id': 'BARCO-01', 'cliente_id': 'cli-1', 'nome': 'Barco 01'}),
                ('cameras', {'id': 'cam-1', 'embarcacao_id': 'BARCO-01', 'rotulo': 'Camera 1',
                             'fluxo_id': 'fx-1'}),
            ):
                validos = {r[1] for r in con.execute(f"PRAGMA table_info({tabela})")}
                campos = {k: v for k, v in campos.items() if k in validos}
                con.execute(f"INSERT OR REPLACE INTO {tabela} ({','.join(campos)}) "
                            f"VALUES ({','.join('?' * len(campos))})", tuple(campos.values()))
            con.commit()
        finally:
            con.close()
    passo('cadastrar cliente, embarcacao e camera', cadastrar_contexto)

    # T041 — config publicada (duas vezes: a segunda com o MESMO valor nao deve duplicar)
    passo('T041 publicar_config (alvo 2000)', lambda: api.publicar_config(
        'BARCO-01', 'cam-1', 'alvo_kbps', '2000', 'terra'))
    passo('T041 publicar_config repetido (MESMO valor)', lambda: api.publicar_config(
        'BARCO-01', 'cam-1', 'alvo_kbps', '2000', 'terra'))
    passo('T041 publicar_config com valor novo (alvo 1200)', lambda: api.publicar_config(
        'BARCO-01', 'cam-1', 'alvo_kbps', '1200', 'terra'))

    # T038 — ciclo da gravacao
    passo('T038 registrar_gravacao_comecou', lambda: api.registrar_gravacao_comecou(
        {'id': 'TX-1', 'embarcacao_id': 'BARCO-01', 'usuario_email': 'cliente@x.com',
         'camera_id': 'cam-1'}))
    passo('T038 registrar_gravacao_pronta', lambda: api.registrar_gravacao_pronta(
        'TX-1', {'bytes': 123456, 'segundos': 42}))

    # T037 — transmissao pedida (a linha como o proprio api.py a cria) e encerrada
    def pedir_transmissao():
        con = sqlite3.connect(tmp)
        con.execute("""INSERT INTO transmissoes
                       (id,seq,embarcacao_id,camera_id,fluxo_id,usuario_email,segundos_max,
                        criada_em,batimento_em,termina_em,estado,motivo)
                       VALUES ('TX-2',1,'BARCO-01','cam-1','fx-1','cliente@x.com',600,
                               '2026-12-17T12:00:00Z','2026-12-17T12:00:00Z','','pedida','')""")
        con.commit()
        con.close()
    passo('T037 linha de transmissao pedida', pedir_transmissao)

    # T037/T040 — a flag do bordo: estado no ar, ordem atendida e desejo das cameras
    passo('T037/T040 guardar_estado_real (flag do bordo)', lambda: api.guardar_estado_real(
        'BARCO-01', [{'camera_id': 'cam-1', 'estado': 'no_ar', 'motivo': 'flag',
                      'fluxo_id': 'fx-1', 'desde': '2026-12-17T12:01:00Z',
                      'gravando': True, 'versao_desejo': 1}]))
    passo('T040 _desejo_das_cameras', lambda: api._desejo_das_cameras('BARCO-01'))

    passo('T037 fechar_transmissao', lambda: api.fechar_transmissao('TX-2', 'encerrada', 'fim da prova'))

    # ---- a trilha do sistema ----
    print('\n2. trilha escrita pelo sistema (eventos por tipo):')
    con = sqlite3.connect(tmp)
    con.row_factory = sqlite3.Row
    linhas = con.execute(
        "SELECT tipo, COUNT(*) AS n FROM eventos_auditoria GROUP BY tipo ORDER BY tipo").fetchall()
    con.close()
    for l in linhas:
        print(f'   {l["n"]:>3}  {l["tipo"]}')
    tipos = {l['tipo'] for l in linhas}

    esperados = {
        'ordem.pedido': 'T039',
        'config.publicada': 'T041',
        'gravacao.iniciada': 'T038',
        'gravacao.pronta': 'T038',
        'transmissao.no_ar': 'T037',
        'transmissao.encerrada': 'T037',
    }
    for tipo, t_id in esperados.items():
        conferir(f'{t_id}: evento "{tipo}" registrado', tipo in tipos)

    _n_config = next((l['n'] for l in linhas if l['tipo'] == 'config.publicada'), 0)
    conferir('T041: config repetida NAO gerou evento duplicado', _n_config == 2,
             f"{_n_config} eventos para 3 publicacoes (2000, 2000 repetido, 1200) — "
             "a repeticao do mesmo valor nao conta")

    ok, quebras = trilha.validar_integridade(db_path=tmp)
    conferir('a cadeia da trilha do sistema esta INTEGRA', ok is True, quebras)
    conferir('a cadeia tem mais de um elo', trilha.contar(db_path=tmp) >= 6,
             f"{trilha.contar(db_path=tmp)} eventos")

    print('\n3. eventos com contexto (empresa/embarcacao/camera):')
    for evento in trilha.obter(db_path=tmp, limite=20, desc=False)[:8]:
        print(f'   {evento["tipo"]:<22} {evento["embarcacao"]:<9} {evento["camera"]:<7} '
              f'{evento["origem"]:<6} {evento["detalhes"][:60]}')

    print(f'\nRESULTADO: {len(falhas)} falha(s)' + ('' if not falhas else ' -> ' + '; '.join(falhas)))
    return 1 if falhas else 0


if __name__ == '__main__':
    sys.exit(main())
