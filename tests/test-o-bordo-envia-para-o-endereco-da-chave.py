#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O BORDO ENVIA PARA O ENDEREÇO QUE VEIO DENTRO DA CHAVE (dono, 07/12/2026 — rodada 030, T003).

A decisão do dono, VERBATIM: *"sim, chave de licença, configuro a embarcação com o endereço e a chave já
leva o endereço"* e (D4) *"nós podemos acessar tanto o terra quanto o bordo"*.

A chave leva o endereço (`licenca.base_do_terra()`), mas quem **ENVIA** do bordo não é o módulo de
licença: é o `ground/repasse.py` (anúncio da câmera e telemetria) e o `ground/agente_de_ordens.py` (o
agente que pergunta ao lado terra). Se esses dois continuarem lendo `LECSOR_LADO_TERRA_API`, o endereço
da chave não muda nada na prática — o bordo anunciaria no lugar errado.

Esta prova roda os dois de verdade (arquivo de licença em pasta temporária):

    python tests/test-o-bordo-envia-para-o-endereco-da-chave.py
"""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-envio-")
os.environ["LECSOR_LICENCA"] = str(pathlib.Path(LONGE) / "licenca.json")
os.environ.pop("LECSOR_DESTINO_SRT", None)

END = "https://terra.do-cliente.com.br"
DA_INSTALACAO = "http://lado-terra-legado.invalid:8085"
CH = "ABCD-EFGH-JKLM-NPQR"          # 16 caracteres do alfabeto da chave

falhas: list[str] = []


def exigir(cond, texto: str) -> None:
    print(("  OK   " if cond else "  FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def principal() -> int:
    import agente_de_ordens  # noqa: PLC0415
    import licenca  # noqa: PLC0415
    import repasse  # noqa: PLC0415

    print("A) com a chave QUE LEVA o endereço, quem envia do bordo usa o endereço DA CHAVE")
    token = licenca.gerar_token(CH, END, "bancada")
    licenca.gravar({"chave": token, "embarcacao_id": "bancada", "validade_tipo": "indeterminada"})
    os.environ["LECSOR_LADO_TERRA_API"] = DA_INSTALACAO   # a instalação aponta para OUTRO lugar
    exigir(licenca.base_do_terra() == END, "o módulo de licença já resolve pela chave [%r]"
           % (licenca.base_do_terra(),))
    exigir(repasse._api_lado_terra("") == END,
           "e o REPASSE (anúncio da câmera + telemetria) também [%r]" % (repasse._api_lado_terra(""),))
    exigir(agente_de_ordens.base_do_lado_terra() == END,
           "e o AGENTE DE ORDENS também [%r]" % (agente_de_ordens.base_do_lado_terra(),))
    exigir(repasse.sou_o_lado_terra() is False,
           "e o bordo NÃO se confunde com o lado terra (o endereço da chave não é esta máquina)")

    print("B) a chave antiga (sem endereço) cai no endereço da instalação — nada quebra")
    licenca.gravar({"chave": CH, "embarcacao_id": "bancada", "validade_tipo": "indeterminada"})
    exigir(licenca.base_do_terra() == DA_INSTALACAO, "a licença cai na instalação [%r]"
           % (licenca.base_do_terra(),))
    exigir(repasse._api_lado_terra("") == DA_INSTALACAO, "o repasse também [%r]"
           % (repasse._api_lado_terra(""),))
    exigir(agente_de_ordens.base_do_lado_terra() == DA_INSTALACAO, "e o agente também [%r]"
           % (agente_de_ordens.base_do_lado_terra(),))

    print("C) sem chave nenhuma, o anúncio não tem destino (e a tela sabe explicar por quê)")
    licenca.apagar()
    os.environ.pop("LECSOR_LADO_TERRA_API", None)
    os.environ.pop("LECSOR_DESTINO_SRT", None)
    e = repasse.estado_do_anuncio()
    exigir(not repasse._api_lado_terra(""), "sem chave e sem instalação, o repasse não inventa destino")
    exigir("endereço do lado terra" in " ".join(e.get("faltando", [])),
           "e o estado do anúncio diz que falta o endereço [%r]" % (e.get("faltando"),))

    print()
    if falhas:
        print("RESULTADO: %d falha(s):" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("RESULTADO: tudo passou — quem ENVIA do bordo (repasse e agente de ordens) usa o endereço que "
          "veio dentro da chave, e a chave antiga continua valendo pelo endereço da instalação.")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
