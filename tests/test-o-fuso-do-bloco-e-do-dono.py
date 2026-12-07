#!/usr/bin/env python3
"""O FUSO DO BLOCO E O DO DONO (0.59.0) — o eixo do tempo e' UM so'.

Palavras do dono (07/12/2026): "a hora que ele esta' fornecendo tem um erro de 3h, um deve estar em utc
e outro em brt, o bloco selecionado e' de minutos atras, nao de horas".

O nome do bloco carrega a hora LOCAL da maquina de captura. O que esta prova fixa:
  1) o bordo CARIMBA o fuso no `inicio` do bloco (sem isso a terra adivinha);
  2) o instante do bloco e' o do NOME na hora local (nao muda o eixo, so' deixa de ser ambíguo);
  3) a TERRA (que roda em UTC) le' o `inicio` com fuso e cai no instante certo;
  4) catalogo VELHO, sem fuso, e' lido como hora do BORDO (-03:00) — nunca como hora da terra: e' este
     o erro de 3h que o dono viu (08:12 lido como 08:12 UTC em vez de 08:12 BRT);
  5) o fuso do bordo e' do PRODUTO, corrigivel por instalacao (`LECSOR_FUSO_BORDO`).

    python tests/test-o-fuso-do-bloco-e-do-dono.py
"""
from __future__ import annotations

import datetime as dt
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
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-fuso-"))
    hd = tmp / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    (hd / "bloco-20261207-081200.mp4").write_bytes(b"x" * 1024)
    os.environ["LECSOR_HD_DIR"] = str(hd)
    os.environ.pop("LECSOR_FUSO_BORDO", None)

    # ------------------------------------------------------------------ o BORDO (o catalogo que o terra le')
    import gravacao_continua as g  # noqa: PLC0415

    bs = g.blocos()
    exigir(len(bs) == 1, "o bordo ve o bloco que esta' no HD desta maquina (1 bloco)")
    if not bs:
        return 1
    inicio = bs[0]["inicio"]
    t = dt.datetime.fromisoformat(inicio)
    exigir(t.tzinfo is not None, f"o `inicio` do bloco carrega o FUSO: {inicio}")
    local = dt.datetime.strptime("20261207081200", "%Y%m%d%H%M%S").astimezone()
    exigir(t == local, f"o instante e' o do NOME na hora LOCAL do bordo ({inicio} == {local.isoformat()})")

    # ------------------------------------------------------------------ a TERRA (roda em UTC)
    os.environ["LECSOR_BANCO"] = str(tmp / "pipeline.db")
    con = sqlite3.connect(os.environ["LECSOR_BANCO"])
    esquemas = [RAIZ / "db" / "schema.sql"] + sorted(
        p for p in (RAIZ / "db").glob("schema*.sql") if p.name != "schema.sql")
    for esquema in esquemas:
        con.executescript(esquema.read_text(encoding="utf-8"))
    con.commit()
    con.close()
    import api  # noqa: PLC0415

    exigir(api._hora_do_bloco(inicio) == local,
           "a terra le' o `inicio` COM fuso e cai no instante certo")

    # catalogo VELHO (escrito antes da 0.59.0): sem fuso. E' hora do BORDO — este era o erro de 3h.
    velho = api._hora_do_bloco("2026-12-07T08:12:00")
    exigir(velho is not None and velho.utcoffset() == dt.timedelta(hours=-3),
           f"catalogo velho, sem fuso, e' hora do BORDO (-03:00): {velho.isoformat() if velho else None}")
    exigir(velho == local.astimezone(dt.timezone.utc).astimezone(velho.tzinfo),
           "e o instante do catalogo velho NAO vira 3h de diferenca (08:12 BRT = 11:12 UTC)")

    # o piso de instalacao (bordo em outro fuso)
    os.environ["LECSOR_FUSO_BORDO"] = "-04:00"
    outro = api._hora_do_bloco("2026-12-07T08:12:00")
    exigir(outro.utcoffset() == dt.timedelta(hours=-4),
           "o fuso do bordo e' de PRODUTO e a instalacao corrige (LECSOR_FUSO_BORDO=-04:00)")
    os.environ.pop("LECSOR_FUSO_BORDO", None)
    exigir(api._fuso_do_bordo().utcoffset(None) == dt.timedelta(hours=-3),
           "sem `LECSOR_FUSO_BORDO`, o padrao do produto e' o fuso do Brasil (-03:00)")

    print()
    if falhas:
        print(f"FALHOU ({len(falhas)})")
        for f in falhas:
            print("  - " + f)
        return 1
    print("TUDO VERDE — o fuso do bloco e o do dono sao o mesmo eixo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
