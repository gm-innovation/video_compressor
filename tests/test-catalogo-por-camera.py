#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O CATALOGO PUBLICADO POR CAMERA (feature 010, F4 — item 4).

O plano aprovado da 010, F4 item 1: *"O gravador vira N instancias (uma por dispositivo), cada uma com o
seu acervo, o seu indice e a sua fita."* — e o catalogo que sobe para terra tem de levar CADA UMA.

Esta prova mede o AGENTE DE VERDADE (`agente_de_ordens.publicar_catalogo`), com o bordo dobrado por um
objeto de bancada: o que interessa aqui e' QUANTOS catalogos sobem, com QUE camera e COM QUE conteudo
(os blocos e o indice da camera dela) — e que com UMA camera so' (o bordo instalado) nada muda.

    python tests/test-catalogo-por-camera.py
"""
from __future__ import annotations

import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))
falhas: list[str] = []


def exigir(cond, texto: str) -> None:
    print(("  OK   " if cond else "  FALHA ") + texto)
    if not cond:
        falhas.append(texto)


class BordoDeBancada:
    """O bordo (o gravador) dobrado: as cameras da instalacao e um catalogo DIFERENTE por camera."""

    CAMERA_PADRAO = "radar"

    def __init__(self, cameras):
        self._cameras = list(cameras)
        self.ligada_ = True

    def ligada(self):
        return self.ligada_

    def cameras_de_gravacao(self):
        return list(self._cameras)

    def resumo(self, nome: str = ""):
        c = nome or "radar"
        return {"camera": c, "camera_id": "cam-" + c, "blocos": 1 if c == "flir" else 2,
                "ligada": self.ligada_, "dispositivo": "video=" + c}

    def blocos(self, nome: str = ""):
        c = nome or "radar"
        return [{"arquivo": f"bloco-{c}-1.ts", "inicio": "2026-12-01T10:00:00", "bytes": 10},
                {"arquivo": f"bloco-{c}-2.ts", "inicio": "2026-12-01T10:01:00", "bytes": 20}]

    def indice(self, nome: str = ""):
        return [{"dia": "2026-12-01", "segundos": 60.0 if (nome or "radar") == "flir" else 120.0}]


def principal() -> int:  # noqa: C901
    import agente_de_ordens as ag   # noqa: PLC0415

    print("A) COM UMA CAMERA (o bordo instalado) — o catalogo de sempre, uma publicacao")
    dois = BordoDeBancada(["radar"])
    envios: list = []
    ag._gravacao_continua = lambda: dois
    ag._http = lambda metodo, url, corpo, token=None: envios.append((metodo, url, corpo, token))
    ag.publicar_catalogo("http://terra", "tok-1", "emb-1")
    exigir(len(envios) == 1, f"uma camera, um POST (o comportamento de sempre) [{len(envios)}]")
    exigir(envios[0][1] == "http://terra/api/hd/catalogo" and envios[0][3] == "tok-1",
           "o destino e o token sao os de sempre")
    exigir(envios[0][2].get("camera_id") == "cam-radar" and envios[0][2].get("embarcacao_id") == "emb-1",
           "o `camera_id` e o do CADASTRO (resolvido no resumo), nao o nome da instalacao")
    exigir(len(envios[0][2].get("blocos", [])) == 2 and envios[0][2].get("resumo", {}).get("camera") == "radar",
           "vai o resumo e a lista de blocos do radar")

    print("B) COM DUAS CAMERAS — cada uma sobe o SEU catalogo (era o que faltava do item 4)")
    dois = BordoDeBancada(["radar", "flir"])
    envios = []
    ag._gravacao_continua = lambda: dois
    ag._http = lambda metodo, url, corpo, token=None: envios.append((metodo, url, corpo, token))
    ag.publicar_catalogo("http://terra", "tok-1", "emb-1")
    exigir(len(envios) == 2, f"duas cameras, DOIS POSTs (antes subia so' o do radar) [{len(envios)}]")
    por_id = {e[2].get("camera_id"): e[2] for e in envios}
    exigir(set(por_id) == {"cam-radar", "cam-flir"},
           f"um catalogo por camera, cada um com a SUA identidade [{sorted(por_id)}]")
    exigir(por_id["cam-flir"]["resumo"].get("camera") == "flir"
           and por_id["cam-flir"]["resumo"].get("dispositivo") == "video=flir",
           "o resumo da camera nova e' o DELA (o dispositivo do radar nao vai junto)")
    exigir([b["arquivo"] for b in por_id["cam-flir"]["blocos"]] == ["bloco-flir-1.ts", "bloco-flir-2.ts"],
           "e os blocos sao os da pasta DELA, nunca os do radar")
    exigir(por_id["cam-flir"]["indice"][0].get("segundos") == 60.0
           and por_id["cam-radar"]["indice"][0].get("segundos") == 120.0,
           "o indice por dia tambem e' o de cada uma")

    print("C) A GRAVACAO DESLIGADA — nao sobe catalogo nenhum (a guarda continua onde estava)")
    off = BordoDeBancada(["radar", "flir"])
    off.ligada_ = False
    envios = []
    ag._gravacao_continua = lambda: off
    ag._http = lambda metodo, url, corpo, token=None: envios.append((metodo, url, corpo, token))
    ag.publicar_catalogo("http://terra", "tok-1", "emb-1")
    exigir(envios == [], "com o desejo desligado, nem o radar nem a camera nova sobem catalogo")

    print()
    if falhas:
        print("RESULTADO: %d falha(s):" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("RESULTADO: tudo passou — o catalogo sobe por CAMERA, com a identidade, os blocos e o indice "
          "de cada uma; com uma camera so' (o bordo instalado) e' exatamente o de sempre.")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
