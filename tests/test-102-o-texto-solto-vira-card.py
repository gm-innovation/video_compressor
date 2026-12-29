#!/usr/bin/env python3
"""074 F10.5/F10.6 (prova) — o texto que estava SOLTO na grade vira CARD no padrao dos demais.

MEDIDO na bancada (foto do dono, 28/12/2026): "acervo preservado na atualizacao" (verde) e "gravador EM FREIO"
(vermelho) apareciam SOLTOS entre os cards do painel, quebrando a grade, e o card do encoder saia com o texto
partido ("QuickSync (hardware) ao vivo").

O que esta prova mede — no DOM RENDERIZADO (Playwright/Chromium), nao a olho e nao por marca no HTML:
  (1) TODO filho direto do `#painel` e' um CARD (`dash-kpi`): nenhum texto solto na grade;
  (2) nao existe `div.fraco` dentro do painel (era o elemento solto do defeito);
  (3) os quatro avisos que nasceram soltos continuam identificaveis (data-alerta-disco, data-acervo-abandonado,
      data-acervo-preservado, data-gravador) — e agora sao card;
  (4) o CARD do encoder escreve a FRASE UNICA (encoder vigente + teto vigente) no pe', com o valor sendo so' o
      encoder: nada de "QuickSync (hardware) ao vivo" colado;
  (5) print do painel renderizado (prova visual anexada).

Tem de FALHAR antes do conserto: na 0.90.0 os quatro eram `div.fraco` soltos no painel.
"""
from __future__ import annotations

import os
import pathlib
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

RAIZ = pathlib.Path(__file__).resolve().parents[1]
BORDO = RAIZ / "bordo" / "index.html"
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


PAYLOAD = """() => {
  const d = {
    gravacoes: [{ gravando: true, bytes: 5.0e9, blocos: 120, primeiro: '2026-12-01T00:00:00',
                  camera_rotulo: 'Radar de oleo', estado: 'gravando' }],
    gravacao_total: { ok: true, bytes: 5.0e9, cota_gb: 50, blocos: 120, cota_pct: 72,
      alerta_de_disco: { nivel: 'critico', texto: 'o disco chegou a 96% da cota', fora_da_gravacao_gb: 3 },
      acervo_abandonado: { existe: true, bytes: 2.0e8, arquivos: 12,
                           pastas: [{ caminho: 'D:/antigo', gb: 0.2 }] },
      acervo_preservado: { existe: true, blocos: 6, arquivos: 7, gb: 0.4,
                           para: 'C:/Users/muse/AppData/Local/LECSOR/hd', quando: '2026-12-28 16:20:00' } },
    gravador: { freio: true, tentativa: 93, espera_s: 120, viveu_s: 2, motivo: 'orfao da versao anterior',
                texto: 'gravador EM FREIO (tentativa 93, espera 120s) - orfao da versao anterior' },
    encode: { hardware: true, encoder: 'h264_qsv', encoder_nome: 'QuickSync (hardware)', teto: 2,
              texto: 'encoder vigente: QuickSync (hardware) - teto de 2 envio(s) ao vivo ao mesmo tempo' },
    orfaos: { quando: '2026-12-28T17:00:00', encerrados: [12345, 12346], teimosos: [], duvidas: [],
              versao_anterior: '0.89.0',
              texto: '2 orfao(s) da versao anterior encerrado(s) (pid 12345, 12346) - versao 0.89.0' },
    processos: [{ estado: 'transmitindo', rotulo: 'Cam1' }],
    internet: { medido: true, subido_mb: 100, recebido_mb: 5, media_por_dia_mb: 3, dias_medidos: 10 } };
  pintarPainel(d, { individual: [{ rotulo: 'Cam1' }], sinais: [], resumo: { medido: true } });
  const painel = document.getElementById('painel');
  const filhos = [...painel.children];
  const texto = (el) => (el ? el.textContent.replace(/\\s+/g, ' ').trim() : '');
  const enc = painel.querySelector('[data-encoder]');
  return {
    filhos: filhos.length,
    todos_card: filhos.every((f) => f.classList.contains('dash-kpi')),
    classes: filhos.map((f) => f.className),
    fraco: painel.querySelectorAll('div.fraco, .fraco').length,
    solto_fora_do_card: filhos.filter((f) => !f.classList.contains('dash-kpi')).map((f) => texto(f).slice(0, 60)),
    atributos: {
      disco: !!painel.querySelector('[data-alerta-disco]'),
      abandonado: !!painel.querySelector('[data-acervo-abandonado]'),
      preservado: !!painel.querySelector('[data-acervo-preservado]'),
      gravador: !!painel.querySelector('[data-gravador="freio"]'),
    },
    cards_dos_avisos: ['[data-alerta-disco]', '[data-acervo-abandonado]', '[data-acervo-preservado]',
                       '[data-gravador="freio"]'].every((sel) => {
      const el = painel.querySelector(sel);
      return !!el && el.classList.contains('dash-kpi');
    }),
    // 074/F12.4: o pe' LONGO (acervo/incerto/orfaos) passou a ser `.pe`; o pe' curto dos demais segue `.rot`.
    encoder: enc ? { valor: texto(enc.querySelector('.num')),
                     pe: texto(enc.querySelector('.pe') || enc.querySelectorAll('.rot')[1]) } : null,
    orfaos: (() => { const o = painel.querySelector('[data-orfaos]');
      return o ? { card: o.classList.contains('dash-kpi'), valor: texto(o.querySelector('.num')),
                   unidade: texto(o.querySelector('.num small')),
                   pe: texto(o.querySelector('.pe') || o.querySelectorAll('.rot')[1]) } : null; })(),
    // 074/F12.4 (dono, 29/12/2026): o pe' do card carrega CAMINHO LONGO (a pasta do acervo) e lista de pids.
    // Sem `min-width:0` no item de grade + quebra de palavra, o texto ESTOURA a coluna por cima do card vizinho
    // (medido nas fotos do dono no pacote instalado). Aqui o texto longo e' FORCADO e a medida e' de geometria.
    estouro: (() => {
      // O caminho e' escrito com `/`: no string do payload o escape do Windows deixaria a aspa ABERTA
      // na prova (MEDIDO: uma barra final escapava a aspa e o payload nao compilava com SyntaxError).
      // O que a medida exige e' o TOKEN LONGO sem espaco (o caminho real do acervo), nao a barra.
      const LONGO = 'C:/Users/Engenharia/AppData/Local/LECSOR/hd/blocos/cam1/'
        + 'bloco-'.repeat(8) + '20261229-094912.ts';
        + 'bloco-'.repeat(8) + '20261229-094912.ts';
      const PIDS = ' · pid ' + Array.from({length: 9}, (_, i) => 40000 + i).join(', ');
      const alvos = ['[data-acervo-preservado]', '[data-orfaos]', '[data-gravador]'];
      const fora = [];
      for (const sel of alvos) {
        const c = painel.querySelector(sel);
        if (!c) continue;
        // O texto longo e' FORCADO so' quando `__f12Forcar` esta' ligado: o print do painel original (F10.5) sai
        // limpo e a medida do estouro (F12.4) roda com o caso das fotos do dono.
        if (window.__f12Forcar) {
          const pe = c.querySelector('.pe') || c.querySelectorAll('.rot')[1] || c.lastElementChild;
          if (pe) pe.textContent = LONGO + PIDS;
        }
        const rc = c.getBoundingClientRect();
        if (c.scrollWidth - c.clientWidth > 1) fora.push(sel + ':estoura-scroll');
        c.querySelectorAll('*').forEach((d) => {
          const rd = d.getBoundingClientRect();
          if (rd.right > rc.right + 1) fora.push(sel + ':' + (d.className || d.tagName));
        });
      }
      return fora;
    })(),
  };
}"""

print("(1)-(4) o painel RENDERIZADO: card em tudo, sem texto solto, encoder em frase unica")
with sync_playwright() as pw:
    nav = pw.chromium.launch(executable_path=_chromium() or None, args=["--no-sandbox"])
    # O painel e' servido PELO BORDO com o CSS do dashboard (`/fronts/dashboard.css`) — servir a raiz do
    # repositorio deixa o print fiel (cards com a linguagem do Dock Check, nao um HTML sem estilo).
    class SemLog(SimpleHTTPRequestHandler):
        def log_message(self, *a):  # noqa: D102
            pass

    servidor = ThreadingHTTPServer(("127.0.0.1", 0),
                                   partial(SemLog, directory=str(RAIZ)))
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    porta = servidor.server_address[1]
    pag = nav.new_page(viewport={"width": 1280, "height": 900})
    pag.goto(f"http://127.0.0.1:{porta}/bordo/index.html", wait_until="load")
    pag.wait_for_timeout(600)
    r = pag.evaluate(PAYLOAD)
    print("      painel:", r["filhos"], "card(s) |", r["classes"][:6])
    ok(r["filhos"] >= 6, "o painel desenhou os cards (medido, nao presumido)")
    ok(r["todos_card"], "TODO filho direto do #painel e' card `dash-kpi` (nada de texto solto na grade)")
    ok(r["fraco"] == 0, "nao existe `div.fraco` dentro do painel (era o elemento do defeito)")
    ok(r["cards_dos_avisos"], "os quatro avisos que nasciam soltos agora sao CARD (disco, acervo fora, acervo preservado, freio)")
    for nome, tem in r["atributos"].items():
        ok(tem, f"o aviso `{nome}` continua identificavel no painel (data-* preservado)")
    enc = r["encoder"] or {}
    print("      encoder:", enc)
    ok(enc.get("valor") == "QuickSync (hardware)", "o valor do card do encoder e' SO' o encoder (sem 'ao vivo' colado)")
    ok("ao vivo" not in str(enc.get("valor")), "nada de rotulo/valor partidos ('QuickSync (hardware) ao vivo')")
    ok("encoder vigente" in str(enc.get("pe")) and "teto de 2" in str(enc.get("pe")),
       "o pe' do card traz a FRASE UNICA: encoder vigente + teto vigente")
    orf = r["orfaos"] or {}
    print("      orfaos:", orf)
    ok(bool(orf.get("card")), "os orfaos encerrados na subida aparecem em CARD no painel (074/F10.2)")
    ok("2" in str(orf.get("valor")), "o card diz QUANTOS orfaos foram encerrados")
    ok("0.89.0" in str(orf.get("unidade")), "o card diz DE QUE VERSAO eram (a versao anterior registrada)")
    ok("encerrado" in str(orf.get("pe")), "o pe' do card declara o que a subida fez (log + painel)")
    pag.locator("#painel").screenshot(path=str(PROVA / "f10-5-painel-em-cards.png"))
    print("      print:", PROVA / "f10-5-painel-em-cards.png")
    # 074/F12.4: agora o caso do defeito — o pe'/valor com TEXTO LONGO (caminho do acervo + lista de pids).
    pag.evaluate("() => { window.__f12Forcar = true; }")
    r = pag.evaluate(PAYLOAD)
    # 074/F12.4 (dono, 29/12/2026): "os cards novos ... estouram texto para fora da grade nas fotos do dono".
    print("      estouro (1280):", r["estouro"])
    ok(r["estouro"] == [], "nenhum card estoura a coluna com TEXTO LONGO no pe' (a 1280px)")
    # a FOTO desta prova: o painel COM o texto longo forcado (o caso das fotos do dono, sem estouro)
    pag.locator("#painel").screenshot(path=str(PROVA / "f12-4-painel-com-texto-longo-sem-estouro.png"))
    print("      print (texto longo):", PROVA / "f12-4-painel-com-texto-longo-sem-estouro.png")
    pag.set_viewport_size({"width": 760, "height": 1000})
    pag.wait_for_timeout(300)
    r_estreito = pag.evaluate(PAYLOAD)
    print("      estouro (760):", r_estreito["estouro"])
    ok(r_estreito["estouro"] == [], "e nao estoura nem na GRADE ESTREITA (760px) — o item de grade encolhe")
    pag.set_viewport_size({"width": 1280, "height": 900})
    # o card tem de estar VESTIDO como card (a linguagem do dashboard), nao um div cru
    estilo = pag.evaluate("""() => { const c = document.querySelector('#painel .dash-kpi');
        const cs = getComputedStyle(c);
        return { raio: cs.borderRadius, fundo: cs.backgroundColor, display: cs.display }; }""")
    print("      card computado:", estilo)
    ok(estilo.get("raio") not in ("", "0px"), "o card sai VESTIDO pelo dashboard.css (borda arredondada medida)")
    nav.close()
    servidor.shutdown()

ok((PROVA / "f10-5-painel-em-cards.png").exists(), "a prova VISUAL do painel foi gerada (print do pacote renderizado)")

print()
if falhas:
    print(f"PROVA: VERMELHA — {len(falhas)} falha(s): " + " | ".join(falhas[:6]))
    sys.exit(1)
print("PROVA: VERDE — o painel renderizado nao tem texto solto na grade: tudo card, encoder em frase unica")
