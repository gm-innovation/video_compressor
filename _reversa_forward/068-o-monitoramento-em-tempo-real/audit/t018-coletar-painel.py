"""068 / T018 — coleta lado a lado do PAINEL REAL (/admin) para o aceite de campo do dono.

O aceite do T018 e' humano: o dono olha o painel e o PC de bordo ao mesmo tempo. Este script NÃO julga
nada — ele so' carimba, ciclo a ciclo, o que o painel REAL mostra (hora do relogio da tela, a idade do
retrato de cada embarcacao e um print), para que a comparacao com a maquina de bordo fique registrada em
arquivo em vez de "de olho".

Uso (da raiz do repo), ja' com a rede da LECSOR:

    uv run --with websocket-client --python 3.14 python \
        _reversa_forward/068-o-monitoramento-em-tempo-real/audit/t018-coletar-painel.py \
        [url] [--ciclos 4] [--passo 10]

Saida: tabela no terminal + `audit/t018-coleta.md` + prints em `audit/capturas/t018-ciclo-*.png`.
A coluna "no PC de bordo" sai em BRANCO: quem preenche e' o dono, olhando a maquina.
"""

import argparse
import base64
import json
import os
import subprocess
import sys
import time
import urllib.request

import websocket  # websocket-client

AQUI = os.path.dirname(os.path.abspath(__file__))
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORTA_CDP = 9231
PERFIL = os.path.join(os.environ.get('TEMP', '/tmp'), 't018-chrome-cdp')
URL_PADRAO = 'http://187.127.60.250:8085/admin'

LEITURA = """(() => {
  const tela = document.getElementById('tela');
  const idade = (sel) => [...document.querySelectorAll(sel)].map((e) => (e.textContent || '').replace(/\\s+/g, ' ').trim());
  return {
    status: (document.getElementById('status-atualizar') || {}).textContent || '',
    quando: (document.querySelector('.dash-quando') || {}).textContent || '',
    idades: idade('.dash-idade, .dash-quando'),
    kpis: idade('.dash-kpi'),
    itens: idade('.dash-item'),
    tela_pronta: !!tela,
  };
})()"""


def _ws_url(timeout=60):
    fim = time.time() + timeout
    while time.time() < fim:
        try:
            for alvo in json.load(urllib.request.urlopen(f'http://127.0.0.1:{PORTA_CDP}/json/list', timeout=3)):
                if alvo.get('type') == 'page':
                    return alvo['webSocketDebuggerUrl']
        except Exception:
            pass
        time.sleep(0.5)
    raise RuntimeError('CDP nao respondeu (o Chrome abriu?)')


class Cdp:
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=60, suppress_origin=True)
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

    def js(self, expr):
        return self.cmd('Runtime.evaluate', expression=expr, returnByValue=True).get('result', {}).get('value')

    def esperar(self, expr, timeout=40):
        fim = time.time() + timeout
        while time.time() < fim:
            try:
                if self.js(expr):
                    return True
            except Exception:
                pass
            time.sleep(0.4)
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('url', nargs='?', default=URL_PADRAO)
    ap.add_argument('--ciclos', type=int, default=4)
    ap.add_argument('--passo', type=float, default=10.0, help='segundos entre leituras (cadencia da tela)')
    args = ap.parse_args()

    chrome = subprocess.Popen([
        CHROME, '--remote-debugging-port=%d' % PORTA_CDP, '--user-data-dir=' + PERFIL,
        '--no-first-run', '--no-default-browser-check', '--window-size=1500,1000', args.url,
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    linhas = []
    try:
        cdp = Cdp(_ws_url())
        cdp.cmd('Page.enable')
        if not cdp.esperar("!!document.getElementById('tela')", timeout=60):
            print('a tela /admin nao carregou (login? rede?) — abortado')
            return 2
        print(f'painel: {args.url}\nciclos: {args.ciclos} · passo: {args.passo:.0f} s\n')
        for i in range(1, args.ciclos + 1):
            t0 = time.time()
            d = cdp.js(LEITURA) or {}
            quando = (d.get('quando') or d.get('status') or '').strip()
            idade = (d.get('idades') or [''])[0] if d.get('idades') else ''
            kpis = ' | '.join((d.get('kpis') or [])[:4])
            png = cdp.cmd('Page.captureScreenshot', format='png').get('data')
            caminho = os.path.join(AQUI, 'capturas', f't018-ciclo-{i}.png')
            os.makedirs(os.path.dirname(caminho), exist_ok=True)
            with open(caminho, 'wb') as fh:
                fh.write(base64.b64decode(png))
            linhas.append((i, time.strftime('%H:%M:%S'), quando, idade, kpis, os.path.basename(caminho)))
            print(f'ciclo {i}: {linhas[-1][1]} · painel diz "{quando}" · idade "{idade}" · {kpis[:70]}')
            if i < args.ciclos:
                time.sleep(max(0.0, args.passo - (time.time() - t0)))
    finally:
        chrome.terminate()

    md = ['# 068 / T018 — coleta do painel real', '',
          f'- URL: `{args.url}`', f'- Ciclos: {args.ciclos} · passo: {args.passo:.0f} s',
          '- Regra do aceite: o painel tem de acompanhar o PC de bordo em **até 2 ciclos (≤ 20 s)**.', '',
          '| ciclo | hora do painel | o painel diz | idade do retrato | KPIs | o que o PC de bordo mostrava | print |',
          '|---|---|---|---|---|---|---|']
    for i, hora, quando, idade, kpis, arquivo in linhas:
        md.append(f'| {i} | {hora} | {quando} | {idade} | {kpis[:80]} | **preencher olhando a máquina** | `{arquivo}` |')
    destino = os.path.join(AQUI, 't018-coleta.md')
    with open(destino, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(md) + '\n')
    print(f'\ncoleta escrita em {destino}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
