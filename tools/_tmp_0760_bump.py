#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.75.0 -> 0.76.0: 069 — QUEM VE O TRECHO DO HD (e a lista que nao vaza).

    python tools/_tmp_0760_bump.py              # aplica
    python tools/_tmp_0760_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"
if b"\r\n" in (RAIZ / "tools" / "publicar-releases.py").read_bytes():
    NL = "\r\n"  # o publicar-releases.py esta' em CRLF nesta maquina
ANTES = "0.75.0"
DEPOIS = "0.76.0"

NOTA = """**O trecho do HD passa a ter dono: quem pediu e' quem ve, quem guarda e' quem decide — e a lista de gravacoes nao acompanha mais voce para a tela de transmissao.** Este pacote leva ao **lado terra** (os `.tar.gz` e o `.zip`) a autorizacao por dono/empresa, a guarda de 7 dias que **executa**, o cache do vizinho com as travas aprovadas e a correcao do vazamento de tela que o dono mediu.

**O defeito que abriu a 069 (medido).** O trecho de um usuario aparecia na tela de outro: a lista era montada por embarcacao, **sem filtro de dono** (`ground/api.py`), e o `POST /api/hd/pedir` devolvia como "ja' tenho" o pedido de OUTRO usuario do mesmo bloco — um `id` que ele nao pode baixar (403): um pedido que termina sem arquivo. Prova vermelha: `test-069-quem-ve-o-trecho.py` da **4 falhas e o `id` do colega** (`p-bloco`, de `a1@alfa.test`) no codigo anterior.

**O vazamento de tela (dono, 18/12/2026, verbatim).** *"sai da tela de gravacoes para a de transmissao e o bloco de lista de gravacoes foi junto"* — `desenharTela()` escondia a barra de abas e o player por `S.tela`, mas as duas listas eram escondidas so' por `S.abaGravacoes` (que fica grudada na ultima aba): quem saia de "Gravado do HD" para o Radar ao vivo levava o cartao dos trechos junto, e ele ainda era redesenhado com os valores da tela viva ("4 embarcacoes" na coluna EMBARACAO). Agora a visibilidade das listas exige `S.tela === 'gravacoes'` **alem** da aba, e fora dela a lista nem e' desenhada.

**O que mudou.** (1) Autorizacao com duas regras separadas: `pode_ver_trecho` (o **arquivo** e' de quem pediu, ou de quem opera) e `pedido_na_lista_do_usuario` (a **lista** e' a da empresa dele; o observador, so' os proprios) — em **toda** rota do trecho (`catalogo`, `intervalo`, `baixar`, `tocar`, batimento), e o `intervalo` deixou de ter atribuicao direta. (2) A **guarda de 7 dias executa**: `expurgar_trechos_vencidos()` apaga o arquivo e limpa o `trecho` do pedido, **sem** tocar na linha de `hd_pedidos` nem na auditoria, e **baixar nao apaga** (so' registra quem baixou). (3) O **cache do vizinho** da tela "Gravado do HD" (e so' dela): `origem` no pedido (`pedido`/`cache`/`guarda`), linha de cache **nunca** aparece na lista de ninguem, promocao para guarda **so'** pela acao deliberada (auditada com quem promoveu), teto de **3 por sessao** e **200 MB** no disco, e o cache sai ao sair da tela/sem batimento e na subida da API. (4) O pedido do colega **nao e' reusado** (`_pode_reusar_pedido`): quem pede recebe um pedido DELE.

**O que a prova mede (verde, no codigo deste pacote).** `test-069-quem-ve-o-trecho.py` **22 checagens** (4 falhas no codigo anterior), `test-069-a-guarda-de-7-dias.py` **15 checagens** (7 falhas no anterior), `test-069-o-cache-do-vizinho.py` **22 checagens** (A1 falha no anterior) — todas `rc=0`. O `test-intervalo-continuo.py` e as outras oito provas da area voltaram a `rc=0` depois que a checagem estrita do T009 (`KeyError: 'papel'` com `usuario` magro de chamador interno) virou a tolerante. O vermelho do T009 foi medido num `git worktree` em `main`, sem tocar a arvore de trabalho.

**O que NAO esta provado (declarado).** A **tela**: o botao "guardar por 7 dias" (T010), o texto de vazio (T013) e a correcao do vazamento (T024) estao no codigo e passam no `node --check`, mas eu **nao** os vi no navegador; a prova de tela e o aceite de campo seguem abertos. A suite completa falha nos **mesmos nomes de ambiente** de sempre (o lado terra `187.127.60.250:8085`, o bordo, `playwright` de 30 s) mais as duas raizes conhecidas (`no such column: fonte`, `IndexError` em `test-transmissao-a-pedido.py`). Nada em `desktop/`, `entrada/` ou `portal/` (legado). O **P0 da 067 segue aberto e fora deste pacote**. O expurgo de 18/12/2026 no VPS era dado de teste (autorizado pelo dono) e nao viaja no pacote.

**Fonte:** feature `069-quem-ve-o-trecho-do-hd` (Reversa)."""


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
