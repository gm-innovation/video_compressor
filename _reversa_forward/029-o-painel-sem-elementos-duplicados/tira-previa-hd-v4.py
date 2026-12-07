"""Prévia 029 — tira a imagem do painel v4 (o desenho sem elementos duplicados) e CONTA os fatos
repetidos no DOM renderizado (a régua do 'depois').  Uso: python scratch/tira-previa-hd-v4.py"""
import pathlib
from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[1]
alvo = (RAIZ / "scratch" / "preview-hd-painel-v4.html")
saida = RAIZ / "scratch" / "preview-hd-painel-v4.png"
for css in ("vms.css", "admin.css", "dashboard.css"):
    print("css", css, "->", (RAIZ / "fronts" / css).exists())

with sync_playwright() as p:
    b = None
    for canal in ("chrome", "msedge", None):
        try:
            b = p.chromium.launch(channel=canal) if canal else p.chromium.launch()
            break
        except Exception as e:                      # noqa: BLE001
            print("canal", canal, "falhou:", str(e)[:100])
    pg = b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
    pg.goto(alvo.resolve().as_uri())
    pg.wait_for_timeout(900)
    pg.screenshot(path=str(saida), full_page=True)
    medidas = pg.evaluate("""() => {
      const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect();
        return {x:Math.round(b.x), y:Math.round(b.y), w:Math.round(b.width), h:Math.round(b.height)}; };
      const alvo0 = document.querySelector('.cartao') || document.body;
      const t = (alvo0.innerText || '');
      const conta = (agulha) => (t.match(new RegExp(agulha.replace(/[.*+?^${}()|[\\]\\\\]/g,'\\\\$&'), 'gi')) || []).length;
      return { painel:r('.hd-painel'), cartao1:r('.hd-cartao'), acoes:r('.hd-acoes'), saude:r('.saude-final'),
               cota:conta('cota'), 'cota de gravação':conta('cota de gravação'), 'livre':conta('livre'),
               'escolha do admin':conta('escolha do admin'), 'sem câmeras':conta('sem câmeras|Nenhuma câmera'),
               'sem retorno':conta('sem retorno'), 'cam-device':conta('cam-device'),
               'app do PC de captura':conta('app do PC de captura') };
    }""")
    print("MEDIDAS v4:", medidas)
    b.close()
print("png:", saida.stat().st_size, "bytes ->", saida)
