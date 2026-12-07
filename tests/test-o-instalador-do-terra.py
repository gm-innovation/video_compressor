#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O INSTALADOR DO LADO TERRA (rodada 030 — T009/T010/T011) monta o terra no Linux de fato.

A decisão do dono, VERBATIM: *"D2 - prepara para linux e windows"* e *"D3 - sim, chave de licença,
configuro a embarcação com o endereço e a chave já leva o endereço"*. A rodada 030 tem de entregar o
**instalável do lado terra** — o pacote que o cliente descompacta no servidor/VPS/NAS dele e instala.

Esta prova roda o instalador DE VERDADE, no modo ensaio (não cria usuário nem sobe serviço), sobre um
pacote de mentira igual ao que o `desktop/construir-instalador-terra.sh` produz, e cobra:

  A) o instalador copia o servidor, grava o AMBIENTE (endereço público + modo de TLS + porta) e monta
     as unidades systemd já com os caminhos certos (nenhum `__MARCADOR__` sobrando);
  B) endereço que não é http(s) é RECUSADO — nada é instalado;
  C) TLS `declarado` NÃO gera a unidade de HTTPS; TLS `embutido` gera, e (havendo openssl) o certificado.

    python tests/test-o-instalador-do-terra.py
"""
from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SL = RAIZ / "desktop" / "servidor-linux"
FALHAS: list[str] = []


def exigir(cond, texto: str) -> None:
    print(("  OK   " if cond else "  FALHA ") + texto)
    if not cond:
        FALHAS.append(texto)


def montar_pacote(onde: pathlib.Path) -> pathlib.Path:
    """Um pacote falso, com a mesma forma do que o construir-instalador-terra.sh produz."""
    pacote = onde / "pacote"
    (pacote / "servidor" / "ground").mkdir(parents=True)
    (pacote / "servidor" / "ground" / "api.py").write_text("# api de mentira\n", encoding="utf-8")
    mmtx = pacote / "servidor" / "tools" / "mediamtx"
    mmtx.mkdir(parents=True)
    (mmtx / "mediamtx").write_text("#!/bin/sh\n", encoding="utf-8")
    (pacote / "servidor" / "VERSION").write_text("0.58.0\n", encoding="utf-8")
    (pacote / "servidor" / "servidor-linux").mkdir(parents=True)
    for f in ("instalar-terra.sh", "lecsor-terra.service", "lecsor-mediamtx.service", "lecsor-terra-tls.service"):
        shutil.copy2(SL / f, pacote / f)
    shutil.copy2(SL / "proxy-tls.py", pacote / "servidor" / "servidor-linux" / "proxy-tls.py")
    return pacote


def posix(p: pathlib.Path) -> str:
    """O caminho como o instalador o recebe de verdade: no destino (Linux) é POSIX, sem `\\` (o `\\U` do
    caminho do Windows é diretiva do sed e corromperia o ensaio — em produção não existe)."""
    return str(p).replace("\\", "/")


def rodar(pacote: pathlib.Path, destino: pathlib.Path, extras: dict) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["LECSOR_DESTINO"] = posix(destino)
    env.update(extras)
    return subprocess.run(["bash", str(pacote / "instalar-terra.sh"), "--ensaio"],
                          capture_output=True, text=True, env=env, timeout=180)


def ler(caminho: pathlib.Path) -> str:
    return caminho.read_text(encoding="utf-8", errors="replace") if caminho.exists() else ""


def principal() -> int:
    base = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-terra-prova-"))
    pacote = montar_pacote(base)
    END = "https://terra.do-cliente.com.br"

    print("A) ensaio de verdade: o servidor é copiado, o ambiente gravado e as unidades montadas")
    destino = base / "destino-a"
    p = rodar(pacote, destino, {"LECSOR_ENDERECO": END, "LECSOR_TLS": "embutido",
                                "LECSOR_PORTA": "18085", "LECSOR_PORTA_TLS": "18443"})
    exigir(p.returncode == 0, "o instalador rodou sem erro (exit %d)" % p.returncode)
    exigir((destino / "app" / "ground" / "api.py").exists(), "o servidor foi copiado para <destino>/app")
    exigir((destino / "app" / "tools" / "mediamtx" / "mediamtx").exists(),
           "o mediamtx EMBUTIDO foi para dentro do app (T005, fora do Docker)")
    amb = ler(destino / "ambiente")
    exigir("LECSOR_TERRA_ENDERECO=%s" % END in amb, "o ambiente gravou o ENDEREÇO público")
    exigir("LECSOR_TERRA_TLS=embutido" in amb, "o ambiente gravou o modo de TLS")
    exigir("LECSOR_PORTA_API=18085" in amb, "o ambiente gravou a porta da API")
    terra = ler(destino / "unidades" / "lecsor-terra.service")
    exigir(terra and "__" not in terra, "a unidade da API foi renderizada SEM marcador sobrando")
    exigir(posix(destino) in terra, "a unidade da API aponta para o destino real")
    med = ler(destino / "unidades" / "lecsor-mediamtx.service")
    exigir(posix(destino / "app" / "tools" / "mediamtx" / "mediamtx") in med,
           "a unidade do mediamtx executa o binário embutido no app")
    tls = ler(destino / "unidades" / "lecsor-terra-tls.service")
    exigir("18443" in tls, "no modo embutido, a unidade de HTTPS usa a porta de TLS pedida")
    crt = destino / "tls" / "lecsor.crt"
    if shutil.which("openssl"):
        exigir(crt.exists() and crt.stat().st_size > 0, "o certificado auto-assinado foi gerado")
    else:
        print("  (nota) sem openssl nesta máquina — o certificado não foi cobrado")

    print("B) endereço que não é http(s) é RECUSADO e nada é instalado")
    destino_b = base / "destino-b"
    p = rodar(pacote, destino_b, {"LECSOR_ENDERECO": "ftp://terra.invalid", "LECSOR_TLS": "declarado"})
    exigir(p.returncode != 0, "o instalador recusou o endereço (exit %d)" % p.returncode)
    exigir("http" in (p.stderr + p.stdout), "e explicou por quê [%r]" % (p.stderr.strip().splitlines()[-1:] or [""]))
    exigir(not (destino_b / "ambiente").exists(), "e não gravou ambiente nenhum")

    print("C) TLS declarado não gera a unidade de HTTPS (o proxy é do cliente)")
    destino_c = base / "destino-c"
    p = rodar(pacote, destino_c, {"LECSOR_ENDERECO": "http://terra.interno.local:8085", "LECSOR_TLS": "declarado"})
    exigir(p.returncode == 0, "o instalador rodou (exit %d)" % p.returncode)
    exigir("LECSOR_TERRA_TLS=declarado" in ler(destino_c / "ambiente"), "o ambiente diz 'declarado'")
    exigir(not (destino_c / "unidades" / "lecsor-terra-tls.service").exists(),
           "e NÃO há unidade de HTTPS — o cliente usa o proxy dele")
    exigir((destino_c / "unidades" / "lecsor-terra.service").exists(), "mas a unidade da API existe")

    print()
    if FALHAS:
        print("RESULTADO: %d falha(s):" % len(FALHAS))
        for f in FALHAS:
            print("  - " + f)
        return 1
    print("RESULTADO: tudo passou — o instalador do lado terra monta o terra no Linux de verdade: copia o "
          "servidor, grava o endereço e o TLS no ambiente (fora do código), embute o mediamtx e sobe as "
          "unidades systemd; endereço inválido é recusado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
