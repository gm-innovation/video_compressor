#!/usr/bin/env python3
"""074/F10.3 (prova REAL) — instalar POR CIMA com a versao anterior VIVA: a arvore morre, o acervo fica.

MEDIDO na bancada (Muse, 28/12/2026 16:56): instalando a 0.90.0 por cima com o app aberto e gravando, os
DOIS `gravacao_continua.py` da 0.89.0 sobreviveram como ORFAOS e seguiram com o dispositivo, e o gravador novo
entrou em freio por erro de I/O. Esta prova REPRODUZ o defeito na maquina e mede o conserto com o INSTALADOR
DE VERDADE:

  1. instala a 0.90.0 (publicada) em silencio num alvo limpo;
  2. poem o ACERVO dentro da instalacao (blocos + o pidfile com pid/hora de criacao) e sobe DOIS processos da
     versao anterior cuja linha de comando aponta para a pasta DAQUELA instalacao (mais um de OUTRA pasta,
     que nao pode ser tocado);
  3. instala a 0.91.0 POR CIMA, em silencio, com os processos vivos;
  4. mede: zero processo da versao anterior, o de outra pasta vivo, o acervo preservado bloco a bloco,
     `versao-anterior.txt` com a versao que estava instalada e `arvore-encerrada.json` com os pids encerrados.

Uso:  python prova-arvore-da-versao-anterior.py <exe-da-versao-CORRIGIDA> [--exe-antes <exe-da-0.90.0>]
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

RAIZ = pathlib.Path(__file__).resolve().parents[3]
TEMP = pathlib.Path(os.environ.get("LOCALAPPDATA") or __import__("tempfile").gettempdir()) / "Temp"
usuario = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "LECSOR"

falhas: list[str] = []
medidas: dict = {}


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def sha256(p: pathlib.Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def instalar(exe: pathlib.Path, destino: pathlib.Path) -> int:
    """Instalacao SILENCIOSA do NSIS no alvo escolhido (`/S /D=<alvo>` — o /D tem de ser o ultimo)."""
    destino.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([str(exe), "/S", f"/D={destino}"], capture_output=True, text=True, timeout=900)
    return r.returncode


# As familias do app que o encerramento tem de varrer (o powershell que MEDE, o conhost e o proprio medidor
# ficam de fora: senao a prova se acusa a si mesma - MEDIDO em 28/12/2026).
FAMILIAS = ("python", "ffmpeg", "mediamtx", "node", "lecso", "api", "agente", "conhost")


def processos_da_pasta(pasta: pathlib.Path) -> list[dict]:
    """Processo DAS FAMILIAS DO APP cuja linha de comando cita a pasta (o que o instalador tem de encerrar)."""
    if os.name != "nt":
        return []
    script = (
        "$p='%s'; Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and "
        "$_.CommandLine -like ('*'+$p+'*') } | ForEach-Object { \"$($_.ProcessId)|$($_.Name)\" }" % pasta
    )
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    fora = []
    for linha in (r.stdout or "").splitlines():
        linha = linha.strip()
        if "|" in linha:
            pid, nome = linha.split("|", 1)
            base = nome.lower().replace(".exe", "")
            if base not in FAMILIAS or int(pid) == os.getpid():
                continue
            fora.append({"pid": int(pid), "nome": nome})
    return fora


def vivo(pid: int) -> bool:
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                        f"if (Get-Process -Id {int(pid)} -ErrorAction SilentlyContinue) {{'1'}} else {{'0'}}"],
                       capture_output=True, text=True, timeout=60)
    return (r.stdout or "").strip() == "1"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("--exe-antes", default=str(RAIZ / "desktop" / "dist" / "unico" / "LECSOR-0.90.0-x64.exe"))
    ap.add_argument("--alvo", default=str(TEMP / "f10-prova" / "app"))
    a = ap.parse_args()

    corrigido = pathlib.Path(a.exe)
    antes = pathlib.Path(a.exe_antes)
    alvo = pathlib.Path(a.alvo)
    print(f"versao CORRIGIDA : {corrigido} ({corrigido.stat().st_size} B, sha256 {sha256(corrigido)[:16]}...)")
    if antes.exists():
        print(f"versao ANTERIOR  : {antes} ({antes.stat().st_size} B, sha256 {sha256(antes)[:16]}...)")
    print(f"alvo da instalacao: {alvo}")

    # (1) limpeza: a pasta do usuario tem de estar limpa para a medida ser inequivoca
    if usuario.exists():
        shutil.rmtree(usuario, ignore_errors=True)
    if alvo.exists():
        shutil.rmtree(alvo, ignore_errors=True)

    print("\n(1) instala a versao ANTERIOR em silencio")
    if antes.exists():
        rc = instalar(antes, alvo)
        ok(rc == 0, f"a versao anterior instalou em silencio (rc={rc})")
    raiz_app = alvo / "resources" / "servidor"
    ok((raiz_app / "VERSION").exists(), f"a instalacao tem a VERSION ({raiz_app / 'VERSION'})")
    versao_antes = (raiz_app / "VERSION").read_text(encoding="utf-8").strip() if (raiz_app / "VERSION").exists() else ""
    print(f"      versao instalada: {versao_antes!r}")

    print("(2) o ACERVO dentro da instalacao + a VERSAO ANTERIOR VIVA (dois gravadores + um de outra pasta)")
    hd = raiz_app / "ground" / "hd"
    (hd / "cam1").mkdir(parents=True, exist_ok=True)
    blocos = {}
    for nome, tam in (("bloco-20261228-1600.mp4", 2 * 1024 * 1024), ("bloco-20261228-1610.mp4", 3 * 1024 * 1024)):
        p = hd / "cam1" / nome
        p.write_bytes(b"B" * tam)
        blocos[nome] = {"tam": tam, "sha256": sha256(p)}
    print("      blocos semeados:", {k: v["tam"] for k, v in blocos.items()})

    script = raiz_app / "ground" / "gravacao_continua.py"
    ok(script.exists(), "o script do gravador esta na pasta da instalacao (como no cliente)")
    antigos = []
    for _ in range(2):     # os DOIS orfaos medidos na bancada
        p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(900)", str(script)])
        antigos.append(p)
    outra = TEMP / "f10-prova" / "outra-instalacao" / "ground"
    outra.mkdir(parents=True, exist_ok=True)
    (outra / "gravacao_continua.py").write_text("import time\ntime.sleep(900)\n", encoding="utf-8")
    alheio = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(900)",
                               str(outra / "gravacao_continua.py")])
    # o pidfile da versao anterior (pid + hora de criacao) — e' a identidade que o app confere depois
    sys.path.insert(0, str(raiz_app / "ground"))
    import processos as pr  # noqa: PLC0415
    (hd / "gravador-radar.pid").write_text(f"{antigos[0].pid}\n{pr.criado_em(antigos[0].pid)}", encoding="utf-8")
    time.sleep(2.0)
    vivos_antes = [p.pid for p in antigos if vivo(p.pid)]
    print(f"      versao anterior VIVA: pid {vivos_antes} · outra pasta: pid {alheio.pid}")
    ok(len(vivos_antes) == 2, "os DOIS processos da versao anterior estao vivos ANTES da instalacao (defeito reproduzido)")

    print("(3) instala a versao CORRIGIDA por cima, com os processos vivos")
    rc = instalar(corrigido, alvo)
    ok(rc == 0, f"a versao corrigida instalou por cima em silencio (rc={rc})")
    time.sleep(2.0)

    print("(4) MEDIDAS")
    vivos_depois = [p for p in antigos if vivo(p.pid)]
    ok(not vivos_depois, f"ZERO processo da versao anterior depois da instalacao (vivos: {[p.pid for p in vivos_depois]})")
    ok(vivo(alheio.pid), "o processo de OUTRA pasta NAO foi tocado (caso negativo do dono)")
    restou = processos_da_pasta(alvo)
    print("      processos que ainda citam a pasta alvo:", restou)
    ok(not [x for x in restou if x["pid"] not in (os.getpid(),)],
       "nenhum processo da arvore daquela instalacao sobrou")

    # a versao anterior registrada + o que a arvore encerrou
    va = usuario / "versao-anterior.txt"
    ok(va.exists(), "o instalador registrou a VERSAO anterior ao lado do usuario")
    if va.exists():
        ok(va.read_text(encoding="utf-8").strip() == versao_antes,
           f"a versao registrada e' a que estava instalada ({versao_antes!r})")
    ae = usuario / "arvore-encerrada.json"
    ok(ae.exists(), "o instalador registrou o que encerrou (`arvore-encerrada.json`)")
    if ae.exists():
        d = json.loads(ae.read_text(encoding="utf-8-sig"))
        print("      arvore-encerrada.json:", {k: d.get(k) for k in ("encerrados", "ainda_vivos", "fora_do_usuario", "texto")})
        ok(int(antigos[0].pid) in [int(x) for x in (d.get("encerrados") or [])],
           "o registro declara o pid encerrado da versao anterior")
    log = usuario / "log-preservacao.txt"
    texto_log = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    ok("ARVORE" in texto_log, "o log da preservacao leva a linha da ARVORE (o instalador declara o que fez)")
    if "ARVORE" in texto_log:
        print("      linha do log:", [l for l in texto_log.splitlines() if "ARVORE" in l][0][:220])
        ok("encerrado(s)" in texto_log and str(len(antigos)) in texto_log,
           f"a linha declara QUANTOS foram encerrados ({len(antigos)})")

    # o acervo preservado, bloco a bloco
    destino = usuario / "hd"
    ok(destino.exists(), f"o acervo foi preservado em {destino}")
    for nome, esperado in blocos.items():
        achados = list(destino.rglob(nome))
        if not achados:
            ok(False, f"o bloco {nome} chegou ao destino")
            continue
        p = achados[0]
        mesmo_tam = p.stat().st_size == esperado["tam"]
        mesmo_hash = sha256(p) == esperado["sha256"]
        ok(mesmo_tam and mesmo_hash, f"o bloco {nome} preservado com o MESMO tamanho e sha256")
    marcador = destino / "preservado-na-atualizacao.txt"
    ok(marcador.exists(), "o marcador `preservado-na-atualizacao.txt` esta no destino")
    if marcador.exists():
        print("      marcador:", marcador.read_text(encoding="utf-8", errors="replace").replace("\n", " ")[:200])
    novas = [p.name for p in (destino / "cam1").glob("bloco-*.mp4")] if (destino / "cam1").exists() else []
    print("      blocos no destino:", sorted(novas))
    ok(all(n in novas for n in blocos), "todos os blocos de antes estao no destino com os MESMOS nomes")

    # limpa os processos desta prova
    try:
        alheio.kill()
    except Exception:  # noqa: BLE001
        pass

    print()
    if falhas:
        print(f"PROVA: VERMELHA — {len(falhas)} falha(s): " + " | ".join(falhas[:8]))
        return 1
    print("PROVA: VERDE — a atualizacao por cima com a versao anterior VIVA encerra a arvore daquela "
          "instalacao (e nao toca outra pasta) e preserva o acervo bloco a bloco")
    return 0


if __name__ == "__main__":
    sys.exit(main())
