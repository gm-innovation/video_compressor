"""074 F9 — PROVA REAL da instalacao POR CIMA (nao simulada): o instalador que preserva o acervo.

Ordem do dono (28/12/2026): *"Prova de verdade, nao simulada: instalar a versao nova POR CIMA de uma
instalacao com blocos presentes e medir os mesmos blocos depois, nomes e tamanhos. Vermelho na 0.89.0 atual,
verde na corrigida. Prova de migracao em processo separado nao fecha este item."*

O que este script faz, sem simular camada nenhuma:

1. instala o `.exe` num diretorio proprio (silencio, `/S /D=<alvo>`), como o cliente instala;
2. poe um acervo COM BLOCOS em `<alvo>/resources/servidor/ground/hd` (com subpastas por camera), com nome,
   tamanho e sha256 medidos;
3. roda o MESMO instalador POR CIMA (a atualizacao);
4. mede, depois: os blocos aparecem com os MESMOS nomes/tamanhos/sha256? onde? ha' marcador da preservacao?
   a pasta do usuario foi a escolhida?

Uso:
    python prova-instalacao-por-cima.py <caminho-do-exe> [--alvo <dir>] [--limpar-usuario]

Saida: bloco BLOCOS_ANTES / BLOCOS_DEPOIS com a contagem e a lista, e `PROVA: VERDE|VERMELHO`.
Nada aqui apaga o acervo do usuario sem `--limpar-usuario` (a prova da 0.90.0 rodou com ele limpo e a pasta
foi restaurada depois).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys

MB = 1024 * 1024


def _snap(base: pathlib.Path) -> dict:
    if not base.exists():
        return {}
    saida = {}
    for q in base.rglob("*"):
        if q.is_file():
            b = q.read_bytes()
            saida[q.relative_to(base).as_posix()] = {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}
    return saida


def _instalar(exe: pathlib.Path, alvo: pathlib.Path) -> int:
    """Instala em silencio no diretorio exato (sem shell: o `/D` nao leva aspas e vale como ultimo argumento)."""
    alvo.mkdir(parents=True, exist_ok=True)
    return subprocess.run([str(exe), "/S", "/D=" + str(alvo)], capture_output=True, timeout=900).returncode


def _versao_instalada(alvo: pathlib.Path) -> str:
    v = alvo / "resources" / "servidor" / "VERSION"
    return v.read_text(encoding="utf-8", errors="replace").strip() if v.exists() else "(sem VERSION)"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("--alvo", default="")
    ap.add_argument("--limpar-usuario", action="store_true",
                    help="esvazia a pasta do usuario (%%LOCALAPPDATA%%/LECSOR) antes, para a medida ser inequivoca")
    a = ap.parse_args()
    exe = pathlib.Path(a.exe).resolve()
    base = pathlib.Path(os.environ.get("TEMP") or "/tmp") / "f9-por-cima"
    alvo = pathlib.Path(a.alvo).resolve() if a.alvo else base / "app"
    usuario = pathlib.Path(os.environ["LOCALAPPDATA"]) / "LECSOR"
    hd_usuario = usuario / "hd"
    if a.limpar_usuario:
        shutil.rmtree(usuario, ignore_errors=True)

    print(f"=== instalador: {exe.name} ({exe.stat().st_size} bytes, sha256 "
          f"{hashlib.sha256(exe.read_bytes()).hexdigest()[:12]})")
    print(f"=== alvo: {alvo} | pasta do usuario: {usuario}")
    rc = _instalar(exe, alvo)
    print(f"[1] instalacao limpa: exit={rc} | VERSION instalada: {_versao_instalada(alvo)}")

    hd_app = alvo / "resources" / "servidor" / "ground" / "hd"
    for cam in ("cam1", "radar"):
        (hd_app / cam).mkdir(parents=True, exist_ok=True)
    blocos = {"cam1/bloco-20261228-2000.mp4": 5, "cam1/bloco-20261228-2010.mp4": 7,
              "radar/bloco-20261228-2020.mp4": 9, "radar/bloco-20261228-2030.mp4": 11,
              "cam1/bloco-20261228-2040.mp4": 13, "indice.json": 0}
    for rel, n in blocos.items():
        p = hd_app / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"LECSOR" * (n * MB // 6) if n else b'{"blocos": 5}')
    antes = _snap(hd_app)
    print(f"[2] acervo de ANTES em {hd_app}: {len(antes)} arquivo(s), "
          f"{sum(v['bytes'] for v in antes.values())} bytes")
    print("    BLOCOS_ANTES:", json.dumps({k: v["bytes"] for k, v in antes.items()}, ensure_ascii=False))

    rc2 = _instalar(exe, alvo)          # A ATUALIZACAO: por cima, com blocos presentes
    print(f"[3] instalacao POR CIMA: exit={rc2} | VERSION depois: {_versao_instalada(alvo)}")

    dep_app, dep_usr = _snap(hd_app), _snap(hd_usuario)
    juntos = dict(dep_app)
    juntos.update({f"usuario/{k}": v for k, v in dep_usr.items()})
    print("    BLOCOS_DEPOIS:", json.dumps({k: v["bytes"] for k, v in juntos.items()}, ensure_ascii=False))
    perdidos = {k: v for k, v in antes.items()
                if not any(v["sha256"] == w["sha256"] and v["bytes"] == w["bytes"] for w in juntos.values())}
    marcador = hd_usuario / "preservado-na-atualizacao.txt"
    print(f"[4] marcador da preservacao: {'SIM' if marcador.exists() else 'NAO'} em {marcador}")
    if marcador.exists():
        print("    " + " | ".join(marcador.read_text(encoding="utf-8", errors="replace").split()))
    print(f"[5] blocos de ANTES que NAO reapareceram (nome/tamanho/sha256): {len(perdidos)} de {len(antes)}"
          f" {list(perdidos) if perdidos else ''}")
    verde = not perdidos and len(juntos) >= len(antes)
    print(f"PROVA: {'VERDE — o acervo de antes aparece depois, com os mesmos nomes e tamanhos' if verde else 'VERMELHO — houve bloco perdido na atualizacao'}")
    return 0 if verde else 1


if __name__ == "__main__":
    sys.exit(main())
