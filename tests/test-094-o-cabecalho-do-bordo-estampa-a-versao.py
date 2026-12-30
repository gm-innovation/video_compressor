#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""094 — A VERSÃO NO CABEÇALHO DAS DUAS TELAS (075 F11; defeito nomeado pelo dono em 30/12/2026).

    "ele já pediu a versão estampada no cabeçalho e a tela do bordo do notebook não mostra versão nenhuma —
     não dá para saber se ali roda 0.95.0 ou 0.100.0 depois de instalar por cima. O terra mostra v0.100.0 no
     cabeçalho; o bordo tem que mostrar igual, sempre, nas duas telas."

Medido em 30/12/2026 (arquivo:linha, antes desta frente):

  * TERRA estampa: `ground/front_do_terra.py:410-414` (o `<header class="topo">`) e `:439`
    `S('versao').textContent = 'v' + sa.versao`.
  * BORDO NÃO estampava: `bordo/index.html:211` (o `div#dash-topo`) é montado por `pintarDashboardDoBordo()`
    e não escrevia versão nenhuma; a versão só aparecia no cartão de diagnóstico (`:659`).

Esta prova mede:
  (A) o BORDO passa a estampar a versão no cabeçalho, com o número do app que está RODANDO
      (`saude.versao_app` = `app.getVersion()` do Electron — `ground/saude_do_bordo.py:42-60`);
  (B) o número medido é MESMO o do app em execução (env `LECSOR_VERSAO_APP`), não o do instalador;
  (C) PARIDADE: o terra continua estampando a versão no cabeçalho — "igual, sempre, nas duas telas".

Rode:  python tests/test-094-o-cabecalho-do-bordo-estampa-a-versao.py
"""
from __future__ import annotations

import os
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

FALHAS = []


def ok(cond, texto):
    print(("   OK  " if cond else "  FALHA") + " " + texto)
    if not cond:
        FALHAS.append(texto)


def corpo_da_funcao(fonte: str, nome: str) -> str:
    """O corpo de `function <nome>(...)` ate' a proxima funcao de topo (medido, nao a olho)."""
    i = fonte.find("function " + nome)
    assert i >= 0, "funcao " + nome + " nao existe"
    j = fonte.find("\nfunction ", i + 1)
    return fonte[i:j if j > 0 else len(fonte)]


pagina = (RAIZ / "bordo/index.html").read_text(encoding="utf-8")
terra = (RAIZ / "ground/front_do_terra.py").read_text(encoding="utf-8")

print("\n(A) o cabecalho do BORDO estampa a versao")
corpo = corpo_da_funcao(pagina, "pintarDashboardDoBordo")
ok("dash-topo" in pagina, "o cabecalho do bordo e' o `div#dash-topo` (bordo/index.html)")
ok("topo = $('dash-topo')" in corpo, "`pintarDashboardDoBordo()` monta esse cabecalho")
ok("versao_bordo" in corpo, "o cabecalho ganha o elemento da versao (`#versao_bordo`)")
ok("topo.appendChild(cab)" in corpo, "ele e' anexado AO CABECALHO (nao num cartao de diagnostico)")
ok("('v' + s.versao_app)" in corpo,
   "o numero sai de `saude.versao_app` — a versao do app que esta RODANDO")
ok("s.versao_app ? " in corpo and "versão não informada" in corpo,
   "sem medida a tela declara 'versão não informada' (nao inventa)")

print("\n(B) o numero medido e' o do app EM EXECUCAO (nao o do instalador)")
os.environ["LECSOR_VERSAO_APP"] = "0.101.0"
os.environ.setdefault("LECSOR_BANCO", str(RAIZ / "db" / "pipeline.db"))
sys.modules.pop("saude_do_bordo", None)
import saude_do_bordo  # noqa: E402
retrato = saude_do_bordo.retrato() or {}
ok(retrato.get("versao_app") == "0.101.0",
   "`saude_do_bordo.retrato()['versao_app']` = o app em execucao: %r" % retrato.get("versao_app"))

print("\n(C) paridade: o TERRA ja' estampava a versao no cabecalho (medido em arquivo:linha)")
casa_header = re.search(r'<header class="topo">.*?</header>', terra, re.S)
ok(bool(casa_header) and 'id="versao"' in casa_header.group(0),
   "`ground/front_do_terra.py`: o `<header class=\"topo\">` tem o elemento `#versao`")
ok("S('versao').textContent = sa.versao ? ('v' + sa.versao) : 'versão não informada'" in terra,
   "`ground/front_do_terra.py`: o terra escreve 'v' + a versao no cabecalho")

print("\n== resultado ==")
if FALHAS:
    print("FALHOU: %d de %d" % (len(FALHAS), len(FALHAS)))
    for f in FALHAS:
        print("   - " + f)
    sys.exit(1)
print("OK: o cabecalho das duas telas estampa a versao do app em execucao")
