#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O VINCULO DO TERRA DO CLIENTE COM A NOSSA OPERACAO (rodada 030, T012/T013).

Decisao do dono (verbatim, 07/12/2026): *"nos podemos acessar tanto o terra quanto o bordo... no caso do
terra, devemos poder enviar atualizacoes e o app cliente autorizar"*. E a regra de sempre, agora do outro
lado: **o terra do cliente NAO abre porta** — ele PUBLICA. De tempo em tempo ele empurra para a nossa
operacao quem ele e' (URL + identificacao) e o que ele ve': o estado DELE e o **ultimo sinal conhecido do
bordo** (a regra do dono: *"terra precisa saber se a tela foi fechada, computador desligado ou falta de
conexao"* — aqui a nossa operacao passa a saber o mesmo do terra do cliente).

Dois papeis no MESMO arquivo:
  * `empurrar()`  — roda NO TERRA DO CLIENTE: monta o retrato e faz POST para a nossa operacao;
  * `registrar()` — roda NA NOSSA OPERACAO (rota `/api/vinculo/terra`): guarda o que chegou;
  * `listar()`    — roda NA NOSSA OPERACAO: le' o ultimo retrato de cada terra.

Sem segredo: nada de senha de camera, endereco de camera ou credencial passa por aqui — so' o retrato de
operacao (versao, contagens, estado do bordo). Nada abre porta no cliente.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sqlite3
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ferramentas import caminho_banco  # noqa: E402

VAR_URL = "LECSOR_VINCULO_URL"          # o endereco da nossa operacao (lado que RECEBE)
VAR_TOKEN = "LECSOR_VINCULO_TOKEN"      # o token do vinculo (nunca fica no codigo)
ROTA = "/api/vinculo/terra"
ENV_ENDERECO = "LECSOR_TERRA_ENDERECO"  # o endereco publico DESTE terra (o instalador grava no ambiente)


def conexao() -> sqlite3.Connection:
    c = sqlite3.connect(caminho_banco(), timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout=30000")
    return c


def em_iso(quando=None) -> str:
    return (quando or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")


def ha_segundos(carimbo) -> int | None:
    """Ha' quantos segundos o carimbo ISO foi escrito (a tela mostra o vinculo ENVELHECENDO)."""
    try:
        q = dt.datetime.fromisoformat(str(carimbo))
        if q.tzinfo is None:
            q = q.replace(tzinfo=dt.timezone.utc)
        return max(0, int((dt.datetime.now(dt.timezone.utc) - q).total_seconds()))
    except Exception:  # noqa: BLE001
        return None


def versao_deste_lado() -> str:
    """A versao do app deste lado (mesma ordem do `api.versao_do_app`, sem importar o api — evita ciclo)."""
    v = (os.environ.get("LECSOR_VERSAO_APP") or "").strip()
    if v:
        return v
    raiz = Path(__file__).resolve().parent.parent
    for p in (raiz / "VERSION", raiz / "desktop" / "package.json"):
        try:
            if not p.exists():
                continue
            if p.name == "package.json":
                return str(json.loads(p.read_text(encoding="utf-8")).get("version") or "").strip()
            return p.read_text(encoding="utf-8").strip()
        except Exception:  # noqa: BLE001
            continue
    return ""


def estado_do_terra() -> dict:
    """O que ESTE terra ve' de si: versao e os numeros do cadastro DELE (nada de segredo)."""
    try:
        with conexao() as c:
            empresas = int(c.execute("SELECT COUNT(*) AS n FROM clientes").fetchone()["n"])
            embarcacoes = int(c.execute("SELECT COUNT(*) AS n FROM embarcacoes").fetchone()["n"])
            cameras = int(c.execute("SELECT COUNT(*) AS n FROM cameras").fetchone()["n"])
            ativas = int(c.execute("SELECT COUNT(*) AS n FROM cameras WHERE ativo=1").fetchone()["n"])
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "motivo": f"{type(e).__name__}: {e}", "versao": versao_deste_lado()}
    return {"ok": True, "versao": versao_deste_lado(), "empresas": empresas, "embarcacoes": embarcacoes,
            "cameras": cameras, "cameras_ativas": ativas}


def estado_do_bordo(embarcacao: str = "") -> dict:
    """O ULTIMO SINAL CONHECIDO do bordo, como ESTE terra o guardou (`saude_bordo`).

    O terra nunca abre conexao para o bordo — entao o que ele sabe do bordo e' o que o bordo publicou. E'
    isso que a nossa operacao passa a ver: quando o terra ficar mudo, o ultimo sinal continua visivel, com
    a IDADE (ha' quanto tempo), em vez de sumir.
    """
    try:
        with conexao() as c:
            linha = c.execute(
                "SELECT maquina, versao_app, estado, recebido_em FROM saude_bordo "
                "WHERE embarcacao_id=? ORDER BY id DESC LIMIT 1", ((embarcacao or "").strip(),)).fetchone()
    except Exception as e:  # noqa: BLE001
        return {"visto": False, "motivo": f"{type(e).__name__}: {e}"}
    if not linha:
        return {"visto": False, "motivo": "nenhum sinal conhecido do bordo"}
    return {"visto": True, "maquina": linha["maquina"] or "", "versao_app": linha["versao_app"] or "",
            "estado": linha["estado"] or "", "recebido_em": linha["recebido_em"] or "",
            "ha_segundos": ha_segundos(linha["recebido_em"])}


def retrato() -> dict:
    """O retrato que viaja: quem e' este terra e o que ele ve' (dele e do bordo). Nada de segredo."""
    emb = (os.environ.get("LECSOR_EMBARCACAO") or "").strip()
    return {"terra_url": (os.environ.get(ENV_ENDERECO) or "").strip().rstrip("/"),
            "embarcacao": emb,
            "empresa": (os.environ.get("LECSOR_CLIENTE_ID") or "").strip(),
            "versao": versao_deste_lado(),
            "estado_terra": estado_do_terra(),
            "estado_bordo": estado_do_bordo(emb),
            "quando": em_iso()}


def empurrar(base: str = "", token: str = "", segundos: int = 10, decisao: dict | None = None) -> dict:
    """(Terra do cliente) Empurra o retrato para a nossa operacao. Nunca abre porta: so' SAI.

    `decisao` (opcional, T014) leva a resposta do app do cliente sobre um pedido de atualizacao
    (`{"pedido_id":N,"estado":"autorizada|recusada|aplicada","quem":"...","detalhe":"..."}`); a RESPOSTA
    desta publicacao traz o proximo pedido pendente em `resposta["atualizacao"]`.

    Sem `LECSOR_VINCULO_URL`/`LECSOR_VINCULO_TOKEN` devolve o MOTIVO sem inventar destino — a tela do terra
    explica por que o vinculo nao esta' de pe', em vez de falhar em silencio.
    """
    base = (base or os.environ.get(VAR_URL) or "").strip().rstrip("/")
    token = (token or os.environ.get(VAR_TOKEN) or "").strip()
    if not base:
        return {"ok": False, "motivo": f"sem {VAR_URL}: o vinculo nao sabe para onde ir"}
    if not token:
        return {"ok": False, "motivo": f"sem {VAR_TOKEN}: o vinculo precisa do token"}
    dados = retrato()
    if decisao:
        dados["atualizacao"] = decisao
    corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(base + ROTA, data=corpo, method="POST",
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + token})
    try:
        with urllib.request.urlopen(req, timeout=segundos) as r:
            texto = r.read().decode("utf-8", "replace")
            try:
                resposta = json.loads(texto or "{}")
            except Exception:  # noqa: BLE001
                resposta = {"bruto": texto[:200]}
            return {"ok": True, "status": r.status, "resposta": resposta}
    except urllib.error.HTTPError as e:
        return {"ok": False, "status": e.code, "motivo": e.read().decode("utf-8", "replace")[:300]}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "motivo": f"{type(e).__name__}: {e}"}


def registrar(dados: dict) -> dict:
    """(Nossa operacao) Guarda o retrato que um terra do cliente publicou. Um por (terra_url, embarcacao)."""
    terra = str((dados or {}).get("terra_url") or "").strip().rstrip("/")
    if not terra or not terra.startswith(("http://", "https://")):
        return {"ok": False, "erro": "terra_url tem de vir com http:// ou https://"}
    emb = str((dados or {}).get("embarcacao") or "").strip()[:120]
    with conexao() as c:
        c.execute("""INSERT INTO vinculos_terra
                       (terra_url,embarcacao,empresa,versao,estado_terra,estado_bordo,recebido_em)
                     VALUES (?,?,?,?,?,?,?)
                     ON CONFLICT(terra_url,embarcacao) DO UPDATE SET
                       empresa=excluded.empresa, versao=excluded.versao,
                       estado_terra=excluded.estado_terra, estado_bordo=excluded.estado_bordo,
                       recebido_em=excluded.recebido_em""",
                  (terra, emb, str((dados or {}).get("empresa") or "")[:120],
                   str((dados or {}).get("versao") or "")[:40],
                   json.dumps((dados or {}).get("estado_terra") or {}, ensure_ascii=False)[:4000],
                   json.dumps((dados or {}).get("estado_bordo") or {}, ensure_ascii=False)[:4000], em_iso()))
    return {"ok": True, "terra_url": terra, "embarcacao": emb}


def listar(embarcacao: str = "") -> list:
    """(Nossa operacao) O ultimo retrato de cada terra — com a IDADE, para a tela nao mentir."""
    try:
        with conexao() as c:
            if embarcacao:
                linhas = c.execute("SELECT * FROM vinculos_terra WHERE embarcacao=? "
                                   "ORDER BY recebido_em DESC", (embarcacao,)).fetchall()
            else:
                linhas = c.execute("SELECT * FROM vinculos_terra ORDER BY recebido_em DESC "
                                   "LIMIT 200").fetchall()
    except Exception:  # noqa: BLE001  (banco antigo, sem a tabela: nao e' erro de tela)
        return []
    saida = []
    for l in linhas:
        d = dict(l)
        for k in ("estado_terra", "estado_bordo"):
            try:
                d[k] = json.loads(d.get(k) or "{}")
            except Exception:  # noqa: BLE001
                d[k] = {}
        d["ha_segundos"] = ha_segundos(d.get("recebido_em"))
        saida.append(d)
    return saida


def principal() -> int:
    """`python ground/vinculo.py` — empurra o vinculo UMA vez (o laco/agendador chama `empurrar`)."""
    r = empurrar()
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(principal())
