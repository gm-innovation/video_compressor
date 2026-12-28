#!/usr/bin/env python3
"""O ACERVO DO RADAR NAO PODE MORAR DENTRO DO APLICATIVO (dono, 30/11/2026).

Pedido do dono: *"no cliente, gravações, não quero por blocos, preciso que seja contínuo, e onde estão as
gravações anteriores? ficou o final de semana inteiro gravando e não posso ver nada"*.

Medido em 30/11/2026 no banco real (`saude_bordo`), bordo `DESKTOP-78DSH57`:

  * 27/11 16:25 -> 30/11 10:46: o bordo guardou **3.998 blocos** (o fim de semana inteiro);
  * 30/11 10:46:51: `blocos 3998 -> 3` na MESMA subida do app 0.30.0 -> 0.31.0;
  * 30/11 13:13:07: `blocos 148 -> 2` na subida 0.31.0 -> 0.34.0.

Causa: o acervo morava em `resources/servidor/ground/hd` — DENTRO do pacote — e a instalacao substitui a
pasta do aplicativo (o desinstalador do electron-builder roda e apaga `$INSTDIR`). O disco tinha 206 GB
livres: nao foi o anel.

Provas (bancada, sem dispositivo de video):
  1) SEM `LECSOR_HD_DIR` e SEM escolha do admin, `diretorio()` aponta para FORA da pasta do aplicativo;
  2) `acervo_fora_do_aplicativo()` mede isso;
  3) `migrar_acervo_antigo()` MOVE o acervo da pasta antiga (nada e' apagado) e e' idempotente;
  4) `indice()` agrupa por dia — a resposta a "onde estao as gravacoes anteriores?".

    python tests/test-acervo-fora-do-app.py
"""
from __future__ import annotations

import os
import pathlib
import shutil
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

falhas: list[str] = []


def exige(cond, nome: str, detalhe: str = "") -> None:
    if cond:
        print(f"  ok    {nome}")
    else:
        print(f"  FALHA {nome}  {detalhe}")
        falhas.append(nome)


def main() -> int:
    import gravacao_continua as g

    guardados = {k: os.environ.get(k) for k in ("LECSOR_HD_DIR", "LECSOR_HD_CONFIG",
                                                      "LECSOR_MIGRAR_ACERVO_ANTIGO")}
    guardados["CONFIG_DO_HD"] = g.CONFIG_DO_HD
    guardados["PASTA_ANTIGA_DO_ACERVO"] = g.PASTA_ANTIGA_DO_ACERVO
    try:
        # ---------------------------------------------------------------- 1) o padrao e' FORA do pacote
        print("1) o acervo NAO mora dentro da pasta do aplicativo")
        os.environ.pop("LECSOR_HD_DIR", None)
        os.environ.pop("LECSOR_HD_CONFIG", None)
        g.CONFIG_DO_HD = pathlib.Path(tempfile.gettempdir()) / "lecsor-sem-escolha-TESTE.json"
        try:
            g.CONFIG_DO_HD.unlink()
        except OSError:
            pass
        d = g.diretorio()
        exige(not str(d).lower().startswith(str(RAIZ).lower()),
              "o padrao NAO e' a pasta do aplicativo", str(d))
        exige(d.name == "hd" and "LECSOR" in str(d), "o padrao e' a pasta do usuario", str(d))
        exige(g.acervo_fora_do_aplicativo() is True, "acervo_fora_do_aplicativo() = True")

        # ---------------------------------------------------------------- 2) a migracao MOVE (nao apaga)
        print("2) migrar_acervo_antigo() move o acervo da pasta do pacote")
        temp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-acervo-"))
        try:
            antigo = temp / "pacote" / "ground" / "hd"
            novo = temp / "usuario" / "hd"
            antigo.mkdir(parents=True)
            for nome in ("bloco-20261127-162500.mp4", "bloco-20261128-090000.mp4"):
                (antigo / nome).write_bytes(b"x" * 32)
            g.PASTA_ANTIGA_DO_ACERVO = antigo
            os.environ["LECSOR_HD_DIR"] = str(novo)
            # 074/RN-02 (dono, 28/12/2026): a migracao automatica ACABOU — sem a decisao declarada o boot
            # alerta e espera ("nao migra automatico e nao expurga sem decisao declarada e registrada").
            # Esta prova e' da MIGRACAO, entao DECLARA a decisao (era o unico jeito de medir o movimento).
            os.environ["LECSOR_MIGRAR_ACERVO_ANTIGO"] = "1"
            r = g.migrar_acervo_antigo()
            exige(r.get("moveram") == 2, "os 2 blocos foram MOVIDOS", str(r))
            exige(sorted(p.name for p in novo.glob("bloco-*.mp4")) ==
                  ["bloco-20261127-162500.mp4", "bloco-20261128-090000.mp4"],
                  "os blocos estao na pasta nova", str(list(novo.glob('*'))))
            exige(not list(antigo.glob("bloco-*.mp4")), "a pasta antiga ficou vazia (nada duplicado)")
            r2 = g.migrar_acervo_antigo()
            exige(r2.get("moveram") == 0, "idempotente: a segunda passada nao move nada", str(r2))
        finally:
            shutil.rmtree(temp, ignore_errors=True)

        # ---------------------------------------------------------------- 3) o indice por dia
        print("3) indice() agrupa o acervo por dia")
        temp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-indice-"))
        try:
            os.environ["LECSOR_HD_DIR"] = str(temp)
            for nome in ("bloco-20261127-162500.mp4", "bloco-20261127-162600.mp4",
                         "bloco-20261128-090000.mp4"):
                (temp / nome).write_bytes(b"x" * 32)
            idx = g.indice()
            exige(len(idx) == 2, "dois dias no indice", str(idx))
            exige(idx[0]["dia"] == "2026-11-27" and idx[0]["blocos"] == 2, "27/11 com 2 blocos", str(idx[0]))
            exige(idx[1]["dia"] == "2026-11-28" and idx[1]["blocos"] == 1, "28/11 com 1 bloco", str(idx[1]))
            exige(bool(idx[0]["primeiro"]) and bool(idx[0]["ultimo"]),
                  "primeiro/ultimo preenchidos", str(idx[0]))
            exige(idx[0]["bytes"] > 0, "bytes somados", str(idx[0]))
        finally:
            shutil.rmtree(temp, ignore_errors=True)
    finally:
        for k, v in guardados.items():
            if k == "CONFIG_DO_HD":
                g.CONFIG_DO_HD = v
            elif k == "PASTA_ANTIGA_DO_ACERVO":
                g.PASTA_ANTIGA_DO_ACERVO = v
            elif v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    print()
    if falhas:
        print(f"FALHOU: {len(falhas)} prova(s): {falhas}")
        return 1
    print("TUDO OK: o acervo mora fora do aplicativo, a migracao move sem apagar e o indice por dia existe.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
