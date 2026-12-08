#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A SEGUNDA CAMERA QUE GRAVA — o interruptor do admin vale para TODAS (rodada 032).

O dono marcou DUAS cameras na tela de admin (`USB Video (1)` e `Radar de Oleo`) e no bordo so' o radar
estava gravando. Medido no bordo (DESKTOP-78DSH57, 08/12/2026): a lista `hd_cameras` chegou e foi
aplicada (os dois ids), o dispositivo da segunda camera foi resolvido — e o catalogo dela subiu com
`ligada: false` / `gravando: false`. O defeito estava no INTERRUPTOR:

  * `ligar()`/`desligar()` escreviam o desejo SO' da camera "radar" (o arquivo sem sufixo) — a segunda
    camera tem o desejo proprio (`ligada-<camera>.txt`) e ninguem o escrevia;
  * a lista do admin fala em ID do cadastro e o id da camera do radar nunca voltava para o nome
    `radar` — o radar ficava com DUAS identidades (o laco de verdade e a linha do catalogo);
  * ninguem reerguia os lacos ao mudar a lista.

    python tests/test-a-segunda-camera-que-grava.py
"""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
falhas: list[str] = []

# OS IDS COMO O ADMIN PUBLICA (o id do cadastro; `hd_cameras` chega assim do terra).
ID_RADAR = "cam-device-pnp-usb-vid-345f-pid-2131-mi-00-6-f69"
ID_USB = "cam-device-pnp-usb-vid-534d-pid-2109-mi-00-6-37f"


def exigir(cond, texto: str) -> None:
    print(("  OK   " if cond else "  FALHA ") + texto)
    if not cond:
        falhas.append(texto)


class ApiFalsa:
    """O cadastro desta maquina: DUAS cameras, cada uma com o SEU dispositivo (o video e' exclusivo)."""

    def dispositivo_do_radar(self, nome: str = "") -> dict:
        alvo = str(nome or "").strip()
        if alvo == ID_USB:
            return {"camera": ID_USB, "dispositivo": "video=usb-video-1", "origem": "cadastro",
                    "rotulo": "USB Video (1)", "nome": "usb", "motivo": ""}
        return {"camera": ID_RADAR, "dispositivo": "video=radar-de-oleo", "origem": "cadastro",
                "rotulo": "Radar de Óleo", "nome": "radar", "motivo": ""}

    def conexao(self):  # o resumo nao precisa de banco nesta prova
        raise RuntimeError("sem banco na prova")


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-032-"))
    hd = tmp / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    os.environ["LECSOR_HD_DIR"] = str(hd)        # a prova NUNCA escreve no hd do repositorio
    os.environ.pop("LECSOR_HD_CAMERA", None)
    os.environ.pop("LECSOR_HD_CAMERAS", None)
    os.environ.pop("LECSOR_GRAVACAO_CONTINUA", None)
    os.environ.pop("LECSOR_HD_DISPOSITIVO", None)   # o dispositivo vem do CADASTRO (por camera)
    sys.path.insert(0, str(GROUND))
    import gravacao_continua as g    # noqa: PLC0415

    g.CONFIG_DO_HD = tmp / "config.json"
    g.RAIZ = tmp
    g._modulo_da_api = lambda: ApiFalsa()
    g._RESOLUCAO.clear()
    try:
        _corpo(g, hd)
    except Exception as e:  # noqa: BLE001 — a prova tem de dizer o que explodiu
        print(f"  FALHA excecao: {type(e).__name__}: {e}")
        falhas.append(f"{type(e).__name__}: {e}")
    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s): " + "; ".join(falhas[:4]))
        return 1
    print("A-SEGUNDA-CAMERA-QUE-GRAVA_OK — o interruptor liga e desliga TODAS as cameras que gravam")
    return 0


def _corpo(g, hd) -> None:  # noqa: C901
    print("A) A LISTA DO ADMIN (por ID) VIROU A LISTA DO GRAVADOR — o radar com o nome de sempre")
    r = g.definir_cameras([ID_RADAR, ID_USB])
    exigir(r.get("ok") is True, "a lista do admin (dois ids) foi gravada na escolha do HD")
    exigir(g.cameras_de_gravacao() == ["radar", ID_USB],
           f"o id da camera do radar vira o nome de sempre (`radar`); a outra fica com o id — "
           f"veio {g.cameras_de_gravacao()}")
    exigir(g.cameras_de_gravacao().count("radar") == 1 and ID_RADAR not in g.cameras_de_gravacao(),
           "o radar NAO aparece duas vezes (nem pelo id, nem pelo nome)")

    print("B) O INTERRUPTOR DO ADMIN E' UM SO' — LIGAR escreve o desejo de TODAS")
    subiram: list[str] = []

    def _falso_subir():
        cam = g.camera()
        subiram.append(cam)
        g._arquivo_do_pid().write_text("424242\n0\n", encoding="utf-8")
        return 424242

    reais = (g._subir_gravador, g._parar_gravador)
    g._subir_gravador = _falso_subir
    parados: list[str] = []

    def _falso_parar():
        parados.append(g.camera())
        return True

    g._parar_gravador = _falso_parar
    try:
        msg = g.ligar()
        exigir((hd / "ligada.txt").exists() and (hd / "ligada.txt").read_text(encoding="utf-8") == "1",
               "o desejo da camera de sempre (`ligada.txt`) esta' escrito")
        exigir((hd / f"ligada-{ID_USB}.txt").exists(),
               f"o desejo da SEGUNDA camera (`ligada-{ID_USB}.txt`) tambem — era o que faltava")
        exigir(sorted(subiram) == sorted(["radar", ID_USB]),
               f"o laco de CADA camera foi subido (veio {sorted(subiram)})")
        exigir((hd / "gravador.pid").exists() and (hd / f"gravador-{ID_USB}.pid").exists(),
               "e cada uma tem o SEU carimbo de pid (nao dividem arquivo)")
        exigir(msg.count("gravador no ar") == 2,
               f"o motivo devolvido traz o gravador das DUAS (veio {msg!r})")
        exigir(g.ligada() is True and g.ligada(ID_USB) is True,
               "as DUAS leem 'ligada' — a segunda nao fica 'desligada pelo desejo'")

        print("C) O LACO DE CADA CAMERA ESTA' DE PE' — o supervisor enxerga as duas")
        g._subir_gravador = _falso_subir
        r2 = g.garantir()
        exigir(isinstance(r2.get("cameras"), dict) and set(r2["cameras"]) == {"radar", ID_USB},
               "o supervisor cobre as DUAS cameras da escolha")
        exigir(all(v.get("ligada") for v in r2["cameras"].values()),
               "e nenhuma delas esta' desligada pelo desejo")

        print("D) DESLIGAR NAO DEIXA ORFA — a segunda camera nao continua gravando sozinha")
        g.desligar()
        exigir((hd / "ligada.txt").read_text(encoding="utf-8") == "0"
               and (hd / f"ligada-{ID_USB}.txt").read_text(encoding="utf-8") == "0",
               "o desejo das DUAS virou 0 nos arquivos DELAS")
        exigir(sorted(parados) == sorted(["radar", ID_USB]),
               f"o gravador das DUAS foi parado (veio {sorted(parados)})")
        exigir(g.ligada() is False and g.ligada(ID_USB) is False, "e o estado das duas le' desligado")
    finally:
        g._subir_gravador, g._parar_gravador = reais

    print("E) A CAMERA DE SEMPRE NAO MUDOU — sem escolha do admin, a instalacao decide")
    g.definir_cameras([])
    os.environ["LECSOR_HD_CAMERAS"] = "radar,flir"
    exigir(g.cameras_de_gravacao() == ["radar", "flir"],
           "a lista da INSTALACAO continua sem traducao (os nomes ja' sao os do gravador)")
    os.environ.pop("LECSOR_HD_CAMERAS")
    exigir(g.cameras_de_gravacao() == ["radar"],
           "e sem nada escolhido continua a camera unica de sempre (o bordo instalado nao muda)")


if __name__ == "__main__":
    raise SystemExit(main())
