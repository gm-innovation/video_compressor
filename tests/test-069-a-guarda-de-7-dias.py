#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""069 — A GUARDA DE 7 DIAS DO TRECHO (T014) e QUEM BAIXOU (T008): prova de verdade, no banco e no disco.

A Q3 do dono (18/12/2026), verbatim:

    "7 dias corridos, expurgo real do arquivo, download NAO apaga (so' registra na auditoria),
     a auditoria nunca e' apagada."

Antes desta feature a guarda era so' ROTULO da tela: o diretorio em terra tinha 1049 arquivos / 10,46 GiB,
com blocos de 17,98 dias (T002, 18/12/2026), e o `/api/hd/baixar` entregava trecho vencido normalmente.

Esta prova sobe a API de verdade num banco proprio e mede, com o arquivo no DISCO:

  A) o VENCIDO (enviado ha' 8 dias)  — o arquivo SAI, o pedido FICA com `trecho` vazio, a auditoria ganha
                                       `trecho_do_hd_expurgado`, e `/api/hd/baixar` passa a 404
  B) o RECENTE (enviado agora)       — o arquivo FICA e o `/api/hd/baixar` entrega (200)
  C) o DOWNLOAD (T008)               — baixar NAO apaga o arquivo nem encurta a guarda; so' entra
                                       `trecho_do_hd_baixado` na auditoria
  D) a TRILHA                        — nenhuma LINHA de `hd_pedidos` e nenhuma linha antiga de auditoria
                                       foi apagada (a guarda apaga ARQUIVO, nunca a trilha)

    python tests/test-069-a-guarda-de-7-dias.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import pathlib
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parents[1]
AGORA = dt.datetime.now(dt.timezone.utc)
OITO_DIAS = (AGORA - dt.timedelta(days=8)).isoformat(timespec="seconds")
falhas: list[str] = []


def checar(texto: str, cond, detalhe: str = "") -> None:
    print(("  OK   " if cond else "  FALHA ") + texto + (f" — {detalhe}" if detalhe and not cond else ""))
    if not cond:
        falhas.append(texto)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(url: str, cookie: str = ""):
    cab = {"Cookie": f"sessao={cookie}"} if cookie else {}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=cab), timeout=40) as f:
            return f.status, f.read()
    except urllib.error.HTTPError as e:
        return e.code, (e.read() or b"")


def ler(banco: pathlib.Path, sql: str, args=()) -> list[tuple]:
    con = sqlite3.connect(str(banco))
    try:
        return con.execute(sql, args).fetchall()
    finally:
        con.close()


def inserir(banco: pathlib.Path, tabela: str, **campos) -> None:
    """Insere SO' nas colunas que existem (le o `PRAGMA`, nao inventa DDL)."""
    con = sqlite3.connect(str(banco))
    try:
        cols = [r[1] for r in con.execute(f"PRAGMA table_info({tabela})")]
        usar = {k: v for k, v in campos.items() if k in cols}
        con.execute(f"INSERT OR REPLACE INTO {tabela} ({','.join(usar)}) "
                    f"VALUES ({','.join('?' * len(usar))})", tuple(usar.values()))
        con.commit()
    finally:
        con.close()


def sessao_de(banco: pathlib.Path, uid: str, email: str, papel: str, cliente_id) -> str:
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", b"senha-de-teste", bytes.fromhex(salt), 200_000).hex()
    inserir(banco, "usuarios", id=uid, email=email, nome=uid, papel=papel, cliente_id=cliente_id,
            senha_hash=senha, salt=salt, interacoes=200000, ativo=1)
    tok = "tok-" + uid
    inserir(banco, "sessoes", token=tok, usuario_id=uid, user_agent="teste-069-guarda",
            expira_em=(AGORA + dt.timedelta(hours=1)).isoformat(timespec="seconds"))
    return tok


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-069-guarda-"))
    banco = tmp / "terra.db"
    hd = tmp / "gr" / "hd"          # hd_dir() = LECSOR_GRAVACOES_DIR/hd
    hd.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_BIND": "127.0.0.1",
                "LECSOR_GRAVACOES_DIR": str(tmp / "gr"), "PYTHONIOENCODING": "utf-8"})
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_EMBARCACAO", "LECSOR_DESTINO_SRT",
              "LECSOR_CAPTURA_LOCAL", "LECSOR_HD_DIR", "LECSOR_TOKEN_INGESTAO"):
        env.pop(k, None)
    porta = porta_livre()
    api = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                           cwd=str(RAIZ), env=env, stdout=(tmp / "api.log").open("wb"),
                           stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{porta}"
    pronto = False
    for _ in range(80):
        if api.poll() is not None:
            break
        try:
            with urllib.request.urlopen(base + "/api/saude", timeout=3):
                pronto = True
                break
        except Exception:
            time.sleep(0.5)
    if not pronto:
        print("FALHA a API nao subiu:", (tmp / "api.log").read_text(errors="replace")[-600:])
        api.terminate()
        return 1

    try:
        # ---- elenco minimo: uma empresa, uma camera, um cliente dono dos pedidos
        inserir(banco, "clientes", id="alfa", nome="Alfa Navegacao")
        inserir(banco, "embarcacoes", id="emb-alfa", cliente_id="alfa", nome="Alfa 1")
        inserir(banco, "cameras", id="cam-alfa", embarcacao_id="emb-alfa", rotulo="Radar de oleo",
                tipo="radar", fluxo_id="", local=1, ativo="", ip="", porta="", protocolo="rtsp",
                canal="", alvo="300k")
        tok_cli = sessao_de(banco, "cli-a1", "a1@alfa.test", "cliente", "alfa")
        tok_adm = sessao_de(banco, "adm", "adm@lecsor.test", "admin", None)
        comum = dict(embarcacao_id="emb-alfa", camera_id="cam-alfa", estado="enviado", bytes=4096,
                     motivo="", batimento_em=OITO_DIAS)
        # p-velho: enviado ha' 8 dias (FORA da guarda) e COM arquivo no disco
        inserir(banco, "hd_pedidos", id="p-velho", arquivo="p-velho-bloco.mp4", trecho="p-velho.mp4",
                usuario_email="a1@alfa.test", criado_em=OITO_DIAS, pronto_em=OITO_DIAS, **comum)
        (hd / "p-velho.mp4").write_bytes(b"\x00" * 4096)
        # p-novo: enviado agora (DENTRO da guarda) e com arquivo
        agora_s = AGORA.isoformat(timespec="seconds")
        inserir(banco, "hd_pedidos", id="p-novo", arquivo="p-novo-bloco.mp4", trecho="p-novo.mp4",
                usuario_email="a1@alfa.test", criado_em=agora_s, pronto_em=agora_s,
                embarcacao_id="emb-alfa", camera_id="cam-alfa", estado="enviado", bytes=4096,
                motivo="", batimento_em=agora_s)
        (hd / "p-novo.mp4").write_bytes(b"\x00" * 4096)
        # p-velho-sem-arquivo: vencido e SEM arquivo (nao pode nem aparecer no expurgo)
        inserir(banco, "hd_pedidos", id="p-sem-arquivo", arquivo="p-sem-arquivo-bloco.mp4",
                trecho="p-sem-arquivo.mp4", usuario_email="a1@alfa.test", criado_em=OITO_DIAS,
                pronto_em=OITO_DIAS, **comum)
        antes_pedidos = ler(banco, "SELECT COUNT(*) FROM hd_pedidos")[0][0]
        antes_auditoria = ler(banco, "SELECT COUNT(*) FROM auditoria_acesso")[0][0]
        print(f"  (antes) hd_pedidos={antes_pedidos}  auditoria={antes_auditoria}  "
              f"arquivos no disco={sorted(p.name for p in hd.glob('*.mp4'))}")

        # ---- A leitura da lista e' o gatilho do expurgo (a guarda roda junto dos outros fechadores)
        st, corpo = pedir(f"{base}/api/hd/catalogo?embarcacao_id=emb-alfa", tok_adm)
        checar("a lista do operador abre (200)", st == 200, f"status={st}")

        # A. o VENCIDO saiu do disco e o pedido FICOU, com `trecho` vazio
        checar("A1 o arquivo VENCIDO saiu do disco", not (hd / "p-velho.mp4").exists(),
               f"arquivos: {sorted(p.name for p in hd.glob('*.mp4'))}")
        linha = ler(banco, "SELECT trecho, estado FROM hd_pedidos WHERE id='p-velho'")
        checar("A2 o PEDIDO do vencido continua no banco (a trilha e' imutavel)", len(linha) == 1,
               f"linhas={len(linha)}")
        checar("A3 o vencido ficou SEM trecho (a tela nao oferece mais o download)",
               bool(linha) and (linha[0][0] or "") == "", f"trecho={linha[0][0] if linha else '?'!r}")
        checar("A4 a auditoria ganhou UM `trecho_do_hd_expurgado`",
               ler(banco, "SELECT COUNT(*) FROM auditoria_acesso WHERE acao='trecho_do_hd_expurgado'"
                          )[0][0] == 1,
               f"= {ler(banco, 'SELECT COUNT(*) FROM auditoria_acesso WHERE acao=?', ('trecho_do_hd_expurgado',))[0][0]}")
        st, _ = pedir(f"{base}/api/hd/baixar?id=p-velho", tok_cli)
        checar("A5 baixar o trecho vencido agora da' 404 (nao esta' pronto em terra)", st == 404,
               f"status={st}")

        # B. o RECENTE ficou
        checar("B1 o arquivo RECENTE continua no disco", (hd / "p-novo.mp4").is_file())
        linha = ler(banco, "SELECT trecho FROM hd_pedidos WHERE id='p-novo'")
        checar("B2 o recente mantem o `trecho`", bool(linha) and linha[0][0] == "p-novo.mp4",
               f"trecho={linha[0][0] if linha else '?'!r}")
        st, _ = pedir(f"{base}/api/hd/baixar?id=p-novo", tok_cli)
        checar("B3 o dono baixa o trecho recente (200)", st == 200, f"status={st}")

        # C. T008 — baixar NAO apaga: o arquivo continua e o fato entrou na auditoria
        checar("C1 baixar NAO apagou o arquivo (o download so' registra)", (hd / "p-novo.mp4").is_file())
        checar("C2 a auditoria ganhou o `trecho_do_hd_baixado`",
               ler(banco, "SELECT COUNT(*) FROM auditoria_acesso WHERE acao='trecho_do_hd_baixado'"
                          )[0][0] == 1,
               f"= {ler(banco, 'SELECT COUNT(*) FROM auditoria_acesso WHERE acao=?', ('trecho_do_hd_baixado',))[0][0]}")
        quem = ler(banco, "SELECT email FROM auditoria_acesso WHERE acao='trecho_do_hd_baixado'")
        checar("C3 a auditoria diz QUEM baixou", bool(quem) and quem[0][0] == "a1@alfa.test",
               f"email={quem[0][0] if quem else '?'!r}")

        # D. a trilha inteira: nenhuma LINHA foi apagada
        checar("D1 nenhuma linha de `hd_pedidos` foi apagada",
               ler(banco, "SELECT COUNT(*) FROM hd_pedidos")[0][0] == antes_pedidos,
               f"antes={antes_pedidos} agora={ler(banco, 'SELECT COUNT(*) FROM hd_pedidos')[0][0]}")
        checar("D2 nenhuma linha de auditoria foi apagada",
               ler(banco, "SELECT COUNT(*) FROM auditoria_acesso")[0][0] >= antes_auditoria,
               f"antes={antes_auditoria} agora={ler(banco, 'SELECT COUNT(*) FROM auditoria_acesso')[0][0]}")
        checar("D3 o vencido SEM arquivo nao virou expurgo nenhum (2 pedidos vencidos, 1 arquivo)",
               ler(banco, "SELECT COUNT(*) FROM auditoria_acesso WHERE acao='trecho_do_hd_expurgado'"
                          )[0][0] == 1)
    finally:
        api.terminate()
        try:
            api.wait(timeout=10)
        except Exception:
            api.kill()

    print("\n" + ("VERDE — a guarda de 7 dias e o registro do download estao de pe" if not falhas
                  else f"VERMELHO — {len(falhas)} falha(s): " + "; ".join(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
