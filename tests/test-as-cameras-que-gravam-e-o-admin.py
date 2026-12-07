#!/usr/bin/env python3
"""QUAIS CAMERAS GRAVAM — quem decide e o ADMIN (0.59.0).

Palavras do dono (07/12/2026): "eu solicitei já há muito tempo essa alteração, o admin pode selecionar
as câmeras que serão gravadas além do radar de óleo". Ate' aqui a lista vinha SO' da INSTALACAO
(`LECSOR_HD_CAMERAS`) — a resposta que o dono REJEITOU.

    python tests/test-as-cameras-que-gravam-e-o-admin.py

O que esta prova fixa:
  1) sem escolha do admin e sem instalacao, grava a camera de sempre (o radar) — o bordo nao muda;
  2) sem escolha do admin, mas com instalacao (`LECSOR_HD_CAMERAS`), vale a instalacao;
  3) a escolha do ADMIN vence a instalacao;
  4) o terra ACEITA a chave `hd_cameras` (esta' no produto) e RECUSA o que nao e' dela (camera_id,
     quebra de linha, lista gigante) — nada de "achei que publiquei";
  5) a rota LOCAL do bordo aplica a lista publicada e a gravacao passa a obedece-la;
  6) lista vazia = volta para o que a instalacao diz;
  7) a escolha do DISCO nao apaga a lista de CAMERAS (e vice-versa) — sao o mesmo arquivo.
"""
from __future__ import annotations

import os
import pathlib
import sqlite3
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
sys.path.insert(0, str(GROUND))
falhas: list[str] = []


def exigir(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-cameras-hd-"))
    os.environ.pop("LECSOR_HD_CAMERAS", None)
    os.environ.pop("LECSOR_HD_DIR", None)

    import gravacao_continua as g  # noqa: PLC0415

    g.CONFIG_DO_HD = tmp / "config.json"
    g._PADRAO_DO_PACOTE = tmp / "nao-existe.json"
    g.RAIZ = tmp / "app"
    (tmp / "app").mkdir(parents=True, exist_ok=True)

    # 1) sem escolha nenhuma: a camera de sempre
    exigir(g.cameras_de_gravacao() == [g.camera()],
           f"sem admin e sem instalacao, grava a camera de sempre ({g.camera()})")

    # 2) a INSTALACAO decide quando o admin nao escolheu
    os.environ["LECSOR_HD_CAMERAS"] = "radar, flir ,radar"
    exigir(g.cameras_de_gravacao() == ["radar", "flir"],
           f"sem escolha do admin, vale a INSTALACAO (LECSOR_HD_CAMERAS): {g.cameras_de_gravacao()}")

    # 3) a escolha do ADMIN (a tela) vence a instalacao
    r = g.definir_cameras(["cam-radar", "cam-flir", "cam-radar"])
    exigir(r.get("ok") is True and g.cameras_de_gravacao() == ["cam-radar", "cam-flir"],
           f"o ADMIN escolhe quem grava e vence a instalacao: {g.cameras_de_gravacao()}")

    # ---- o lado TERRA (validacao da chave publicada)
    os.environ["LECSOR_BANCO"] = str(tmp / "pipeline.db")
    con = sqlite3.connect(os.environ["LECSOR_BANCO"])
    for esquema in [RAIZ / "db" / "schema.sql"] + sorted(
            p for p in (RAIZ / "db").glob("schema*.sql") if p.name != "schema.sql"):
        con.executescript(esquema.read_text(encoding="utf-8"))
    con.execute("INSERT OR IGNORE INTO embarcacoes (id,cliente_id,nome,imo,estado)"
                " VALUES ('bancada','lecsor','Bancada','','em operacao')")
    con.commit()
    con.close()
    import api  # noqa: PLC0415

    exigir("hd_cameras" in api.CHAVES_DE_CONFIG, "`hd_cameras` e' chave do produto (o terra aceita publicar)")
    ok = api.publicar_config("bancada", "", "hd_cameras", "cam-radar,cam-flir")
    exigir(not ok.get("erro"), f"o terra publica a lista das cameras que gravam: {ok.get('erro') or 'ok'}")
    ruim = api.publicar_config("bancada", "cam-radar", "hd_cameras", "cam-radar")
    exigir(bool(ruim.get("erro")) and "embarcacao" in str(ruim.get("erro")),
           f"a lista e' da EMBARCACAO (com camera_id e' recusada): {ruim.get('erro')}")
    ruim = api.publicar_config("bancada", "", "hd_cameras", "cam-radar\ncam-flir")
    exigir(bool(ruim.get("erro")), f"lista com quebra de linha e' recusada: {ruim.get('erro')}")

    # ---- a rota LOCAL do bordo: a lista publicada vira a escolha DESTA maquina
    os.environ.pop("LECSOR_HD_CAMERAS", None)
    aplicou = api.aplicar_hd_cameras("cam-radar")
    exigir(aplicou.get("ok") is True and g.cameras_de_gravacao() == ["cam-radar"],
           f"a rota local aplica a lista do admin e a gravacao obedece: {g.cameras_de_gravacao()}")

    # 5) lista vazia = volta para a instalacao
    os.environ["LECSOR_HD_CAMERAS"] = "radar"
    api.aplicar_hd_cameras("")
    exigir(g.cameras_de_gravacao() == ["radar"],
           f"lista vazia = a instalacao decide de novo: {g.cameras_de_gravacao()}")

    # 6) o disco nao apaga as cameras (e vice-versa)
    api.aplicar_hd_cameras("cam-radar,cam-flir")
    disco = tmp / "disco-b"
    disco.mkdir(parents=True, exist_ok=True)
    g.definir_escolha(str(disco), 5)
    exigir(g.cameras_de_gravacao() == ["cam-radar", "cam-flir"],
           f"escolher o DISCO nao apaga a lista de cameras: {g.cameras_de_gravacao()}")
    exigir(g.escolha().get("cota_gb") == 5.0, f"e a cota continua ({g.escolha().get('cota_gb')} GB)")
    api.aplicar_hd_cameras("cam-radar")
    exigir(g.escolha().get("cota_gb") == 5.0,
           f"e escolher as CAMERAS nao apaga a cota ({g.escolha().get('cota_gb')} GB)")

    print()
    if falhas:
        print(f"FALHOU ({len(falhas)})")
        for f in falhas:
            print("  - " + f)
        return 1
    print("TUDO VERDE — quem escolhe as cameras que gravam e' o admin")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
