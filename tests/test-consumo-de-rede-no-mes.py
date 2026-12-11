#!/usr/bin/env python3
"""O CONSUMO DE INTERNET DO MES do PC de captura (0.67.0 · dono, 11/12/2026).

Palavras do dono, verbatim: *"quanto esta consumindo de internet no mes"*.

O retrato da saude (60 s) mede `rede.total.enviado_mb`/`recebido_mb`, mas esses contadores sao ACUMULADOS
desde a instalacao (o psutil le do driver) — ali nao existe "o mes". Esta prova mede o LIVRO-DIARIO
(`ground/consumo_de_rede.py`), que soma o DELTA de cada rodada num dia:

    python tests/test-consumo-de-rede-no-mes.py

Provas (o livro e' desviado para a pasta da prova — nada do repositorio e' tocado):
  1) a PRIMEIRA rodada nao inventa o passado: o dia comeca em 0 e o "desde" fica dito;
  2) a rodada seguinte soma SO' o delta;
  3) contador que ANDA PARA TRAS (reset do driver) nao vira numero negativo: o dia recebe o valor novo;
  4) uptime MENOR que o da rodada anterior = reinicio da maquina (mesma regra, sem negativo);
  5) sem medida de rede no retrato, nada e' gravado (e a tela diz "nao medido");
  6) a virada do mes separa os dias e o resumo soma so' o mes pedido (media por dia incluida);
  7) o livro nao cresce sem fim: guarda o mes corrente + 2 anteriores;
  8) falha de gravacao devolve {"ok": False} e NAO levanta (a captura nunca cai por causa disto).
"""
from __future__ import annotations

import datetime as dt
import pathlib
import shutil
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
falhas: list[str] = []


def exigir(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def nota(texto):
    print("     " + texto)


def retrato(subido_mb, recebido_mb, uptime_s=3600):
    return {"rede": {"total": {"enviado_mb": subido_mb, "recebido_mb": recebido_mb}},
            "uptime_s": uptime_s}


def main() -> int:
    sys.path.insert(0, str(GROUND))
    import consumo_de_rede as c

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="consumo-059-"))
    c.caminho = lambda: tmp / "consumo-da-rede.json"

    dia1 = dt.datetime(2026, 12, 1, 10, 0, 0)
    dia2 = dt.datetime(2026, 12, 2, 10, 0, 0)

    # 1) a primeira rodada nao inventa o passado
    r1 = c.registrar(retrato(1000.0, 100.0, uptime_s=3600), agora=dia1)
    exigir(r1.get("ok") is True and r1.get("dia") == "2026-12-01",
           "a primeira rodada abre o dia de hoje no livro")
    exigir(r1.get("delta_subido_mb") == 1000.0,
           f"a primeira rodada conta o que o contador vale (nao ha' passado para somar): {r1.get('delta_subido_mb')} MB")
    res1 = c.resumo(mes="2026-12", agora=dia1)
    exigir(res1["dias_medidos"] == 1 and res1["hoje_mb"] == 1000.0 and res1["desde"] == "2026-12-01",
           f"o livro ja' diz o dia, o quanto e o desde: {res1['dias']} · desde {res1['desde']}")

    # 2) a rodada seguinte soma SO' o delta
    r2 = c.registrar(retrato(1600.0, 180.0, uptime_s=7200), agora=dia1)
    exigir(r2.get("delta_subido_mb") == 600.0,
           f"a rodada seguinte soma so' o delta (1600 - 1000): {r2.get('delta_subido_mb')} MB")
    exigir(c.resumo(mes="2026-12", agora=dia1)["hoje_mb"] == 1600.0,
           "o dia acumula os deltas (1000 + 600)")

    # 3) contador que anda para tras (reset do driver)
    r3 = c.registrar(retrato(50.0, 10.0, uptime_s=9000), agora=dia1)
    exigir(r3.get("reiniciou") is True and r3.get("delta_subido_mb") == 50.0,
           f"contador que andou para tras = reinicio declarado, sem negativo: +{r3.get('delta_subido_mb')} MB")
    exigir(c.resumo(mes="2026-12", agora=dia1)["hoje_mb"] == 1650.0,
           "o dia do reset soma o valor novo em vez de subtrair")

    # 4) uptime menor que o da rodada anterior = reinicio da maquina
    r4 = c.registrar(retrato(20.0, 5.0, uptime_s=30), agora=dia2)
    exigir(r4.get("reiniciou") is True and r4.get("delta_subido_mb") == 20.0,
           f"uptime menor que o da rodada anterior = reinicio (mesma regra): +{r4.get('delta_subido_mb')} MB")

    # 5) sem medida de rede, nada e' gravado
    r5 = c.registrar({"uptime_s": 60}, agora=dia2)
    exigir(r5.get("ok") is False and "rede" in (r5.get("motivo") or ""),
           f"sem medida de rede nada e' gravado ({r5.get('motivo')})")

    # 6) a virada do mes separa os dias e o resumo soma so' o mes pedido
    dia3 = dt.datetime(2027, 1, 3, 9, 0, 0)
    c.registrar(retrato(90.0, 9.0, uptime_s=300), agora=dia3)
    c.registrar(retrato(190.0, 19.0, uptime_s=600), agora=dia3)
    dez, jan = c.resumo(mes="2026-12", agora=dia3), c.resumo(mes="2027-01", agora=dia3)
    exigir(dez["dias_medidos"] == 2 and dez["subido_mb"] == 1670.0 and dez["media_por_dia_mb"] == 835.0,
           f"o resumo de dezembro soma so' dezembro (2 dias, media {dez['media_por_dia_mb']} MB)")
    exigir(jan["dias_medidos"] == 1 and jan["subido_mb"] == 170.0 and jan["dias"][0]["dia"] == "2027-01-03",
           f"o resumo de janeiro soma so' janeiro: {jan['dias']}")
    exigir(dez["dias"][0]["dia"] < dez["dias"][1]["dia"],
           "a serie vem do dia mais antigo para o mais novo (a torre da esquerda e' a mais velha)")

    # 7) o livro guarda o mes corrente + 2 anteriores (e NUNCA perde o que e' mais novo)
    for mes_velho in ("2026-08-15", "2026-10-10", "2026-11-20"):
        ano, m, d = mes_velho.split("-")
        c.registrar(retrato(5.0, 1.0, uptime_s=100), agora=dt.datetime(int(ano), int(m), int(d), 8, 0, 0))
    guardados = sorted(c._ler()["dias"].keys())
    exigir(guardados == ["2026-10-10", "2026-11-20", "2026-12-01", "2026-12-02", "2027-01-03"],
           f"o livro nao cresce sem fim: junta o mes corrente + 2 anteriores e nao perde o mais novo: {guardados}")
    nota("agosto/2026 (mais de 3 meses atras) saiu; dezembro e janeiro continuam no livro")

    # 8) falha de gravacao devolve {"ok": False} e NAO levanta
    c.caminho = lambda: tmp  # um DIRETORIO no lugar do arquivo: gravar falha
    r8 = c.registrar(retrato(10.0, 1.0, uptime_s=200), agora=dia3)
    exigir(r8.get("ok") is False and r8.get("motivo"),
           f"falha de gravacao devolve ok=False com o motivo, sem levantar ({r8.get('motivo')})")
    nota("quem chama (o envio da saude) ignora o erro: a captura nao cai por causa do livro")

    shutil.rmtree(tmp, ignore_errors=True)
    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s): " + "; ".join(falhas[:4]))
        return 1
    print("OK — o livro-diario do consumo soma o delta de cada rodada, sobrevive ao reset do contador e "
          "entrega o mes com a media por dia e a serie dia a dia")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
