#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A IDENTIDADE ESTAVEL DO EQUIPAMENTO (073 D12, dono, 23/12/2026).

Pedido (verbatim): *"identidade estável por equipamento/app bordo, porque uma embarcação pode ter mais de
um equipamento e mais de um app bordo; entrega grava sinal por equipamento"*.

Aqui mora SO' isso: o `uid` deste computador de captura (gerado uma vez, guardado no estado local, nunca
muda) e o papel do app (`bordo` ou `terra`). O HOSTNAME **nao** serve de identidade: ele muda, e duas
maquinas podem ter o mesmo nome. O uid do equipamento nao tem relacao com a licenca (que e' da EMBARCACAO,
com a mesma chave para todos os equipamentos dela).
"""
from __future__ import annotations

import json
import os
import socket
import sys
import uuid
from pathlib import Path

_PASTA = Path(os.environ.get("LECSOR_ESTADO") or Path(__file__).resolve().parent)


def _arquivo() -> Path:
    return _PASTA / "equipamento.json"


def uid() -> str:
    """O uid deste equipamento. Criado no primeiro uso e reusado sempre (nunca muda, nem no reinstall
    do app: o arquivo fica no diretorio de estado da instalacao)."""
    arq = _arquivo()
    try:
        dados = json.loads(arq.read_text(encoding="utf-8"))
        if str(dados.get("uid") or "").strip():
            return str(dados["uid"]).strip()
    except Exception:  # noqa: BLE001  (arquivo ausente/corrompido: gera de novo)
        dados = {}
    novo = uuid.uuid4().hex
    dados = dict(dados)
    dados.update({"uid": novo, "maquina": socket.gethostname(),
                  "papel": papel(), "criado_em": dados.get("criado_em") or _agora()})
    try:
        _PASTA.mkdir(parents=True, exist_ok=True)
        tmp = arq.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, arq)
    except Exception:  # noqa: BLE001  (sem disco para gravar: o uid vale nesta execucao)
        pass
    return novo


def maquina() -> str:
    """O nome da maquina, para a TELA (nao e' identidade)."""
    return socket.gethostname()


def papel() -> str:
    """`terra` quando esta instalacao e' o lado terra; `bordo` caso contrario (o dono, D8: o PAPEL manda)."""
    if (os.environ.get("LECSOR_PAPEL") or "").strip().lower() == "terra":
        return "terra"
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import repasse
        return "terra" if repasse.sou_o_lado_terra() else "bordo"
    except Exception:  # noqa: BLE001
        return "bordo"


def identidade() -> dict:
    return {"equipamento_uid": uid(), "equipamento": maquina(), "app": papel()}


def _agora() -> str:
    import datetime as dt
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
