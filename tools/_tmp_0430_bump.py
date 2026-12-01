#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.42.0 -> 0.43.0: a nota de release, a lista de versoes publicadas, o `desktop/package.json` e o
`VERSION` da raiz.

A NOTA e' escrita com UMA camada de escape (nova linha de verdade) — quem escapa para o arquivo e' o
`json.dumps`. E' o defeito que voltou DUAS vezes (0.34.0 e 0.36.0) e que a 0.36.0 passou a BARRAR
(`nota_esta_legivel` em `tools/publicar-releases.py`, rc 2 antes de falar com o GitHub).

    python tools/_tmp_0430_bump.py              # aplica
    python tools/_tmp_0430_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.42.0"
DEPOIS = "0.43.0"

# ------------------------------------------------------------------------------- a nota (dono, 01/12/2026)
NOTA = """**A gravacao do bordo vira UM arquivo so por camera, o admin troca a qualidade sem perder a gravacao e o bordo passa a gravar mais de uma camera — o cliente escolhe a camera na tela.**

Palavras do dono (01/12/2026): *"a divisao por blocos e' apenas para a compressao, depois de comprimido, o armazenamento e streaming pode ser um arquivo continuo"* e *"podemos precisar gravar outras cameras alem do radar de oleo"*.

**No bordo: o acervo continuo (a decisao D-01).** O bloco continua sendo a unidade de compressao (60 s), mas o que fica no disco e' o MESMO arquivo que cresce — o container MPEG-TS append-only —, com o indice (tempo → offset) ao lado e o anel cortando pela frente do arquivo, pela mesma reserva de disco e cota que ja' existiam. Custo medido da decisao: o container TS entrega ~892 kbps num alvo de 800 (o MP4 entrega 816,7), e ~29 kbps desses voltam com a PSI em cadencia padrao (`-pat_period 1 -sdt_period 1` → 863,2 kbps).

**A qualidade do admin sem perder o acervo (D-02).** Trocar bitrate, resolucao ou fps pelo admin entra no MESMO arquivo e vale a partir daquele momento: nada e' transcodificado e nada e' reescrito para tras. Medido: a mesma gravacao atravessa 1280x720 → 640x360 no mesmo arquivo (40,000 s, pts 1.400 → 41.367, monotonico), enquanto o `cat` cru de dois blocos com o `-reset_timestamps 1` mentia o tempo (20,000 s, pts voltando no tempo). Anexar o bloco custa 0,20 s / 330 MB / 3,3 ms contra 8,19 s / 10.065 MB / 136,5 ms reescrevendo (30,5x menos bytes, 41x menos tempo); a busca por minuto cai de 77-79 microssegundos para 0,2 (cerca de 380x).

**Mais de uma camera (D-03).** Quais cameras gravam e o teto sao SEMPRE do admin: a instalacao declara a lista (`LECSOR_HD_CAMERAS=radar,flir`) e o produto nao fixa 2, 4 ou 8. Cada camera tem o seu gravador, o seu estado, a sua pasta de blocos e o seu indice; a camera "radar" fica SEM sufixo (os nomes da versao anterior — a atualizacao nao perde o desejo ja' dado) e o dispositivo de video, que e' recurso exclusivo, e' resolvido pela camera do cadastro.

**Na tela do cliente.** A tela de Gravacoes ganhou o seletor de camera (aparece so' quando ha mais de uma) e a fita, o acervo do dia e o player usam o catalogo da camera escolhida, sem misturar os blocos de duas. O acervo ja' gravado nao muda (D-04): nada e' convertido para tras.

**Quem liga o acervo e' a instalacao.** O acervo continuo entra por `LECSOR_ACERVO=1` (a lista de cameras, por `LECSOR_HD_CAMERAS`); sem essa variavel o bordo segue exatamente como na 0.42.0.

**Provas:** `tests/test-acervo-continuo-anexa.py` (22 provas), `tests/test-acervo-continuo-no-bordo.py` (25), `tests/test-alvo-do-admin-na-gravacao.py` (15), `tests/test-qualidade-na-fita.py` (8), `tests/test-gravador-com-mais-de-uma-camera.py` (32), `tests/test-dispositivo-por-camera.py` (11), `tests/test-catalogo-por-camera.py` (10) e `tests/test-camera-na-fita.py` (9), mais a suite completa.

**Fonte:** feature Reversa `010-acervo-continuo-no-bordo-e-mais-cameras`."""


def ler(p: pathlib.Path) -> str:
    """Le' SEM traduzir fim de linha (CRLF tem de sobreviver)."""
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
