#!/usr/bin/env python3
"""074/F14 (prova) — o GRÁFICO RESPONDE ao hover/toque: tooltip com horário + valor do PONTO, ponto
destacado e linha-guia; um componente só para os quatro cards; o hover sobrevive ao redesenho de 30 s e, se o
ponto sair da janela, a tooltip DECLARA e fecha.

Pedido do dono (29/12/2026 12:07, com foto dos gráficos de saúde): *"passar o mouse sobre os gráficos e ver as
informações daquele ponto"* — tooltip com horário do ponto e valor medido, na unidade do card (CPU %, memória %,
disco %, rede Mbps); ponto destacado e linha-guia vertical; nos quatro cards e em qualquer série que use o MESMO
componente; sem quebrar a atualização automática; toque/arraste em tablet/TV.

MEDIDO no DOM REAL (Playwright/Chromium, servido pelo próprio bordo): a série é servida por interceptação de
`/api/bordo/serie` — o painel desenha pelo caminho de produção — e a medida é do tooltip aberto, ponto a ponto,
com o horário e o valor CONFERINDO com o ponto da série.

Tem de FALHAR na 0.94.0: lá não existe handler de hover nem tooltip (`grep mousemove|pointermove|touchstart` = 0
linhas no `bordo/index.html`) — mover o mouse sobre a série não muda nada.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

RAIZ = pathlib.Path(__file__).resolve().parents[1]
BORDO = (RAIZ / "bordo" / "index.html").read_text(encoding="utf-8")
PROVA = RAIZ / "_reversa_forward" / "074-o-disco-que-lota-e-o-vivo-que-nao-sobe" / "prova"

falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


try:
    from playwright.sync_api import sync_playwright
except Exception as e:  # noqa: BLE001
    print(f"PROVA: NAO MEDIDA — playwright indisponivel ({type(e).__name__}: {e})")
    sys.exit(1)


def _chromium() -> str:
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    achados = sorted(base.glob("chromium-*/chrome-win64/chrome.exe"), reverse=True)
    return str(achados[0]) if achados else ""


# ---------------------------------------------------------------- a série da prova (um ponto por minuto)
AGORA = dt.datetime.now().astimezone()
N = 12
PONTOS = []
for i in range(N):
    t = AGORA - dt.timedelta(minutes=(N - 1 - i) + 180)      # o último ponto é de 3 h atrás
    PONTOS.append({"t": t.isoformat(timespec="seconds"),
                   "cpu": 10.0 + 2 * i, "mem": 40.0 + i, "disco": 55.0 + i, "rede_mbps": 3.0 + 0.5 * i})
ALVO = 7                                                     # um ponto ANTIGO da série (não o último)
P_ALVO = PONTOS[ALVO]
HORA_ALVO = P_ALVO["t"][11:16]                               # o que a tooltip tem de declarar
L, A, M = 600, 120, 8
X_ALVO = M + (ALVO / (N - 1)) * (L - 2 * M)                  # mesma geometria do componente
Y_CPU = A - M - (P_ALVO["cpu"] / 100.0) * (A - 2 * M)

print(f"(vigia) série de prova: {N} pontos de 60 s, o último 3 h atrás | alvo = ponto {ALVO} "
      f"({HORA_ALVO}, cpu {P_ALVO['cpu']:.1f} %)")

# ---------------------------------------------------------------- o que a prova mede, no DOM
MEDIR = """(args) => {
  const svg = document.querySelector('#g-cpu');
  const r = svg.getBoundingClientRect();
  return { left: r.left, top: r.top, width: r.width, height: r.height,
           curva: !!document.querySelector('.curva-tip'),
           tips: document.querySelectorAll('.curva-tip').length,
           tem_plotados: typeof PLOTADOS !== 'undefined',
           tem_desenhar: typeof desenharCurva === 'function' };
}"""

TEXTO_TIP = """(rot) => {
  const tip = document.querySelector('#tip-' + rot);
  const svg = document.querySelector('#g-' + rot);
  const guia = svg ? svg.querySelector('.guia') : null;
  const dest = svg ? svg.querySelector('.destaque') : null;
  // A guia é uma LINHA VERTICAL: a caixa dela tem largura ZERO (medir `width > 0` reprovava a guia desenhada
  // — medido na bancada). Para ela a medida é a ALTURA; para a tooltip e o ponto, a caixa normal.
  const vis = (el) => !!el && el.style.display !== 'none' && el.getBoundingClientRect().width > 0;
  const vis_linha = (el) => !!el && el.style.display !== 'none' && el.getBoundingClientRect().height > 0;
  return {
    existe: !!tip,
    visivel: vis(tip),
    estado: tip ? tip.getAttribute('data-tip-estado') : null,
    hora: tip ? tip.getAttribute('data-tip-hora') : null,
    valor: tip ? tip.getAttribute('data-tip-valor') : null,
    antigo: tip ? tip.getAttribute('data-tip-antigo') : null,
    texto: tip ? tip.textContent.replace(/\\s+/g, ' ').trim() : '',
    guia_visivel: vis_linha(guia),
    guia_x: guia ? Number(guia.getAttribute('x1')) : null,
    guia_x2: guia ? Number(guia.getAttribute('x2')) : null,
    dest_visivel: vis(dest),
    dest_x: dest ? Number(dest.getAttribute('cx')) : null,
    dest_y: dest ? Number(dest.getAttribute('cy')) : null,
  };
}"""

print("(A) hover num ponto ANTIGO da série: tooltip com horário e valor na unidade do card, destaque e guia")
with sync_playwright() as pw:
    nav = pw.chromium.launch(executable_path=_chromium() or None, args=["--no-sandbox"])

    class SemLog(SimpleHTTPRequestHandler):
        def log_message(self, *a):  # noqa: D102
            pass

    servidor = ThreadingHTTPServer(("127.0.0.1", 0), partial(SemLog, directory=str(RAIZ)))
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    porta = servidor.server_address[1]

    pag = nav.new_page(viewport={"width": 1280, "height": 900})

    # A SÉRIE da prova entra pelo caminho de produção (`/api/bordo/serie`) — o painel desenha sozinho.
    pag.route("**/api/bordo/serie*", lambda route: route.fulfill(
        status=200, content_type="application/json",
        body=json.dumps({"pontos": PONTOS, "origem": "prova F14"})))
    pag.route("**/api/bordo", lambda route: route.fulfill(
        status=200, content_type="application/json",
        body=json.dumps({"retrato": {"cpu_pct": PONTOS[-1]["cpu"], "memoria_pct": PONTOS[-1]["mem"]},
                         "discos": [{"nome": "hd do radar", "usado_pct": PONTOS[-1]["disco"]}],
                         "rede": {"total": {"taxa_mbps": PONTOS[-1]["rede_mbps"]}}})))
    pag.goto(f"http://127.0.0.1:{porta}/bordo/index.html", wait_until="load")
    pag.wait_for_timeout(900)
    # o card da CPU tem de estar DENTRO da viewport: o mouse de verdade só alcança o que está em tela
    pag.evaluate("() => { document.querySelector('#g-cpu').scrollIntoView({ block: 'center' }); }")
    pag.wait_for_timeout(250)

    g = pag.evaluate(MEDIR, {})
    print("      geometria do card CPU:", {k: round(v, 1) if isinstance(v, float) else v for k, v in g.items()})
    ok(g["width"] > 0, "o card da CPU está desenhado (medido)")
    if not g["tem_desenhar"]:
        ok(False, "0.94.0: não existe o componente do gráfico com a medida do hover (VERMELHO esperado)")

    # o ponto alvo, em coordenadas de tela: x do viewBox → px, e o y pela mesma escala do desenho
    cx = g["left"] + (X_ALVO / L) * g["width"]
    cy = g["top"] + (Y_CPU / A) * g["height"]
    print(f"      alvo em tela: ({cx:.0f}, {cy:.0f})")

    pag.mouse.move(cx, cy)
    pag.wait_for_timeout(250)
    t = pag.evaluate(TEXTO_TIP, "cpu")
    print("      tooltip:", {k: t[k] for k in ("existe", "visivel", "estado", "hora", "valor", "antigo", "texto")})

    ok(t["existe"], "existe tooltip no card da CPU (criada pelo próprio componente)")
    ok(t["visivel"], "o hover ABRE a tooltip")
    ok(t["estado"] == "ponto", "a tooltip declara que é um ponto medido (`data-tip-estado=ponto`)")
    ok(t["hora"] == HORA_ALVO, f"a tooltip traz o HORÁRIO do ponto ({HORA_ALVO} — conferido com a série)")
    ok(abs(float(t["valor"] or -1) - P_ALVO["cpu"]) < 0.05,
       f"a tooltip traz o VALOR daquele ponto (cpu {P_ALVO['cpu']:.1f} %)")
    ok("%" in t["texto"] and "h" in t["texto"].lower(), "o valor sai na UNIDADE do card (%) e o ponto antigo vem datado")
    ok(t["antigo"] == "1", "o ponto é declarado ANTIGO (não é o último da série)")
    ok(t["guia_visivel"] and abs((t["guia_x"] or -1) - X_ALVO) < 2.0,
       "há LINHA-GUIA vertical no x do ponto (medida no DOM)")
    ok(t["guia_x"] == t["guia_x2"], "a guia é vertical (x1 = x2)")
    ok(t["dest_visivel"] and abs((t["dest_x"] or -1) - X_ALVO) < 2.0 and abs((t["dest_y"] or -1) - Y_CPU) < 2.5,
       "o PONTO está destacado no lugar exato da série (cx/cy conferidos)")
    pag.locator(".curvas").screenshot(path=str(PROVA / "f14-1-tooltip-num-ponto-antigo.png"))
    print("      print:", PROVA / "f14-1-tooltip-num-ponto-antigo.png")

    # ------------------------------------------------------------------ (B) os QUATRO cards, um componente
    print("(B) os quatro cards respondem pela MESMA implementação (sem duplicação por card)")
    esperado = {"cpu": ("cpu", "%"), "mem": ("mem", "%"), "disco": ("disco", "%"), "rede": ("rede_mbps", " Mbps")}
    for rot, (chave, unidade) in esperado.items():
        sg = pag.evaluate(MEDIR, {})
        alvo_i = ALVO
        rr = pag.evaluate("""(rot) => { const s = document.querySelector('#g-' + rot); const r = s.getBoundingClientRect();
                              return {left: r.left, top: r.top, width: r.width, height: r.height}; }""", rot)
        x_alvo = M + (alvo_i / (N - 1)) * (L - 2 * M)
        teto = 100.0 if chave != "rede_mbps" else max(p[chave] for p in PONTOS) * 1.15
        y_alvo = A - M - (min(teto, PONTOS[alvo_i][chave]) / teto) * (A - 2 * M)
        pag.mouse.move(rr["left"] + (x_alvo / L) * rr["width"], rr["top"] + (y_alvo / A) * rr["height"])
        pag.wait_for_timeout(180)
        tt = pag.evaluate(TEXTO_TIP, rot)
        print(f"      {rot}: estado={tt['estado']} hora={tt['hora']} valor={tt['valor']} texto={tt['texto'][:46]!r}")
        ok(tt["visivel"] and tt["hora"] == HORA_ALVO,
           f"o card {rot.upper()} mostra o horário do ponto ({HORA_ALVO}) pelo mesmo componente")
        ok(abs(float(tt["valor"] or -1) - PONTOS[alvo_i][chave]) < 0.06,
           f"o card {rot.upper()} mostra o valor daquele ponto na SUA unidade ({chave})")
        ok(unidade.strip() in tt["texto"], f"o card {rot.upper()} escreve a unidade do card no valor")
    g2 = pag.evaluate(MEDIR, {})
    ok(g2["tips"] == 4, "existem QUATRO tooltips — uma por card, criadas pelo componente (não no HTML)")

    # ------------------------------------------------- (C) o redesenho de 30 s com a tooltip aberta
    print("(C) a série é redesenhada com a tooltip aberta: o MESMO ponto continua ativo (não some, não pula)")
    pag.mouse.move(g["left"] + (X_ALVO / L) * g["width"], g["top"] + (Y_CPU / A) * g["height"])
    pag.wait_for_timeout(200)
    antes = pag.evaluate(TEXTO_TIP, "cpu")
    pag.evaluate("(pontos) => { desenharCurva(CURVAS[0], pontos); }", PONTOS)   # o redesenho de 30 s
    pag.wait_for_timeout(150)
    depois = pag.evaluate(TEXTO_TIP, "cpu")
    print("      antes:", antes["hora"], antes["valor"], "| depois:", depois["hora"], depois["valor"])
    ok(depois["visivel"] and depois["estado"] == "ponto", "depois do redesenho a tooltip continua aberta")
    ok(depois["hora"] == antes["hora"] and depois["valor"] == antes["valor"],
       "o MESMO ponto continua ativo — a tooltip não some nem pula para outro valor")
    ok(depois["guia_visivel"] and depois["dest_visivel"], "o destaque e a guia voltam com a série redesenhada")

    # ------------------------------------------------- (D) o ponto saiu da janela
    print("(D) o ponto sai da janela (a série rolou): a tooltip DECLARA e fecha")
    pag.evaluate("(pontos) => { desenharCurva(CURVAS[0], pontos); }", PONTOS[9:])
    pag.wait_for_timeout(150)
    d = pag.evaluate(TEXTO_TIP, "cpu")
    print("      tooltip:", d["estado"], "|", d["texto"][:60])
    ok(d["estado"] == "saiu-da-janela", "a tooltip declara `ponto saiu da janela` (não fica com valor vencido)")
    ok("saiu da janela" in d["texto"], "o texto diz que o ponto saiu da janela")

    # ------------------------------------------------- (E) TOQUE (tablet/TV)
    print("(E) toque e arrasto mostram o MESMO tooltip (mesmo caminho de código, Pointer Events)")
    pag.evaluate("(pontos) => { desenharCurva(CURVAS[0], pontos); }", PONTOS)
    pag.wait_for_timeout(120)
    pag.evaluate("""(args) => {
      const svg = document.querySelector('#g-cpu');
      const r = svg.getBoundingClientRect();
      const cx = r.left + (args.x / 600) * r.width, cy = r.top + (args.y / 120) * r.height;
      const p = { clientX: cx, clientY: cy, pointerId: 7, pointerType: 'touch', bubbles: true, isPrimary: true };
      svg.dispatchEvent(new PointerEvent('pointerdown', p));
      svg.dispatchEvent(new PointerEvent('pointermove', p));
    }""", {"x": X_ALVO, "y": Y_CPU})
    pag.wait_for_timeout(200)
    toque = pag.evaluate(TEXTO_TIP, "cpu")
    print("      toque:", toque["estado"], toque["hora"], toque["valor"])
    ok(toque["visivel"] and toque["estado"] == "ponto" and toque["hora"] == HORA_ALVO,
       "o TOQUE abre o mesmo tooltip, com o mesmo horário e valor (tablet/TV)")
    pag.evaluate("""() => { const svg = document.querySelector('#g-cpu');
      const p = { pointerId: 7, pointerType: 'touch', bubbles: true };
      svg.dispatchEvent(new PointerEvent('pointerup', p)); }""")
    pag.wait_for_timeout(120)
    solto = pag.evaluate(TEXTO_TIP, "cpu")
    ok(solto["visivel"], "depois de soltar o dedo a leitura continua na tela (o operador consegue ler)")
    pag.evaluate("""() => { document.body.dispatchEvent(new PointerEvent('pointerdown',
      { clientX: 1, clientY: 1, pointerId: 9, pointerType: 'touch', bubbles: true })); }""")
    pag.wait_for_timeout(120)
    fora = pag.evaluate(TEXTO_TIP, "cpu")
    ok(not fora["visivel"], "tocar FORA do gráfico fecha a tooltip")

    nav.close()

# ------------------------------------------------- (F) o código: um componente só, medida por arquivo:linha
print("(F) o código: um componente para os quatro cards e os quatro caminhos do requisito (arquivo:linha)")
ok(BORDO.count("function desenharCurva(") == 1,
   "existe UM componente de série (`desenharCurva`) — nenhuma cópia por card")
ok(BORDO.count("ligarHover(cfg)") >= 2 and "for (const cfg of CURVAS) ligarHover(cfg)" in BORDO,
   "o hover é ligado por uma única chamada sobre `CURVAS` (os quatro cards)")
ok("pointermove" in BORDO and "pointerdown" in BORDO and "touch-action" in BORDO,
   "hover e toque entram por Pointer Events (`pointermove`/`pointerdown` + `touch-action`)")
ok("saiu-da-janela" in BORDO and "declararSaida" in BORDO,
   "o ponto fora da janela é DECLARADO (`declararSaida` → `data-tip-estado=saiu-da-janela`)")
ok("reaplicarHover" in BORDO and "HOVER[cfg.rotulo]" in BORDO,
   "o instante ativo é guardado fora do svg e reaplicado no redesenho (`reaplicarHover`)")
ok(".curva-tip" in BORDO and "position: absolute" in BORDO,
   "a tooltip é um div posicionado FORA do svg (o `innerHTML = ''` do redesenho não a apaga)")

print()
if falhas:
    print(f"PROVA: VERMELHA — {len(falhas)} falha(s): " + " | ".join(falhas[:8]))
    sys.exit(1)
print("PROVA: VERDE — o gráfico responde ao hover e ao toque com o ponto medido, num componente só, "
      "sobrevivendo ao redesenho")
