#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A RESPOSTA DO BORDO E POR MAQUINA (dono, 07/12/2026).

O painel do HD da `bancada` mostrava "chave desconhecida: hd_disco / hd_cota_gb / hd_cameras" DEPOIS de
o admin ter escolhido a cota e as cameras — porque um notebook com app ANTIGO anunciava como bordo da
MESMA embarcacao e a resposta dele sobrescrevia a do PC de captura. As linhas de
`config_aplicada_bordo` eram UMA por embarcacao.

Esta prova mede a API de verdade (`ground/api.py`) com banco novo:

    python tests/test-a-resposta-e-por-maquina.py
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

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-maquina-")
os.environ["LECSOR_BANCO"] = str(pathlib.Path(LONGE) / "pipeline.db")

CAPTURA = "PC-DE-CAPTURA-aaaa"      # a maquina da LICENCA (1 PC por embarcacao)
NOTEBOOK = "NOTEBOOK-zzzz"          # o notebook de teste, com app antigo
BOM = "gravacao vai para C:\\Users\\HAVOX\\...\\Programs\\LECSOR\\resources\\servidor\\ground\\hd"

falhas: list[str] = []


def exigir(cond, texto: str) -> None:
    print(("  OK   " if cond else "  FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def banquinho() -> None:
    """O banco da prova: cliente, embarcacao, camera, a LICENCA ativa e a config publicada."""
    import api  # noqa: PLC0415

    api.inicializar()
    c = sqlite3.connect(api.BANCO)
    c.execute("INSERT OR IGNORE INTO clientes (id,nome) VALUES ('prova-cli','Cliente da prova')")
    c.execute("""INSERT OR IGNORE INTO embarcacoes (id,cliente_id,nome)
                 VALUES ('prova-maquina','prova-cli','Prova da maquina')""")
    c.execute("""INSERT OR IGNORE INTO cameras (id,embarcacao_id,rotulo,fluxo_id)
                 VALUES ('prova-cam','prova-maquina','USB Video (1)','f-1')""")
    c.execute("""INSERT OR IGNORE INTO licencas (id,chave,embarcacao_id,maquinas_max,status)
                 VALUES ('prova-lic','prova-chave','prova-maquina',1,'ativa')""")
    c.execute("INSERT OR IGNORE INTO licenca_usos (licenca_id,maquina) VALUES ('prova-lic',?)", (CAPTURA,))
    c.commit()
    c.close()
    api.publicar_config("prova-maquina", "", "hd_cota_gb", "50")
    api.publicar_config("prova-maquina", "", "hd_cameras", "prova-cam")


def principal() -> int:  # noqa: C901
    import api  # noqa: PLC0415

    banquinho()
    ver = max(x["versao"] for x in api.config_publicada("prova-maquina")["chaves"])

    print("A) o PC de captura responde; o notebook responde DEPOIS, com 'chave desconhecida'")
    bom = [{"camera_id": "", "chave": "hd_cota_gb", "valor": "50", "versao": ver, "motivo": BOM},
           {"camera_id": "", "chave": "hd_cameras", "valor": "prova-cam", "versao": ver,
            "motivo": "camera marcada para gravar no cadastro desta maquina"}]
    api.guardar_config_aplicada("prova-maquina", ver, bom, [], CAPTURA)
    ruim = [{"camera_id": "", "chave": "hd_cota_gb", "valor": "50", "versao": ver,
             "motivo": "chave desconhecida: hd_cota_gb"},
            {"camera_id": "", "chave": "hd_cameras", "valor": "prova-cam", "versao": ver,
             "motivo": "chave desconhecida: hd_cameras"}]
    api.guardar_config_aplicada("prova-maquina", ver, ruim, [], NOTEBOOK)

    ap = {x["chave"]: x for x in api.config_publicada("prova-maquina")["aplicadas"]}
    exigir(ap.get("hd_cota_gb", {}).get("motivo") == BOM,
           "vale a resposta do PC DE CAPTURA, mesmo o notebook respondendo DEPOIS "
           "[%r]" % (ap.get("hd_cota_gb", {}).get("motivo"),))
    exigir("chave desconhecida" not in str(ap.get("hd_cameras", {}).get("motivo", "")),
           "o 'chave desconhecida' do notebook NAO aparece no painel "
           "[%r]" % (ap.get("hd_cameras", {}).get("motivo"),))
    exigir(all(x.get("maquina") == CAPTURA for x in ap.values()),
           "e o painel diz de que maquina e' a resposta que esta mostrando")

    print("B) o bordo que ainda NAO se identifica (app antigo) continua valendo onde ninguem respondeu")
    api.guardar_config_aplicada("prova-maquina", ver, [
        {"camera_id": "", "chave": "teto_s", "valor": "900", "versao": ver,
         "motivo": "teto local do bordo em 900 s"},
        {"camera_id": "", "chave": "hd_cota_gb", "valor": "999", "versao": ver,
         "motivo": "legado sem se identificar"}], [], "")
    ap = {x["chave"]: x for x in api.config_publicada("prova-maquina")["aplicadas"]}
    exigir(ap.get("teto_s", {}).get("motivo") == "teto local do bordo em 900 s",
           "numa chave que o PC de captura nao respondeu, o bordo que nao atualizou nao fica sem painel")
    exigir(ap.get("hd_cota_gb", {}).get("valor") == "50",
           "e o que nao se identifica NAO passa por cima do PC de captura "
           "[%r]" % (ap.get("hd_cota_gb", {}).get("valor"),))

    print("C) sem licenca nenhuma, o painel e' o de sempre (nao quebra instalacao de bancada)")
    c = sqlite3.connect(api.BANCO)
    c.execute("UPDATE licencas SET status='revogada' WHERE id='prova-lic'")
    c.commit()
    c.close()
    ap = {x["chave"]: x for x in api.config_publicada("prova-maquina")["aplicadas"]}
    exigir(ap.get("hd_cota_gb", {}).get("valor") == "50",
           "revogada a licenca, volta a mostrar o que houver (o produto nao inventa maquina)")

    print("D) a migracao: a tabela antiga (sem `maquina`) vira a nova e PRESERVA as linhas")
    velho = pathlib.Path(LONGE) / "velho.db"
    c = sqlite3.connect(velho)
    c.executescript(
        """CREATE TABLE config_aplicada_bordo (
             embarcacao_id TEXT NOT NULL, camera_id TEXT NOT NULL DEFAULT '', chave TEXT NOT NULL,
             valor TEXT NOT NULL DEFAULT '', versao INTEGER NOT NULL DEFAULT 0, motivo TEXT DEFAULT '',
             atualizado_em TEXT NOT NULL, PRIMARY KEY (embarcacao_id,camera_id,chave));
           INSERT INTO config_aplicada_bordo
             VALUES ('bancada','','hd_cota_gb','50',3,'ok','2026-12-07T00:00:00+00:00');""")
    c.commit()
    c.close()
    env = dict(os.environ, LECSOR_BANCO=str(velho), PYTHONPATH=str(RAIZ / "ground"))
    r = subprocess.run([sys.executable, "-c", "import api; api.inicializar()"],
                       capture_output=True, text=True, env=env, timeout=180)
    c = sqlite3.connect(velho)
    cols = {x[1] for x in c.execute("PRAGMA table_info(config_aplicada_bordo)")}
    linha = c.execute("SELECT embarcacao_id,chave,valor,maquina FROM config_aplicada_bordo").fetchall()
    c.close()
    exigir("maquina" in cols, "a coluna `maquina` entrou sozinha no boot [%s] rc=%d %s"
           % (sorted(cols), r.returncode, (r.stderr or "")[-160:]))
    exigir(linha == [("bancada", "hd_cota_gb", "50", "")],
           "e a linha que ja' existia foi preservada (com maquina vazia) [%r]" % (linha,))

    print()
    if falhas:
        print("RESULTADO: %d falha(s):" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("RESULTADO: tudo passou — a resposta do bordo e POR MAQUINA: o painel mostra a do PC de "
          "captura (mesmo com outra maquina respondendo depois), o bordo que nao atualizou nao fica "
          "sem painel, e a tabela antiga migra sozinha preservando as linhas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
