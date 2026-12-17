"""067 — Fase 9/10 na TELA DE VERDADE: o /admin real (admin/index.html + admin/admin.js).

Sobe o servidor REAL (Handler de ground/api.py) num banco de prova, abre o /admin no Chrome
(headless, CDP), entra com uma sessao de verdade, clica o item de menu novo "Trilha de auditoria" e
le o que o admin ve:

  1. a tela monta (selo, contadores, alertas, tabela empresa -> embarcacao)
  2. a cadeia esta' QUEBRADA -> selo vermelho + alerta de ERRO + alerta de orfao
  3. o AudioContext do alarme e' criado (o som tem por onde sair) e o botao de som alterna
  4. clicar "Reparar cadeia" -> reparo de verdade + recado na tela + selo volta a verde
  5. a tabela consolidada tem os eventos que o proprio sistema gravou

Uso:  python audit/prova-admin-real-fase5-cdp.py
"""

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
sys.path.insert(0, PACOTE)

import trilha  # noqa: E402

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORTA_CDP = 9226
PERFIL = os.path.join(os.environ.get('TEMP', '/tmp'), '067-chrome-cdp-admin-real')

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

    def esperar(self, expr, timeout=25, intervalo=0.3):
        fim = time.time() + timeout
        while time.time() < fim:
            try:
                if self.js(expr):
                    return True
            except Exception:
                pass
            time.sleep(intervalo)
        return False


LEITURA = """(() => {
  const caixa = document.getElementById('trilha-alertas');
  if (!caixa) return null;
  const selo = caixa.querySelector('.tr-selo');
  return {
    selo: selo ? selo.textContent : '',
    seloClasse: selo ? selo.className : '',
    alertas: [...caixa.querySelectorAll('.tr-alerta')].map((li) => li.textContent.trim()),
    classes: [...caixa.querySelectorAll('.tr-alerta')].map((li) => li.className),
    contadores: [...caixa.querySelectorAll('.tr-conta')].map((c) => c.textContent.trim()),
    vazio: !!caixa.querySelector('.tr-vazio'),
    botoes: [...document.querySelectorAll('.tr-barra button')].map((b) => b.textContent.trim()),
    linhas: document.querySelectorAll('#trilha-tabela tr').length,
    texto: document.getElementById('tela').textContent,
    som_ligado: TRILHA.somLigado,
    tem_contexto_audio: !!TRILHA.contexto,
  };
})()"""


def main():
    tmp = tempfile.mktemp(suffix='.db')
    os.environ['LECSOR_BANCO'] = tmp
    import api  # noqa: E402
    api.BANCO = Path(tmp)
    api.inicializar(semear_demo=False)

    # contexto + eventos gravados PELO SISTEMA
    con = sqlite3.connect(tmp, timeout=30)
    try:
        for tabela, campos in (
            ('clientes', {'id': 'cli-1', 'nome': 'Armador Exemplo'}),
            ('embarcacoes', {'id': 'BARCO-01', 'cliente_id': 'cli-1', 'nome': 'Barco 01'}),
            ('cameras', {'id': 'cam-1', 'embarcacao_id': 'BARCO-01', 'rotulo': 'Camera 1', 'fluxo_id': 'fx-1'}),
            ('usuarios', {'id': 'u-adm', 'email': 'admin@lecsor.com.br', 'nome': 'Admin de prova',
                          'papel': 'admin', 'senha_hash': 'x', 'salt': 'x', 'interacoes': 1}),
        ):
            validos = {r[1] for r in con.execute(f'PRAGMA table_info({tabela})')}
            campos = {k: v for k, v in campos.items() if k in validos}
            con.execute(f"INSERT OR REPLACE INTO {tabela} ({','.join(campos)}) "
                        f"VALUES ({','.join('?' * len(campos))})", tuple(campos.values()))
        con.commit()
    finally:
        con.close()

    api.enfileirar_ordem('BARCO-01', 'cam-1', 'fx-1', 'iniciar', 'prova da tela real')
    api.publicar_config('BARCO-01', 'cam-1', 'alvo_kbps', '2000', 'terra')
    api.registrar_gravacao_comecou({'id': 'TX-1', 'embarcacao_id': 'BARCO-01',
                                    'usuario_email': 'cliente@x.com', 'camera_id': 'cam-1'})
    api.registrar_gravacao_pronta('TX-1', {'bytes': 2048, 'segundos': 5})
    # uma transmissao SEM ordem -> evento orfao (alerta AVISO)
    con = sqlite3.connect(tmp, timeout=30)
    try:
        colunas = {r[1] for r in con.execute('PRAGMA table_info(transmissoes)')}
        campos = {'id': 'TX-9', 'seq': 9, 'embarcacao_id': 'BARCO-01', 'camera_id': 'cam-1',
                  'fluxo_id': 'fx-1', 'usuario_email': 'cliente@x.com', 'segundos_max': 600,
                  'criada_em': '2026-12-17T12:00:00Z', 'batimento_em': '2026-12-17T12:00:00Z',
                  'termina_em': '', 'estado': 'pedida', 'motivo': ''}
        campos = {k: v for k, v in campos.items() if k in colunas}
        con.execute(f"INSERT INTO transmissoes ({','.join(campos)}) "
                    f"VALUES ({','.join('?' * len(campos))})", tuple(campos.values()))
        con.commit()
    finally:
        con.close()
    api.guardar_estado_real('BARCO-01', [{'camera_id': 'cam-1', 'estado': 'no_ar', 'motivo': '',
                                          'fluxo_id': 'fx-1', 'desde': '', 'gravando': False,
                                          'versao_desejo': 1}])

    # quebra a cadeia de verdade -> alerta de ERRO
    conn = trilha._conectar_sem_gatilhos(tmp)
    try:
        conn.execute("UPDATE eventos_auditoria SET detalhes='{\"forcado\":1}' "
                     "WHERE rowid=(SELECT rowid FROM eventos_auditoria ORDER BY rowid ASC LIMIT 1)")
        conn.commit()
    finally:
        conn.close()
    ok, quebras = trilha.validar_integridade(db_path=tmp)
    print(f'banco de prova: {tmp}\ncadeia quebrada de proposito: ok={ok} quebras={len(quebras)}')

    # sessao de verdade (cookie `sessao`) — sem digitar senha em campo nenhum
    token = api.criar_sessao('u-adm', 'probe-cdp-067')

    servidor = api.ThreadingHTTPServer(('127.0.0.1', 0), api.Handler)
    porta = servidor.server_address[1]
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    print(f'API/site REAL em http://127.0.0.1:{porta}/admin\n')

    if os.path.isdir(PERFIL):
        shutil.rmtree(PERFIL, ignore_errors=True)
    chrome = subprocess.Popen([
        CHROME, '--headless=new', f'--remote-debugging-port={PORTA_CDP}', f'--user-data-dir={PERFIL}',
        '--no-first-run', '--no-default-browser-check', '--disable-gpu', '--window-size=1400,1000',
        'about:blank'])
    cdp = None
    try:
        cdp = Cdp(_ws_url())
        cdp.cmd('Network.enable')
        cdp.cmd('Page.enable')
        cdp.cmd('Network.setCookie', name='sessao', value=token, domain='127.0.0.1', path='/')
        cdp.cmd('Page.navigate', url=f'http://127.0.0.1:{porta}/admin')
        # O menu existe no HTML ANTES de o admin.js rodar (e o `abrir()` põe a tela em 'frota'): a
        # espera e' a FUNCAO existir, nunca so' o botao — clicar cedo o app desfaz.
        conferir('a tela do /admin carrega com a sessao e o admin.js pronto',
                 cdp.esperar("typeof telaTrilha === 'function' && typeof A !== 'undefined'", 40))

        cdp.cmd('Runtime.evaluate', expression="window.confirm = () => true")   # reparo sem dialogo
        cdp.js("document.querySelector('.item[data-tela=\"trilha\"]').click()")
        conferir('o clique no menu leva para a tela da trilha', cdp.esperar("A.tela === 'trilha'", 10))
        conferir('a tela "Trilha de auditoria" monta', cdp.esperar("!!document.getElementById('trilha-alertas')", 25))
        conferir('o painel de alertas e a tabela consolidada desenham',
                 cdp.esperar("document.querySelectorAll('#trilha-tabela tr').length > 1", 25))

        d = cdp.js(LEITURA)
        print(f'\n1. o que o admin ve (cadeia quebrada):\n   selo: {d["selo"]}\n'
              f'   contadores: {d["contadores"]}\n   alertas: {len(d["alertas"])}\n'
              f'   linhas na tabela: {d["linhas"]}')
        for a in d['alertas']:
            print(f'     - {a[:110]}')
        conferir('o selo acusa cadeia QUEBRADA', 'QUEBRADA' in d['selo'], d['selo'])
        conferir('o alerta de erro esta' + ' listado na tela', any('Erro' in a for a in d['alertas'])
                 and any('erro' in c for c in d['classes']), d['alertas'][:1])
        # PARIDADE: o que a tela mostra e' EXATAMENTE o que a API responde (nada inventado na tela).
        paridade = cdp.js("(async () => { const r = await fetch('/api/trilha/alertas'); const j = await r.json();"
                          " return {api: j.total, tela: document.querySelectorAll('#trilha-alertas .tr-alerta').length,"
                          " severidade: j.por_severidade}; })()", await_promise=True)
        conferir('a tela mostra EXATAMENTE os alertas que a API reporta (paridade)',
                 paridade.get('api') == paridade.get('tela'), paridade)
        conferir('os contadores por severidade aparecem', len(d['contadores']) == 3, d['contadores'])
        conferir('a tabela consolidada traz os eventos do sistema', d['linhas'] >= 2, f"{d['linhas']} linhas")
        conferir('os botoes (reparar / som / atualizar) estao na tela',
                 any('Reparar' in b for b in d['botoes']) and any('Som' in b for b in d['botoes']),
                 d['botoes'])
        badge = cdp.js("(() => { const s = document.querySelector('.item[data-tela=\"trilha\"] .tr-badge');"
                       " return s ? {texto: s.textContent, classe: s.className} : null; })()")
        conferir('o MENU carrega o contador de alertas (selo vermelho com o numero)',
                 bool(badge) and badge.get('texto') == '1' and 'ruim' in (badge.get('classe') or ''),
                 badge)

        # O SOM: a primeira pintura NAO apita (por desenho). Para exercitar o caminho automatico de
        # verdade (mudanca de conjunto -> alarme), o sentinela faz o codigo ver "mudou" e tocar.
        som = cdp.js("(async () => { TRILHA.ultimaChave = 'sentinela-de-prova';"
                     " await carregarTrilha(); return {contexto: !!TRILHA.contexto, ligado: TRILHA.somLigado}; })()",
                     await_promise=True)
        conferir('uma MUDANCA de alertas dispara o alarme (AudioContext criado)',
                 som.get('contexto') is True, som)
        png = os.path.join(AQUI, 'capturas', 'fase5-admin-real-quebrada.png')
        os.makedirs(os.path.dirname(png), exist_ok=True)
        dados_png = cdp.cmd('Page.captureScreenshot', format='png')
        Path(png).write_bytes(__import__('base64').b64decode(dados_png['data']))
        print(f'   captura: {png}')

        # ---- alternar o som ----
        r = cdp.js("(() => { const b=[...document.querySelectorAll('.tr-barra button')].find(x=>/Som/.test(x.textContent));"
                   "b.click(); const depois=b.textContent; b.click(); return {depois, ligado: TRILHA.somLigado}; })()")
        conferir('o botao de som desliga e volta a ligar', r.get('ligado') is True and 'desligado' in r.get('depois', ''),
                 r)

        # ---- REPARAR pela tela ----
        print('\n2. clicando "Reparar cadeia" na tela:')
        cdp.js("[...document.querySelectorAll('.tr-barra button')].find(b => /Reparar/.test(b.textContent)).click()")
        conferir('a cadeia volta a INTEGRA na tela', cdp.esperar("(document.querySelector('.tr-selo')||{}).textContent.includes('íntegra')", 30))
        conferir('os alertas somem da tela',
                 cdp.esperar("!!document.querySelector('#trilha-alertas .tr-vazio')", 20))
        d2 = cdp.js(LEITURA)
        print(f'   selo: {d2["selo"]}\n   recado: {"reparad" in d2["texto"].lower()}')
        conferir('a tela mostra o recado do reparo (nao e silencioso)',
                 'reparad' in d2['texto'].lower(), d2['texto'][-160:])
        conferir('o contador do menu some depois do reparo',
                 cdp.esperar("!document.querySelector('.item[data-tela=\"trilha\"] .tr-badge')", 25))
        png2 = os.path.join(AQUI, 'capturas', 'fase5-admin-real-reparada.png')
        Path(png2).write_bytes(__import__('base64').b64decode(
            cdp.cmd('Page.captureScreenshot', format='png')['data']))
        print(f'   captura: {png2}')

        ok, quebras = trilha.validar_integridade(db_path=tmp)
        conferir('no BANCO a cadeia ficou integra de verdade', ok is True, quebras)
        conferir('o reparo ficou registrado na trilha (trilha.reparada)',
                 trilha.contar(db_path=tmp, tipo='trilha.reparada') == 1,
                 trilha.contar(db_path=tmp, tipo='trilha.reparada'))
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
