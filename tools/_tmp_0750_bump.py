#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.74.0 -> 0.75.0: 068 — O MONITORAMENTO DA FROTA EM TEMPO REAL.

    python tools/_tmp_0750_bump.py              # aplica
    python tools/_tmp_0750_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"
if b"\r\n" in (RAIZ / "tools" / "publicar-releases.py").read_bytes():
    NL = "\r\n"  # o publicar-releases.py esta' em CRLF nesta maquina
ANTES = "0.74.0"
DEPOIS = "0.75.0"

NOTA = """**O monitoramento da frota passa a acompanhar a maquina: o retrato do bordo de 60 s para 10 s e o botao Atualizar nunca mais fica mudo.** Este pacote leva ao **PC de captura** (o `.exe`) e ao **lado terra** (os `.tar.gz` e o `.zip`) a cadencia curta, a idade que nao congela e a resposta visivel ao clique.

**O pedido (dono, 17/12/2026, verbatim).** *"monitoramento não está em tempo real"*, *"cliquei várias vezes em Atualizar e nada mudava"* — e, cobrando prova: *"eu estava conferindo com os dados reais ao vivo no pc de bordo, não estou falando aleatoriamente"*.

**A causa, MEDIDA por `arquivo:linha` antes de mexer.** O bordo mandava o retrato a cada **60 s** (`ground/agente_de_ordens.py:986`); o relogio da tela era de **15 s** (`admin/admin.js:103`) e o painel de saude de CADA embarcacao so' se redesenhava a cada **60 s** (`:109`); o texto na tela dizia "auto-refresh **5 s**" — errado; e a assinatura do bloco nao carregava o carimbo do retrato, entao com numero repetido a idade **congelava** (`:3393`) — e' isso que fazia o painel parecer morto. A janela anti-pisca de 300 s e a idade por embarcacao **ja' existiam**: a medicao corrigiu o plano (um item cancelado, um redefinido, um virou P0).

**O que mudou.** Retrato do bordo **60 s -> 10 s** por padrao de produto (`ground/agente_de_ordens.py`, com `LECSOR_ESPERA_DA_SAUDE` ainda mandando e piso de 10 s); limiar de silencio **180/600 -> 60/180 s** (`ground/api.py`) — cadencia curta com limiar velho daria **verde falso** com o bordo calado por 3 minutos; no `/admin` (`admin/admin.js`) o relogio da tela **15 -> 10 s**, o painel por embarcacao **60 -> 10 s**, o texto passa a dizer a verdade ("auto-refresh 10 s"), o **clique manual sempre redesenha** e, quando nao veio dado novo, escreve **"sem novidade desde HH:MM:SS"** (o botao nunca parece surdo), e a idade entra na assinatura do bloco (`_baldeDaIdade`) para nao congelar.

**O que a prova mede.** `test-068-monitoramento.py` **9/9 verde** (e **3 vermelhos no codigo anterior** — a prova morde); na tela REAL (`/admin`, Chrome + CDP, contra o `Handler` de verdade) **12 checagens, 0 falhas**: um retrato novo (CPU 95 %) aparece sozinho **em 4,9 s** sem ninguem clicar nem recarregar, e o clique com dado identico escreve "sem novidade desde HH:MM:SS" com o **corpo redesenhado**. **Sem regressao**: a suite completa do repositorio falha exatamente nos **mesmos 13 testes** do commit-base (comparados por nome, na mesma arvore) e o `e2e-dashboard-de-verdade-e-card-compacto.py`, que falhava antes, passa depois.

**O que NAO muda (declarado).** Nada em `desktop/`, `entrada/` ou `portal/` (legado descontinuado) e nenhum LLM no sistema. Nao ha' bump de banco: a tabela de saude do bordo continua a mesma. O **P0 da 067 segue aberto e fora deste pacote** — o motor da trilha de auditoria nao viaja no instalador, entao a tela de trilha aparece e as rotas respondem 503; a correcao (o motor virar modulo do produto) e' outro passo, com liberacao propria. O pacote anterior (**0.74.0**) continua publicado — e' o pacote de volta se algo aparecer em campo.

**O aceite de campo (T018).** Instalar no PC de captura e, com o dono olhando o painel e a maquina ao mesmo tempo, medir o painel acompanhando o bordo em **ate' 2 ciclos (<= 20 s)** e o clique em Atualizar respondendo nas duas situacoes (dado novo e dado igual). O coletor e o roteiro estao no repositorio (`_reversa_forward/068-o-monitoramento-em-tempo-real/audit/t018-coletar-painel.py` e `T018-roteiro-do-aceite.md`). Deploy nao e' prova: o aceite e' no bordo.

**Fonte:** feature `068-o-monitoramento-em-tempo-real` (Reversa)."""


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
