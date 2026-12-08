#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O INSTALADOR DO LADO TERRA NO WINDOWS (rodada 030, T010).

D2 do dono (verbatim, 07/12/2026): *"prepara para linux e windows"*. O Linux ja' tem o
`servidor-linux/instalar-terra.sh` provado; aqui e' a vez do **espelho Windows**: mesmo contrato (pergunta o
endereco publico e o modo de TLS, grava a config FORA do codigo, nao abre janela), trocando as unidades
systemd por **Tarefas Agendadas no boot** (o equivalente Windows) e o `pythonw.exe` (sem console).

Cobrar o `desktop/servidor-windows/instalar-terra.ps1` rodando DE VERDADE (modo `-Ensaio`, que nao
registra nada no sistema) sobre um pacote falso com a mesma forma do build:

  A. copia o servidor, grava o `ambiente.json` (endereco + TLS + porta) e monta as tarefas SEM marcador;
  B. endereco que nao e' http(s) e' RECUSADO (nada instalado);
  C. TLS `declarado` NAO gera a tarefa de HTTPS; `embutido` gera (com o proxy TLS).

Se o PowerShell nao existir nesta maquina, a prova se declara NAO MEDIDA (nao inventa verde).

    python tests/test-o-instalador-do-terra-windows.py
"""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
ORIGEM = RAIZ / "desktop" / "servidor-windows"
falhas: list[str] = []
ENDERECO = "https://terra.do-cliente.invalid"
RUIM = "ftp://nao-serve"


def checar(nome: str, cond: bool, detalhe: str = "") -> None:
    print(("  OK   " if cond else "  FALHA") + f" {nome}" + (f" — {detalhe}" if detalhe else ""))
    if not cond:
        falhas.append(nome)


def powershell() -> str | None:
    for nome in ("powershell.exe", "pwsh.exe", "pwsh"):
        caminho = shutil.which(nome)
        if caminho:
            return caminho
    return None


def montar_pacote(tmp: pathlib.Path) -> pathlib.Path:
    """Um pacote falso com a mesma FORMA do build (servidor/, os templates e o instalador)."""
    pkg = tmp / "pacote"
    (pkg / "servidor" / "ground").mkdir(parents=True)
    (pkg / "servidor" / "ground" / "api.py").write_text("# falso", encoding="utf-8")
    (pkg / "servidor" / "python").mkdir(parents=True)
    (pkg / "servidor" / "python" / "pythonw.exe").write_bytes(b"falso")
    (pkg / "servidor" / "tools" / "mediamtx").mkdir(parents=True)
    (pkg / "servidor" / "tools" / "mediamtx" / "mediamtx.exe").write_bytes(b"falso")
    for nome in ("instalar-terra.ps1", "lecsor-terra.xml", "lecsor-mediamtx.xml", "lecsor-terra-tls.xml"):
        shutil.copy2(ORIGEM / nome, pkg / nome)
    return pkg


def rodar(ps: str, pkg: pathlib.Path, destino: pathlib.Path, endereco: str, tls: str = "") -> tuple:
    args = [ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(pkg / "instalar-terra.ps1"),
            "-Ensaio", "-Destino", str(destino), "-Endereco", endereco]
    if tls:
        args += ["-Tls", tls]
    p = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def ler_utf16(caminho: pathlib.Path) -> str:
    return caminho.read_text(encoding="utf-16", errors="replace")


def main() -> int:
    ps = powershell()
    if not ps:
        print("NAO MEDIDA: sem powershell nesta maquina — a prova nao roda aqui.")
        return 0
    print(f"powershell: {ps}")

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-terra-win-"))
    pkg = montar_pacote(tmp)
    destino = tmp / "destino"

    print("== A. o instalador copia, grava o ambiente.json e monta as tarefas ==")
    rc, saida = rodar(ps, pkg, destino, ENDERECO, "declarado")
    checar("o instalador rodou no ensaio (rc=0)", rc == 0, f"rc={rc} :: {saida[-300:]}")
    amb = destino / "app" / "ambiente.json"
    checar("o ambiente.json foi gravado", amb.exists(), str(amb))
    dados = json.loads(amb.read_text(encoding="utf-8-sig")) if amb.exists() else {}
    checar("o ambiente.json tem o endereco", dados.get("LECSOR_TERRA_ENDERECO") == ENDERECO, str(dados))
    checar("o ambiente.json tem o TLS e a porta",
           dados.get("LECSOR_TERRA_TLS") == "declarado" and dados.get("LECSOR_PORTA_API") == "8085", str(dados))
    checar("o servidor foi copiado", (destino / "app" / "ground" / "api.py").exists())
    terra_xml = destino / "unidades" / "lecsor-terra.xml"
    checar("a tarefa da API foi montada", terra_xml.exists(), str(terra_xml))
    texto = ler_utf16(terra_xml) if terra_xml.exists() else ""
    checar("a tarefa NAO tem marcador sobrando", "__" not in texto, texto[:200])
    checar("a tarefa aponta o pythonw e o endereco/app",
           "pythonw.exe" in texto and "ground\\api.py" in texto, texto[:300])
    checar("a tarefa do mediamtx foi montada", (destino / "unidades" / "lecsor-mediamtx.xml").exists())

    print("== B. endereco fora do http(s) e' RECUSADO ==")
    destino2 = tmp / "destino-ruim"
    rc, saida = rodar(ps, pkg, destino2, RUIM)
    checar("endereco invalido recusado (rc!=0)", rc != 0, f"rc={rc}")
    checar("nada foi instalado com o endereco invalido", not (destino2 / "app").exists())

    print("== C. o modo de TLS decide a tarefa de HTTPS ==")
    checar("declarado NAO gera a tarefa de TLS",
           not (destino / "unidades" / "lecsor-terra-tls.xml").exists())
    destino3 = tmp / "destino-tls"
    rc, saida = rodar(ps, pkg, destino3, ENDERECO, "embutido")
    tls_xml = destino3 / "unidades" / "lecsor-terra-tls.xml"
    checar("embutido GERA a tarefa de TLS (rc=0)", rc == 0 and tls_xml.exists(), f"rc={rc}")
    texto = ler_utf16(tls_xml) if tls_xml.exists() else ""
    checar("a tarefa de TLS chama o proxy TLS", "proxy-tls.py" in texto, texto[:200])

    print()
    if falhas:
        print(f"FALHOU: {len(falhas)} prova(s) vermelha(s): {falhas}")
        return 1
    print("TUDO VERDE: o instalador do lado terra no Windows copia, grava o ambiente e monta as tarefas (T010)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
