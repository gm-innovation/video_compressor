#!/usr/bin/env python3
"""Prova que o pacote do LADO TERRA nao leva o RUNTIME da bancada.

DEFEITO (030/T010): os builders montavam `servidor/` com `cp -a` do diretorio inteiro, e iam junto
1,2 GB de clipes de medicao (`ground/medicoes-hd/`, `ground/envios/`) e — pior — o BANCO LOCAL
`db/pipeline.db`, que carrega credencial de usuario de teste. Pacote de instalacao NUNCA leva isso.

A prova roda o builder do Windows de verdade e olha o .zip que sai.
"""
from __future__ import annotations

import pathlib
import subprocess
import sys
import zipfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DESKTOP = RAIZ / "desktop"
VERSION = (RAIZ / "VERSION").read_text(encoding="utf-8").strip()
ZIP = RAIZ / "dist" / "terra-windows" / f"lecsor-terra-{VERSION}-windows.zip"

falhas: list[str] = []
provas = 0


def checar(titulo: str, ok: bool, detalhe: str = "") -> None:
    global provas
    provas += 1
    if ok:
        print(f"  OK    {titulo}" + (f" — {detalhe}" if detalhe else ""))
    else:
        print(f"  FALHA {titulo}" + (f" — {detalhe}" if detalhe else ""))
        falhas.append(titulo)


print("== A. o builder do Windows roda e produz o .zip ==")
try:
    if ZIP.exists():
        ZIP.unlink()
except OSError as e:  # antivirus/indexador pode segurar o arquivo por alguns segundos
    print(f"  (aviso: nao consegui apagar o .zip antigo: {e})")
r = subprocess.run(["bash", "construir-instalador-terra-windows.sh"], cwd=str(DESKTOP),
                   capture_output=True, text=True, errors="replace")
saida = (r.stdout or "") + (r.stderr or "")
checar("o builder do Windows termina bem (rc=0)", r.returncode == 0,
       f"rc={r.returncode} :: {saida.strip().splitlines()[-1] if saida.strip() else ''}")
if not ZIP.exists():
    print("\nNAO DEU PARA OLHAR O PACOTE: o .zip nao saiu. Abortando.")
    sys.exit(1)

checar("o .zip existe", ZIP.is_file(), f"{ZIP.stat().st_size / 1048576:.1f} MB")

with zipfile.ZipFile(ZIP) as z:
    bruto = z.namelist()
# o .zip sai com a pasta do pacote na frente (lecsor-terra-<versao>-windows/...) — normaliza
PREFIXO = f"lecsor-terra-{VERSION}-windows/"
nomes = [n[len(PREFIXO):] if n.startswith(PREFIXO) else n for n in bruto]
checar("o .zip tem a pasta do pacote na frente", all(n.startswith(PREFIXO) for n in bruto),
       bruto[0] if bruto else "")

print("\n== B. o runtime NAO entrou ==")
runtime = [n for n in nomes if "/envios/" in n or "/medicoes-hd/" in n]
checar("nenhum clipe de medicao / envio entrou", not runtime,
       f"{len(runtime)} entradas" + (f" (ex.: {runtime[0]})" if runtime else ""))

bancos = [n for n in nomes if n.endswith((".db", ".db-wal", ".db-shm"))]
checar("nenhum banco local entrou (nao vaza credencial de usuario)", not bancos,
       ", ".join(bancos[:3]) if bancos else "nenhum")

# o psutil EMBUTIDO no python do pacote tem o .pyc dele — isso e' da lib, nao do nosso codigo
cache = [n for n in nomes if "__pycache__" in n and not n.startswith("servidor/python/")]
checar("nenhum cache do NOSSO python entrou", not cache,
       f"{len(cache)} entradas" + (f" (ex.: {cache[0]})" if cache else ""))

print("\n== C. o que o INSTALADOR precisa ESTA la ==")
precisa = [
    "instalar-terra.ps1",
    "lecsor-terra.xml",
    "lecsor-mediamtx.xml",
    "lecsor-terra-tls.xml",
    "servidor/ground/api.py",
    "servidor/ground/vinculo.py",
    "servidor/ground/atualizacao.py",
    "servidor/python/python.exe",
    "servidor/tools/mediamtx/mediamtx.exe",
    "servidor/servidor-windows/proxy-tls.py",
    "servidor/db/schema.sql",
    "servidor/VERSION",
]
for p in precisa:
    checar(f"o pacote tem {p}", p in nomes)

print("\n== D. os XML do pacote trazem os marcadores a preencher ==")
with zipfile.ZipFile(ZIP) as z:
    terra_xml = z.read(PREFIXO + "lecsor-terra.xml").decode("utf-8", "replace")
checar("o lecsor-terra.xml tem o marcador __COMANDO__", "__COMANDO__" in terra_xml)
checar("o lecsor-terra.xml tem o marcador __DIR__", "__DIR__" in terra_xml)

print("\n== E. o pacote e' de INSTALACAO, nao o dump da bancada ==")
tam_mb = ZIP.stat().st_size / 1048576
checar("o .zip fica na casa das centenas de MB (nao GB)", tam_mb < 400, f"{tam_mb:.1f} MB")

print("\n== F. o builder do Linux exclui o MESMO runtime ==")
linux = (DESKTOP / "construir-instalador-terra.sh").read_text(encoding="utf-8")
for marca in ("ground/envios", "ground/medicoes-hd", "*.db", "__pycache__"):
    checar(f"o builder do Linux exclui {marca}", marca in linux)
checar("o builder do Linux mede o tamanho do pacote", "TAMANHO_MB" in linux)

print()
if falhas:
    print(f"FALHOU: {len(falhas)} de {provas} provas")
    for f in falhas:
        print(f"  - {f}")
    sys.exit(1)
print(f"TUDO VERDE: o pacote do terra leva o codigo e nao leva o runtime ({provas} provas)")
