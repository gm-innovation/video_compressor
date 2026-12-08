#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O CANAL DE ATUALIZACAO DO TERRA DO CLIENTE + A TRILHA IMUTAVEL (rodada 030, T014/T015).

D4 do dono (verbatim, 07/12/2026): *"nos podemos acessar tanto o terra quanto o bordo... no caso do terra,
devemos poder enviar atualizacoes e o app cliente autorizar"*. A regra de sempre vale: **nada abre porta**.

O desenho que respeita a regra:
  1. NOS registramos o pedido (`pedir()`) — versao alvo, pacote, quem pediu. Nao mandamos nada para ninguem.
  2. O terra do cliente, na publicacao seguinte do vinculo (T012), **recebe o pedido na resposta**;
  3. o app do cliente **AUTORIZA** (ou recusa), e o terra devolve a decisao na publicacao seguinte
     (`decidir()`);
  4. a trilha (`atualizacoes_terra`) e' **APPEND-ONLY e ENCADEADA** — cada evento carrega o selo do
     anterior (`_selo`). Apagar ou mudar uma linha quebra a corrente: e' o que `verificar()` mede.

T015 e' exatamente isso: quem pediu, a versao, a autorizacao — numa trilha que nao da' para reescrever.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ferramentas import caminho_banco  # noqa: E402

EVENTOS = ("pedido", "autorizada", "recusada", "aplicada")
LIMITE_TRILHA = 500


def conexao() -> sqlite3.Connection:
    c = sqlite3.connect(caminho_banco(), timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout=30000")
    return c


def _agora() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _selo(anterior: str, *campos) -> str:
    """O selo do evento: encadeia no selo anterior — mexer numa linha quebra o resto."""
    h = hashlib.sha256()
    h.update((anterior or "").encode("utf-8"))
    for campo in campos:
        h.update(b"\x1f")
        h.update(str(campo if campo is not None else "").encode("utf-8"))
    return h.hexdigest()[:32]


def _ultimo_sha(c: sqlite3.Connection) -> str:
    linha = c.execute("SELECT sha FROM atualizacoes_terra ORDER BY id DESC LIMIT 1").fetchone()
    return (linha["sha"] if linha else "") or ""


def _gravar(c: sqlite3.Connection, pedido_id: int, evento: str, *, terra_url: str = "",
            embarcacao: str = "", versao_alvo: str = "", pacote_url: str = "", quem: str = "",
            detalhe: str = "", quando: str = "") -> dict:
    quando = quando or _agora()
    anterior = _ultimo_sha(c)
    sha = _selo(anterior, pedido_id, evento, terra_url, embarcacao, versao_alvo, pacote_url, quem,
                quando, detalhe)
    cur = c.execute(
        """INSERT INTO atualizacoes_terra
             (pedido_id,evento,terra_url,embarcacao,versao_alvo,pacote_url,quem,quando,detalhe,
              anterior_sha,sha)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (int(pedido_id), evento, terra_url, embarcacao, versao_alvo, pacote_url, quem, quando, detalhe,
         anterior, sha))
    return {"ok": True, "id": int(cur.lastrowid), "pedido_id": int(pedido_id), "evento": evento,
            "sha": sha}


def pedir(terra_url: str, embarcacao: str, versao_alvo: str, pacote_url: str = "",
          pedido_por: str = "") -> dict:
    """(Nossa operacao) Registra o PEDIDO de atualizacao para um terra. Nao envia nada: o terra o recebe."""
    terra = str(terra_url or "").strip().rstrip("/")
    if not terra or not terra.startswith(("http://", "https://")):
        return {"ok": False, "erro": "terra_url tem de vir com http:// ou https://"}
    alvo = str(versao_alvo or "").strip()
    if not alvo:
        return {"ok": False, "erro": "versao_alvo e' obrigatoria"}
    with conexao() as c:
        r = _gravar(c, 0, "pedido", terra_url=terra, embarcacao=str(embarcacao or "").strip()[:120],
                    versao_alvo=alvo[:40], pacote_url=str(pacote_url or "").strip()[:500],
                    quem=str(pedido_por or "").strip()[:200])
        r["pedido_id"] = r["id"]
    return r


def pendente(terra_url: str, embarcacao: str = "") -> dict | None:
    """O pedido AINDA sem decisao para aquele terra — e' o que vai na resposta da publicacao do vinculo."""
    terra = str(terra_url or "").strip().rstrip("/")
    if not terra:
        return None
    try:
        with conexao() as c:
            linha = c.execute(
                """SELECT p.* FROM atualizacoes_terra p
                    WHERE p.evento='pedido' AND p.terra_url=? AND p.embarcacao=?
                      AND NOT EXISTS (SELECT 1 FROM atualizacoes_terra d
                                       WHERE d.pedido_id=p.id AND d.evento IN ('autorizada','recusada'))
                    ORDER BY p.id DESC LIMIT 1""",
                (terra, str(embarcacao or "").strip()[:120])).fetchone()
    except Exception:  # noqa: BLE001  (banco antigo, sem a tabela)
        return None
    if not linha:
        return None
    d = dict(linha)
    d.pop("anterior_sha", None)
    d.pop("sha", None)
    return d


def decidir(pedido_id: int, estado: str, quem: str = "", detalhe: str = "") -> dict:
    """(O terra do cliente devolve) A DECISAO do app do cliente sobre um pedido. Fica na trilha."""
    if estado not in ("autorizada", "recusada", "aplicada"):
        return {"ok": False, "erro": f"estado invalido: use {EVENTOS[1:]}"}
    try:
        pedido_id = int(pedido_id)
    except (TypeError, ValueError):
        return {"ok": False, "erro": "pedido_id invalido"}
    with conexao() as c:
        ped = c.execute("SELECT * FROM atualizacoes_terra WHERE id=? AND evento='pedido'",
                        (pedido_id,)).fetchone()
        if not ped:
            return {"ok": False, "erro": f"pedido {pedido_id} nao encontrado"}
        return _gravar(c, pedido_id, estado, terra_url=ped["terra_url"], embarcacao=ped["embarcacao"],
                       versao_alvo=ped["versao_alvo"], pacote_url=ped["pacote_url"],
                       quem=str(quem or "").strip()[:200], detalhe=str(detalhe or "").strip()[:500])


def trilha(limite: int = LIMITE_TRILHA) -> list:
    """A trilha inteira (mais recente primeiro) — quem pediu, a versao, a autorizacao."""
    try:
        with conexao() as c:
            linhas = c.execute("SELECT * FROM atualizacoes_terra ORDER BY id DESC LIMIT ?",
                               (max(1, int(limite)),)).fetchall()
    except Exception:  # noqa: BLE001
        return []
    return [dict(l) for l in linhas]


def verificar() -> dict:
    """Confere a CORRENTE da trilha (T015): cada `sha` tem de bater com o `anterior_sha` seguinte.

    Devolve `{"ok": bool, "quebras": [...], "eventos": n}`. Uma linha apagada ou um campo trocado
    direto no banco quebra a corrente — e' o que torna a trilha imutavel na pratica.
    """
    try:
        with conexao() as c:
            linhas = c.execute("SELECT * FROM atualizacoes_terra ORDER BY id ASC").fetchall()
    except Exception:  # noqa: BLE001
        return {"ok": False, "quebras": ["sem trilha"], "eventos": 0}
    anterior = ""
    quebras = []
    for l in linhas:
        esperado = _selo(anterior, l["pedido_id"], l["evento"], l["terra_url"], l["embarcacao"],
                         l["versao_alvo"], l["pacote_url"], l["quem"], l["quando"], l["detalhe"])
        if (l["anterior_sha"] or "") != anterior:
            quebras.append(f"id {l['id']}: encadeamento quebrado")
        if (l["sha"] or "") != esperado:
            quebras.append(f"id {l['id']}: selo nao confere")
        anterior = l["sha"] or ""
    return {"ok": not quebras, "quebras": quebras, "eventos": len(linhas)}


def principal() -> int:
    import json
    print(json.dumps({"trilha": trilha(20), "corrente": verificar()}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
