#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O PAINEL DO APP DE CAPTURA MOSTRA TODAS AS CAMERAS QUE GRAVAM (rodada 033).

O dono, 08/12/2026, com a tela do app de captura na frente: *"estou vendo no dashboard do app de
captura, ele mostra apenas o radar de óleo gerando blocos no hd e apenas 1 processo ativo"*.

Medido no bordo `DESKTOP-78DSH57` (app 0.60.0, 18:14): o catalogo do HD tinha **as duas** cameras
gravando — `cam-…345f…` (radar) 5 blocos / 31.938.501 B e `cam-…534d…` (`USB Video (1)`) 4 blocos /
11.027.633 B. O gravador estava certo; a TELA lia um `gravacao_continua.resumo()` so' (o do radar) e
por isso escrevia "1 processo ativo" e mostrava os blocos de uma camera so'.

Aqui se prova, no codigo de verdade:
  A) `_processos_do_bordo()` monta UMA entrada por camera que grava (2 cameras = 2 processos ativos);
  B) cada entrada leva o `gravando` MEDIDO da camera dela e os blocos do HD dela (5 e 4 nesta prova);
  C) `_gravacoes_do_bordo()` entrega as duas (e' o que o painel usa em `d.gravacoes`);
  D) camera sem gravador de pe' continua entrando na lista — como NAO gravando (nunca "gravando" sem
     gravador: a licao de 27/11/2026);
  E) o painel do bordo (`bordo/index.html`) consome `d.gravacoes` e escreve uma linha por camera.

    python tests/e2e-o-painel-do-bordo-mostra-as-duas-cameras.py
"""
from __future__ import annotations

import pathlib
import sys
import types

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
falhas: list[str] = []

ROTULOS = {"radar": "Radar de Óleo", "USB Video (1)": "USB Video (1)"}
BLOCOS = {"radar": 5, "USB Video (1)": 4}
BYTES = {"radar": 31938501, "USB Video (1)": 11027633}


def exigir(cond, texto: str) -> None:
    print(("  OK   " if cond else "  FALHA ") + texto)
    if not cond:
        falhas.append(texto)


class GravacaoFalsa:
    """O modulo da gravacao continua com DUAS cameras — a medida que a prova quiser."""

    def __init__(self, gravando: dict | None = None):
        self.gravando = gravando or {"radar": True, "USB Video (1)": True}
        self.perguntadas: list[str] = []

    def cameras_de_gravacao(self) -> list[str]:
        return ["radar", "USB Video (1)"]

    def resumo(self, nome: str = "") -> dict:
        nome = nome or "radar"
        self.perguntadas.append(nome)
        return {"ligada": True, "gravando": bool(self.gravando.get(nome, False)),
                "camera": nome, "camera_id": "cam-" + nome, "camera_rotulo": ROTULOS.get(nome, nome),
                "blocos": BLOCOS.get(nome, 0), "bytes": BYTES.get(nome, 0),
                "diretorio": "C:\\hd", "ultimo": "2026-12-08T18:14:00",
                "livre_bytes": 900, "total_bytes": 1000, "bloco_segundos": 60, "motivo": ""}


def main() -> int:  # noqa: C901
    sys.path.insert(0, str(GROUND))
    # O modulo da gravacao ANTES do `api` — as duas pontas leem `gravacao_continua` em tempo de chamada.
    falso = GravacaoFalsa()
    sys.modules["gravacao_continua"] = falso  # type: ignore[assignment]
    import api  # noqa: PLC0415

    class Bordo(api.Handler):  # type: ignore[misc, valid-type]
        """O `self` do handler sem abrir socket: so' o que os metodos do painel usam."""

        def __init__(self) -> None:  # noqa: D107 — nao chama o `__init__` do servidor (exige socket)
            pass

        def _no_ar_do_bordo(self) -> list:
            return []

    print("A) DUAS CAMERAS GRAVANDO = DOIS PROCESSOS ATIVOS (era 1: so' o radar)")
    proc = api.Handler._processos_do_bordo(Bordo())  # type: ignore[arg-type]
    gravando = [p for p in proc if p.get("gravando")]
    exigir(len(proc) == 2, f"_processos_do_bordo tem 2 entradas (veio {len(proc)})")
    exigir(len(gravando) == 2, f"as 2 estao com `gravando: True` (veio {len(gravando)})")
    nomes = sorted(str(p.get("fluxo") or "") for p in proc)
    exigir(nomes == ["USB Video (1)", "radar"],
           f"os nomes sao das duas cameras (veio {nomes}) — antes era so' o do radar")
    exigir(sorted(falso.perguntadas) == ["USB Video (1)", "radar"],
           f"a medida foi pedida POR CAMERA ao gravador (veio {sorted(set(falso.perguntadas))})")

    print("B) CADA ENTRADA CARREGA O HD DA PROPRIA CAMERA (os blocos de cada uma)")
    bloco_por_nome = {str(p.get("fluxo")): (p.get("hd") or {}).get("blocos") for p in proc}
    exigir(bloco_por_nome.get("radar") == 5 and bloco_por_nome.get("USB Video (1)") == 4,
           f"o HD de cada camera no seu processo (veio {bloco_por_nome})")
    exigir(all((p.get("hd") or {}).get("diretorio") for p in proc), "as duas tem o `hd.diretorio`")

    print("C) A LISTA QUE O PAINEL LE' (`d.gravacoes`) TEM AS DUAS")
    gravs = api.Handler._gravacoes_do_bordo(Bordo())  # type: ignore[arg-type]
    exigir(len(gravs) == 2, f"_gravacoes_do_bordo devolve as 2 (veio {len(gravs)})")
    exigir([g.get("camera_rotulo") for g in gravs] == ["Radar de Óleo", "USB Video (1)"],
           "cada uma com o seu rotulo (o que a tela escreve)")

    print("D) CAMERA LIGADA SEM O GRAVADOR DE PE' — entra na lista como NAO gravando")
    falso.gravando = {"radar": True, "USB Video (1)": False}
    proc2 = api.Handler._processos_do_bordo(Bordo())  # type: ignore[arg-type]
    por_nome = {str(p.get("fluxo")): p for p in proc2}
    exigir(len(proc2) == 2, "a camera sem gravador de pe' NAO some da lista (a tela diz que nao grava)")
    exigir(por_nome.get("USB Video (1)", {}).get("gravando") is False,
           "e ela aparece como `gravando: False` — a MEDIDA, nunca o desejo")
    exigir(bool(por_nome.get("USB Video (1)", {}).get("observacao")),
           "com a `observacao` dizendo que o desejo esta' ligado mas o gravador nao esta' de pe'")

    print("E) O PAINEL DO BORDO CONSOME A LISTA (uma linha por camera)")
    tela = (RAIZ / "bordo" / "index.html").read_text(encoding="utf-8")
    exigir("d.gravacoes" in tela, "bordo/index.html le' `d.gravacoes` (a lista por camera)")
    exigir("linhaDaGravacao" in tela and "gravs.map(linhaDaGravacao)" in tela,
           "e escreve UMA linha por camera (o texto antigo escondia a segunda)")
    exigir("p.rotulo || p.fluxo" in tela, "a lista de processos mostra o ROTULO da camera")
    exigir("bytesGravados" in tela, "o 'HD da gravacao' soma as cameras (nao o bytes de uma so')")
    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s): " + "; ".join(falhas[:4]))
        return 1
    print("E2E-O-PAINEL-DO-BORDO-MOSTRA-AS-DUAS-CAMERAS_OK — 2 cameras = 2 processos ativos na tela")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
