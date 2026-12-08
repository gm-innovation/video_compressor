#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O RELE' DO GRAVADOR E' POR CAMERA — a segunda camera gravada tambem transmite ao vivo.

O dono, 08/12/2026 (com print das 17:12): *"a cam 1 nao transmite mais no player de transmissao ao
vivo"* · *"o usb video 1 parou de transmitir quando começou a gravar no hd, talvez esteja em conflito"*.

MEDIDO no bordo (`saude_bordo` 40734, 17:26; `envios_mortos[0]`): ingestao **457**, rotulo
**"USB Video (1)"**, camera `...vid-534d-pid-2109-mi-00-6-37f`, motivo:
**"a camera nao abriu: pode estar em uso por outro envio ou desconectada — mande parar o outro envio e
ligue de novo"**, as 17:12:16. E o `hd_cameras` do bordo tem DUAS cameras (`...-37f` e o radar).

A CAUSA: o rele' (`fluxo_do_relay`/`url_do_relay`/`dono_da_camera`) foi escrito para UMA camera — ele
comparava o que o vivo pedia com a camera DO PROCESSO (`camera_id()`), nunca com a lista de cameras que
gravam. O vivo da segunda camera nao reconhecia o rele', abria o `dshow` direto — e o dispositivo estava
com o GRAVADOR. Dai o "pode estar em uso".

    python tests/test-o-do-gravador-e-por-camera.py

Provas (a gravacao e' desviada para pasta de teste; nada do produto e' tocado):
  A) a SEGUNDA camera gravada e' reconhecida como do gravador -> o vivo le' o RELE' DELA (nao o dshow);
  B) o caminho do rele' da segunda camera e' DIFERENTE do da primeira (um por camera);
  C) a primeira camera (o radar) continua como sempre (compatibilidade: sem argumento, tudo igual);
  D) camera que NAO grava nao tem rele' (o vivo abre o dispositivo, como antes);
  E) gravador daquela camera FORA do ar -> sem rele' para ela (o vivo volta a abrir o dispositivo).
"""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
falhas: list[str] = []


def exigir(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


RADAR = "cam-radar-de-teste"                 # o ID do cadastro da camera de sempre (o radar)
SEGUNDA = "cam-device-pnp-usb-vid-534d-37f"  # o ID do cadastro da USB Video (1)


class _Base:
    """Um banco FAKE com a tabela `cameras` (id, fluxo_id) — a prova nao toca no banco do produto."""

    def __init__(self, cams):
        self.cams = list(cams)
        self._r = None

    def conexao(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, params=()):
        alvo = str(params[0]) if params else ""
        self._r = None
        for i, f in self.cams:
            if alvo in (i, f):
                self._r = {"id": i, "fluxo_id": f}
                break
        return self

    def fetchone(self):
        return self._r


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-rele-por-camera-"))
    (tmp / "hd").mkdir(parents=True, exist_ok=True)
    os.environ["LECSOR_HD_DIR"] = str(tmp / "hd")
    os.environ.pop("LECSOR_HD_RELAY", None)          # o padrao do produto: o rele' nasce LIGADO
    os.environ.pop("LECSOR_HD_CAMERA", None)
    sys.path.insert(0, str(GROUND))
    import gravacao_continua as g  # noqa: PLC0415
    import ingestao as ing         # noqa: PLC0415

    g.CONFIG_DO_HD = tmp / "config.json"
    g.RAIZ = tmp

    # O CADASTRO: duas cameras, com fluxo_id proprios. O admin escolheu gravar as DUAS (feature 032).
    db = _Base([(RADAR, "radar-de-oleo"), (SEGUNDA, "usb-video-1"), ("cam-que-nao-grava", "outra")])
    g._modulo_da_api = lambda: db
    g.escolha = lambda: {"cameras": [RADAR, SEGUNDA]}
    g.resolucao = lambda recarregar=False: {"camera": RADAR, "rotulo": "Radar de Óleo",
                                            "dispositivo": "video=fake", "origem": "cadastro", "nome": "radar"}
    g.camera_id = lambda: RADAR      # a camera DESTA instancia (no vivo do lado terra: a de sempre)

    print("== A. o caminho do rele' e' POR CAMERA ==")
    f_radar, f_seg = g.fluxo_do_relay(RADAR), g.fluxo_do_relay(SEGUNDA)
    exigir(f_radar == "gravador-radar-de-oleo", f"o rele' da camera de sempre: {f_radar}")
    exigir(f_seg == "gravador-usb-video-1", f"o rele' da SEGUNDA camera (o defeito medido): {f_seg}")
    exigir(f_radar != f_seg, "e os dois caminhos sao DIFERENTES (um por camera)")
    exigir(g.url_do_relay(SEGUNDA) == f"rtsp://{g.MEDIAMTX_RTSP}/{f_seg}",
           f"o vivo le' o rele' DA SEGUNDA por RTSP local: {g.url_do_relay(SEGUNDA)}")
    exigir(g.destino_do_relay(SEGUNDA).endswith(f"streamid=publish:{f_seg}"),
           "e o gravador publica no caminho DA SEGUNDA (mesmo streamid do vivo)")

    print("\n== B. COMPATIBILIDADE: sem argumento, tudo como sempre ==")
    exigir(g.fluxo_do_relay() == f_radar and g.url_do_relay() == f"rtsp://{g.MEDIAMTX_RTSP}/{f_radar}",
           "sem argumento, o rele' e' o da camera desta instancia (o bordo de UMA camera nao muda)")

    print("\n== C. o vivo da SEGUNDA camera le' o RELE' (o defeito medido) ==")
    import processos as _pr  # noqa: PLC0415
    vivo = lambda n="": os.getpid()          # os dois gravadores de pe'
    g.gravador_pid, g.gravador_criado_em = vivo, (lambda n="": _pr.criado_em(os.getpid()))
    exigir(g.gravador_de_pe(RADAR) is True and g.gravador_de_pe(SEGUNDA) is True,
           "os DOIS gravadores estao de pe' (a medida, por camera)")
    exigir(g.dono_da_camera(RADAR) is True, "o gravador e' dono da camera de sempre")
    exigir(g.dono_da_camera(SEGUNDA) is True, "e TAMBEM e' dono da SEGUNDA camera que grava")
    exigir(ing._rele_do_gravador(SEGUNDA) == g.url_do_relay(SEGUNDA),
           f"o vivo da SEGUNDA le' o RELE' DELA: {ing._rele_do_gravador(SEGUNDA)!r}")
    exigir(ing._rele_do_gravador(SEGUNDA) != "" and "usb-video-1" in ing._rele_do_gravador(SEGUNDA),
           "e nao fica vazio (era o defeito: vazio -> abria o dshow -> 'pode estar em uso')")
    args = ing._args_fonte_viva("camera", "video=@device_pnp_\\\\?\\usb#vid_534d", "1280x720", 30, SEGUNDA)
    exigir(args and args[-1].startswith("rtsp://") and "usb-video-1" in args[-1],
           f"o `iniciar()` da SEGUNDA usa a entrada do RELE' (nao o dispositivo): {args[-1] if args else args!r}")

    print("\n== D. camera que NAO grava: sem rele' (o vivo abre o dispositivo, como antes) ==")
    exigir(g.dono_da_camera("cam-que-nao-grava") is False, "quem nao esta' no `hd_cameras` nao tem rele'")
    exigir(ing._rele_do_gravador("cam-que-nao-grava") == "", "e o ingest devolve \"\" (via de sempre)")

    print("\n== E. gravador da SEGUNDA fora do ar: sem rele' para ela ==")
    g.gravador_pid = (lambda n="": os.getpid() if n != SEGUNDA else 0)
    try:
        exigir(g.dono_da_camera(RADAR) is True, "o da camera de sempre continua de pe'")
        exigir(g.dono_da_camera(SEGUNDA) is False, "o da SEGUNDA caiu: nao e' mais dono")
        exigir(ing._rele_do_gravador(SEGUNDA) == "",
               "sem gravador NAO ha' rele': o vivo volta a abrir a camera (nunca fica mudo)")
    finally:
        g.gravador_pid = vivo

    print()
    if falhas:
        print(f"FALHOU: {len(falhas)} exigencia(s)")
        for f in falhas:
            print("  - " + f)
        return 1
    print("O-DO-GRAVADOR-E-POR-CAMERA_OK — a segunda camera gravada tambem transmite ao vivo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
