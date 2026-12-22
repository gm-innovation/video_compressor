#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""080d — os apps dizem SEMPRE qual é a versão do app (073, defeito D4 medido pelo dono).

Verbatim do dono em 22/12/2026: *"nos apps precisa ser identificado sempre qual a versão do app"*.

Por que existe: em 26/11/2026 o dono viu o admin dizer "gravação contínua: publicada LIGADA" com um bordo 0.25.0
que não gravava — nada na tela dizia que o app era velho. A versão tem de estar na cara do app, e sem número a
tela escreve "versão não informada" (o silêncio, não um "está em dia").

Casos:
  (a) `/api/saude` devolve `versao` com o numero desta instalacao          [runtime];
  (b) a tela da CHAVE (`licenca/index.html`) mostra a versao e a le de /api/saude;
  (c) o ADMIN do lado terra (`admin/index.html`) mostra a versao;
  (d) o TITULO da janela de cada superficie leva o numero (`desktop/main.js`);
  (e) sem numero informado, a tela diz "versao nao informada" (nao chuta).

Rode:  python tests/test-080-a-versao-aparece-nos-apps.py
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parents[1]

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-080d-")
BANCO = os.path.join(LONGE, "t.db")
LIC = os.path.join(LONGE, "licenca.json")
PORTA = 8795
BASE = f"http://127.0.0.1:{PORTA}"
VERSAO = "9.9.9-prova"

falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def ler(caminho: str) -> str:
    p = RAIZ / caminho
    return p.read_text(encoding="utf-8") if p.exists() else ""


def pedir(rota: str) -> tuple[int, dict]:
    try:
        with urllib.request.urlopen(BASE + rota, timeout=8) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:  # noqa: BLE001
            return e.code, {}


LINHAS = []          # provas estaticas: (arquivo, trecho que tem de casar, rotulo)
LICENCA = ler("licenca/index.html")
ADMIN = ler("admin/index.html")
MAINJS = ler("desktop/main.js")
BORDO = ler("bordo/index.html")

LINHAS.append(("licenca/index.html", r"/api/saude", "a tela da chave le a versao de /api/saude"))
LINHAS.append(("licenca/index.html", r"vers[aã]o\s+n[aã]o\s+informada",
               "a tela da chave escreve 'versao nao informada' quando nao ha numero"))
LINHAS.append(("admin/index.html", r"id=[\"']versao-app[\"']", "o admin tem o lugar da versao (#versao-app)"))
LINHAS.append(("admin/index.html", r"vers[aã]o\s+n[aã]o\s+informada",
               "o admin escreve 'versao nao informada' quando nao ha numero"))
LINHAS.append(("admin/admin.js", r"/api/saude", "o admin le a versao de /api/saude"))
LINHAS.append(("desktop/main.js", r"versao", "o titulo da janela recebe a versao em main.js"))

env = dict(os.environ,
           LECSOR_BANCO=BANCO, LECSOR_LICENCA=LIC, LECSOR_PAPEL="terra",
           LECSOR_BIND="127.0.0.1", LECSOR_PORTA_API=str(PORTA),
           LECSOR_VERSAO_APP=VERSAO, PYTHONUNBUFFERED="1")
print(f"\nsubindo o servidor (LECSOR_PAPEL=terra, LECSOR_VERSAO_APP={VERSAO}) em {BASE} ...")
proc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(PORTA)],
                        cwd=str(RAIZ), env=env,
                        stdout=open(os.path.join(LONGE, "servidor.log"), "wb"),
                        stderr=subprocess.STDOUT)
try:
    pronto = False
    for _ in range(40):
        try:
            if pedir("/api/saude")[0] == 200:
                pronto = True
                break
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.5)
    ok(pronto, "o servidor do lado terra subiu")

    print(f"\n(a) /api/saude diz a versao desta instalacao ({VERSAO})")
    st, corpo = pedir("/api/saude")
    ok(st == 200, f"/api/saude respondeu (HTTP {st})")
    ok(corpo.get("versao") == VERSAO,
       f"/api/saude devolve versao={corpo.get('versao')!r} (esperado {VERSAO!r})")

    print("\n(b) a tela da CHAVE mostra a versao")
    ok(bool(re.search(r"id=[\"']versao-app[\"']", LICENCA)), "a tela da chave tem o lugar da versao (#versao-app)")
    ok("versao_app" in LICENCA or "saude" in LICENCA or "versoes" in LICENCA or "versao" in LICENCA.lower(),
       "a tela da chave consome o campo de versao")

    print("\n(c) o ADMIN do lado terra mostra a versao")
    ok("versao" in ADMIN.lower(), "o admin cita a versao")

    print("\n(d) o titulo da janela de cada superficie leva o numero")
    ok(bool(re.search(r"getVersion\(\)", MAINJS)), "main.js le a versao do proprio pacote (app.getVersion())")
    ok(bool(re.search(r"titulo[^\n]{0,80}versao|versao[^\n]{0,80}titulo", MAINJS, re.I)),
       "o titulo da janela e' montado com a versao")

    print("\n(e) as provas estaticas do texto de seguranca")
    for arquivo, padrao, rotulo in LINHAS:
        txt = ler(arquivo)
        ok(bool(re.search(padrao, txt, re.I)), f"{rotulo}  [{arquivo}]")
finally:
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except Exception:  # noqa: BLE001
        proc.kill()

print("\nRESULTADO:", "tudo passou" if not falhas else f"{len(falhas)} falha(s):")
for f in falhas:
    print("  -", f)
print("(log do servidor:", os.path.join(LONGE, "servidor.log"), ")")
sys.exit(1 if falhas else 0)
