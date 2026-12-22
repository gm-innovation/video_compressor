#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.76.0 -> 0.77.0: 070 fases 1-4 (terra plug & play) + chave curta.

    python tools/_tmp_0770_bump.py              # aplica
    python tools/_tmp_0770_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"
if b"\r\n" in (RAIZ / "tools" / "publicar-releases.py").read_bytes():
    NL = "\r\n"  # o publicar-releases.py esta' em CRLF nesta maquina
ANTES = "0.76.0"
DEPOIS = "0.77.0"

NOTA = """**O lado terra vira plug & play: o terra do cliente entra na lista, e a chave do bordo encurtou para 16 caracteres que se digitam.** Este pacote leva aos `.zip`/`.tar.gz` do lado terra a lista de terras (com pendente visivel), a identidade resolvida no servidor, o diretorio de anuncio/resolucao e o caminho direto com porta liberada.

**O defeito que abriu a 070 (dono).** O admin so' tinha o campo de texto livre "Endereco do lado terra (vazio = a nossa VPS)": nao havia lista, nao havia como cadastrar o terra de um cliente, e o terra que nascia sem endereco caia em silencio na nossa VPS. Agora o terra e' uma entidade com credencial propria (nasce **pendente**, com endereco a preencher), empresa e embarcacao escolhem da **lista**, e "pendente" aparece como pendente na tela — nao ha mais texto livre para endereco.

**A correcao da chave (dono, 21/12/2026).** O admin mostrava o token longo `LECSOR1-...` para digitar. Agora sai a **chave curta de 16 caracteres `XXXX-XXXX-XXXX-XXXX`**, com alfabeto sem `0/O` e sem `1/I/L` (nada ambiguo ao digitar a mao); a **identidade** (empresa, embarcacao, terra, endereco, diretorio) deixou de morar na chave digitada e passou a ser resolvida **no servidor/diretorio** na ativacao e na resolucao. O servidor guarda so' o `hash` e os ultimos 4 (a chave em claro nao fica no banco), a licenca antiga em claro e' convertida no boot, e o token longo ja' emitido **continua ativando** (a curta e' extraida de dentro dele).

**O que a prova mede (verde, no codigo deste pacote).** `tests/test-070-terra-plug-and-play.py` = **33 checagens, 0 falhas, rc=0**: schema/migracao idempotente, lista de terras, `terra_id` em empresa/embarcacao, identidade no token, recusa auditada do token de outro terra, diretorio (anuncio/resolucao/recusa/pendente), caminho direto com porta liberada e as tres checagens novas da chave curta (formato, legado longo, ativacao com identidade no servidor). Os legados `tests/test-licenca-de-ativacao.py` e `tests/test-licenca-nao-vaza.py` seguem `rc=0`. Medido no servidor em 21/12/2026.

**O que NAO esta entregue (declarado).** As **fases 5-6** da 070 (hole punching/tunel) ficam **fora** deste pacote: o terra que nao tem porta liberada ainda depende do diretorio para ser encontrado. O **aceite de bancada** — o dono abrir o `/admin` do terra novo, cadastrar o terra de um cliente e resolver o endereco — esta' **pendente**, e e' para isso que esta release existe. O `allowedPaths` do gate Reversa segue como estava.

**Fonte:** features `070-terra-plug-and-play` e `070-chave-curta` (Reversa)."""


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
