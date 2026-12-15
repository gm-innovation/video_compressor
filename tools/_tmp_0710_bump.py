#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.70.0 -> 0.71.0: o BUG-20261215-EXPA — o vivo tem de publicar no mediamtx local.

Medido no bordo (15/12/2026 13:22): o ultimo envio de Cam2 e Radar tinha o IP do terra GRAVADO
(`srt_host=187.127.60.250`), entao o vivo daquelas cameras nascia apontado para o terra direto —
a path `cam-...` nunca nascia no mediamtx local e o repasse (runOnReady) nunca era chamado.

    python tools/_tmp_0710_bump.py              # aplica
    python tools/_tmp_0710_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"
if b"\r\n" in (RAIZ / "tools" / "publicar-releases.py").read_bytes():
    NL = "\r\n"  # o publicar-releases.py esta' em CRLF nesta maquina (medido 15/12/2026)
ANTES = "0.70.0"
DEPOIS = "0.71.0"

NOTA = """**O BUG-20261215-EXPA — o vivo publica SEMPRE no mediamtx local.** Este pacote leva a correcao ao **PC de captura** (o `.exe`) e ao **lado terra** (os `.tar.gz` e o `.zip`).

**O defeito medido no bordo (15/12/2026 13:22).** Dos 5 `ffmpeg` vivos, o vivo da **Cam1** ia para o alvo certo (`srt://127.0.0.1:8890`), mas o da **Radar** ia para `srt://187.127.60.250:8890` — o **terra, direto**. Como o alvo do vivo era o `srt_host` gravado no ultimo envio (o terra), a path `cam-...` **nunca nascia** no mediamtx local e o repasse (que o mediamtx dispara por `runOnReady`) **nunca era chamado**. No `/v3/paths/list` do bordo so apareciam a Cam1 e os `gravador-`; a Cam2 e o Radar ficavam de fora.

**A correcao — o alvo do vivo e' INVARIANTE, nao um padrao** (`ground/ingestao.py`).
(1) `MEDIAMTX_SRT_HOST` / `MEDIAMTX_SRT_PORT` (`127.0.0.1:8890`) num lugar so'.
(2) `_comando` **recusa** um `srt_host` que nao seja endereco desta maquina: o destino externo fica registrado em `destino-recusado-<fluxo>.log` (so' `host:porta`, nunca segredo) e o alvo e' **forcado** para o mediamtx local. Trocar o padrao nao resolveria: o valor do terra ja' estava **gravado** no banco.
(3) `ligar_camera` passa o alvo local nos 3 caminhos (camera, rede, sintetica) — nunca o registro do ultimo envio.

**O que a prova mede.** `tests/test-bug-expa-o-vivo-publica-no-mediamtx.py` (exit 0): o caso **gravado** (`srt_host` = terra) nos **4 tipos** (camera, rede, sintetica, radar) com o comando saindo para `127.0.0.1:8890` e a recusa registrada; e a path **nascendo `ready` com video H264 num mediamtx de verdade** — nao passa so' por conter a string do comando. **Sem regressao:** `test-062`, `test-063`, `test-064`, `test-065`, o repasse e os testes de radar verdes.

**O aceite de campo (A1-A5).** As paths de Cam1, Cam2 e Radar presentes no `/v3/paths/list` **ao mesmo tempo**, os **3 repasses vivos**, o painel estavel por **30 minutos sem piscar**, **zero** `teto de 5 reaberturas` e **zero** `srt://187.127.60.250` nos `ffmpeg` de vivo.

**O que NAO muda.** O nome dos blocos e o acervo, o gravador, o painel do bordo e as telas do admin e do cliente. O sistema **NAO** usa LLM. O pacote anterior (**0.70.0**) continua publicado na lista de releases — e' o pacote de volta se algo aparecer em campo.

**Fonte:** bug `BUG-20261215-EXPA-o-vivo-nao-publica` (Reversa)."""


def ler(p: pathlib.Path) -> str:
    with open(p, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def escrever(p: pathlib.Path, texto: str) -> None:
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(texto)


def sanidade() -> bool:
    ok = True
    s = ler(RAIZ / "tools" / "publicar-releases.py")
    if f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"' not in s:
        print(f"FALTA: VERSOES_PUBLICADAS com {DEPOIS}")
        ok = False
    if f'"{DEPOIS}": "' not in s:
        print(f"FALTA: a nota {DEPOIS} em publicar-releases.py")
        ok = False
    if f'"version": "{DEPOIS}"' not in ler(RAIZ / "desktop" / "package.json"):
        print(f"FALTA: desktop/package.json em {DEPOIS}")
        ok = False
    if (RAIZ / "VERSION").read_text(encoding="utf-8").strip() != DEPOIS:
        print(f"FALTA: VERSION com {DEPOIS}")
        ok = False
    return ok


if "--verificar" in sys.argv:
    _ok = sanidade()
    print(f"CONFERIDO: {DEPOIS} no lugar" if _ok else "INCOMPLETO")
    raise SystemExit(0 if _ok else 1)

arq = RAIZ / "tools" / "publicar-releases.py"
src = ler(arq)
orig = src
escapada = json.dumps(NOTA, ensure_ascii=False)[1:-1]

anc = "NOTAS = {" + NL
if src.count(anc) != 1:
    print(f"ABORTA: ancora `NOTAS = {{` esperava 1, achei {src.count(anc)}")
    sys.exit(2)
if f'"{DEPOIS}": ' in src:
    print(f"ja' estava: a nota {DEPOIS}")
else:
    src = src.replace(anc, anc + f'    "{DEPOIS}": "{escapada}",{NL}', 1)

anc2 = f'VERSOES_PUBLICADAS = ("{ANTES}"'
if f'VERSOES_PUBLICADAS = ("{DEPOIS}"' in src:
    print(f"ja' estava: VERSOES_PUBLICADAS com {DEPOIS}")
elif src.count(anc2) == 1:
    src = src.replace(anc2, f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"', 1)
else:
    print(f"ABORTA: ancora VERSOES_PUBLICADAS esperava 1, achei {src.count(anc2)}")
    sys.exit(2)

if src != orig:
    escrever(arq, src)
    print(f"OK publicar-releases.py: nota {DEPOIS} + VERSOES_PUBLICADAS")
else:
    print("OK publicar-releases.py: ja' estava")

pkg = RAIZ / "desktop" / "package.json"
txt = pkg.read_text(encoding="utf-8")
if f'"version": "{DEPOIS}"' in txt:
    print(f"OK desktop/package.json: ja' estava {DEPOIS}")
else:
    alvo_ver = f'"version": "{ANTES}"'
    if txt.count(alvo_ver) != 1:
        print(f"ABORTA: version {ANTES} esperava 1, achei {txt.count(alvo_ver)}")
        sys.exit(2)
    escrever(pkg, txt.replace(alvo_ver, f'"version": "{DEPOIS}"', 1))
    print(f"OK desktop/package.json: {DEPOIS}")

ver = RAIZ / "VERSION"
if ver.exists() and ver.read_text(encoding="utf-8").strip() == DEPOIS:
    print(f"OK VERSION: ja' estava {DEPOIS}")
else:
    escrever(ver, DEPOIS + "\n")
    print(f"OK VERSION: {DEPOIS}")

import ast  # noqa: E402

ast.parse(arq.read_text(encoding="utf-8"))
json.loads(pkg.read_text(encoding="utf-8"))
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("pr_", arq)
_m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_m)
if "\n" not in _m.NOTAS.get(DEPOIS, ""):
    print("ABORTA: a nota publicada nao tem quebra real")
    sys.exit(1)
print(f"OK ast.parse + json.loads + nota com {len(_m.NOTAS[DEPOIS].splitlines())} linhas")
if not sanidade():
    print("INCOMPLETO")
    sys.exit(1)
