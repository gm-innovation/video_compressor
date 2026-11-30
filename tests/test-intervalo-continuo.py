#!/usr/bin/env python3
"""O INTERVALO CONTINUO — o cliente pede o periodo e baixa UM arquivo, nao sessenta.

Palavras do dono (30/11/2026, com a tela do cliente aberta): *"no cliente, gravacoes, nao quero por
blocos, preciso que seja continuo"*. O bordo entrega UM bloco por pedido; aqui o TERRA pede os blocos do
intervalo e os junta com o ffmpeg (`-f concat -c copy`), para o cliente baixar o periodo inteiro de uma
vez. Sem algum bloco, o intervalo DIZ o que faltou (nao vira um arquivo silenciosamente furado).

    python tests/test-intervalo-continuo.py

Provas (ffmpeg do PROPRIO produto, blocos sinteticos — a bancada nao tem o dispositivo `dshow`):
  1) `_blocos_do_intervalo` pega SO' os blocos de [de, de+minutos) — o da fronteira fica de fora;
  2) com todos os trechos em terra, `intervalo_do_hd` devolve `pronto` e junta UM mp4 que ABRE;
  3) com um trecho faltando, `pronto` e' False e a conta diz quantos faltam;
  4) o intervalo tem teto (nao se pede a semana inteira) e o limite e' dito.
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
_EXE = ".exe" if os.name == "nt" else ""
FFMPEG = RAIZ / "tools" / "ffmpeg" / f"ffmpeg{_EXE}"
FFPROBE = RAIZ / "tools" / "ffmpeg" / f"ffprobe{_EXE}"

BASE = pathlib.Path(tempfile.mkdtemp(prefix="intervalo-continuo-"))
os.environ["LECSOR_HD_DIR"] = str(BASE / "hd")           # o acervo/trechos da bancada
os.environ["LECSOR_HD_CONFIG"] = str(BASE / "hd-escolha.json")
os.environ["LECSOR_BANCO"] = str(BASE / "pipeline.db")
os.environ["LECSOR_SEM_AMBIENTE"] = "1"
os.environ["LECSOR_FFMPEG"] = str(FFMPEG)

sys.path.insert(0, str(GROUND))
import api  # noqa: E402

falhas: list[str] = []


def exigir(cond, texto):
    print(("  ok    " if cond else "  FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def gerar_bloco(destino: pathlib.Path, segundos: int = 2) -> bool:
    """Um bloco de verdade: mp4 FRAGMENTADO, com SPS/PPS (o mesmo formato que o gravador produz)."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    cmd = [str(FFMPEG), "-hide_banner", "-nostdin", "-loglevel", "error",
           "-f", "lavfi", "-i", f"testsrc=size=320x240:rate=25", "-t", str(segundos),
           "-c:v", "libx264", "-flags", "+global_header", "-pix_fmt", "yuv420p",
           "-f", "mp4", "-movflags", "+frag_keyframe+empty_moov+default_base_moof",
           "-y", str(destino)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    return r.returncode == 0 and destino.exists() and destino.stat().st_size > 0


def duracao(caminho: pathlib.Path) -> float:
    r = subprocess.run([str(FFPROBE), "-v", "error", "-show_entries", "format=duration",
                        "-of", "json", str(caminho)], capture_output=True, text=True, timeout=120)
    try:
        return float(json.loads(r.stdout)["format"]["duration"])
    except Exception:  # noqa: BLE001
        return -1.0


U = {"id": 1, "email": "cliente@lecsor.com.br"}
CAM = "cam-radar"
EMB = "bancada"
DIAS = [("bloco-20261130-100000.mp4", "2026-11-30T10:00:00-03:00"),
        ("bloco-20261130-100100.mp4", "2026-11-30T10:01:00-03:00"),
        ("bloco-20261130-100200.mp4", "2026-11-30T10:02:00-03:00"),
        ("bloco-20261130-100300.mp4", "2026-11-30T10:03:00-03:00")]  # a FRONTEIRA (fica de fora)


def pedido_pronto(nome: str) -> str:
    """Simula a entrega do bordo: o trecho ja' esta' em terra e o pedido esta' `enviado`."""
    pid = "pid" + nome[6:].replace(".mp4", "")
    trecho = f"{pid}-{nome}"
    assert gerar_bloco(api.hd_dir() / trecho), f"nao consegui gerar o trecho {trecho}"
    with sqlite3.connect(os.environ["LECSOR_BANCO"]) as c:
        c.execute("""INSERT INTO hd_pedidos (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,
                     trecho,bytes,criado_em,pronto_em) VALUES (?,?,?,?,?,'enviado',?,?,?,?)""",
                  (pid, EMB, CAM, nome, "cliente@lecsor.com.br", trecho, (api.hd_dir() / trecho).stat().st_size,
                   "2026-11-30T10:05:00-03:00", "2026-11-30T10:06:00-03:00"))
    return pid


def main() -> int:  # noqa: C901
    print(f"ffmpeg do produto: {FFMPEG}  (existe: {FFMPEG.exists()})\nbancada: {BASE}\n")
    api.inicializar()
    with sqlite3.connect(os.environ["LECSOR_BANCO"]) as c:
        c.execute("INSERT INTO cameras (id,embarcacao_id,rotulo,fluxo_id,tipo,alvo,ativo) VALUES (?,?,?,?,?,?,1)",
                  (CAM, EMB, "Radar de óleo", "radar-bancada", "radar", ""))

    print("1. `_blocos_do_intervalo` pega SO' o periodo pedido (a fronteira fica de fora)")
    blocos = [{"arquivo": n, "inicio": t, "bytes": 1} for n, t in DIAS]
    api.guardar_catalogo_do_hd(EMB, CAM, {"ligada": True}, blocos, [])
    r = api._blocos_do_intervalo(CAM, "2026-11-30T10:00", 3)
    nomes = [b["arquivo"] for b in r["blocos"]]
    exigir(nomes == [n for n, _ in DIAS[:3]], f"o intervalo de 3 minutos pegou 3 blocos ({nomes})")
    exigir(all("100300" not in n for n in nomes), "o bloco da fronteira (10:03) NAO entrou no intervalo")
    r2 = api._blocos_do_intervalo(CAM, "2026-11-30T10:00", 1)
    exigir([b["arquivo"] for b in r2["blocos"]] == [DIAS[0][0]], "1 minuto pega 1 bloco")

    print("\n2. Com os trechos em terra, o intervalo fica PRONTO e junta UM mp4 que abre")
    for nome, _ in DIAS[:3]:
        pedido_pronto(nome)
    it = api.intervalo_do_hd(U, CAM, "2026-11-30T10:00", 3)
    exigir(it.get("ok") and it.get("pronto") is True, f"o intervalo ficou pronto ({it.get('prontos')}/{it.get('total')})")
    exigir(it.get("total") == 3 and it.get("minutos") == 3, f"veio o periodo inteiro ({it.get('total')} blocos)")
    junto = api.hd_dir() / "intervalos" / f"{it['chave']}.mp4"
    exigir(junto.is_file() and junto.stat().st_size > 0,
           f"o terra juntou UM arquivo ({junto.name}, {it.get('bytes')} B)")
    dur = duracao(junto)
    exigir(dur >= 5.0, f"o arquivo junto decodifica e tem ~6 s dos 3 blocos de 2 s (ffprobe: {dur:.1f} s)")
    exigir(it.get("url", "").startswith("/api/hd/intervalo?chave="), f"a tela recebe o link de UM arquivo ({it.get('url')})")

    print("\n3. Faltando um trecho, o intervalo DIZ — nao vira um arquivo furado")
    api.guardar_catalogo_do_hd(EMB, CAM, {"ligada": True}, [{"arquivo": "bloco-20261130-101000.mp4",
                                 "inicio": "2026-11-30T10:10:00-03:00"}], [])
    falt = api.intervalo_do_hd(U, CAM, "2026-11-30T10:10", 5)
    alvo = api._blocos_do_intervalo(CAM, "2026-11-30T10:10", 5)
    exigir(len(alvo["blocos"]) == 1 and falt.get("pronto") is False,
           f"1 bloco no catalogo, nenhum entregue: nao ha' o que juntar ({falt.get('prontos')}/{falt.get('total')})")
    exigir(falt.get("faltando") == 1, f"a conta diz quantos faltam ao bordo ({falt.get('faltando')})")
    exigir("arquivo" not in falt, "e o arquivo NAO aparece antes de todos chegarem")

    print("\n4. O teto do intervalo e' dito (nao se pede a semana inteira numa tacada)")
    teto = api.intervalo_do_hd(U, CAM, "2026-11-30T10:00", 7 * 24 * 60)
    exigir("erro" in teto and str(api.INTERVALO_MAX_MINUTOS) in teto["erro"],
           f"pedido acima do teto e' recusado com o limite: {teto.get('erro')}")
    vazio = api.intervalo_do_hd(U, CAM, "2026-11-30T03:00", 5)
    exigir("erro" in vazio, f"periodo sem bloco no catalogo e' dito (nao volta vazio): {vazio.get('erro')}")

    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s):\n  - " + "\n  - ".join(falhas))
        return 1
    print("TUDO CERTO — o cliente pede o periodo e baixa UM arquivo; o que faltar e' dito.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    finally:
        shutil.rmtree(BASE, ignore_errors=True)
