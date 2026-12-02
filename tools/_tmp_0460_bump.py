#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.45.0 -> 0.46.0: a tela de Gravacoes IGUAL ao mockup congelado (a feature 013).

Mesmo desenho de `_tmp_0450_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape
(quem escapa para o arquivo e' o `json.dumps`) — o defeito que a 0.36.0 passou a BARRAR.

    python tools/_tmp_0460_bump.py              # aplica
    python tools/_tmp_0460_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.45.0"
DEPOIS = "0.46.0"

# ------------------------------------------------------------------------------- a nota (dono, 02/12/2026)
NOTA = """**A tela de Gravacoes do cliente passa a SER o desenho aprovado: a aba "Linha do tempo" entra como a inicial, as duas abas de lista ganham o seu cartao e a janela do player recebe os controles do mockup.** O dono, 02/12/2026, devolveu a imagem do mockup: *"tem que ser esse front!"* — e antes ja' tinha dito: *"falta a aba de linha do tempo que e' a inicial da tela de gravacoes"*.

**1) A aba que faltava.** "Linha do tempo" entra como a aba INICIAL (a fita do dia e' o conteudo dela); as abas passam a ser "Linha do tempo" / "Gravado do HD" / "Gravado ao Vivo", com a nota *"os trechos ficam no terra 7 dias ou até o download"* a' direita. Nas duas abas de lista a janela do player sai de cena — com um trecho aberto ela volta, por cima, como no desenho.

**2) As duas listas com o cartao do mockup.** "Gravado do HD" lista SO' o que foi gravado do HD (os trechos que vieram do barco para o terra), na tabela embarcacao / camera / trecho / duracao / tamanho / guarda ate', com "assistir" e "baixar" e o botao "escolher outro trecho no HD"; o acervo do HD do bordo NAO entra nessa aba — ele vive na fita. "Gravado ao Vivo" ganha a mesma lista (embarcacao / camera / quando / duracao / tamanho) com a nota da regra: o arquivo sai do lado terra quando o cliente deixa a tela.

**3) A janela do player.** O cabecalho fica `Reproducao do trecho · dd/mm/aaaa hh:mm:ss` (sem o sufixo do arquivo), com pausa, "baixar o trecho (N min)", tela cheia e "voltar para a lista"; entra a barra de reproducao propria (−10 s, a fita, +10 s, atual / total e o volume) e a linha unica *trecho marcado na fita A -> B · N min* · *X MB — guardado no lado terra* · *o streaming so' se mantem enquanto voce esta acompanhando*.

**4) O defeito do prazo.** O "guarda ate" saia **Invalid Date** (o codigo somava "Z" a uma data que ja' vinha com fuso): agora sai em `dd/mm/aaaa hh:mm`.

**Provas:** `tests/e2e-a-tela-de-gravacoes-igual-ao-mockup.py` — a prova vermelha (17 falhas), publicada em `b60c8f2`, agora 44/44 — mais a regressao inteira.

**Fonte:** feature Reversa `013-a-aba-linha-do-tempo-e-as-duas-listas`."""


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
print("NOTA[:160] =", repr(_m.NOTAS[DEPOIS][:160]))
if not sanidade():
    print("INCOMPLETO")
    sys.exit(1)
