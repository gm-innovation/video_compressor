#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O GRAVADOR COM MAIS DE UMA CAMERA (feature 010, F4) — presa ao codigo que roda.

O plano aprovado da 010, F4:
  1. *"O gravador vira N instancias (uma por dispositivo), cada uma com o seu acervo, o seu indice e a
     sua fita."*
  2. *"Quais cameras gravam e o teto sao sempre do admin (D-03)"* — o produto NAO fixa 2, 4 ou 8.

O probe0203 mediu o VERMELHO: `gravador.pid`, `ligada.txt` e a pasta dos blocos eram UNICOS — a segunda
camera encontrava o pid da primeira de pe' e nao subia nada, e desligar uma desligava a outra. Esta prova
mede o conserto no codigo DE VERDADE (o modulo `gravacao_continua`, com o HD temporario) e, sobretudo,
que a camera de SEMPRE (o radar) ficou exatamente como estava: e' ela que o bordo instalado usa.

    python tests/test-gravador-com-mais-de-uma-camera.py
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


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-f4-"))
    hd = tmp / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    os.environ["LECSOR_HD_DIR"] = str(hd)          # a prova NUNCA escreve no hd do repositorio
    os.environ.pop("LECSOR_HD_CAMERA", None)
    os.environ.pop("LECSOR_HD_CAMERAS", None)
    os.environ.pop("LECSOR_GRAVACAO_CONTINUA", None)
    os.environ["LECSOR_HD_DISPOSITIVO"] = "video=fake"   # a bancada: sem dispositivo de verdade
    sys.path.insert(0, str(GROUND))
    import gravacao_continua as g    # noqa: PLC0415
    import processos                 # noqa: PLC0415

    g.CONFIG_DO_HD = tmp / "config.json"
    g.RAIZ = tmp
    g._modulo_da_api = lambda: None   # sem banco: a lei da bancada (o ambiente) manda
    try:
        _corpo(g, hd, os, processos)
    finally:
        pass
    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s): " + "; ".join(falhas[:4]))
        return 1
    print("OK — o gravador admite mais de uma camera (cada uma com o seu pid, o seu desejo e a sua pasta "
          "de blocos) e a camera de sempre ficou indistinguivel do que era")
    return 0


def _corpo(g, hd, os, processos) -> None:  # noqa: C901
    print("A) A LEI DAS CAMERAS — a instalacao declara (`LECSOR_HD_CAMERAS`); o produto nao fixa nada")
    exigir(g.cameras_de_gravacao() == ["radar"],
           "sem a lista: a camera unica de sempre (o bordo instalado nao muda em nada)")
    os.environ["LECSOR_HD_CAMERAS"] = "radar,flir"
    exigir(g.cameras_de_gravacao() == ["radar", "flir"], "a instalacao declara duas: a ordem e' respeitada")
    os.environ["LECSOR_HD_CAMERAS"] = " radar , , flir ,radar "
    exigir(g.cameras_de_gravacao() == ["radar", "flir"], "espaco em branco e repeticao nao viram camera")
    os.environ["LECSOR_HD_CAMERAS"] = "flir"
    exigir(g.cameras_de_gravacao() == ["flir"], "uma so' (e nao a de sempre): quem manda e' a lista")
    os.environ.pop("LECSOR_HD_CAMERAS")

    print("B) O ESTADO POR CAMERA — o radar mantem os nomes da 0.42.0; a camera nova NAO divide nada")
    os.environ["LECSOR_HD_CAMERA"] = "radar"
    exigir(g._arquivo_do_pid().name == "gravador.pid" and g._arquivo_do_desejo().name == "ligada.txt",
           "a camera de sempre: `gravador.pid` e `ligada.txt` (os nomes que o bordo instalado ja' tem)")
    exigir(g.pasta_dos_blocos() == g.diretorio(),
           "e os blocos na pasta PLANA de sempre (a linha do tempo do cliente nao muda)")
    os.environ["LECSOR_HD_CAMERA"] = "flir"
    exigir(g._arquivo_do_pid().name == "gravador-flir.pid" and g._arquivo_do_desejo().name == "ligada-flir.txt",
           "a segunda camera: o estado dela em arquivos proprios (nao ha' mais um pid so')")
    exigir(g.pasta_dos_blocos() == g.diretorio() / "blocos" / "flir",
           "e os blocos dela na pasta dela (o nome do bloco e' o relogio: colidiria)")
    os.environ["LECSOR_HD_CAMERA"] = "camera 1/2"
    exigir(g._arquivo_do_pid().name == "gravador-camera-1-2.pid",
           "nome de camera com barra/espaco vira um nome de arquivo seguro")
    os.environ["LECSOR_HD_CAMERA"] = "radar"

    print("C) O SUPERVISOR DAS DUAS — cada uma sobe com o SEU estado (o vermelho do probe0203)")
    os.environ["LECSOR_HD_CAMERAS"] = "radar,flir"
    subiram: list[str] = []

    def _falso_subir():
        cam = g.camera()
        subiram.append(cam)
        g._arquivo_do_pid().write_text(f"{os.getpid()}\n{processos.criado_em(os.getpid())}", encoding="utf-8")
        return 4242

    real_subir = g._subir_gravador
    real_ligada = g.ligada
    g._subir_gravador = _falso_subir
    try:
        for cam, quer in (("radar", "1"), ("flir", "0")):
            os.environ["LECSOR_HD_CAMERA"] = cam
            g._arquivo_do_desejo().write_text(quer, encoding="utf-8")
        os.environ["LECSOR_HD_CAMERA"] = "radar"
        r = g.garantir()
        exigir(isinstance(r.get("cameras"), dict) and set(r["cameras"]) == {"radar", "flir"},
               "o supervisor cobre as DUAS cameras da instalacao")
        exigir(r["cameras"]["radar"].get("ok") is True and r["cameras"]["radar"].get("pid") == os.getpid(),
               "o radar: ligado, com o laco dele de pe' (o pid lido e' o do carimbo DELE)")
        exigir(r["cameras"]["flir"].get("ligada") is False and r["cameras"]["flir"].get("subido") is None,
               "a flir: DESLIGADA pelo desejo DELA — sem tocar no radar (era o defeito medido)")
        exigir(r["cameras"]["radar"].get("ligada") is True, "e o desejo do radar continua LIGADO")

        for cam in ("radar", "flir"):
            os.environ["LECSOR_HD_CAMERA"] = cam
            g._arquivo_do_pid().unlink(missing_ok=True)
            g._arquivo_do_desejo().write_text("1", encoding="utf-8")
        os.environ["LECSOR_HD_CAMERA"] = "radar"
        r2 = g.garantir()
        exigir(r2.get("ok") is True and r2["cameras"]["radar"].get("ok") and r2["cameras"]["flir"].get("ok"),
               "com as duas LIGADAS, as duas sobem — nenhuma ve' o laco da outra")
        exigir((hd / "gravador.pid").exists() and (hd / "gravador-flir.pid").exists(),
               "e os DOIS carimbos existem ao mesmo tempo (antes, o segundo sobrescrevia o primeiro)")
        exigir(sorted(subiram) == ["flir", "flir", "radar", "radar"] or len(set(subiram)) == 2,
               f"as duas foram subidas, cada uma com a SUA camera no ambiente ({sorted(set(subiram))})")
    finally:
        g._subir_gravador = real_subir
        g.ligada = real_ligada

    print("D) A PROVA VERMELHA (probe0203) NAO VOLTA — as duas cameras nao dividem NADA")
    caminhos = {}
    for cam in ("radar", "flir"):
        os.environ["LECSOR_HD_CAMERA"] = cam
        caminhos[cam] = (g._arquivo_do_pid(), g._arquivo_do_desejo(), g.pasta_dos_blocos())
    os.environ["LECSOR_HD_CAMERA"] = "radar"
    exigir(caminhos["radar"][0] != caminhos["flir"][0],
           "o arquivo do pid (era o MESMO: a segunda encontrava a primeira de pe' e nao subia)")
    exigir(caminhos["radar"][1] != caminhos["flir"][1],
           "o arquivo do desejo (era o MESMO: desligar a flir desligava o radar)")
    exigir(caminhos["radar"][2] != caminhos["flir"][2],
           "a pasta dos blocos (era a MESMA: o mesmo nome de bloco para duas cameras)")

    print("E) A CAMERA DE SEMPRE — o bordo instalado: a resposta do supervisor e' a de sempre")
    os.environ.pop("LECSOR_HD_CAMERAS")
    os.environ["LECSOR_HD_CAMERA"] = "radar"
    g._subir_gravador = _falso_subir
    try:
        r3 = g.garantir()
    finally:
        g._subir_gravador = real_subir
    exigir("cameras" not in r3 and r3.get("ok") is True and r3.get("ligada") is True,
           "com uma camera so' nao ha' a chave `cameras` — o formato dos que ja' existem nao mudou")
    exigir(r3.get("pid") == os.getpid() and r3.get("gravando") is False,
           "o pid e o `gravando` seguem la' (a tela do admin le esses dois)")

    print("F) OS LEITORES POR CAMERA — o catalogo de uma camera nova e' feito da pasta/acervo DELA")
    os.environ["LECSOR_HD_CAMERA"] = "radar"
    (hd / "blocos" / "flir").mkdir(parents=True, exist_ok=True)
    (hd / "bloco-20261201-000000.ts").write_bytes(b"radar" * 10)
    (hd / "blocos" / "flir" / "bloco-20261201-000100.ts").write_bytes(b"flir" * 20)
    exigir([b["arquivo"] for b in g.blocos()] == ["bloco-20261201-000000.ts"],
           "sem nome, os blocos sao os da camera DESTE processo (o radar — o comportamento de sempre)")
    exigir([b["arquivo"] for b in g.blocos("flir")] == ["bloco-20261201-000100.ts"],
           "com o nome da camera nova, o catalogo e' o DELA — o mesmo leitor, outra pasta")
    exigir(g.pasta_dos_blocos("flir") == g.diretorio() / "blocos" / "flir"
           and g.pasta_dos_blocos() == g.diretorio(),
           "a pasta continua sendo a da camera (plana no radar, `blocos/<camera>` nas novas)")
    exigir([i["dia"] for i in g.indice("flir")] == ["2026-12-01"],
           "o indice por dia tambem e' o da camera pedida")
    exigir(g.trechos_do_acervo("flir") == [] and g.trechos_do_acervo() == [],
           "com o acervo desligado nao ha' trecho de ninguem (o acervo continua opt-in)")

    print("G) O ESTADO E O RESUMO POR CAMERA — o catalogo da camera nova nao herda o do radar")
    (hd / "ligada.txt").write_text("1", encoding="utf-8")          # o desejo do radar: LIGADO
    (hd / "ligada-flir.txt").write_text("0", encoding="utf-8")     # o da flir: DESLIGADO
    exigir(g.ligada() is True and g.ligada("flir") is False,
           "cada camera obedece o SEU desejo (desligar a flir nao desliga o radar)")
    (hd / "gravador-flir.pid").write_text("4242\n0\n", encoding="utf-8")
    exigir(g.gravador_pid("flir") == 4242 and g.gravador_pid() == g.gravador_pid("radar"),
           "o pid do laco e' lido do arquivo DA camera (`gravador-flir.pid`)")
    (hd / "bloco-20261201-000200.ts").write_bytes(b"radar" * 30)
    r_flir, r_radar = g.resumo("flir"), g.resumo()
    exigir(r_flir["camera"] == "flir" and r_radar["camera"] == "radar",
           "o resumo diz de QUEM ele e' (o radar segue o `radar` de sempre)")
    exigir(r_flir["blocos"] == 1 and r_radar["blocos"] == 2,
           "e conta os blocos DA camera (a flir nao soma os do radar)")
    exigir(r_flir["ligada"] is False and r_radar["ligada"] is True,
           "o `ligada` do catalogo e' o desejo da camera, nao o do processo")


if __name__ == "__main__":
    raise SystemExit(main())
