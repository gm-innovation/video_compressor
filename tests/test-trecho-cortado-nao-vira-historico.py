#!/usr/bin/env python3
"""TRECHO CORTADO NAO VIRA HISTORICO — pedaço de bloco aberto nao pode virar "pronto em terra".

Medido em 30/11/2026, no banco real da VPS: o cliente pediu o bloco `bloco-20261130-105100.mp4` as
10:51:15 — o MESMO minuto do bloco, ainda aberto. O bordo leu o arquivo e mandou o que existia:
**2.621.468 B** de um bloco que o proprio catalogo dizia ter **11.136.572 B**. O pedido ficou
`estado='enviado'` e o player abriu preto (o arquivo nao decodifica: `ffprobe` -> *"could not find codec
parameters"*).

    python tests/test-trecho-cortado-nao-vira-historico.py

Provas:
  1) `bloco_fechado` — o bloco mais NOVO (o da hora) esta' aberto; os anteriores estao fechados;
  2) `atender_pedidos` do bordo NAO envia o bloco aberto: responde "bloco ainda em gravacao" e nao manda
     byte nenhum (o pedido nao vira historico com pedaco);
  3) o mesmo pedido de um bloco FECHADO e' enviado normalmente (a trava nao quebra o caminho bom);
  4) `_trecho_inteiro` (lado terra) — bloco inteiro passa; prefixo do mesmo bloco e' recusado como
     "cortado"; bloco com `avcC` vazio (gravado antes da 0.32.0) e' recusado com o motivo do SPS/PPS.
"""
from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
_EXE = ".exe" if os.name == "nt" else ""
FFMPEG = RAIZ / "tools" / "ffmpeg" / f"ffmpeg{_EXE}"

falhas: list[str] = []


def exigir(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def _gerar_bloco(pasta: pathlib.Path, nome: str, global_header: bool) -> pathlib.Path:
    """Gera um bloco com a MESMA forma de saida do gravador (segment + movflags fragmentado)."""
    pasta.mkdir(parents=True, exist_ok=True)
    spec = ("[f=segment:segment_time=2:segment_atclocktime=1:reset_timestamps=1:strftime=1:"
            "segment_format_options=movflags=+frag_keyframe+empty_moov+default_base_moof]")
    com = [str(FFMPEG), "-hide_banner", "-loglevel", "error", "-f", "lavfi",
           "-i", "testsrc=size=320x180:rate=30", "-t", "3", "-pix_fmt", "yuv420p",
           "-c:v", "libx264", "-preset", "ultrafast", "-g", "30"]
    if global_header:
        com += ["-flags", "+global_header"]
    # dentro do `tee` os `:` separam opcao — o caminho do Windows precisa sair escapado (como o app faz)
    destino = str(pasta / nome).replace("\\", "/").replace(":", "\\:")
    com += ["-f", "tee", "-map", "0:v", f"{spec}{destino}"]
    subprocess.run(com, capture_output=True, text=True, timeout=180)
    achados = sorted(pasta.glob("bloco-*.mp4"))
    return achados[-1] if achados else pasta / nome


def main() -> int:
    base = pathlib.Path(tempfile.mkdtemp(prefix="trecho-cortado-"))
    os.environ["LECSOR_HD_DIR"] = str(base)
    os.environ["LECSOR_SEM_AMBIENTE"] = "1"
    sys.path.insert(0, str(GROUND))

    import gravacao_continua as g  # noqa: E402
    import api  # noqa: E402
    import agente_de_ordens as ag  # noqa: E402

    # --- 1) o bloco da hora esta' aberto; o anterior esta' fechado -------------------------------
    print("== 1) bloco_fechado")
    _gerar_bloco(base, "bloco-20261130-100000.mp4", True)
    _gerar_bloco(base, "bloco-20261130-100100.mp4", True)
    todos = g.blocos()
    mais_novo = pathlib.Path(todos[-1]["arquivo"]).name
    anterior = pathlib.Path(todos[-2]["arquivo"]).name
    exigir(g.bloco_fechado(anterior) is True, f"o bloco anterior ({anterior}) esta' fechado")
    exigir(g.bloco_fechado(mais_novo) is False, f"o bloco da hora ({mais_novo}) esta' ABERTO")

    # --- 2) e 3) o bordo nao envia bloco aberto; envia o fechado ---------------------------------
    print("\n== 2) o bordo nao manda pedaco do bloco aberto")
    chamadas: list[tuple] = []
    enviados_bytes: list[tuple] = []
    ag._http = lambda metodo, url, corpo=None, token="", timeout=40.0: (  # type: ignore[assignment]
        chamadas.append((metodo, url, corpo)) or (200, {}))
    ag._http_bytes = lambda url, dados, token="": (  # type: ignore[assignment]
        enviados_bytes.append((url, len(dados))) or (200, {"ok": True}))

    ag.atender_pedidos("http://terra", "tok", "bancada",
                       [{"id": "p-aberto", "arquivo": mais_novo}])
    exigir(not enviados_bytes, "nenhum byte foi enviado do bloco aberto")
    exigir(any("bloco+ainda+em+gravacao" in c[1] for c in chamadas),
           "o bordo respondeu 'bloco ainda em gravacao' ao terra")

    print("\n== 3) o bloco fechado continua sendo enviado")
    chamadas.clear()
    enviados_bytes.clear()
    ag.atender_pedidos("http://terra", "tok", "bancada",
                       [{"id": "p-fechado", "arquivo": anterior}])
    exigir(bool(enviados_bytes) and enviados_bytes[0][1] > 0,
           f"o bloco fechado foi enviado ({enviados_bytes[0][1] if enviados_bytes else 0} B)")

    # --- 4) o lado terra recusa o trecho cortado e o sem SPS/PPS ---------------------------------
    print("\n== 4) _trecho_inteiro (lado terra)")
    bom = _gerar_bloco(base / "bom", "bloco-20261130-110000.mp4", True)
    ok, motivo = api._trecho_inteiro(bom)
    exigir(ok, f"bloco inteiro passa ({motivo or 'ok'})")

    cortado = base / "cortado.mp4"
    dados = bom.read_bytes()
    cortado.write_bytes(dados[:int(len(dados) * 0.6)])
    ok2, motivo2 = api._trecho_inteiro(cortado)
    exigir(not ok2 and "cortado" in motivo2, f"prefixo do bloco e' recusado: {motivo2}")

    sem_sps = _gerar_bloco(base / "velho", "bloco-20261130-120000.mp4", False)
    ok3, motivo3 = api._trecho_inteiro(sem_sps)
    exigir(not ok3 and "SPS/PPS" in motivo3, f"bloco sem SPS/PPS e' recusado: {motivo3}")

    print()
    if falhas:
        print(f"FALHOU: {len(falhas)} prova(s): " + " | ".join(falhas))
        shutil.rmtree(base, ignore_errors=True)
        return 1
    print("TUDO VERDE — pedaco do bloco aberto nao vira historico e o trecho cortado e' recusado")
    shutil.rmtree(base, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
