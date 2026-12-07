#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Proxy TLS minimo (so' biblioteca padrao) do lado terra: termina o HTTPS e repassa para a API local.

Por que existe (D2/D11 da rodada 030): o lado terra pode ficar no servidor ou no NAS do cliente, e o
cliente nao deveria precisar montar um nginx so' para ter HTTPS. No modo `embutido` este processo entra
na frente da API; no modo `declarado` o cliente usa o proxy dele e este processo NAO sobe.

Nao ha' nada aqui alem de `ssl` + `socket`: sem dependencia, sem senha, sem log de conteudo.
"""
from __future__ import annotations

import os
import socket
import ssl
import sys
import threading


def _encaminhar(origem: socket.socket, destino: socket.socket) -> None:
    try:
        while True:
            dados = origem.recv(65536)
            if not dados:
                break
            destino.sendall(dados)
    except OSError:
        pass
    finally:
        for s in (origem, destino):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                s.close()
            except OSError:
                pass


def _atender(conexao: socket.socket, contexto: ssl.SSLContext, destino: str) -> None:
    host, _, porta = destino.rpartition(":")
    try:
        tls = contexto.wrap_socket(conexao, server_side=True)
    except (ssl.SSLError, OSError):
        try:
            conexao.close()
        except OSError:
            pass
        return
    try:
        with tls, socket.create_connection((host, int(porta)), timeout=15) as servidor:
            threading.Thread(target=_encaminhar, args=(servidor, tls), daemon=True).start()
            _encaminhar(tls, servidor)
    except OSError:
        pass


def principal() -> int:
    destino = os.environ.get("LECSOR_TLS_DESTINO", "127.0.0.1:8085").strip()
    porta = int((os.environ.get("LECSOR_TLS_PORTA") or "8443").strip() or "8443")
    cert = (os.environ.get("LECSOR_TLS_CERT") or "").strip()
    chave = (os.environ.get("LECSOR_TLS_CHAVE") or "").strip()
    if not cert or not chave or not os.path.exists(cert) or not os.path.exists(chave):
        print("sem certificado/chave (LECSOR_TLS_CERT/LECSOR_TLS_CHAVE) — nao subo o HTTPS", file=sys.stderr)
        return 2
    contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    contexto.load_cert_chain(cert, chave)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as servidor:
        servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        servidor.bind(("0.0.0.0", porta))
        servidor.listen(64)
        print(f"HTTPS na porta {porta} -> {destino}", flush=True)
        while True:
            try:
                conexao, _ = servidor.accept()
            except OSError:
                break
            threading.Thread(target=_atender, args=(conexao, contexto, destino), daemon=True).start()
    return 0


if __name__ == "__main__":
    sys.exit(principal())
