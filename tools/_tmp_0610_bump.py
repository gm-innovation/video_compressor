#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.60.0 -> 0.61.0: a rodada 033 — o painel do app de captura mostra TODAS as cameras que gravam.

Pedido do dono, 08/12/2026, com o painel do app de captura na frente: *"o dashboard do app de captura,
ele mostra apenas o radar de óleo gerando blocos no hd e apenas 1 processo ativo"* -> *"então corrija
isso"*. O gravador ja' estava certo (a 032 fez as duas gravarem; o catalogo do bordo mostrava 5 e 4
blocos) — quem lia um gravador so' era a TELA.

Mesmo desenho de `_tmp_0600_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape.

    python tools/_tmp_0610_bump.py              # aplica
    python tools/_tmp_0610_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"  # o publicar-releases.py esta' em LF
ANTES = "0.60.0"
DEPOIS = "0.61.0"

# ------------------------------------------------------------------------------- a nota (dono, 08/12/2026)
NOTA = """**A rodada 033 — o painel do PC de captura mostra TODAS as cameras que gravam.** Este e' o pacote para o PC de captura.

**O defeito.** O dono abriu o dashboard do app de captura e viu *"apenas o radar de óleo gerando blocos no hd e apenas 1 processo ativo"*. A medicao do proprio bordo (`DESKTOP-78DSH57`, app 0.60.0) dizia o contrario: o catalogo do HD tinha **as duas** cameras gravando — a do radar com 5 blocos / 31.938.501 bytes e a `USB Video (1)` com 4 blocos / 11.027.633 bytes. O gravador estava certo; a TELA lia um gravador so'.

**A causa.** Com a 032 o interruptor do admin passou a valer para todas as cameras, mas o painel do bordo continuava perguntando o resumo de UMA camera: `_processos_do_bordo` e `_gravacao_do_bordo` liam um unico `gravacao_continua.resumo()` e a tela escrevia "Processos ativos: 1 de 1", com os blocos de uma camera so'.

**O conserto.** O painel passou a ser POR CAMERA: `_processos_do_bordo()` percorre as cameras que gravam (`cameras_de_gravacao()` — o radar + as que o admin marcou) e cada uma entra com a MEDIDA do seu proprio gravador (desejo + laco de pe' + bloco) e com os blocos do HD DELA; o payload ganhou `gravacoes` (a lista) e a tela escreve uma linha por camera, alem de somar o gravado no cartao do HD. Camera ligada sem o gravador de pe' continua aparecendo — como NAO gravando, com o motivo. *Ligar nao e' gravar*: e' a medida desde 27/11/2026.

**O que a prova mede.** `tests/e2e-o-painel-do-bordo-mostra-as-duas-cameras.py` (15 provas) — VERMELHO antes do conserto (1 processo, so' o radar) e verde depois (2 cameras = 2 processos ativos, com os blocos 5 e 4 de cada uma).

**O que NAO muda.** O gravador (que ja' gravava as duas), o admin (que ja' mostra o estado por camera), os blocos de 60 s e o acervo em `%LOCALAPPDATA%\\\\LECSOR\\\\hd`. Nada do que ja' foi gravado e' movido ou apagado. O sistema NAO usa LLM. Nada de camera/DVR entra no admin: IP e senha de camera IP so' existem no app de captura (o lado terra nunca ve nem o IP nem a senha) — e a aquisicao de video nunca sai por porta publicada, so' por dentro da VPN.

**Fonte:** feature Reversa `033-o-painel-do-bordo-mostra-as-duas-cameras`."""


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
    nota = json.loads('"' + json.dumps(NOTA, ensure_ascii=False)[1:-1] + '"')
    if "\n" not in nota:
        print("FALHA: a nota sairia SEM quebra real")
        raise SystemExit(1)
    _ok = sanidade()
    print(f"CONFERIDO: {DEPOIS} no lugar, nota com {len(nota.splitlines())} linhas" if _ok else "INCOMPLETO")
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
