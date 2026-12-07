#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A CHAVE CARREGA O ENDEREÇO DO TERRA (dono, 07/12/2026 — decisão D3 da rodada 030).

Pedido do dono, VERBATIM: *"sim, chave de licença, configuro a embarcação com o endereço e a chave já
leva o endereço"*.

O bordo NÃO abre porta (regra dura, `docs/instalacao-transmissao-a-pedido.md`): o endereço do lado
terra tem de CHEGAR no bordo no provisionamento. Então quem leva o endereço é a CHAVE, e o bordo
tem de resolvê-lo sem rede.

Esta prova mede `ground/licenca.py` de verdade (banco/arquivo em pasta temporária):

    python tests/test-a-chave-carrega-o-endereco.py
"""
from __future__ import annotations

import os
import pathlib
import sqlite3
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-endereco-")
os.environ["LECSOR_LICENCA"] = str(pathlib.Path(LONGE) / "licenca.json")
os.environ.pop("LECSOR_DESTINO_SRT", None)

END = "https://terra.do-cliente.com.br"
CH = "ABCD-EFGH-JKLM-NPQR"          # 16 caracteres do alfabeto da chave
DE_INSTALACAO = "http://lado-terra-legado.invalid:8085"

falhas: list[str] = []


def exigir(cond, texto: str) -> None:
    print(("  OK   " if cond else "  FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def com_token():
    import licenca  # noqa: PLC0415

    print("A) o que o admin gera leva o endereço, e o bordo o lê sem rede")
    try:
        token = licenca.gerar_token(CH, END, "bancada")
    except AttributeError as e:  # a prova VERMELHA: a chave ainda não leva o endereço
        exigir(False, "a chave ainda não carrega o endereço (%s: %s)" % (type(e).__name__, e))
        return None
    exigir(bool(token) and len(token) > len(CH),
           "a chave com endereço é maior que a chave sozinha [%d caracteres]" % len(token or ""))
    lido = licenca.ler_token(token)
    exigir(lido.get("endereco") == END, "o endereço volta do que o admin gerou [%r]" % (lido.get("endereco"),))
    exigir(lido.get("chave") == licenca.normalizar(CH),
           "e a chave continua dentro dele [%r]" % (lido.get("chave"),))
    exigir(lido.get("embarcacao_id") == "bancada",
           "e ele é da embarcação [%r]" % (lido.get("embarcacao_id"),))
    exigir(licenca.ler_token(token[:-1] + ("X" if token[-1] != "X" else "Y")) == {},
           "um caractere trocado na cópia é RECUSADO (não aponta o bordo para o lugar errado)")
    exigir(licenca.ler_token(CH) == {}, "a chave sozinha (16 caracteres) não é um token")
    return token


def principal() -> int:  # noqa: C901
    import licenca  # noqa: PLC0415

    token = com_token()

    print("B) o bordo guarda o que o cliente colou e resolve o destino por ele")
    if token:
        licenca.gravar({"chave": token, "embarcacao_id": "bancada", "validade_tipo": "indeterminada"})
        guardado = licenca.ler()
        exigir(guardado.get("chave") == licenca.normalizar(CH),
               "o vínculo guarda a chave canônica [%r]" % (guardado.get("chave"),))
        exigir(guardado.get("endereco") == END,
               "e guarda o endereço que veio com ela [%r]" % (guardado.get("endereco"),))
        os.environ["LECSOR_LADO_TERRA_API"] = DE_INSTALACAO
        exigir(licenca.base_do_terra() == END,
               "e o bordo fala com o endereço DA CHAVE, não com o da instalação [%r]"
               % (licenca.base_do_terra(),))
        exigir(licenca.resumo().get("endereco") == END,
               "a tela do bordo mostra o endereço que está usando")

    print("C) a chave antiga (sem endereço) continua valendo e cai no endereço da instalação")
    licenca.gravar({"chave": CH, "embarcacao_id": "bancada", "validade_tipo": "indeterminada"})
    guardado = licenca.ler()
    exigir(guardado.get("chave") == licenca.normalizar(CH),
           "a chave digitada à mão continua sendo aceita [%r]" % (guardado.get("chave"),))
    exigir(not guardado.get("endereco"), "sem endereço dentro dela")
    exigir(licenca.base_do_terra() == DE_INSTALACAO,
           "então vale o endereço da instalação [%r]" % (licenca.base_do_terra(),))
    os.environ.pop("LECSOR_LADO_TERRA_API", None)

    print("D) a instalação que ATUALIZA ganha a coluna do endereço sozinha (sem passo manual no cliente)")
    velho = pathlib.Path(LONGE) / "pipeline.db"
    c = sqlite3.connect(velho)
    c.executescript("""CREATE TABLE embarcacoes (id TEXT PRIMARY KEY, cliente_id TEXT NOT NULL,
                          nome TEXT NOT NULL, imo TEXT DEFAULT '',
                          estado TEXT NOT NULL DEFAULT 'em operacao');
                        INSERT INTO embarcacoes VALUES ('bancada','lecsor','Bancada','','em operacao');""")
    c.commit()
    c.close()
    env = dict(os.environ, LECSOR_BANCO=str(velho), PYTHONPATH=str(RAIZ / "ground"))
    r = subprocess.run([sys.executable, "-c", "import api; api.inicializar()"],
                       capture_output=True, text=True, env=env, timeout=300)
    c = sqlite3.connect(velho)
    colunas = {x[1] for x in c.execute("PRAGMA table_info(embarcacoes)")}
    linhas = c.execute("SELECT id, terra_url FROM embarcacoes").fetchall()
    c.close()
    exigir("terra_url" in colunas, "a coluna `terra_url` entrou sozinha no boot %s rc=%d %s"
           % (sorted(colunas), r.returncode, (r.stderr or "")[-200:]))
    exigir(("bancada", "") in linhas, "e a embarcação que já existia foi preservada [%r]" % (linhas,))

    print()
    if falhas:
        print("RESULTADO: %d falha(s):" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("RESULTADO: tudo passou — a chave leva o endereço da embarcação, o bordo o resolve sem rede, "
          "um caractere trocado é recusado, e a chave antiga continua valendo pelo endereço da instalação.")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
