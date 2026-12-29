#!/usr/bin/env python3
"""074/F11.3 (prova REAL) — o ffmpeg NETO do gravador sobrevive a atualizacao por cima.

MEDIDO na bancada (Muse, 29/12/2026 08:44): instalando a 0.91.0 por cima COM Cam1 e Radar gravando, o
instalador encerrou app/mediamtx/pythons da versao anterior, mas os DOIS ffmpeg gravadores (pids 40332 e
38332, pais ja' mortos) continuaram VIVOS segurando os dispositivos e gerando blocos; o gravador novo entrou
em FREIO por erro de I/O. A causa medida no proprio pacote (`ground/gravacao_continua.py:2259`): o gravador
sobe o ffmpeg pelo NOME (`comuns = ["ffmpeg", ...]`) e a linha de comando do ffmpeg NAO carrega a pasta da
instalacao — o casamento do instalador e' por pasta+usuario e ele e' NETO (o pai ja' morreu).

Esta prova reproduz a forma medida: um processo "gravador" cuja linha de comando CITA a pasta da instalacao
(como o `gravacao_continua.py` do app instalado) sobe um ffmpeg REAL pelo nome, escrevendo blocos na pasta
declarada do usuario; depois o instalador entra por cima.

Uso:  python prova-neto-ffmpeg-orfao.py <exe-da-versao-CORRIGIDA> [--exe-antes <exe-anterior>]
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
FAMILIAS = ("python", "ffmpeg", "ffprobe", "mediamtx", "node", "lecso", "api", "agente")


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
    destino.mkdir(parents=True, exist_ok=True)
    return subprocess.run([str(exe), "/S", f"/D={destino}"], capture_output=True, text=True, timeout=900).returncode


def processos(pasta=None) -> list[dict]:
    script = ("Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'ffmpeg|ffprobe|python|mediamtx|LECSOR|node' } | "
              "ForEach-Object { \"$($_.ProcessId)|$($_.Name)|$($_.ParentProcessId)|$($_.CommandLine)\" }")
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    fora = []
    for linha in (r.stdout or "").splitlines():
        partes = linha.strip().split("|", 3)
        if len(partes) != 4:
            continue
        pid, nome, ppid, cmd = partes
        base = nome.lower().replace(".exe", "")
        if base not in FAMILIAS:
            continue
        if pasta and str(pasta).lower() not in (cmd or "").lower():
            continue
        fora.append({"pid": int(pid), "nome": nome, "ppid": int(ppid or 0), "cmd": cmd})
    return fora


def vivo(pid: int) -> bool:
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                        f"if (Get-Process -Id {int(pid)} -ErrorAction SilentlyContinue) {{'1'}} else {{'0'}}"],
                       capture_output=True, text=True, timeout=60)
    return (r.stdout or "").strip() == "1"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("exe")
    ap.add_argument("--exe-antes", default=str(RAIZ / "desktop" / "dist" / "unico" / "LECSOR-0.91.0-x64.exe"))
    ap.add_argument("--alvo", default=str(TEMP / "f11-prova" / "app"))
    a = ap.parse_args()
    corrigido, antes, alvo = pathlib.Path(a.exe), pathlib.Path(a.exe_antes), pathlib.Path(a.alvo)
    ffmpeg = shutil.which("ffmpeg") or ""
    print(f"versao ANTERIOR : {antes.name} ({antes.stat().st_size} B)")
    print(f"versao CORRIGIDA: {corrigido.name} ({corrigido.stat().st_size} B)")
    print(f"alvo            : {alvo}")
    print(f"ffmpeg da prova : {ffmpeg} (o cliente sobe pelo NOME: `comuns = ['ffmpeg', ...]`)")

    for p in (usuario, alvo):
        if p.exists():
            shutil.rmtree(p, ignore_errors=True)

    print("\n(1) instala a versao ANTERIOR em silencio e monta o acervo")
    ok(instalar(antes, alvo) == 0, "a versao anterior instalou em silencio")
    raiz_app = alvo / "resources" / "servidor"
    ok((raiz_app / "VERSION").exists(), f"a instalacao tem a VERSION ({raiz_app / 'VERSION'})")
    versao_antes = (raiz_app / "VERSION").read_text(encoding="utf-8").strip() if (raiz_app / "VERSION").exists() else ""
    hd_blocos = usuario / "hd" / "blocos" / "cam1"
    hd_blocos.mkdir(parents=True, exist_ok=True)
    antigo_bloco = usuario / "hd" / "blocos" / "cam1" / "bloco-20261229-084400.ts"
    antigo_bloco.write_bytes(b"B" * (1024 * 1024))
    guardado = {"tam": antigo_bloco.stat().st_size, "sha256": sha256(antigo_bloco)}

    print("(2) o GRAVADOR da versao anterior + o ffmpeg NETO (pai registrado, linha de comando sem a pasta)")
    gravador = raiz_app / "ground" / "gravacao_continua.py"
    ok(gravador.exists(), "o script do gravador esta na pasta da instalacao (como no cliente)")
    # o gravador: linha de comando CITA a pasta da instalacao (e' o que o instalador casa hoje) e sobe o ffmpeg
    saida_ff = TEMP / "f11-prova" / "ffmpeg-saida.txt"
    saida_ff.parent.mkdir(parents=True, exist_ok=True)
    codigo_gravador = (
        "import subprocess,sys,time,os\n"
        "alvo, ff, blocos, saida = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]\n"
        "os.makedirs(blocos, exist_ok=True)\n"
        "p = subprocess.Popen([ff, '-hide_banner','-nostdin','-loglevel','warning',\n"
        "  '-f','lavfi','-i','testsrc=size=320x240:rate=10','-an','-c:v','libx264','-preset','ultrafast',\n"
        "  '-f','segment','-segment_time','3','-segment_atclocktime','1','-strftime','1','-segment_format','mpegts',\n"
        "  blocos + os.sep + 'bloco-%Y%m%d-%H%M%S.ts'],\n"
        "  stdout=open(saida,'w'), stderr=subprocess.STDOUT)\n"
        "open(saida + '.pid','w').write(str(p.pid))\n"
        "time.sleep(600)\n")
    p_grav = subprocess.Popen([sys.executable, "-c", codigo_gravador, str(alvo), ffmpeg, str(hd_blocos),
                               str(saida_ff), str(gravador)])   # ultimo argv: cita a pasta (como o app real)
    for _ in range(40):
        if (saida_ff.parent / "ffmpeg-saida.txt.pid").exists():
            break
        time.sleep(0.5)
    for _ in range(40):
        if list(hd_blocos.glob("bloco-*.ts")):
            break
        time.sleep(0.5)
    time.sleep(1.5)
    pid_ff = int((saida_ff.parent / "ffmpeg-saida.txt.pid").read_text().strip()) if (saida_ff.parent / "ffmpeg-saida.txt.pid").exists() else 0
    if not vivo(pid_ff):
        print("      (o ffmpeg da prova morreu; log do ffmpeg:)")
        print("      " + (saida_ff.read_text(encoding='utf-8', errors='replace')[:400] if saida_ff.exists() else "(sem log)"))
    do_ff = [x for x in processos() if x["pid"] == pid_ff]
    ok(bool(do_ff), f"o ffmpeg neto esta' VIVO antes da instalacao (pid {pid_ff})")
    if do_ff:
        cmd = do_ff[0]["cmd"] or ""
        print("      linha de comando do ffmpeg:", cmd[:200])
        ok(str(alvo).lower() not in cmd.lower(),
           "MEDIDO: a linha de comando do ffmpeg NAO carrega a pasta da instalacao (por isso o casamento atual nao o pega)")
        ok(do_ff[0]["ppid"] == p_grav.pid, f"MEDIDO: o pai do ffmpeg e' o gravador (ppid {do_ff[0]['ppid']})")
    blocos_antes = sorted(p.name for p in hd_blocos.glob("bloco-*.ts"))

    print("(3) instala a versao CORRIGIDA por cima, com o gravador e o ffmpeg VIVOS")
    rc = instalar(corrigido, alvo)
    ok(rc == 0, f"a versao corrigida instalou por cima em silencio (rc={rc})")
    time.sleep(3.0)

    print("(4) MEDIDAS")
    ok(not vivo(p_grav.pid), "o processo GRAVADOR da versao anterior foi encerrado")
    vivo_ff = vivo(pid_ff)
    ok(not vivo_ff, f"ZERO ffmpeg da versao anterior depois da instalacao (o ffmpeg neto pid {pid_ff} {'CONTINUA VIVO' if vivo_ff else 'morreu'})")
    restantes = [x for x in processos() if x["pid"] not in (os.getpid(), pid_ff)
                 and ("blocos" in (x["cmd"] or "").lower() or x["nome"].lower().startswith("ffmpeg"))]
    print("      ffmpeg que ainda citam a pasta de blocos:", [(x['pid'], x['nome']) for x in restantes])
    ae = usuario / "arvore-encerrada.json"
    if ae.exists():
        d = json.loads(ae.read_text(encoding="utf-8-sig"))
        print("      arvore-encerrada.json:", {k: d.get(k) for k in ("encerrados", "ainda_vivos", "fora_do_usuario")})
    # o acervo de antes nao pode ser perdido
    achado = list((usuario / "hd").rglob("bloco-20261229-084400.ts"))
    ok(bool(achado) and sha256(achado[0]) == guardado["sha256"], "o bloco de antes continua no acervo com o mesmo sha256")
    novos = sorted(p.name for p in hd_blocos.glob("bloco-*.ts") if p.name not in blocos_antes)
    print("      blocos que o ffmpeg gerou:", len(blocos_antes), "antes |", len(novos), "novos durante a prova")

    for p in (p_grav,):
        try:
            p.kill()
        except Exception:  # noqa: BLE001
            pass
    if vivo(pid_ff):
        subprocess.run(["powershell", "-NoProfile", "-Command", f"Stop-Process -Id {pid_ff} -Force -ErrorAction SilentlyContinue"])

    print()
    if falhas:
        print(f"PROVA: VERMELHA — {len(falhas)} falha(s): " + " | ".join(falhas[:6]))
        return 1
    print("PROVA: VERDE — nenhum ffmpeg da versao anterior sobrevive a instalacao por cima")
    return 0


if __name__ == "__main__":
    sys.exit(main())
