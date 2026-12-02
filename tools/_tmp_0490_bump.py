#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.48.0 -> 0.49.0: a tela de Gravacoes FIXA, o clique na fita que nao troca a imagem por uma tela vazia
e o "baixar o trecho" que so' oferece o link quando o arquivo esta' em terra (a feature 016 — o defeito que o
dono reportou na 0.48.0, com o print da tela).

Mesmo desenho de `_tmp_0480_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape
(quem escapa para o arquivo e' o `json.dumps`).

    python tools/_tmp_0490_bump.py              # aplica
    python tools/_tmp_0490_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.48.0"
DEPOIS = "0.49.0"

# ------------------------------------------------------------------------------- a nota (dono, 02/12/2026)
NOTA = """**A tela de Gravacoes fica fixa, o clique na fita nao troca a imagem por uma tela vazia e o "baixar o trecho" so' oferece o link quando o arquivo esta' em terra.** O dono, 02/12/2026, devolveu a 0.48.0 no ar com o print da tela: *"precisa ficar tudo fixo na tela, quando clico na faixa o player fecha, esta' cheio de bugs, o botao de baixar o trecho tambem nao funciona, precisa fazer os testes corretamente!"*.

**1) A tela nao pula mais.** A barra do trecho marcado aparecia e sumia com a marcacao, e a caixa da fita ia de 164 px para 114 px (50 px de pulo) — medido na prova nova. Agora a barra reserva o lugar dela (altura minima da barra cheia) e e' sempre renderizada: marcar, limpar ou abrir as acoes do intervalo nao move a fita nem o player.

**2) O clique na fita nao "fecha o player".** O ramo do clique (sem arrasto) zerava `S.selecao` e `S.intervalo` — o trecho marcado sumia e a barra de acoes fechava — e trocava o trecho do cliente pelo bloco debaixo do ponteiro, que ainda nao tem bytes; sem bytes a caixa do video esconde, a tela fica vazia e parece o player fechando. Agora o clique leva o cursor, PEDE o bloco apontado ao bordo e so' troca o trecho quando o bloco apontado ja' tem bytes em terra (ou quando nao ha nada tocando). O trecho marcado so' sai no "limpar".

**3) O "baixar o trecho" nao mente nem morre.** O botao nascia com `href` junto com o PEDIDO e a API responde 404 "trecho nao esta' pronto em terra" — o link que o dono clicou era esse. Agora o `href` so' existe quando o pedido esta' `enviado` (o arquivo em terra); sem o arquivo, o botao diz o que falta ("aguardando o barco"), o clique PEDE o trecho ao bordo e a tela conta em que pe' esta'. O rotulo tambem parou de prometer os minutos da marcacao ao lado do pedido de um bloco: ele diz o tamanho do arquivo que o botao entrega.

**4) O "baixar o trecho" e' um BOTAO.** O `<a class="pil">` saia com o azul e o sublinhado do link cru do navegador (medido no print: `rgb(0, 0, 238)` + `underline`). Agora a pilula tem a cor do texto, sem sublinhado (`:visited` incluso) e fica esmaecida quando o trecho ainda nao chegou.

**5) A prova que o dono cobrou.** `tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py`: a pagina sem rolagem com a fita inteira na janela, a geometria que nao pula quando o player abre ou quando um clique redesenha a tela, o clique que nao troca nem apaga, o `href` que so' nasce com o arquivo em terra e o DOWNLOAD de verdade (200 + bytes + `Content-Disposition`). Cinco falhas na 0.48.0 no ar, TUDO VERDE depois. A prova da 015 foi alinhada ao contrato novo (o bordo manda o trecho antes de o link existir) e a regressao vai de 91 para 92 provas.

**Fonte:** feature Reversa `016-a-tela-fixa-o-clique-na-fita-e-o-baixar` (o plano `.hermes/plans/2026-12-02-tela-fixa-clique-na-fita-e-baixar.md`, 5 fases P0/P1)."""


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
