#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Confere os pacotes da 0.77.0 DENTRO do pacote (nao no diretorio de staging).

    python tools/_tmp_0770_conferir.py

Mede: limpeza (o que nao pode viajar), os marcadores da 070 e da chave curta no admin empacotado,
o teste da 070 rodando a partir do codigo do PACOTE e o sha256 de cada artefato.
"""
from __future__ import annotations

import hashlib
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
VERSAO = (RAIZ / "VERSION").read_text(encoding="utf-8").strip()
ZIP = RAIZ / "dist" / "terra-windows" / f"lecsor-terra-{VERSAO}-windows.zip"
TGZ = RAIZ / "dist" / "terra-linux-amd64" / f"lecsor-terra-{VERSAO}-linux-amd64.tar.gz"
EXE = RAIZ / "desktop" / "dist" / "unico" / f"LECSOR-{VERSAO}-x64.exe"

PROIBIDOS_EXT = (".log", ".db", ".db-wal", ".db-shm", ".mp4", ".mkv", ".ts", ".env.local")
PROIBIDOS_DIR = ("/gravacoes/", "/envios/", "/ground/hd/", "/medicoes-hd/", "/ground/ordens/",
                 "/relatorio-cenario2/")

falhas: list[str] = []


def exigir(cond: bool, texto: str) -> None:
    print(("  OK   " if cond else "  FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def proibidos(nomes: list[str]) -> list[str]:
    return [n for n in nomes if n.endswith(PROIBIDOS_EXT) or any(d in n for d in PROIBIDOS_DIR)]


def sha256(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for bloco in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


print(f"== conferencia da {VERSAO} DENTRO do pacote")

# 1. os tres artefatos existem
print("\n-- artefatos")
for p in (EXE, TGZ, ZIP):
    if p.exists():
        exigir(p.stat().st_size > 50_000_000,
               f"{p.name}: {p.stat().st_size} bytes ({p.stat().st_size // 1048576} MB)")
    else:
        exigir(False, f"{p.name}: AUSENTE em {p}")

# 2. limpeza: o zip e o tar.gz
print("\n-- limpeza (o que NAO pode viajar)")
for p in (ZIP, TGZ):
    if not p.exists():
        continue
    if p.suffix == ".zip":
        with zipfile.ZipFile(p) as z:
            nomes = z.namelist()
            ruins = proibidos(nomes)
    else:
        with tarfile.open(p) as t:
            nomes = t.getnames()
            ruins = proibidos(nomes)
    exigir(not ruins, f"{p.name}: {len(nomes)} arquivos, proibidos = {len(ruins)}")
    for n in ruins[:10]:
        print("      VAZOU:", n)

# 3. conteudo e marcadores, dentro do ZIP
print("\n-- conteudo do zip")
if ZIP.exists():
    with zipfile.ZipFile(ZIP) as z:
        nomes = z.namelist()
        base = f"lecsor-terra-{VERSAO}-windows/"
        terras = [n for n in nomes if n.endswith("servidor/ground/terras.py")]
        exigir(bool(terras), "ground/terras.py presente no pacote")
        admin = [n for n in nomes if n.endswith("servidor/admin/admin.js")]
        exigir(bool(admin), "servidor/admin/admin.js presente no pacote")
        if admin:
            js = z.read(admin[0]).decode("utf-8", "replace")
            exigir("vazio = o da nossa VPS" not in js,
                   "admin empacotado SEM o campo de texto livre 'vazio = o da nossa VPS'")
            exigir("Lado terra (lista)" in js and "opcoesDeTerra" in js,
                   "admin empacotado COM a lista de terras (opcoesDeTerra)")
            exigir("Digite esta chave curta (16 caracteres)" in js,
                   "admin empacotado COM a chave curta de 16 caracteres")
            exigir("chave_ultimos4" in js or "ultimos4" in js,
                   "admin empacotado mostra so' os ultimos4 da chave guardada")
        ver = [n for n in nomes if n.endswith("servidor/VERSION")]
        if ver:
            exigir(z.read(ver[0]).decode().strip() == VERSAO, f"servidor/VERSION = {VERSAO}")
        # o teste da 070 roda a partir do codigo do PACOTE
        print("\n-- teste da 070 a partir do codigo do pacote")
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-070-pacote-"))
        try:
            with zipfile.ZipFile(ZIP) as z2:
                z2.extractall(tmp)
            pacote = tmp / base
            # O teste vive em <raiz>/tests e importa <raiz>/ground: dentro do pacote a raiz e' `servidor/`
            # (o zip entrega o codigo ali) — rodar em <pacote> da ModuleNotFoundError: licenca.
            raiz = pacote / "servidor"
            (raiz / "tests").mkdir(exist_ok=True)
            shutil.copy2(RAIZ / "tests" / "test-070-terra-plug-and-play.py",
                         raiz / "tests" / "test-070-terra-plug-and-play.py")
            r = subprocess.run([sys.executable, "tests/test-070-terra-plug-and-play.py"],
                               cwd=str(raiz), capture_output=True, text=True, timeout=900)
            saida = (r.stdout or "") + (r.stderr or "")
            ok = len(re.findall(r"^  OK", saida, re.M))
            falha = len(re.findall(r"FALHA", saida))
            exigir(r.returncode == 0 and falha == 0,
                   f"test-070 no pacote: {ok} OK, {falha} FALHA, rc={r.returncode}")
            if r.returncode != 0 or falha:
                print(saida[-3000:])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

# 4. sha256
print("\n-- sha256")
for p in (ZIP, TGZ, EXE):
    if p.exists():
        print(f"   {sha256(p)}  {p.name}")

print("\nRESULTADO:", "tudo passou" if not falhas else f"{len(falhas)} FALHA(S)")
for f in falhas:
    print("  -", f)
raise SystemExit(0 if not falhas else 1)
