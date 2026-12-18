"""0.75.0 — confere NA FONTE se o pacote leva a cadencia de 10 s (068) e declara o P0 da 067.

Olha os tres artefatos construidos (sem depender da rede):
  * .exe      -> `desktop/dist/unico/win-unpacked/resources/servidor/...`
  * .tar.gz   -> `dist/terra-linux-amd64/*/...`
  * .zip      -> `dist/terra-windows/*/...`
Para cada um: presenca dos marcadores da 068 por arquivo, e a contagem do motor da trilha (067)
- que a 0.74.0 ja' nao levava (o P0 declarado na nota).

Uso: python tools/_tmp_0750_conferir.py [--fonte <url-do-tar.gz>]
"""
from __future__ import annotations

import io
import json
import pathlib
import sys
import tarfile
import urllib.request
import zipfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
MARCADORES = {
    "servidor/ground/agente_de_ordens.py": ["or 10.0", "max(10.0, v)", "espera_da_saude"],
    "servidor/ground/api.py": ['"atencao": 60.0, "problema": 180.0'],
    "servidor/admin/admin.js": ["auto-refresh 10 s", "sem novidade desde", "_baldeDaIdade", "}, 10000);"],
}
P0_067 = ["trilha.py"]


def conta(texto: str, agulhas) -> dict:
    return {a: texto.count(a) for a in agulhas}


def do_tar(caminho: pathlib.Path) -> dict:
    saida = {}
    with tarfile.open(caminho) as tf:
        nomes = tf.getnames()
        for alvo, agulhas in MARCADORES.items():
            hit = next((n for n in nomes if n.endswith(alvo)), None)
            if not hit:
                saida[alvo] = {"AUSENTE": True}
                continue
            dados = tf.extractfile(hit).read().decode("utf-8", "replace")
            saida[alvo] = conta(dados, agulhas)
        saida["_motor_da_trilha_067"] = {n: 1 for n in P0_067 if any(x.endswith("/" + n) or x.endswith(n) for x in nomes)} or {"trilha.py": 0}
        saida["_total_de_entradas"] = len(nomes)
    return saida


def do_zip(caminho: pathlib.Path) -> dict:
    saida = {}
    with zipfile.ZipFile(caminho) as zf:
        nomes = zf.namelist()
        for alvo, agulhas in MARCADORES.items():
            hit = next((n for n in nomes if n.endswith(alvo)), None)
            if not hit:
                saida[alvo] = {"AUSENTE": True}
                continue
            dados = zf.read(hit).decode("utf-8", "replace")
            saida[alvo] = conta(dados, agulhas)
        saida["_motor_da_trilha_067"] = {n: 1 for n in P0_067 if any(x.endswith("/" + n) or x.endswith(n) for x in nomes)} or {"trilha.py": 0}
        saida["_total_de_entradas"] = len(nomes)
    return saida


def da_pasta(base: pathlib.Path) -> dict:
    saida = {}
    for alvo, agulhas in MARCADORES.items():
        p = base / alvo
        if not p.is_file():
            saida[alvo] = {"AUSENTE": True}
            continue
        saida[alvo] = conta(p.read_text(encoding="utf-8", errors="replace"), agulhas)
    return saida


def main() -> int:
    relatorio: dict = {}
    win = RAIZ / "desktop" / "dist" / "unico" / "win-unpacked" / "resources"
    relatorio["exe (win-unpacked)"] = da_pasta(win) if win.is_dir() else {"AUSENTE": str(win)}

    tars = sorted((RAIZ / "dist").glob("terra-linux-amd64/*.tar.gz"))
    relatorio["tar.gz"] = {str(p.relative_to(RAIZ)): do_tar(p) for p in tars} or {"AUSENTE": True}

    zips = sorted((RAIZ / "dist").glob("terra-windows/*.zip"))
    relatorio["zip"] = {str(p.relative_to(RAIZ)): do_zip(p) for p in zips} or {"AUSENTE": True}

    if "--fonte" in sys.argv:
        url = sys.argv[sys.argv.index("--fonte") + 1]
        print(f"baixando da fonte: {url}")
        dados = urllib.request.urlopen(url, timeout=300).read()
        tmp = pathlib.Path(__import__("os").environ.get("TEMP", "/tmp")) / "conferir-0750.tar.gz"
        tmp.write_bytes(dados)
        relatorio["fonte (baixado)"] = {
            "bytes": len(dados),
            "sha256": __import__("hashlib").sha256(dados).hexdigest(),
            **do_tar(tmp),
        }
    print(json.dumps(relatorio, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
