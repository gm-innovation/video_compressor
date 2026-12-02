#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.46.0 -> 0.47.0: a tela de Gravacoes com os componentes do mockup NO LUGAR e a fita marcando so'
o arrastado (a feature 014 — o defeito que o dono reportou na 0.46.0).

Mesmo desenho de `_tmp_0460_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape
(quem escapa para o arquivo e' o `json.dumps`).

    python tools/_tmp_0470_bump.py              # aplica
    python tools/_tmp_0470_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.46.0"
DEPOIS = "0.47.0"

# ------------------------------------------------------------------------------- a nota (dono, 02/12/2026)
NOTA = """**A tela de Gravacoes volta a ser a tela que o dono aprovou: os componentes do mockup voltam ao lugar e a fita passa a marcar SO' o que o cliente arrasta.** O dono, 02/12/2026, mandou cinco recortes numerados do mockup congelado: *"nao, nao esta' com o layout novo, onde estao esses componentes?"* — e respondeu C-01 a C-05 (*"C-05 1"* · *"tem que ser simples, intuitivo, o usuario nao deve precisar de um curso pra utilizar"* · *"C-02 some"* · *"C-03 so' no que vem do hd"* · *"C-04 o trecho marcado"*).

**1) O seletor de camera volta ao cabecalho.** Ele existia mas ficava ESCONDIDO quando o bordo publicava um so' tipo de camera — o cliente nao sabia de qual camera era a gravacao. Agora fica a' vista na faixa do dia sempre que houver camera no HD (R-C03: ele vale so' para o que vem do HD).

**2) A pausa volta para a BARRA de reproducao.** Ela estava no cabecalho do player; agora e' o PRIMEIRO controle da barra (pausa, −10 s, a fita de progresso, +10 s, atual / total e o volume), como no desenho.

**3) O cabecalho do player com os rotulos do desenho.** "baixar o trecho (N min)" nunca mais sai vazio e "tela cheia" ganhou o rotulo (antes saia so' o simbolo) — ao lado de "voltar para a lista".

**4) "Baixar o trecho" baixa O TRECHO MARCADO na fita (R-C04).** Com uma marcacao viva, o botao do cabecalho aponta para o pedido daquele trecho e mostra os minutos marcados; sem marcacao, baixa o que esta' tocando.

**5) A FITA MARCA SO' O ARRASTADO — o defeito medido.** Fora do zoom de 24h, um arrasto pequeno marcava o ACERVO INTEIRO (o print do dono: `00:07 -> 11:16 (120 min)`): o `pointerdown` ligava o `S.arrastando` antes de congelar a janela, e `janelaDaFita()` lia o `S.janelaIni` ainda NULO como 0 (`Number(null) === 0` passa no `Number.isFinite`) — a fita saltava para o comeco do dia. Agora a janela e' congelada ANTES do arrasto e o nulo nao vale como janela. O rotulo tambem nao esconde mais o tamanho real atras do teto de 120 min.

**6) O trecho que NAO ABRE some da fita (R-C02).** O bloco gravado sem SPS/PPS (anterior a' 0.32.0) nao aparece mais como promessa de video: era ali que o cliente clicava para receber "o player nao abre".

**7) "Assistir dali" abre o trecho marcado num clique (R-C01)** e, com o player aberto, a tela reconsulta a cada 3 s enquanto ha pedido vivo — o video abre sozinho assim que o trecho chega, em vez de esperar o relogio de 15 s (era isso que fazia o player parecer morto).

**8) A lista mostra o NOME da camera.** O id CRU do dispositivo que o PC de captura achou (`cam-device-xyz`) aparecia na coluna da camera quando esse id nao estava no cadastro da embarcacao: agora a tela usa o nome do catalogo do bordo ("Radar de oleo").

**Provas:** `tests/e2e-a-tela-de-gravacoes-como-o-dono-pediu.py` — a prova vermelha (13 falhas, `00611f7`), agora 22/22 verde — mais a regressao inteira. O defeito da fita foi isolado na bancada pela sonda `scratch/sonda-019-marcacao-na-fita.py`.

**Fonte:** feature Reversa `014-a-tela-como-o-dono-pediu` (o plano `.hermes/plans/2026-12-02-defeito-da-tela-de-gravacoes-e-do-player.md`, 5 fases P0/P1)."""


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
