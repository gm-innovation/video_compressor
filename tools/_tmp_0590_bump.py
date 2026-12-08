#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.58.0 -> 0.59.0: AS CINCO RODADAS ACUMULADAS (026 a 030) — o pacote que o dono vai instalar no PC de captura.

Pedido do dono, 08/12/2026: *"faça o bump pra eu baixar a nova versão no pc de captura para testarmos"*.

Mesmo desenho de `_tmp_0580_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape.

    python tools/_tmp_0590_bump.py              # aplica
    python tools/_tmp_0590_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.58.0"
DEPOIS = "0.59.0"

# ------------------------------------------------------------------------------- a nota (dono, 08/12/2026)
NOTA = """**As CINCO rodadas que estavam no codigo e ainda nao tinham virado pacote (026, 027, 028, 029 e 030).** A 0.58.0 foi a ultima release; desde ela o codigo andou em cinco frentes e nenhuma chegou ao instalador. Este e' o pacote para o PC de captura.

**1) 026 — o fuso, a cota e as cameras que gravam.** O eixo do tempo passa a ser UM so': o horario GRAVADO chega em BRT e o RECEBIDO em UTC (medidos 3 h de diferenca: `gerado_em 08:37:18-03:00` x `recebido_em 11:37:19+00:00`). O admin escolhe a COTA do HD e QUAIS CAMERAS gravam (`hd_cameras`) na tela viva — *o bordo propoe, o admin decide*. Antes o campo nao existia no bordo instalado (o PC respondia *\"chave desconhecida: hd_cameras\"*).

**2) 027 — a janela de console no bordo.** O app de captura nao abre mais janela preta de console a cada processo filho (`ground/sem_janela.py`): o `mediamtx`, a API e o gravador sobem escondidos.

**3) 028 — a resposta por MAQUINA.** A resposta do `config_aplicada_bordo` passou a ser POR MAQUINA: duas maquinas com a mesma licenca nao se confundem mais no painel (a escolha de uma nao aparece \"aplicada\" na outra).

**4) 029 — o painel do HD sem elementos duplicados.** Cada FATO aparece UMA vez: o meta do cartao do disco (livre/cota/origem) saiu (mora no painel de saude), o cartao \"Quais cameras gravam\" so' aparece quando ha' camera para escolher, o aviso sem retrato vira acao e a linha de publicacao vira estado, sem imprimir id cru. Medido com sonda (API real + navegador real): **7 fatos acima da meta -> 0**.

**5) 030 — o terra do cliente e o destino por EMBARCACAO.** O instalavel do lado terra (Linux `.tar.gz` e Windows `.zip`), a CHAVE que carrega o endereco (o bordo nao abre porta: ele so' PUBLICa), o vinculo por token (rota fechada, comparacao em tempo constante) e o canal de atualizacao ENCADEADO (`sha` do anterior). O pacote do terra saiu de 1,26 GB para 61,6 MB (nao leva mais o runtime de bancada nem o banco local).

**O que a prova mede.** A regressao inteira: **TUDO VERDE (115 provas), rc=0** — inclui as provas novas da 026 (`test-a-resposta-e-por-maquina.py`), da 029 (`tests/e2e-o-painel-do-hd-e-das-cameras.py`, secao 5) e as 8 da 030 (`test-a-chave-carrega-o-endereco.py` 17/17, `test-o-instalador-do-terra.py` 21, `test-o-vinculo-do-terra-do-cliente.py` 14, `test-o-canal-de-atualizacao-do-terra.py` 14, `test-o-instalador-do-terra-windows.py` 14, `test-o-pacote-do-terra-nao-leva-o-runtime.py` 26).

**O que NAO muda.** O bordo continua gravando em blocos de 60 s e o acervo segue em `%LOCALAPPDATA%\\LECSOR\\hd`. O sistema NAO usa LLM. Nada de camera/DVR entra no admin: IP e senha de camera IP so' existem no app de captura (o lado terra nunca ve nem o IP nem a senha).

**Fonte:** features Reversa `026-o-fuso-a-cota-e-as-cameras-que-gravam`, `027-a-janela-de-console-no-bordo`, `028-a-resposta-e-por-maquina`, `029-o-painel-sem-elementos-duplicados` e `030-o-terra-do-cliente-e-o-destino`."""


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
