#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O SELO DO HD DIZ A VERDADE — "gravando"/"parado" e' a MEDIDA (rodada 032).

O dono, 08/12/2026, com a tela do admin na frente: *"as imagens do radar estao sendo gravadas no hd,
mas no painel admin esta' como 'parado'"*. Medido no bordo: 33 blocos no disco, o ultimo escrito
SEGUNDOS antes do retrato — e o cartao "HD do radar" com o selo vermelho "parado".

A causa: a linha do disco que o BORDO publica no retrato nao levava o campo `gravando`, e o cartao do
admin escolhe o selo exatamente por ele (`emUso = discos.find(d => d.gravando)`), caindo no primeiro
disco da lista e escrevendo "parado" sempre. Aqui se prova que a linha CARREGA a medida — e que a
medida e' do GRAVADOR (desejo + laco de pe' + bloco recente), nao do desejo sozinho.

    python tests/test-o-selo-do-hd-diz-a-verdade.py
"""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
falhas: list[str] = []


def exigir(cond, texto: str) -> None:
    print(("  OK   " if cond else "  FALHA ") + texto)
    if not cond:
        falhas.append(texto)


class GravacaoFalsa:
    """O modulo da gravacao continua, com a medida que a prova quiser."""

    def __init__(self, hd: pathlib.Path, gravando: bool):
        self.hd = hd
        self._gravando = gravando
        self.perguntados: list[str] = []

    def diretorio(self) -> pathlib.Path:
        return self.hd

    def escolha(self) -> dict:
        return {"cota_gb": 50.0, "origem": "admin", "disco": "", "pasta": str(self.hd)}

    def cameras_de_gravacao(self) -> list[str]:
        return ["radar", "cam-usb"]

    def gravando_agora(self, nome: str = "") -> bool:
        self.perguntados.append(nome or "radar")
        # so' o radar grava nesta prova: e' ele que enche o disco do cartao
        return bool(self._gravando) and (nome or "radar") == "radar"


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-selo-"))
    hd = tmp / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    (hd / "bloco-20261208-133700.ts").write_bytes(b"a" * 1024)
    os.environ["LECSOR_HD_DIR"] = str(hd)
    sys.path.insert(0, str(GROUND))
    import saude_do_bordo as s    # noqa: PLC0415

    print("A) COM O GRAVADOR NO AR — a linha do disco carrega `gravando: True` (o selo do admin)")
    falso = GravacaoFalsa(hd, True)
    real = s._gravacao_continua
    s._gravacao_continua = lambda: falso
    try:
        linhas = s._discos()
        hd_radar = [x for x in linhas if x.get("nome") == "hd do radar"]
        exigir(bool(hd_radar), "a linha do 'hd do radar' existe no retrato")
        linha = hd_radar[0] if hd_radar else {}
        exigir("gravando" in linha,
               "a linha carrega o `gravando` — era o campo que faltava (o cartao le' exatamente ele)")
        exigir(linha.get("gravando") is True,
               "e o valor e' True com o gravador no ar (o cartao do admin escreve 'gravando')")
        exigir("radar" in falso.perguntados,
               "a medida e' do GRAVADOR por camera (`gravando_agora`), nao do desejo")
        exigir(linha.get("cota_gb") == 50.0 and linha.get("origem_da_escolha") == "admin",
               "o resto da linha do HD (cota e origem) continua como estava")

        print("B) COM O GRAVADOR PARADO — o selo e' 'parado' (a medida, nao o desejo)")
        falso._gravando = False
        linha2 = [x for x in s._discos() if x.get("nome") == "hd do radar"][0]
        exigir(linha2.get("gravando") is False,
               "parado quando o gravador nao esta' de pe' — nunca 'gravando' sem gravador (029)")

        print("C) SEM O MODULO DA GRAVACAO — sem medida, o selo e' 'parado' (nunca inventado)")
        s._gravacao_continua = lambda: None
        linha3 = [x for x in s._discos() if x.get("nome") == "hd do radar"][0]
        exigir(linha3.get("gravando") is False,
               "sem o modulo, o campo existe e vale False — o cartao nunca le' um selo ausente")
    finally:
        s._gravacao_continua = real
    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s): " + "; ".join(falhas[:4]))
        return 1
    print("O-SELO-DO-HD-DIZ-A-VERDADE_OK — o retrato leva o `gravando` medido do disco do radar")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
