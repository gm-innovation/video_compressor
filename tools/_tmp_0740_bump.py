#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.73.0 -> 0.74.0: TRILHA (a auditoria de transmissao e gravacao, com cadeia conferivel).

    python tools/_tmp_0740_bump.py              # aplica
    python tools/_tmp_0740_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"
if b"\r\n" in (RAIZ / "tools" / "publicar-releases.py").read_bytes():
    NL = "\r\n"  # o publicar-releases.py esta' em CRLF nesta maquina
ANTES = "0.73.0"
DEPOIS = "0.74.0"

NOTA = """**Cada transmissao, gravacao e ordem deixa de ser historico solto e passa a ser cadeia conferivel: a TRILHA de auditoria.** Este pacote leva ao **PC de captura** (o `.exe`) e ao **lado terra** (os `.tar.gz` e o `.zip`) o registro auditavel das operacoes, provado no sistema real.

**CAUSA — o que faltava.** Nao havia registro que provasse o que aconteceu numa operacao: se um evento sumisse, ninguem sabia; se a rede caísse no meio, o que ficava registrado era o que o log em texto quisesse. Historico solto nao prova nada: falta o elo.

**O que mudou.** O pacote `_reversa_forward/067-trilha-de-auditoria-de-transmissao-e-gravacao/` traz o motor da trilha (`trilha.py`): cada evento guarda o hash do anterior e o seu (`eventos_auditoria`, 17 colunas), a tabela e' **INSERT ONLY** (dois triggers `RAISE(ABORT)` em `UPDATE`/`DELETE`) — nao se apaga nem se edita elo —, com 8 indices e o `origem` conferido no `CHECK`. O `ground/api.py` liga a trilha no `inicializar()`: um bordo novo **nasce com a tabela**. O registro entra pela **mesma conexao e transacao da operacao** (`ponte_api.py`: `antes_de`/`depois_de`), entao ou a operacao e o registro acontecem juntos, ou os dois voltam — registro partido deixou de existir, e falha da trilha **nunca** derruba a operacao. Ficam registrados, vindos do sistema real: transmissao pedida/no ar/encerrada, gravacao iniciada/pronta, ordem pedida/atendida, desejo de camera e config publicada. A trilha se **confere** sozinha (`GET /api/trilha`, `/api/trilha/integridade`, `/api/trilha/alertas`) e sabe **acusar o buraco**: lacuna acima de 15 min (o bordo publica a cada 5) e orfaos (transmissao sem ordem e vice-versa) viram alerta por severidade; o `/admin` ganhou o menu **Trilha de auditoria** com o selo de integridade, os contadores, os alertas em cor, som **somente quando o conjunto de alertas muda**, um contador vermelho no proprio menu e o botao **Reparar cadeia** (`POST /api/trilha/reparar`). Sem o pacote, as rotas respondem 503 — nunca 500, nunca dado inventado.

**O que a prova mede.** O pacote fecha com **118 testes verdes**; os hooks rodam no **sistema real** (o bordo criado do zero pelo proprio `ground/api.py`), com `audit/probe-hooks-api-real-fase5.py` em **0 falhas** e 8 tipos de evento no registro; as rotas sobem no `Handler` de verdade e a cadeia e' quebrada de proposito para ver a trilha acusar e o reparo restaurar (`audit/probe-rotas-trilha-api-real-fase5.py`, **0 falhas**); a tela roda no Chrome real contra o `/admin` real (`audit/prova-admin-real-fase5-cdp.py`, **16 checagens, 0 falhas**, com print do estado quebrado e reparado). **Sem regressao**: a suite completa do repo falha exatamente nos mesmos testes de antes desta mudanca (conferido no commit-base). Evidencia em `audit/T005-prova-da-fase-5-20261217.txt`.

**O que NAO muda (declarado).** Nada em `desktop/`, `entrada/` ou `portal/` (legado descontinuado) e nenhum LLM no sistema. Os limites de acesso do gate continuam fechados para o legado (`allowLegacyEdits: false`, com os caminhos da 067 liberados um a um). O pacote anterior (**0.73.0**) continua publicado — e' o pacote de volta se algo aparecer em campo.

**O aceite de campo.** Instalar no bordo e operar normalmente (pedir uma transmissao, gravar, ligar/desligar uma camera, publicar uma config, encerrar) e ver na tela **Trilha de auditoria** esses eventos na tabela, com a cadeia **integra** e **sem alerta**; o roteiro de 30 min e o coletor de prova (`audit/T043-ROTEIRO-DE-ACEITE-NO-BORDO.md` e `audit/coletar-prova-t043.py`, que grava o mesmo retrato antes e depois) estao no pacote. Deploy nao e' prova: o aceite e' no bordo.

**Fonte:** feature `067-trilha-de-auditoria-de-transmissao-e-gravacao` (Reversa)."""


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
