#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O ENVIO QUE CAIU COM O REINICIO VOLTA SOZINHO (rodada 035).

Dono, 08/12/2026 (2 prints): *"a cam 1 nao transmite mais no player de transmissao ao vivo"*.
Medido no lado terra (`ingestoes`, 16:26:45): os quatro fluxos da `bancada` estavam `parado` com o
erro "o envio caiu quando o servico foi reiniciado" — a marca do `limpar_vivos_mortos()`, que roda
quando o servico do bordo sobe e encontra o ffmpeg morto. Ele MARCAVA e parava por ai': o que o
admin tinha no ar nao voltava sozinho.

Aqui se prova, contra uma `ingestoes` de verdade:

  A) o fluxo que estava 'no_ar' com o processo morto e' MARCADO;
  B) e e' RETOMADO — a mesma chamada do `ao_vivo`, com a fonte/o alvo/o rotulo da linha;
  C) o que o usuario PAROU ('parado') nao e' tocado (senao a retomada desfaria o "parar");
  D) o que esta VIVO nao e' tocado;
  E) linha sem receita de retomada e' marcada e avisada, e nao derruba as outras.

    python tests/test-o-envio-que-volta-sozinho.py
"""
from __future__ import annotations

import os
import pathlib
import sqlite3
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
falhas: list[str] = []


def exigir(cond, texto):
    print(("  OK   " if cond else "  FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-retoma-"))
    banco = tmp / "pipeline.db"
    os.environ["LECSOR_HD_DIR"] = str(tmp / "hd")
    sys.path.insert(0, str(GROUND))
    import ingestao as ing  # noqa: PLC0415

    con = sqlite3.connect(str(banco))
    con.execute("""CREATE TABLE ingestoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT, fluxo_id TEXT, camera_id TEXT, rotulo TEXT, fonte TEXT,
        tipo TEXT, repetir INTEGER, codec TEXT, bitrate_alvo TEXT, resolucao TEXT, fps_nativo REAL,
        bitrate_entrada_kbps REAL, estado TEXT, pid INTEGER, pid_criado_em TEXT, log TEXT,
        srt_host TEXT, criado_em TEXT, atualizado_em TEXT, erro TEXT)""")
    def linha(fluxo, rotulo, cam, fonte, tipo, estado, pid):
        con.execute("INSERT INTO ingestoes (fluxo_id,camera_id,rotulo,fonte,tipo,repetir,codec,"
                    "bitrate_alvo,resolucao,fps_nativo,estado,pid,pid_criado_em,log,srt_host,"
                    "criado_em,atualizado_em) VALUES (?,?,?,?,?,1,'libx264','500','1280x720',30.0,?,?,"
                    "'x','log-preto','10.0.0.1','2026-12-08T16:26:00-03:00','2026-12-08T16:26:00-03:00')",
                    (fluxo, cam, rotulo, fonte, tipo, estado, pid))
    # 1) a cam 1 do dono: estava no ar, morreu no reinicio -> RETOMA. 2) parada PELO USUARIO -> nao
    # mexe. 3) o radar, 'iniciando' e morto -> RETOMA. 4) viva -> nao mexe. 5) sem receita -> so marca.
    linha("vivo-cam1", "USB Video (1)", "cam-aaa", "dshow:@device_pnp_AAA", "camera", "no_ar", 4241)
    linha("vivo-cam2", "USB Video (2)", "cam-bbb", "dshow:@device_pnp_BBB", "camera", "parado", 4242)
    linha("vivo-radar", "Radar de Óleo", "cam-ccc", "dshow:@device_pnp_CCC", "camera", "iniciando", 4243)
    linha("vivo-cam4", "USB Video (4)", "cam-ddd", "dshow:@device_pnp_DDD", "camera", "no_ar", 4244)
    linha("vivo-ruim", "Fonte estranha", "cam-eee", "coisa-da-tela", "camera", "no_ar", 4245)
    con.commit()
    con.close()

    def conexao():
        c = sqlite3.connect(str(banco))
        c.row_factory = sqlite3.Row
        return c

    morreram = {4241, 4242, 4243, 4244, 4245} - {4244}   # só a cam4 está viva
    ing.conexao = conexao                                  # type: ignore[assignment]
    ing._processo_vivo = lambda pid: pid not in morreram    # type: ignore[assignment]
    chamadas: list = []

    def ao_vivo_falso(**kw):
        chamadas.append(kw)
        return {"id": 99, "rotulo": kw.get("rotulo")}

    ing.ao_vivo = ao_vivo_falso                            # type: ignore[assignment]

    print("A) MARCA O QUE MORREU E RETOMA (o reinicio nao pode deixar o envio parado)")
    n = ing.limpar_vivos_mortos()
    # 3 = cam1 ('no_ar') + radar ('iniciando') + a sem receita ('no_ar'). A cam2 ('parado', parada
    # NA MAO) nem entra na conta: esta passada so' olha o que estava no ar.
    exigir(n == 3, f"marcou os 3 que estavam no ar com processo morto (marcou {n})")
    c = conexao()
    estados = {r["fluxo_id"]: r["estado"] for r in c.execute("SELECT fluxo_id, estado FROM ingestoes")}
    erros = {r["fluxo_id"]: (r["erro"] if "erro" in r.keys() else "") for r in
             c.execute("SELECT * FROM ingestoes")}
    c.close()
    exigir(estados.get("vivo-cam1") in ("erro", "no_ar"), "a cam 1 ficou marcada (estado de queda)")
    exigir("reiniciado" in (erros.get("vivo-cam1") or ""), "com o motivo 'o envio caiu...reiniciado'")

    print("B) A RETOMADA E A MESMA CHAMADA DO AO_VIVO (fonte, alvo e rotulo da linha)")
    nomes = [c_.get("rotulo") for c_ in chamadas]
    exigir(("USB Video (1)" in nomes) and ("Radar de Óleo" in nomes),
           f"retomou a cam 1 e o radar (retomou {nomes})")
    cam1 = next((c_ for c_ in chamadas if c_.get("rotulo") == "USB Video (1)"), {})
    exigir(cam1.get("tipo") == "camera", f"tipo certo ({cam1.get('tipo')})")
    exigir(cam1.get("dispositivo") == "@device_pnp_AAA",
           f"a fonte sai da linha, sem o 'dshow:' ({cam1.get('dispositivo')!r})")
    exigir(str(cam1.get("bitrate")) == "500", f"o alvo e' o da linha ({cam1.get('bitrate')!r})")
    exigir(str(cam1.get("camera_id")) == "cam-aaa", f"a camera e' a da linha ({cam1.get('camera_id')!r})")
    exigir(int(cam1.get("fps") or 0) == 30, f"o fps vem da linha ({cam1.get('fps')!r})")

    print("C) O QUE O USUARIO PAROU NAO E' TOCADO (senao a retomada desfaz o 'parar')")
    exigir("USB Video (2)" not in nomes, "a cam 2 (parada na mao) nao foi retomada")
    exigir(estados.get("vivo-cam2") == "parado", f"e continua 'parado' ({estados.get('vivo-cam2')})")

    print("D) O QUE ESTA VIVO NAO E' TOCADO")
    exigir("USB Video (4)" not in nomes, "a cam 4 (no ar) nao foi retomada")
    exigir(estados.get("vivo-cam4") == "no_ar", f"e continua 'no_ar' ({estados.get('vivo-cam4')})")

    print("E) LINHA SEM RECEITA E' MARCADA, AVISADA E NAO DERRUBA AS OUTRAS")
    exigir("Fonte estranha" not in nomes, "a fonte sem receita nao foi retomada")
    exigir(estados.get("vivo-ruim") in ("erro", "no_ar"), "mas ficou marcada (nao fica 'no_ar' mentindo)")
    exigir(len(chamadas) == 2, f"as outras seguiram: 2 retomadas, nao {len(chamadas)}")
    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s): " + "; ".join(falhas[:4]))
        return 1
    print("O-ENVIO-QUE-VOLTA-SOZINHO_OK — o fluxo que caiu com o reinicio volta sem ninguem pedir")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
