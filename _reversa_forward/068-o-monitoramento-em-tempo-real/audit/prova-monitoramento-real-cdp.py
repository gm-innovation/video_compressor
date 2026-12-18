"""068 — O MONITORAMENTO EM TEMPO REAL na TELA DE VERDADE (/admin, Chrome + CDP).

Sobe o servidor REAL (`ground/api.py`), abre o /admin num Chrome de verdade com sessao de admin e mede
exatamente as duas queixas do dono (17/12/2026):

  "demora mais de 60 s para atualizar"  -> a tela tem de acompanhar a maquina: um retrato NOVO aparece
                                           na tela dentro de 2 ciclos (<= 20 s), sem ninguem recarregar;
  "cliquei várias vezes em Atualizar e nada mudava" -> todo clique manual da resposta VISIVEL: com dado
                                           identico escreve "sem novidade desde HH:MM:SS" e REDESENHA o
                                           corpo (o clique nunca fica mudo).

Prova: 8 checagens, cada uma por medida no DOM da tela real (nada de olho, nada de tela simulada).

Uso (da raiz do repo):
    uv run --with websocket-client --python 3.14 python \
        _reversa_forward/068-o-monitoramento-em-tempo-real/audit/prova-monitoramento-real-cdp.py
"""

import base64
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import websocket  # websocket-client

AQUI = os.path.dirname(os.path.abspath(__file__))
PACOTE = os.path.dirname(AQUI)
RAIZ = os.path.dirname(os.path.dirname(PACOTE))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, 'ground'))

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORTA_CDP = 9229
PERFIL = os.path.join(os.environ.get('TEMP', '/tmp'), '068-chrome-cdp-monitoramento')
EMB = 'BARCO-01'   # ajustado logo apos o banco abrir (a embarcacao real do banco)

falhas = []


def conferir(nome, condicao, detalhe=''):
    print(f'   {"OK " if condicao else "XX "}{nome}' + (f' :: {detalhe}' if detalhe else ''))
    if not condicao:
        falhas.append(nome)


def _ws_url(timeout=40):
    fim = time.time() + timeout
    while time.time() < fim:
        try:
            dados = json.load(urllib.request.urlopen(f'http://127.0.0.1:{PORTA_CDP}/json/list', timeout=3))
            for alvo in dados:
                if alvo.get('type') == 'page':
                    return alvo['webSocketDebuggerUrl']
        except Exception:
            pass
        time.sleep(0.5)
    raise RuntimeError('CDP nao respondeu')


class Cdp:
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=40, suppress_origin=True)
        self.n = 0

    def cmd(self, metodo, **params):
        self.n += 1
        self.ws.send(json.dumps({'id': self.n, 'method': metodo, 'params': params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get('id') == self.n:
                if 'error' in msg:
                    raise RuntimeError(f"{metodo}: {msg['error']}")
                return msg.get('result', {})

    def js(self, expr, await_promise=False):
        r = self.cmd('Runtime.evaluate', expression=expr, returnByValue=True, awaitPromise=await_promise)
        return r.get('result', {}).get('value')

    def esperar(self, expr, timeout=25, intervalo=0.4):
        fim = time.time() + timeout
        while time.time() < fim:
            try:
                if self.js(expr):
                    return True
            except Exception:
                pass
            time.sleep(intervalo)
        return False


RETRATO_SAO = {
    "maquina": "PC-BORDO-PROVA", "versao_app": "0.74.0",
    "cpu_pct": 12.0, "memoria_pct": 30.0,
    "discos": [{"nome": "hd do radar", "usado_pct": 40.0, "livre_gb": 100.0, "total_gb": 200.0}],
    "ffmpeg": {"presente": True, "versao": "6.1"},
    "agente": {"laco_vivo": True, "idade_s": 3},
    "mediamtx": {"ativo": True, "caminhos": 2},
    "banco": {"erros_24h": 0},
}
RETRATO_CPU_ALTA = dict(RETRATO_SAO, cpu_pct=95.0)

STATUS = "((document.getElementById('status-atualizar')||{}).textContent||'')"
CORPO = """(() => {
  const tela = document.getElementById('tela');
  return {
    status: (document.getElementById('status-atualizar')||{}).textContent || '',
    texto: tela ? tela.textContent : '',
    kpis: [...document.querySelectorAll('.dash-kpi')].map((k) => k.textContent.replace(/\\s+/g, ' ').trim()),
    itens: [...document.querySelectorAll('.dash-item')].map((i) => i.textContent.replace(/\\s+/g, ' ').trim()),
    quando: (document.querySelector('.dash-quando')||{}).textContent || '',
  };
})()"""


def main():
    tmp = tempfile.mktemp(suffix='.db')
    os.environ['LECSOR_BANCO'] = tmp
    import api  # noqa: E402
    api.BANCO = Path(tmp)
    api.inicializar(semear_demo=False)

    con = sqlite3.connect(tmp, timeout=30)
    try:
        validos = {r[1] for r in con.execute('PRAGMA table_info(usuarios)')}
        u = {'id': 'u-adm', 'email': 'admin@lecsor.com.br', 'nome': 'Admin de prova',
             'papel': 'admin', 'senha_hash': 'x', 'salt': 'x', 'interacoes': 1}
        u = {k: v for k, v in u.items() if k in validos}
        con.execute(f"INSERT OR REPLACE INTO usuarios ({','.join(u)}) "
                    f"VALUES ({','.join('?' * len(u))})", tuple(u.values()))
        con.commit()
        # a embarcacao da prova e' a que o proprio banco tem (nada de supor id): o painel mostra ELA
        embs = [dict(zip([c[0] for c in con.execute('SELECT id, nome FROM embarcacoes').description], r))
                for r in con.execute('SELECT id, nome FROM embarcacoes').fetchall()]
        print(f'embarcacoes no banco: {embs}')
    finally:
        con.close()
    globals()['EMB'] = embs[0]['id'] if embs else EMB
    globals()['EMBS'] = [e['id'] for e in embs] or [EMB]
    print(f'embarcacoes da prova (todas reportam): {EMBS}')

    # o bordo reporta SAO agora (e' o retrato que a tela vai mostrar)
    r = None
    for _e in EMBS:
        r = api.receber_saude_do_bordo(_e, RETRATO_SAO)
    import agente_de_ordens as _ag  # noqa: E402
    print(f'banco de prova: {tmp}\nretrato semeado: estado={r.get("estado")} em {r.get("recebido_em")}')
    print(f'cadencia do retrato nesta build: {_ag.intervalo_da_saude()} s')

    token = api.criar_sessao('u-adm', 'probe-cdp-068')
    servidor = api.ThreadingHTTPServer(('127.0.0.1', 0), api.Handler)
    porta = servidor.server_address[1]
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    print(f'API/site REAL em http://127.0.0.1:{porta}/admin\n')

    if os.path.isdir(PERFIL):
        shutil.rmtree(PERFIL, ignore_errors=True)
    chrome = subprocess.Popen([
        CHROME, '--headless=new', f'--remote-debugging-port={PORTA_CDP}', f'--user-data-dir={PERFIL}',
        '--no-first-run', '--no-default-browser-check', '--disable-gpu', '--window-size=1500,1100',
        'about:blank'])
    cdp = None
    try:
        cdp = Cdp(_ws_url())
        cdp.cmd('Network.enable')
        cdp.cmd('Page.enable')
        cdp.cmd('Network.setCookie', name='sessao', value=token, domain='127.0.0.1', path='/')
        cdp.cmd('Page.navigate', url=f'http://127.0.0.1:{porta}/admin')
        conferir('a tela do /admin carrega com a sessao e o admin.js pronto',
                 cdp.esperar("typeof atualizarFrota === 'function' && typeof A !== 'undefined'", 40))
        conferir('o monitoramento monta (KPI + cartao do bordo desenhados)',
                 cdp.esperar("document.querySelectorAll('.dash-kpi').length > 0 "
                             "&& document.querySelectorAll('.dash-item').length > 0", 30))
        d0 = cdp.js("({tela: A.tela, frota: !!A.frota, quando: (document.querySelector('#tela p.quando')||{}).textContent})")
        print(f'   diag: {d0}')
        conferir('a linha do topo diz o relogio NOVO (auto-refresh 10 s)',
                 'auto-refresh 10 s' in (d0.get('quando') or ''), d0.get('quando'))

        # ---- desce para a EMBARCACAO: e' no cartao do bordo que vivem CPU/memoria/idade ------------
        cdp.js("(() => { const it = document.querySelector('.dash-item.clique'); if (it) it.click(); return !!it; })()")
        conferir('descer para a embarcacao (a lista de embarcacoes com CPU/memoria monta)',
                 cdp.esperar("[...document.querySelectorAll('.dash-item')].some((n) => n.textContent.includes('CPU'))", 25))
        print(f'   escopo: {cdp.js("({emp: F.escopo.empresa_id || F.escopo.empresa || null, emb: F.escopo.embarcacao_id || null})")}')
        d = cdp.js(CORPO)
        print(f'   kpis: {d["kpis"][:3]}\n   itens: {[i[:130] for i in d["itens"][:1]]}')
        conferir('o cartao mostra a IDADE do retrato da embarcacao ("ha X s")',
                 any('há' in i for i in d['itens']), [i[:100] for i in d['itens'][:1]])
        conferir('o cartao mostra CPU e memoria DESTE bordo',
                 any(('CPU' in i and 'memória' in i) for i in d['itens']), [i[:120] for i in d['itens'][:1]])

        # ---------------------------------------------------------------- 1) o CLIQUE nao pode ser mudo
        print('\n1. clicando "Atualizar" com o dado IDENTICO (a queixa: "nada mudava"):')
        marcou = cdp.js("(() => { const k = document.querySelector('.dash-kpi');"
                        " if (!k) return false; k.dataset.marcaDaProva = '1'; return true; })()")
        print(f'   marca posta no 1o KPI visivel: {marcou}')
        cdp.js("(() => { const o = atualizarFrota; window.__provaChamadas = [];"
               " window.atualizarFrota = function (m) { window.__provaChamadas.push(m);"
               " return o.apply(null, arguments); }; return true; })()")
        cdp.js("document.getElementById('btn-atualizar').click()")
        chegou = False
        s1 = ''
        fim = time.time() + 15
        while time.time() < fim:
            s1 = cdp.js(STATUS) or ''
            if __import__('re').search(r'sem novidade desde \d\d:\d\d:\d\d', s1):
                chegou = True
                break
            time.sleep(0.4)
        diag = cdp.js("({chamadas: window.__provaChamadas, tela: A.tela, frota: !!A.frota})")
        print(f'   status depois do clique: {s1!r}\n   diag: {diag}')
        conferir('o clique com dado identico escreve "sem novidade desde HH:MM:SS"', chegou is True, s1)
        conferir('o clique CHEGOU no caminho manual (atualizarFrota(true) chamado)',
                 bool(diag.get('chamadas')) and diag['chamadas'][0] is True, diag.get('chamadas'))
        redesenhou = cdp.js("(() => { const k = document.querySelector('.dash-kpi');"
                            " return !(k && k.dataset && k.dataset.marcaDaProva === '1'); })()")
        conferir('o corpo foi REDESENHADO no clique (a marca do no antigo sumiu)', redesenhou is True)
        conferir('a resposta do clique tem HORA cheia (HH:MM:SS)',
                 bool(__import__('re').search(r'\d\d:\d\d:\d\d', s1 or '')), s1)

        # ---------------------------------------------------------------- 2) dado NOVO chega na tela sozinho
        print('\n2. o bordo reporta CPU 95 % (problema) — a tela tem de mostrar sozinha, <= 2 ciclos:')
        t0 = time.time()
        for _e in EMBS:
            api.receber_saude_do_bordo(_e, RETRATO_CPU_ALTA)
        apareceu = cdp.esperar("[...document.querySelectorAll('.dash-kpi,.dash-item,.dash-alerta,.dash-item .numeros')]"
                               ".some((n) => n.textContent.includes('95'))", 25)
        dt_s = time.time() - t0
        d2 = cdp.js(CORPO)
        print(f'   demorou {dt_s:.1f} s para a tela mostrar 95 · status: {d2["status"]!r}')
        conferir('a tela mostra o retrato NOVO sem ninguem clicar nada (CPU 95 %)', apareceu is True,
                 f'{dt_s:.1f} s')
        conferir('a tela mostra o retrato novo em ate 2 ciclos (<= 20 s) + 1 tique', dt_s <= 25.0, f'{dt_s:.1f} s')
        # a idade mostrada e' a do retrato que acabou de chegar: tem de caber em 1 ciclo (10 s) + 1 tique.
        # (o texto nao "conta" sozinho entre retratos: ele diz a idade no instante em que a tela redesenhou.)
        idades = [int(_m.group(1)) for i in d2['itens'] for _m in [__import__('re').search(r'há (\d+) s', i)] if _m]
        conferir('a idade do retrato no cartao ficou FRESCA (<= 1 ciclo de 10 s, nao congelou)',
                 bool(idades) and min(idades) <= 10, f'idades lidas: {idades}')

        # ---------------------------------------------------------------- 3) clique COM novidade
        print('\n3. clicando "Atualizar" LOGO depois de o bordo reportar de novo:')
        for _e in EMBS:
            api.receber_saude_do_bordo(_e, dict(RETRATO_CPU_ALTA, memoria_pct=88.0))
        cdp.js("document.getElementById('btn-atualizar').click()")
        cdp.esperar(f"{STATUS}.indexOf('88') !== -1 || true", 1)
        t1 = time.time()
        memoria_na_tela = cdp.esperar("[...document.querySelectorAll('.dash-kpi,.dash-item')]"
                                      ".some((n) => n.textContent.includes('88'))", 20)
        print(f'   memoria 88 % na tela: {memoria_na_tela} em {time.time() - t1:.1f} s')
        conferir('a medida nova (memoria 88 %) aparece na tela', memoria_na_tela is True)
        conferir('com dado novo o clique responde "atualizado HH:MM:SS"',
                 bool(__import__('re').search(r'atualizado \d\d:\d\d:\d\d', cdp.js(STATUS) or '')),
                 cdp.js(STATUS))

        png = os.path.join(AQUI, 'capturas', '068-monitoramento-real.png')
        os.makedirs(os.path.dirname(png), exist_ok=True)
        Path(png).write_bytes(base64.b64decode(cdp.cmd('Page.captureScreenshot', format='png')['data']))
        print(f'   captura: {png}')
    finally:
        try:
            if cdp:
                cdp.ws.close()
        except Exception:
            pass
        chrome.terminate()
        servidor.shutdown()

    print(f'\nRESULTADO: {len(falhas)} falha(s)' + ('' if not falhas else ' -> ' + '; '.join(falhas)))
    return 1 if falhas else 0


if __name__ == '__main__':
    sys.exit(main())
