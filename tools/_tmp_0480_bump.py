#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.47.0 -> 0.48.0: a fita marcando o que o cliente arrasta, as abas com o player aberto funcionando e o
cabecalho do player como o print (a feature 015 — o defeito que o dono reportou na 0.47.0).

Mesmo desenho de `_tmp_0470_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape
(quem escapa para o arquivo e' o `json.dumps`).

    python tools/_tmp_0480_bump.py              # aplica
    python tools/_tmp_0480_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.47.0"
DEPOIS = "0.48.0"

# ------------------------------------------------------------------------------- a nota (dono, 02/12/2026)
NOTA = """**A fita passa a marcar o trecho que o cliente arrasta, as abas voltam a funcionar com o player aberto e o cabecalho do player volta a ser o do print.** O dono, 02/12/2026, devolveu a tela viva: *"nao consigo selecionar o trecho que quero gravar/baixar, as abas 'Gravado do HD' e 'Gravado ao Vivo' nao funcionam, o player esta' ainda bem diferente da imagem do print"*.

**1) A fita: a faixa "gravado" e' recortada na janela.** Ela era posicionada com o minuto do DIA dentro de uma escala de JANELA — no zoom de 20m dava 42 631 px comecando em x = -41 407 (a trilha visivel tem 1 084 px). Fora do quadro ninguem via a faixa, e o que a tela mostrava nao era o trecho que o cliente apontava. Agora a faixa vive so' na janela: o que esta' a' vista e' o gravado.

**2) A fita: o arrasto marca o minuto DEBAIXO DO PONTEIRO.** A janela do arrasto era congelada pelo CURSOR (que anda com o ponteiro sem redesenhar a fita) em vez da fita desenhada — a janela congelava em 789 com a regua mostrando 785..805. E o `janelaDaFita()` so' honrava o congelamento DURANTE o gesto: quando o cliente soltava, a janela se recalculava pelo cursor e a marcacao, redesenhada na escala nova, aparecia fora do que ele arrastou (medido: arrasto em x 574..899, faixa em x 791..1116). Agora a janela e' congelada pela fita DESENHADA, o congelamento vale enquanto existir, o cancelamento do gesto segue a regra do soltar e o zoom (ou a troca de dia) e' quem devolve o foco.

**3) "Baixar o trecho" baixa O TRECHO MARCADO.** Marcar na fita agora PEDE o trecho marcado (o pedido e' o que faz existir arquivo em terra) e o botao do cabecalho aponta para o pedido DAQUELE trecho; sem marcacao, baixa o que esta' tocando. Antes o botao saia como um `<a download>` SEM destino nenhum.

**4) As abas funcionam COM O PLAYER ABERTO — o defeito medido.** Com um trecho no ar (o estado do print do dono), clicar em "Gravado do HD" ou "Gravado ao Vivo" mudava o estado e nao a tela: a janela do player ficava por cima e as duas listas seguiam ocultas. Agora cada aba manda na sua parte, e sair da "Linha do tempo" fecha o trecho (o trecho pertence a fita); abrir um trecho da lista leva a tela para a fita, onde o player vive.

**5) O cabecalho do player como o print.** O "⏻ sair" e o "«" vao para um grupo proprio no canto superior direito (o "sair" vivia dentro dos controles das transmissoes e sumia justamente na tela de Gravacoes), o campo de data mostra o DIA em foco (abria em `dd/mm/aaaa`) e a fita perde a linha de legenda que o print nao tem.

**6) A nota da fita e' a curta do print:** "N minuto(s) gravado(s) neste dia · o HD do barco tem N bloco(s)". Antes ela costurava uma frase de acervo longa ("... em 3 dia(s), de 30/11 15:31 ate' agora") e o "gravando agora".

**Provas:** `tests/e2e-a-fita-o-cabecalho-e-as-abas-como-o-print.py` — 14 falhas na 0.47.0 no ar (o defeito medido antes da correcao), TUDO VERDE depois — mais a regressao inteira (90 -> 91 provas).

**Fonte:** feature Reversa `015-a-fita-o-cabecalho-e-as-abas` (o plano `.hermes/plans/2026-12-02-fita-abas-e-cabecalho-como-o-print.md`, 5 fases P0/P1)."""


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
