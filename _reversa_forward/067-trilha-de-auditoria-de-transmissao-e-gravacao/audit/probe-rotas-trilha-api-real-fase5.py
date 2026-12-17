"""067 — Fase 9/10 na API DE VERDADE: as rotas /api/trilha* do `ground/api.py`.

Sobe o Handler REAL do sistema (o mesmo que atende o /admin e o /app) num banco de prova e bate
nas rotas por HTTP:
  GET  /api/trilha              -> eventos (visao consolidada)
  GET  /api/trilha/alertas      -> alertas ativos (cor/som do dashboard)
  GET  /api/trilha/integridade  -> estado da cadeia
  POST /api/trilha/reparar      -> auto-reparo (200 reparou / 409 ja' estava integra)

Quebra a cadeia DE VERDADE (sem gatilhos) e mostra a trilha acusando e o reparo recolocando de pe'.

Uso:  python audit/probe-rotas-trilha-api-real-fase5.py
"""

import json
import os
import sqlite3
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

AQUI = os.path.dirname(os.path.abspath(__file__))
PACOTE = os.path.dirname(AQUI)
RAIZ = os.path.dirname(os.path.dirname(PACOTE))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, 'ground'))
sys.path.insert(0, PACOTE)

import trilha  # noqa: E402

falhas = []


def conferir(nome, condicao, detalhe=''):
    print(f'   {"OK " if condicao else "XX "}{nome}' + (f' :: {detalhe}' if detalhe else ''))
    if not condicao:
        falhas.append(nome)


def pedir(porta, rota, metodo='GET', corpo=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    pedido = urllib.request.Request(f'http://127.0.0.1:{porta}{rota}', data=dados, method=metodo,
                                    headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(pedido, timeout=20) as r:
            return r.status, json.loads(r.read().decode() or '{}')
    except urllib.error.HTTPError as e:
        bruto = e.read().decode()
        try:
            return e.code, json.loads(bruto or '{}')
        except json.JSONDecodeError:
            return e.code, {'bruto': bruto}


def main():
    tmp = tempfile.mktemp(suffix='.db')
    os.environ['LECSOR_BANCO'] = tmp
    import api  # noqa: E402  (o sistema de verdade)
    api.BANCO = Path(tmp)
    api.inicializar(semear_demo=False)

    servidor = api.ThreadingHTTPServer(('127.0.0.1', 0), api.Handler)
    porta = servidor.server_address[1]
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    print(f'API REAL do sistema em http://127.0.0.1:{porta} (banco {tmp})\n')

    # ---- 1. cadeia vazia: integra, sem alerta ----
    print('1. cadeia vazia:')
    cod, d = pedir(porta, '/api/trilha/integridade')
    conferir('GET /api/trilha/integridade responde 200', cod == 200, f'{cod}')
    conferir('cadeia vazia e INTEGRA', d.get('ok') is True, d)
    cod, d = pedir(porta, '/api/trilha/alertas')
    conferir('GET /api/trilha/alertas responde 200 e sem alerta', cod == 200 and d.get('total') == 0,
             f"{cod} total={d.get('total')}")

    # ---- 2. o sistema escreve na trilha e a rota devolve ----
    print('\n2. eventos escritos pelo sistema, lidos pela rota:')
    con = sqlite3.connect(tmp, timeout=30)
    try:
        for tabela, campos in (
            ('clientes', {'id': 'cli-1', 'nome': 'Cliente 067'}),
            ('embarcacoes', {'id': 'BARCO-01', 'cliente_id': 'cli-1', 'nome': 'Barco 01'}),
            ('cameras', {'id': 'cam-1', 'embarcacao_id': 'BARCO-01', 'rotulo': 'Camera 1',
                         'fluxo_id': 'fx-1'}),
        ):
            validos = {r[1] for r in con.execute(f'PRAGMA table_info({tabela})')}
            campos = {k: v for k, v in campos.items() if k in validos}
            con.execute(f"INSERT OR REPLACE INTO {tabela} ({','.join(campos)}) "
                        f"VALUES ({','.join('?' * len(campos))})", tuple(campos.values()))
        con.commit()
    finally:
        con.close()

    api.enfileirar_ordem('BARCO-01', 'cam-1', 'fx-1', 'iniciar', 'prova 067 rotas')
    api.publicar_config('BARCO-01', 'cam-1', 'alvo_kbps', '2000', 'terra')
    api.registrar_gravacao_comecou({'id': 'TX-1', 'embarcacao_id': 'BARCO-01',
                                    'usuario_email': 'cliente@x.com', 'camera_id': 'cam-1'})
    api.registrar_gravacao_pronta('TX-1', {'bytes': 1024, 'segundos': 3})

    cod, d = pedir(porta, '/api/trilha?limite=50')
    conferir('GET /api/trilha responde 200', cod == 200, f'{cod}')
    eventos = d.get('eventos', [])
    conferir('a rota devolve os eventos do sistema', len(eventos) >= 4, f'{len(eventos)} eventos')
    conferir('cada evento traz empresa/embarcacao/camera/origem/hash',
             all(all(k in e for k in ('empresa', 'embarcacao', 'camera', 'origem', 'hash', 'tipo'))
                 for e in eventos))
    conferir('a visao vem com o mais NOVO primeiro (desc)',
             [e['seq'] for e in eventos] == sorted((e['seq'] for e in eventos), reverse=True))

    cod, d = pedir(porta, '/api/trilha?tipo=gravacao.%25')          # 'gravacao.%' url-encoded
    tipos = {e['tipo'] for e in d.get('eventos', [])}
    conferir('o filtro por familia (tipo=gravacao.%%) funciona', tipos and
             all(t.startswith('gravacao.') for t in tipos), sorted(tipos))

    cod, d = pedir(porta, '/api/trilha?embarcacao=BARCO-01&limite=5')
    conferir('o filtro por embarcacao funciona e respeita o limite',
             cod == 200 and len(d.get('eventos', [])) <= 5)

    # ---- 3. quebra a cadeia DE VERDADE: a alerta aparece e o reparo conserta ----
    print('\n3. cadeia quebrada de verdade -> alerta -> reparo:')
    conn = trilha._conectar_sem_gatilhos(tmp)
    try:
        conn.execute("UPDATE eventos_auditoria SET detalhes='{\"forcado\":1}' "
                     "WHERE rowid=(SELECT rowid FROM eventos_auditoria ORDER BY rowid ASC LIMIT 1)")
        conn.commit()
    finally:
        conn.close()

    cod, d = pedir(porta, '/api/trilha/integridade')
    conferir('a rota de integridade ACUSA a quebra', d.get('ok') is False,
             f"ok={d.get('ok')} quebras={len(d.get('quebras') or [])}")

    cod, d = pedir(porta, '/api/trilha/alertas')
    sev = d.get('por_severidade') or {}
    tem_quebrada = any(a.get('tipo') == 'chain_quebrada' for a in d.get('alertas', []))
    conferir('o alerta de chain quebrada aparece como ERRO',
             cod == 200 and tem_quebrada and sev.get('erro', 0) >= 1, f'{sev}')

    cod, d = pedir(porta, '/api/trilha/reparar', 'POST', {})
    conferir('POST /api/trilha/reparar responde 200 e repara',
             cod == 200 and d.get('reparado') is True,
             f"{cod} reparado={d.get('reparado')} total={d.get('total_reparado')}")

    cod, d = pedir(porta, '/api/trilha/integridade')
    conferir('depois do reparo a cadeia esta INTEGRA de novo', d.get('ok') is True)
    cod, d = pedir(porta, '/api/trilha/alertas')
    conferir('os alertas se resolvem depois do reparo', d.get('total') == 0, f"total={d.get('total')}")

    cod, d = pedir(porta, '/api/trilha?tipo=trilha.reparada')
    conferir('o reparo FICOU REGISTRADO na propria trilha (nao e silencioso)',
             cod == 200 and d.get('total') == 1, f"{d.get('total')} evento(s)")

    cod, d = pedir(porta, '/api/trilha/reparar', 'POST', {})
    conferir('reparar cadeia integra responde 409 (nada a fazer)',
             cod == 409 and d.get('reparado') is False, f"{cod}")

    servidor.shutdown()
    print(f'\nRESULTADO: {len(falhas)} falha(s)' + ('' if not falhas else ' -> ' + '; '.join(falhas)))
    return 1 if falhas else 0


if __name__ == '__main__':
    sys.exit(main())
