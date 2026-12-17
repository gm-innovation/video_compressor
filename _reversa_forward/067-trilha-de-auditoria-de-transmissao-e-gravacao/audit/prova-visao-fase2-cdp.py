"""067 — Fase 2: prova da visão /admin em navegador real (CDP / Chrome headless).

Bateria executada dentro da página, como o CLIENTE faria:
  1. abre /admin/trilha, conta linhas, lê o indicador de integridade e as cores por tipo;
  2. filtra por tipo no select e clica em "Filtrar" (T007);
  3. expande o detalhe de um evento (.payload-toggle → .payload-detalhe.aberto) (T009);
  4. baixa o CSV pelo botão "Exportar CSV" com download interceptado, confere BOM e cabeçalho (T010);
  5. salva uma captura do estado final.

Com o 4o argumento 'quebrada' verifica o alerta de cadeia rompida (T008) numa base
com evento removido do meio: espera badge vermelho '⚠ N quebra(s)' e '❌ Chain QUEBRADA'.

Uso:
  python audit/prova-visao-fase2-cdp.py <url> <png> [baixados_dir] [normal|quebrada]
"""

import base64
import glob
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

import websocket  # websocket-client

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORTA_CDP = 9223
PERFIL = os.path.join(os.environ.get('TEMP', '/tmp'), '067-chrome-cdp')

URL = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8095/admin/trilha'
PNG = sys.argv[2] if len(sys.argv) > 2 else None
DEST = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.environ.get('TEMP', '/tmp'), '067-downloads')
MODO = (sys.argv[4] if len(sys.argv) > 4 else 'normal').lower()


def _ws_url(timeout=30):
    fim = time.time() + timeout
    while time.time() < fim:
        try:
            dados = json.load(urllib.request.urlopen(
                f'http://127.0.0.1:{PORTA_CDP}/json/list', timeout=3))
            for alvo in dados:
                if alvo.get('type') == 'page':
                    return alvo['webSocketDebuggerUrl']
        except Exception:
            pass
        time.sleep(0.5)
    raise RuntimeError('CDP nao respondeu')


class Cdp:
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=30, suppress_origin=True)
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
        r = self.cmd('Runtime.evaluate', expression=expr, returnByValue=True,
                     awaitPromise=await_promise)
        return r.get('result', {}).get('value')

    def esperar(self, expr, timeout=20, intervalo=0.3):
        fim = time.time() + timeout
        while time.time() < fim:
            if self.js(expr):
                return True
            time.sleep(intervalo)
        return False


def main():
    shutil.rmtree(DEST, ignore_errors=True)
    os.makedirs(DEST, exist_ok=True)
    chrome = subprocess.Popen(
        [CHROME, '--headless=new', '--disable-gpu', '--no-first-run',
         '--no-default-browser-check', f'--remote-debugging-port={PORTA_CDP}',
         f'--user-data-dir={PERFIL}', '--window-size=1500,1300',
         '--remote-allow-origins=*', 'about:blank'],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    falhas = []
    try:
        cdp = Cdp(_ws_url())
        cdp.cmd('Page.enable')
        cdp.cmd('Browser.setDownloadBehavior', behavior='allow',
                downloadPath=DEST, eventsEnabled=True)
        cdp.cmd('Page.setDownloadBehavior', behavior='allow', downloadPath=DEST)
        cdp.cmd('Page.navigate', url=URL)
        if MODO == 'vazia':
            ok = cdp.esperar("document.getElementById('chain-status').textContent !== 'Verificando...'")
        else:
            ok = cdp.esperar("document.querySelectorAll('#corpo-tabela tr').length > 0")
        print(f"1. pagina carregada com dados: {ok}")

        if MODO == 'quebrada':
            estado = cdp.js("""(() => ({
                badge: document.getElementById('badge-alerta').textContent,
                badge_classe: document.getElementById('badge-alerta').className,
                status: document.getElementById('chain-status').textContent,
                detalhes: document.getElementById('chain-detalhes').textContent,
                quebras_visiveis: document.getElementById('quebras-detalhes').style.display !== 'none',
                quebras_aberto: document.getElementById('quebras-detalhes').open,
                quebras_linhas: document.querySelectorAll('#quebras-corpo tr').length
            }))()""")
            print("T008 alerta de quebra:", json.dumps(estado, ensure_ascii=False))
            if 'QUEBRADA' not in estado['status']:
                falhas.append(f"status nao acusa quebra: {estado['status']}")
            if not estado['badge'].startswith('⚠') or estado['badge_classe'] != 'on':
                falhas.append(f"badge de alerta errado: {estado}")
            if not estado['quebras_visiveis'] or not estado['quebras_aberto'] or estado['quebras_linhas'] < 1:
                falhas.append(f"lista de quebras nao apareceu aberta: {estado}")
        elif MODO == 'vazia':
            estado = cdp.js("""(() => ({
                badge: document.getElementById('badge-alerta').textContent,
                badge_classe: document.getElementById('badge-alerta').className,
                status: document.getElementById('chain-status').textContent,
                detalhes: document.getElementById('chain-detalhes').textContent,
                total_label: document.getElementById('total-label').textContent,
                linhas: document.querySelectorAll('#corpo-tabela tr').length,
                vazio_visivel: document.getElementById('estado-vazio').style.display !== 'none'
            }))()""")
            print("T014 trilha vazia:", json.dumps(estado, ensure_ascii=False))
            if estado['badge'] != 'chain vazia' or estado['badge_classe'] != 'off':
                falhas.append(f"badge de trilha vazia errado: {estado}")
            if 'vazia' not in estado['status']:
                falhas.append(f"status nao indica trilha vazia: {estado['status']}")
            if estado['linhas'] != 0 or not estado['vazio_visivel']:
                falhas.append(f"lista/aviso de vazio errados: {estado}")
        else:
            visao = cdp.js("""(() => ({
                titulo: document.title,
                total_label: document.getElementById('total-label').textContent,
                linhas: document.querySelectorAll('#corpo-tabela tr').length,
                status: document.getElementById('chain-status').textContent,
                detalhes: document.getElementById('chain-detalhes').textContent,
                badge: document.getElementById('badge-alerta').textContent,
                badge_classe: document.getElementById('badge-alerta').className,
                cores: Array.from(new Set(Array.from(document.querySelectorAll('.tag-tipo')).map(e => e.style.background))).sort(),
                tipos_opcoes: document.getElementById('filtro-tipo').options.length
            }))()""")
            print("T004/T005/T006 visão:", json.dumps(visao, ensure_ascii=False))
            if visao['linhas'] != 12:
                falhas.append(f"linhas esperadas 12, veio {visao['linhas']}")
            if 'íntegra' not in visao['status'] or visao['badge'] != 'chain ok':
                falhas.append(f"integridade nao indicada como ok: {visao['status']} / {visao['badge']}")
            if visao['badge_classe'] != 'off':
                falhas.append(f"badge deveria estar 'off' no caso integro: {visao['badge_classe']}")
            if len(visao['cores']) < 5:
                falhas.append(f"poucas cores por categoria: {visao['cores']}")

            cdp.js("""(() => { const s = document.getElementById('filtro-tipo');
                               s.value = 'transmissao.pedida'; return true; })()""")
            cdp.js("document.getElementById('btn-filtrar').click()")
            cdp.esperar("document.querySelectorAll('#corpo-tabela tr').length === 1")
            filtro = cdp.js("""(() => ({
                total_label: document.getElementById('total-label').textContent,
                linhas: document.querySelectorAll('#corpo-tabela tr').length,
                tipos: Array.from(document.querySelectorAll('#corpo-tabela .tag-tipo')).map(e => e.textContent)
            }))()""")
            print("T007 filtro tipo=transmissao.pedida + Filtrar:", json.dumps(filtro, ensure_ascii=False))
            if filtro['linhas'] != 1 or filtro['tipos'] != ['transmissao.pedida']:
                falhas.append(f"filtro por tipo falhou: {filtro}")

            cdp.js("document.getElementById('btn-limpar').click()")
            cdp.esperar("document.querySelectorAll('#corpo-tabela tr').length === 12")

        if MODO != 'vazia':
            detalhe = cdp.js("""(() => { const t = document.querySelector('.payload-toggle'); t.click();
                                          const box = document.querySelector('.payload-detalhe.aberto');
                                          return { abriu: !!box, texto: box ? box.textContent.trim() : null }; })()""")
            print("T009 detalhe expansivel:", json.dumps(detalhe, ensure_ascii=False))
            if not detalhe['abriu'] or not detalhe['texto']:
                falhas.append(f"detalhe nao expandiu: {detalhe}")

        if MODO == 'normal':
            csv_bytes = cdp.js("""(async () => { const r = await fetch('/api/trilha/csv');
                                              const b = new Uint8Array(await r.arrayBuffer());
                                              const t = new TextDecoder('utf-8').decode(b);
                                              return { status: r.status, b0: b[0], b1: b[1], b2: b[2],
                                                       cabecalho: t.split('\\n')[0],
                                                       linhas: t.trim().split('\\n').length }; })()""",
                               await_promise=True)
            print("T010 CSV (fetch):", json.dumps(csv_bytes, ensure_ascii=False))
            if (csv_bytes['b0'], csv_bytes['b1'], csv_bytes['b2']) != (0xEF, 0xBB, 0xBF):
                falhas.append(f"CSV sem BOM UTF-8: {csv_bytes}")
            if not csv_bytes['cabecalho'].lstrip('\ufeff').startswith('id,tipo'):
                falhas.append(f"cabecalho do CSV inesperado: {csv_bytes['cabecalho']}")
            if csv_bytes['linhas'] != 13:
                falhas.append(f"CSV deveria ter 13 linhas (12 eventos + cabecalho): {csv_bytes['linhas']}")

            cdp.js("document.getElementById('btn-csv').click()")
            baixado = None
            fim = time.time() + 20
            while time.time() < fim and not baixado:
                time.sleep(0.4)
                arquivos = [f for f in glob.glob(os.path.join(DEST, '*'))
                            if not f.endswith('.crdownload')]
                if arquivos:
                    baixado = arquivos[0]
            if not baixado:
                import time as _t
                agora = _t.time()
                recentes = [os.path.join(raiz, f)
                            for base in (DEST, os.environ.get('TEMP', ''), PERFIL)
                            for raiz, _, fs in os.walk(base) if os.path.isdir(raiz)
                            for f in fs
                            if f.lower().endswith('.csv') and agora - os.path.getmtime(os.path.join(raiz, f)) < 300]
                falhas.append(f"botao Exportar CSV nao gerou download; DEST={DEST} conteudo={os.listdir(DEST)} csvs_recentes={recentes[:5]}")
            else:
                dados = open(baixado, 'rb').read()
                linhas = dados.decode('utf-8-sig').strip().splitlines()
                print(f"T010 botao Exportar CSV: {os.path.basename(baixado)} · "
                      f"{len(dados)} bytes · BOM={dados[:3].hex()} · {len(linhas)} linhas")
                if dados[:3] != b'\xef\xbb\xbf' or len(linhas) != 13:
                    falhas.append("download do CSV divergente")

        if PNG:
            shot = cdp.cmd('Page.captureScreenshot', format='png', captureBeyondViewport=True)
            with open(PNG, 'wb') as fh:
                fh.write(base64.b64decode(shot['data']))
            print(f"captura salva: {PNG}")

        print(f"\nRESULTADO ({MODO}): {len(falhas)} falha(s)" +
              (f" -> {falhas}" if falhas else " — TODAS VERDES"))
        return 1 if falhas else 0
    finally:
        chrome.terminate()
        try:
            chrome.wait(timeout=10)
        except Exception:
            chrome.kill()


if __name__ == '__main__':
    sys.exit(main())
