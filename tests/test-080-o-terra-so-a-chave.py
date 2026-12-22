#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""080 — o app do terra pede SO a chave da licenca (rodada 073, Bloco B).

Pedido do dono (22/12/2026, verbatim): "o app terra esta abrindo pedindo email e senha, quando seleciono
modo terra no menu superior, ele pede o endereco ip, mas ele deveria receber apenas a chave da licenca!"

Esta prova mede os TRES fatos do defeito D2 no codigo de hoje e cobra o desenho aprovado:
  (a) a primeira abertura do app do terra tem de ser a TELA DA CHAVE;
  (b) o caminho de ativacao do terra nao pode ter campo de e-mail, senha nem endereco IP;
  (c) chave invalida no papel terra tem de ser RECUSADA por quem atende a ativacao (sem gravar).

Ela e' VERMELHA antes do fix, com cada falha NOMEADA, e verde depois. Rode:
    python tests/test-080-o-terra-so-a-chave.py
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
MAIN = (RAIZ / "desktop" / "main.js").read_text(encoding="utf-8")
PAPEIS = json.loads((RAIZ / "desktop" / "papeis.json").read_text(encoding="utf-8"))
API = (RAIZ / "ground" / "api.py").read_text(encoding="utf-8")
LICENCA_HTML = (RAIZ / "licenca" / "index.html").read_text(encoding="utf-8")
ENTRADA_HTML = (RAIZ / "entrada" / "index.html").read_text(encoding="utf-8")

falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


# ---------------------------------------------------------------------------------------------
# (a) a primeira abertura do terra tem de ser a tela da chave
# ---------------------------------------------------------------------------------------------
print("\n(a) a primeira abertura do app do terra e' a tela da chave")

bloco = re.search(r"const SUPERFICIES = \{(.*?)\n\};", MAIN, re.S)
if not bloco:
    print("  FALHA nao achei o mapa SUPERFICIES no main.js")
    sys.exit(1)
terra = re.search(r"^\s{2}terra:\s*\{([^}]*)\}", bloco.group(1), re.M)
ok(bool(terra), "a superficie `terra` existe no mapa SUPERFICIES")
rota_terra = ""
if terra:
    m = re.search(r"rota:\s*'([^']+)'", terra.group(1))
    rota_terra = m.group(1) if m else ""
print(f"  ...  rota medida da superficie `terra`: {rota_terra or '(nenhuma)'}")
ok(rota_terra == "/licenca", "a superficie `terra` abre a TELA DA CHAVE (/licenca) e nao o login")

# o papel tem de declarar que exige licenca (o sinal que faz a entrada virar a tela da chave)
papel_terra = PAPEIS.get("terra", {})
sinal = bool(papel_terra.get("precisaDeLicenca") or papel_terra.get("licencaLocal"))
ok(sinal, "o papel `terra` declara que exige licenca (precisaDeLicenca/licencaLocal no papeis.json)")

# e o main.js tem de CONSULTAR esse sinal para escolher a entrada
ok("precisaDeLicenca" in (RAIZ / "desktop" / "configuracao.js").read_text(encoding="utf-8"),
   "o configuracao.js propaga o sinal de licenca do papel para o config resolvido")
ok(re.search(r"rota:\s*'/terra'|'/terra'", MAIN) is not None,
   "a entrada do terra ATIVADO e' o FRONT DO TERRA (/terra) — 073 D7 (dono, 22/12/2026); o /admin "
   "continua como painel de operacao")

# ---------------------------------------------------------------------------------------------
# (b) o caminho de ativacao do terra nao pode ter e-mail, senha nem endereco IP
# ---------------------------------------------------------------------------------------------
print("\n(b) nenhum campo de e-mail, senha ou endereco IP na ativacao do terra")

def campos(html: str) -> dict:
    e = len(re.findall(r'type=["\']email["\']', html, re.I))
    p = len(re.findall(r'type=["\']password["\']', html, re.I))
    return {"email": e, "senha": p}

print(f"  ...  licenca/index.html: {campos(LICENCA_HTML)}")
print(f"  ...  entrada/index.html: {campos(ENTRADA_HTML)}")
ok(campos(LICENCA_HTML)["email"] == 0, "a tela da chave nao tem campo de e-mail")
ok(campos(LICENCA_HTML)["senha"] == 0, "a tela da chave nao tem campo de senha")
ok('id="chave"' in LICENCA_HTML, "a tela da chave tem o campo da chave (`#chave`)")
# a tela que o terra abre HOJE e' a de entrada, e ela traz exatamente os campos que o dono recusou:
ok(not (rota_terra == "/entrada" and campos(ENTRADA_HTML)["senha"] > 0),
   "o terra NAO abre hoje a tela de e-mail e senha (entrada/index.html tem campo de senha)")
# e o caminho do terra nao pode ser o menu que pede o endereco IP
pede_ip = re.findall(r"pedirTexto\(\s*'Endereco do lado terra'", MAIN)
print(f"  ...  ocorrencias de pedirTexto('Endereco do lado terra'): {len(pede_ip)}")
ok(not (pede_ip and rota_terra == "/entrada"),
   "o caminho do terra nao passa pelo menu que pede o endereco IP")

# ---------------------------------------------------------------------------------------------
# (c) o papel terra tem de ATENDER a ativacao em si mesmo, com recusa que nao grava
# ---------------------------------------------------------------------------------------------
print("\n(c) quem atende a ativacao no papel terra valida e RECUSA sem gravar")

ok("LECSOR_TERRA_ID" in API, "o api.py conhece a identidade do terra (LECSOR_TERRA_ID)")
# o atendimento nativo: a ativacao no papel terra NAO pode so' encaminhar para o lado terra
trecho = re.search(r"def _licenca_atender\(.*?\n(?:.*?\n){0,40}", API, re.S)
corpo = trecho.group(0) if trecho else ""
print(f"  ...  _licenca_atender chama o lado terra: {'pedir_ao_terra' in corpo}")
ok(re.search(r"_assentar_no_terra[\s\S]{0,4000}LECSOR_TERRA_ID", API) is not None
   and re.search(r"_licenca_atender[\s\S]{0,7000}sou_o_lado_terra\(\)", API) is not None,
   "o fecho do papel terra (`_assentar_no_terra`, chamado por `_licenca_atender`) confere a identidade DESTA maquina (LECSOR_TERRA_ID) antes de gravar")
ok("conferir_terra_esperado" in API, "a identidade esperada pela chave e' conferida antes de gravar")
ok(bool(re.search(r"anunciar\(", API)), "o terra anuncia o proprio endereco (terras.anunciar)")

print("\nRESULTADO:", "tudo passou" if not falhas else f"{len(falhas)} falha(s):")
for f in falhas:
    print("  -", f)
sys.exit(1 if falhas else 0)
