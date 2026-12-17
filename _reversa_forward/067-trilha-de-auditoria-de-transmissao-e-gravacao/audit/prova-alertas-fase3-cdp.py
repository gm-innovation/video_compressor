"""067 — Fase 3/T019-T021/T025-T026: prova no navegador REAL (headless Chrome via CDP).

Dirige a página /admin/trilha de verdade e lê o que o operador vê:
  modo ok     → widget verde, "Nenhum alerta ativo", sem botão de reparo
  modo aviso  → widget amarelo, 3 alertas listados, contadores por severidade
  modo erro   → widget vermelho, alerta de chain quebrada, botão "Reparar chain" VISÍVEL
                → clica o botão e prova: toast "Chain reparada", widget volta a verde,
                  cadeia íntegra na tela e toast "Resolvido" (reconciliação)
  modo vazia  → trilha vazia não alarma

Uso:
    python audit/prova-alertas-fase3-cdp.py <url> <png-saida> <modo>
"""

import base64
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

import websocket  # websocket-client

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORTA_CDP = 9225
PERFIL = os.path.join(os.environ.get('TEMP', '/tmp'), '067-chrome-cdp-alertas')

URL = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8095/admin/trilha'
PNG = sys.argv[2] if len(sys.argv) > 2 else None
MODO = (sys.argv[3] if len(sys.argv) > 3 else 'ok').lower()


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


LEITURA = """(() => {
  const w = document.getElementById('widget-alertas');
  const btn = document.getElementById('btn-reparar');
  return {
    classe: w.className,
    titulo: document.getElementById('alertas-titulo').textContent,
    detalhe: document.getElementById('alertas-detalhe').textContent,
    linhas: [...document.querySelectorAll('#alertas-lista li')].map(li => li.textContent),
    sev_erro: document.getElementById('sev-erro').textContent,
    sev_erro_on: document.getElementById('sev-erro').className.indexOf('on') >= 0,
    sev_aviso: document.getElementById('sev-aviso').textContent,
    sev_aviso_on: document.getElementById('sev-aviso').className.indexOf('on') >= 0,
    reparar_visivel: getComputedStyle(btn).display !== 'none',
    toasts: [...document.querySelectorAll('#toast-area .toast')].map(t => t.textContent),
    chain: document.getElementById('chain-status').textContent,
  };
})()"""


def conferir(nome, condicao, falhas, detalhe=''):
    marca = 'OK ' if condicao else 'XX '
    print(f'   {marca}{nome}{(" :: " + str(detalhe)) if detalhe else ""}')
    if not condicao:
        falhas.append(nome)


def main():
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
        cdp.cmd('Page.navigate', url=URL)
        carregou = cdp.esperar(
            "document.getElementById('alertas-titulo').textContent !== 'Verificando alertas...'")
        print(f'1. widget de alertas respondeu: {carregou}')
        if not carregou:
            falhas.append('widget nao respondeu')
            raise SystemExit(1)

        vista = cdp.js(LEITURA)
        print(f"2. estado lido: classe={vista['classe']!r} titulo={vista['titulo']!r} "
              f"linhas={len(vista['linhas'])} sev=({vista['sev_erro']}/{vista['sev_aviso']})")
        print(f"   chain={vista['chain']!r} reparar_visivel={vista['reparar_visivel']}")

        if MODO in ('ok', 'vazia'):
            conferir('widget verde', vista['classe'] == 'ok', falhas, vista['classe'])
            conferir('sem alerta ativo', vista['titulo'] == 'Nenhum alerta ativo', falhas, vista['titulo'])
            conferir('lista vazia', len(vista['linhas']) == 0, falhas, vista['linhas'])
            conferir('botao de reparo escondido', not vista['reparar_visivel'], falhas)
            conferir('sem contador aceso', not vista['sev_erro_on'] and not vista['sev_aviso_on'], falhas)

        elif MODO == 'aviso':
            conferir('widget amarelo', vista['classe'] == 'aviso', falhas, vista['classe'])
            conferir('3 alertas listados', len(vista['linhas']) == 3, falhas, len(vista['linhas']))
            conferir('titulo conta os alertas', vista['titulo'] == '3 alerta(s) ativo(s)', falhas, vista['titulo'])
            conferir('contador de aviso aceso', vista['sev_aviso'] == '3 aviso' and vista['sev_aviso_on'], falhas, vista['sev_aviso'])
            conferir('contador de erro apagado', vista['sev_erro'] == '0 erro' and not vista['sev_erro_on'], falhas, vista['sev_erro'])
            conferir('sem botao de reparo (nada a reparar)', not vista['reparar_visivel'], falhas)
            texto = ' | '.join(vista['linhas'])
            conferir('lacuna aparece na lista', 'Lacuna' in texto, falhas)
            conferir('orfao transmissao sem ordem na lista', 'Transmissão sem ordem' in texto, falhas)
            conferir('orfao ordem sem transmissao na lista', 'Ordem sem transmissão' in texto, falhas)

        elif MODO == 'erro':
            conferir('widget vermelho', vista['classe'] == 'erro', falhas, vista['classe'])
            conferir('1 alerta ativo', vista['titulo'] == '1 alerta(s) ativo(s)', falhas, vista['titulo'])
            conferir('contador de erro aceso', vista['sev_erro'] == '1 erro' and vista['sev_erro_on'], falhas, vista['sev_erro'])
            conferir('alerta e de chain quebrada', 'Chain quebrada' in ' | '.join(vista['linhas']), falhas, vista['linhas'])
            conferir('botao de reparo VISIVEL', vista['reparar_visivel'], falhas)
            conferir('chain acusada na tela', 'QUEBRADA' in vista['chain'], falhas, vista['chain'])

            print('3. clicando em "Reparar chain" na propria pagina...')
            cdp.js("document.getElementById('btn-reparar').click()")
            voltou = cdp.esperar(
                "document.getElementById('widget-alertas').className === 'ok'", timeout=20)
            conferir('widget voltou a verde depois do reparo', voltou, falhas)

            depois = cdp.js(LEITURA)
            print(f"   pos-reparo: titulo={depois['titulo']!r} chain={depois['chain']!r}")
            print(f"   toasts: {depois['toasts']}")
            conferir('sem alerta ativo', depois['titulo'] == 'Nenhum alerta ativo', falhas, depois['titulo'])
            conferir('lista de alertas esvaziou', len(depois['linhas']) == 0, falhas, depois['linhas'])
            conferir('chain nao esta mais quebrada', 'QUEBRADA' not in depois['chain'], falhas, depois['chain'])
            conferir('botao de reparo sumiu', not depois['reparar_visivel'], falhas)
            juntos = ' | '.join(depois['toasts'])
            conferir('toast de reparo apareceu', 'reparad' in juntos.lower(), falhas, juntos)
            conferir('toast de resolvido apareceu (reconciliacao)', 'Resolvido' in juntos, falhas, juntos)

        if PNG:
            os.makedirs(os.path.dirname(PNG), exist_ok=True)
            shot = cdp.cmd('Page.captureScreenshot', format='png')
            with open(PNG, 'wb') as f:
                f.write(base64.b64decode(shot['data']))
            print(f'4. captura: {PNG}')

        print(f"RESULTADO ({MODO}): {len(falhas)} falha(s)"
              + ('' if not falhas else ' -> ' + '; '.join(falhas)))
    finally:
        chrome.terminate()
        try:
            chrome.wait(timeout=10)
        except Exception:
            chrome.kill()
        shutil.rmtree(PERFIL, ignore_errors=True)

    return 1 if falhas else 0


if __name__ == '__main__':
    sys.exit(main())
