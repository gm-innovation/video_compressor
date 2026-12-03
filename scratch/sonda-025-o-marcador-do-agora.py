#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SONDA 025 — o MARCADOR AMARELO (o "agora") esta' em sincronia com o relogio? (medicao)

O dono, 03/12/2026, sobre a 0.52.0 no ar: *"como o marcador amarelo mostra o momento atual se nao esta' em
sincronia com o horario do computador e esta' 1 minuto antes do final da gravacao?"*.

O que a tela usa (lido no codigo ANTES de medir):
  * o `#ldd-agora` (CSS `.ldd-agora{... background:#f59e0b}` — o amarelo/laranja) e' posicionado em
    `pos(agoraMin) + '%'` dentro do `desenharLinhaDoDia()`;
  * `agoraMin = new Date().getHours()*60 + new Date().getMinutes()` — o minuto do NAVEGADOR, **sem os
    segundos**;
  * o `desenharLinhaDoDia()` (quem escreve o `left` do marcador) so' roda quando a TELA e' redesenhada.

Esta sonda mede, na tela real (API local + Chromium, com 241 blocos de 1 min semeados EM VOLTA DO AGORA):
  1. a posicao do MARCADOR (px -> minuto do dia) contra o relogio do navegador, amostrada a cada 3 s por
     45 s — mostra a DEFASAGEM e se o marcador ANDA;
  2. o "final da gravacao" (o fim do ultimo bloco do acervo) contra o marcador e contra o relogio;
  3. o `S.agoraMin`, o `S.cursor`, o `S.selecao` e o `S.tocando` em cada amostra (o estado que a tela usa).

Roda: python scratch/sonda-025-o-marcador-do-agora.py
"""
from __future__ import annotations

import json
import os
import pathlib
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SENHA = "senha-da-sonda-025"
TOKEN = "token-da-sonda-025"


def _chromium() -> str:
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    achados = sorted(base.glob("chromium-*/chrome-win64/chrome.exe"), reverse=True)
    return str(achados[0]) if achados else ""


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# O marcador: onde ele ESTA' desenhado (px -> minuto do dia), onde DEVERIA estar (o relogio) e o estado do S.
MEDIDA = """() => {
  const r = (sel) => { const e = document.querySelector(sel);
    if (!e) return null; const b = e.getBoundingClientRect();
    return [Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height)]; };
  const agora = new Date();
  const relogio = agora.getHours() * 60 + agora.getMinutes() + agora.getSeconds() / 60;
  const campo = r('#ldd-campo');
  const marc = r('#ldd-agora');
  const el = document.querySelector('#ldd-agora');
  const janela = (typeof S !== 'undefined' && S.janela) ? Number(S.janela) : 1440;
  const fitaIni = (typeof S !== 'undefined' && S.fitaIni != null) ? Number(S.fitaIni) : null;
  let minMarcador = null;
  if (marc && campo && campo[2] && fitaIni != null) {
    minMarcador = fitaIni + ((marc[0] + marc[2] / 2) - campo[0]) / campo[2] * janela;
  }
  let minCursor = null;
  const cur = r('#ldd-cursor');
  if (cur && campo && campo[2] && fitaIni != null) {
    minCursor = fitaIni + ((cur[0] + cur[2] / 2) - campo[0]) / campo[2] * janela;
  }
  const blocos = (typeof S !== 'undefined' && S.blocosDoDia) ? S.blocosDoDia : [];
  const fimBloco = blocos.length ? (blocos[blocos.length - 1].inicio || null) : null;
  return {
    relogio: relogio, relogioTxt: agora.toTimeString().slice(0, 8),
    minMarcador: minMarcador, marcadorTxt: el ? (el.style.left || '') : null,
    marcadorOculto: el ? el.classList.contains('oculto') : null,
    minCursor: minCursor,
    agoraMin: (typeof S !== 'undefined') ? S.agoraMin : null,
    fitaIni: fitaIni, janela: janela,
    nBlocos: blocos.length, primeiroBloco: blocos.length ? blocos[0].inicio : null, fimBloco: fimBloco,
    cursor: (typeof S !== 'undefined') ? S.cursor : null,
    selecao: (typeof S !== 'undefined') ? S.selecao : null,
    tocando: (typeof S !== 'undefined') ? S.tocando : null,
  };
}"""


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-025-"))
    banco = tmp / "pipeline.db"
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SENHA_DEMO": SENHA, "LECSOR_TOKEN_INGESTAO": TOKEN,
                "LECSOR_GRAVACOES_DIR": str(tmp / "gravacoes"), "PYTHONIOENCODING": "utf-8"})
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_DESTINO_SRT", "LECSOR_EMBARCACAO"):
        env.pop(k, None)
    porta = porta_livre()
    api = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta), "--semear-demo"],
                           cwd=str(RAIZ), env=env, stdout=(tmp / "api.log").open("wb"), stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{porta}"
    for _ in range(80):
        try:
            with urllib.request.urlopen(base + "/api/saude", timeout=3):
                break
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    else:
        print("FALHA: a API nao subiu:", (tmp / "api.log").read_text(errors="replace")[-600:])
        api.terminate()
        return 1

    hd = tmp / "gravacoes" / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    dados = b"\x00\x00\x00\x18ftypmp42" + b"radar" * 200000
    hoje = time.strftime("%Y-%m-%d")
    meia_noite = time.mktime(time.strptime(hoje, "%Y-%m-%d"))
    agora_min = int((time.time() - meia_noite) // 60)

    def iso(m):
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(meia_noite + m * 60))

    def nome(m):
        return time.strftime("bloco-%Y%m%d-%H%M%S", time.localtime(meia_noite + m * 60)) + ".mp4"

    con = sqlite3.connect(str(banco))
    cliente = con.execute("SELECT cliente_id FROM usuarios WHERE email='cliente@lecsor.test'").fetchone()[0]
    emb = con.execute("SELECT id FROM embarcacoes WHERE cliente_id=? LIMIT 1", (cliente,)).fetchone()[0]
    con.execute("""INSERT OR REPLACE INTO cameras
                   (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,tipo,alvo)
                   VALUES ('radar-01',?,'Radar de oleo','',1,1,'','','dshow','','radar','300k')""", (emb,))
    # 241 blocos: do agora-240 ao agora (o ultimo bloco e' o do minuto ATUAL — o "final da gravacao" e' o
    # fim dele). Assim o marcador do "agora" e o fim do acervo ficam a 1 min um do outro, como no print.
    ini = max(0, min(1440 - 241, agora_min - 240))
    blocos = []
    for m in range(ini, ini + 241):
        (hd / nome(m)).write_bytes(dados)
        blocos.append({"arquivo": nome(m), "inicio": iso(m), "bytes": len(dados), "fim": ""})
    resumo = {"ligada": True, "camera": "radar", "camera_rotulo": "Radar de oleo", "blocos": len(blocos),
              "bytes": len(dados) * len(blocos)}
    con.execute("""INSERT OR REPLACE INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,atualizado_em)
                   VALUES (?,?,?,?,?)""",
                (emb, "radar-01", json.dumps(resumo), json.dumps(blocos), time.strftime("%Y-%m-%dT%H:%M:%S")))
    con.commit()
    con.close()
    print("acervo semeado: %d blocos, de %s a %s (o ultimo +1 min = o 'final da gravacao')"
          % (len(blocos), blocos[0]["inicio"][11:16], blocos[-1]["inicio"][11:16]))
    print("agora do computador: %s" % time.strftime("%H:%M:%S"))

    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=_chromium() or None,
                                args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        pag = nav.new_page(viewport={"width": 1366, "height": 768})
        pag.goto(base + "/app/")
        pag.fill("#email", "cliente@lecsor.test")
        pag.fill("#senha", SENHA)
        pag.click("form#form-entrar button[type=submit]")
        pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
        pag.click('.item[data-tela="gravacoes"]')
        pag.wait_for_timeout(2000)
        pag.click('#ldd-zoom button[data-janela="20"]')
        pag.wait_for_timeout(1500)

        print()
        print("=" * 118)
        print("1. O MARCADOR AMARELO (o 'agora') contra o RELOGIO DO NAVEGADOR — a cada 3 s por 45 s")
        print("-" * 118)
        print("  %-9s %-12s %-12s %-10s %-9s %-9s %-12s %s"
              % ("t(s)", "relogio", "marcador", "defasag.", "agoraMin", "cursor", "fitaIni+jan", "estado"))
        t0 = time.time()
        amostras = []
        while time.time() - t0 < 45:
            m = pag.evaluate(MEDIDA)
            amostras.append(m)
            defas = (m["relogio"] - m["minMarcador"]) if m["minMarcador"] is not None else None
            print("  %-9.1f %-12s %-12s %-10s %-9s %-9s %-12s %s"
                  % (time.time() - t0, m["relogioTxt"],
                     ("%.2f" % m["minMarcador"]) if m["minMarcador"] is not None else "-",
                     ("%.2f min" % defas) if defas is not None else "-",
                     m["agoraMin"], ("%.2f" % m["cursor"]) if m["cursor"] is not None else "-",
                     "%s+%s" % (m["fitaIni"], m["janela"]),
                     ("oculto" if m["marcadorOculto"] else "visivel") + " left=" + str(m["marcadorTxt"])))
            pag.wait_for_timeout(3000)

        m = pag.evaluate(MEDIDA)
        print()
        print("=" * 118)
        print("2. O FIM DA GRAVACAO (o ultimo bloco do acervo) contra o marcador e contra o relogio")
        print("-" * 118)
        print("  primeiro bloco: %s   ultimo bloco: %s (+1 min = o fim)" % (m["primeiroBloco"], m["fimBloco"]))
        print("  blocos no acervo: %s" % m["nBlocos"])
        if m["minMarcador"] is not None:
            print("  marcador desenhado em %.2f min | relogio do navegador em %.2f min | defasagem %.2f min"
                  % (m["minMarcador"], m["relogio"], m["relogio"] - m["minMarcador"]))
        print("  S.agoraMin=%s   S.cursor=%s   S.selecao=%s   S.tocando=%s"
              % (m["agoraMin"], m["cursor"], m["selecao"], m["tocando"]))
        print("  amostras: %d" % len(amostras))
        if len(amostras) >= 2:
            d_marc = None
            if amostras[0]["minMarcador"] is not None and amostras[-1]["minMarcador"] is not None:
                d_marc = amostras[-1]["minMarcador"] - amostras[0]["minMarcador"]
            print("  o MARCADOR andou %.2f min em %.0f s (o relogio andou %.2f min)"
                  % (d_marc or 0.0, time.time() - t0, (amostras[-1]["relogio"] - amostras[0]["relogio"])))
            if d_marc is not None and abs(d_marc) < 0.05:
                print("  >>> MEDIDO: o marcador NAO se move sozinho — ele so' muda quando a fita e' redesenhada")
        pag.close()
        nav.close()
    api.terminate()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
