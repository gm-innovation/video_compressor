#!/usr/bin/env python3
"""PROVA: o acervo continuo LIGADO no gravador do bordo (feature 010, F2 — 01/12/2026).

O dono decidiu (D-01): *"D-01 tem que manter o mesmo arquivo"*. Esta prova mede as DUAS pontas — e, desde
o follow-up de 01/12/2026, tambem a PSI do bloco e o FIM DA SOMBRA:

  A) O COMANDO do gravador (`comando_do_gravador` / `especificacao_do_tee`), sem ligar camera nenhuma:
     - acervo DESLIGADO (o que o produto publica na 0.42.0): bloco mp4 + `-reset_timestamps 1` + os
       `movflags` do mp4 fragmentado — NADA muda (e nada de PSI: o mp4 nao tem PAT/PMT);
     - acervo LIGADO (`LECSOR_ACERVO=1`): bloco `.ts` + `-segment_format mpegts` + `-reset_timestamps 0`
       (o relogio continua) + o `-output_ts_offset` que continua o arquivo entre processos + a PSI mais
       barata (`pat_period=1`, e `sdt_period=1` quando o muxer aceita a lista).

  B) O APPENDER de verdade (`anexar_fechados`), com o ffmpeg REAL gerando blocos TS com o relogio
     continuo em duas rodadas (a segunda com o offset da primeira): os blocos fechados viram UM arquivo,
     o arquivo tem a duracao somada, o relogio NAO volta e o indice aponta os dois trechos. O bloco
     FECHADO sai do disco (a D-01: um arquivo, nao a sobra); `apagar=False` mantem a SOMBRA, e e' com ela
     que a bancada prova que os dois caminhos servem o MESMO trecho.

    python tests/test-acervo-continuo-no-bordo.py
"""
from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))
for _c in (RAIZ / "tools" / "ffmpeg" / "ffprobe.exe", RAIZ / "tools" / "ffmpeg" / "ffprobe"):
    if _c.exists():
        os.environ.setdefault("LECSOR_FFPROBE", str(_c))
        break

falhas: list[str] = []
PASTA = pathlib.Path(tempfile.mkdtemp(prefix="acervo-bordo-"))
os.environ["LECSOR_SEM_AMBIENTE"] = "1"
os.environ["LECSOR_HD_DIR"] = str(PASTA / "hd")
os.environ["LECSOR_HD_CAMERA"] = "radar"
os.environ["LECSOR_HD_RELAY"] = "0"
os.environ["LECSOR_BLOCO_SEGUNDOS"] = "1"
os.environ.pop("LECSOR_ACERVO", None)
os.environ["LECSOR_HD_RESERVA_MB"] = "16"

import gravacao_continua as gc  # noqa: E402
import acervo_continuo as ac  # noqa: E402


def exigir(cond, nome: str, detalhe: str = "") -> bool:
    if cond:
        print("  ok   " + nome)
        return True
    falhas.append(nome + ((" — " + detalhe) if detalhe else ""))
    print("  FALHA " + nome + ((" — " + detalhe) if detalhe else ""))
    return False


def ffmpeg() -> str:
    for c in (os.environ.get("LECSOR_FFMPEG"), str(RAIZ / "tools" / "ffmpeg" / "ffmpeg.exe"),
              str(RAIZ / "tools" / "ffmpeg" / "ffmpeg"), shutil.which("ffmpeg")):
        if c and pathlib.Path(c).exists():
            return c
    return "ffmpeg"


def ffprobe(*args) -> str:
    r = subprocess.run([os.environ.get("LECSOR_FFPROBE") or "ffprobe", "-v", "error", *args],
                       capture_output=True, text=True)
    return r.stdout or ""


def duracao(arquivo) -> float:
    try:
        return float(ffprobe("-select_streams", "v", "-show_entries", "format=duration",
                             "-of", "default=nw=1:nk=1", str(arquivo)).strip().splitlines()[0])
    except Exception:
        return -1.0


def pts(arquivo) -> list[float]:
    bruto = ffprobe("-select_streams", "v", "-show_entries", "packet=pts_time", "-of", "csv=p=0", str(arquivo))
    saida = []
    for linha in bruto.replace("\r", "").split("\n"):
        linha = linha.strip().strip(",")
        if linha and linha != "N/A":
            try:
                saida.append(float(linha))
            except ValueError:
                pass
    return saida


def resolucoes(arquivo) -> list[tuple]:
    bruto = ffprobe("-select_streams", "v", "-show_entries", "frame=width,height", "-of", "csv=p=0", str(arquivo))
    vistas = []
    for linha in bruto.replace("\r", "").split("\n"):
        linha = linha.strip().rstrip(",")
        if linha and linha != "N/A":
            par = tuple(linha.split(",")[:2])
            if par not in vistas:
                vistas.append(par)
    return vistas


def rodada(destino: pathlib.Path, tamanho: str, segundos: float, offset: str) -> pathlib.Path:
    """UM bloco TS com o MESMO relogio que o gravador usa com o acervo ligado.

    Um processo = um trecho (e' o RESTART do gravador que a prova precisa medir: o segundo processo
    continua o relogio com o `-output_ts_offset`). O nome vem do chamador — o nome do bloco e' o
    relogio e, na escala de 1 s do teste, deixar o ffmpeg nomear faria as rodadas colidirem.
    """
    destino.parent.mkdir(parents=True, exist_ok=True)
    cmd = [ffmpeg(), "-hide_banner", "-y", "-f", "lavfi", "-i",
           "testsrc=size=%s:rate=30" % tamanho, "-t", "%.2f" % segundos,
           "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-g", "30", "-an",
           "-output_ts_offset", offset, "-f", "mpegts", str(destino)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg falhou: " + (r.stderr or "")[-600:])
    return destino


def main() -> int:
    hd = pathlib.Path(os.environ["LECSOR_HD_DIR"])
    hd.mkdir(parents=True, exist_ok=True)

    print("=== A) o COMANDO do gravador: desligado (0.42.0) contra ligado (o acervo) ===")
    desligado = gc.comando_do_gravador()
    exigir("bloco-%Y%m%d-%H%M%S.mp4" in desligado[-1], "desligado: bloco mp4 (o produto de hoje)")
    exigir("-reset_timestamps" in desligado and desligado[desligado.index("-reset_timestamps") + 1] == "1",
           "desligado: `-reset_timestamps 1` (nada muda)")
    exigir(any("movflags=+frag_keyframe" in str(a) for a in desligado),
           "desligado: os movflags do mp4 fragmentado")
    exigir("-output_ts_offset" not in desligado, "desligado: sem offset de relogio")
    exigir(not any("pat_period" in str(a) for a in desligado),
           "desligado: nada de PSI no mp4 (a opcao e' do muxer mpegts)")

    os.environ["LECSOR_ACERVO"] = "1"
    ligado = gc.comando_do_gravador()
    exigir("bloco-%Y%m%d-%H%M%S.ts" in ligado[-1], "ligado: bloco .ts")
    exigir(ligado[ligado.index("-reset_timestamps") + 1] == "0", "ligado: `-reset_timestamps 0` (o relogio continua)")
    exigir(ligado[ligado.index("-segment_format") + 1] == "mpegts", "ligado: `-segment_format mpegts`")
    exigir("-output_ts_offset" in ligado, "ligado: o `-output_ts_offset` (o arquivo continua entre processos)")
    exigir(not any(a == "-flags" for a in ligado), "ligado: sem `+global_header` (no TS o SPS/PPS vai no fluxo)")
    # A PSI DO BLOCO (follow-up 01/12/2026): medido na bancada (testsrc2, 800 kbps, 30 s), a PAT/PMT de
    # 0,1 s para 1 s devolve 27,1 dos 28,6 kbps que a PSI custa; a SDT so' 1,5. Sem o rele' a lista de
    # pares cabe inteira e o comando leva as duas.
    exigir("-segment_format_options" in ligado
           and ligado[ligado.index("-segment_format_options") + 1] == gc.PSI_DO_TS_COMPLETA,
           "ligado: a PSI mais barata no bloco (`%s`)" % gc.PSI_DO_TS_COMPLETA)
    # COM O RELE' o muxer vira `tee`, e dentro do `tee` o `:` separa opcao (nao ha' escape p/ o valor):
    # cabe UM par — medido (`Unknown option 'sdt_period'`), e e' o `pat_period` que devolve quase tudo.
    os.environ["LECSOR_HD_RELAY"] = "1"
    com_rele = gc.comando_do_gravador()
    spec = str(com_rele[-1])          # o spec do tee e' o ULTIMO argumento do comando
    exigir(com_rele[com_rele.index("-f", com_rele.index("-an")) + 1] == "tee",
           "com o rele': o muxer do comando e' o `tee` (um encode, dois destinos)")
    exigir("segment_format_options=pat_period=1" in spec.split("|")[0],
           "com o rele': o `pat_period=1` entra no spec do tee (o bloco continua TS)")
    exigir("sdt_period" not in spec.split("|")[0],
           "com o rele': e SO' um par (no tee o segundo viraria opcao do muxer externo)")
    os.environ["LECSOR_HD_RELAY"] = "0"

    print("\n=== B) o appender de verdade: tres processos viram UM arquivo ===")
    os.environ["LECSOR_BLOCO_SEGUNDOS"] = "1"
    b1 = rodada(hd / "bloco-20261201-100000.ts", "1280x720", 2.2, "0")
    dur1 = ac.duracao_segundos(b1)
    exigir(1.5 < dur1 < 3.0, "a 1a rodada deixou um bloco medivel (%.2f s)" % dur1)
    # a 2a rodada CONTINUA o relogio (o `-output_ts_offset`) e MUDA a resolucao
    b2 = rodada(hd / "bloco-20261201-100002.ts", "640x360", 2.2, "%.3f" % dur1)
    dur2 = ac.duracao_segundos(b2)
    # a 3a e' o bloco que o ffmpeg AINDA estaria escrevendo (o mais novo) — tem de ficar de fora
    rodada(hd / "bloco-20261201-100004.ts", "640x360", 1.0, "%.3f" % (dur1 + dur2))

    todos = sorted(hd.glob("bloco-*.ts"))
    mais_novo = todos[-1].name
    exigir(len(todos) == 3, "tres blocos no HD (dois fechados + o que ainda grava)")
    orig = (hd / b1.name).read_bytes()   # ANTES do anexo: com o flip o bloco sai do disco
    anexados = gc.anexar_fechados()
    exigir(len(anexados) == len(todos) - 1,
           "anexar_fechados() anexou %d de %d bloco(s) fechado(s)" % (len(anexados), len(todos) - 1))
    exigir(not any(str(it.get("bloco") or "") == mais_novo for it in anexados),
           "o bloco MAIS NOVO (o que o ffmpeg ainda escreve) ficou de fora")

    arq = ac.caminho(hd, "radar")
    exigir(arq.exists(), "o arquivo unico existe na pasta do bordo")
    itens = ac.ler_indice(hd, "radar")
    exigir(len(itens) >= 2, "o indice tem %d trecho(s)" % len(itens))
    # A D-01 (o fim da sombra): o bloco FECHADO sai do disco — o que fica e' UM arquivo, nao a sobra.
    restam = sorted(p.name for p in hd.glob("bloco-*.ts"))
    exigir(restam == [mais_novo],
           "os blocos FECHADOS sairam do disco (a D-01: um arquivo); o que o ffmpeg escreve continua: %s" % restam)
    d = duracao(arq)
    exigir(abs(d - sum(i["segundos"] for i in itens)) < 0.6, "a duracao do acervo e' a soma dos trechos (%.2f s)" % d)
    p = pts(arq)
    exigir(bool(p) and p == sorted(p), "no arquivo do bordo o relogio NAO volta (%d pacotes)" % len(p))
    res = resolucoes(arq)
    exigir(len(res) >= 2 and res[0] != res[-1], "a resolucao mudou DENTRO do mesmo arquivo: %s" % res)
    exigir(float(ac.offset_ts(hd, "radar")) > 0, "o estado guarda o relogio (%s) p/ o proximo processo"
           % ac.offset_ts(hd, "radar"))

    print("\n=== B2) a SOMBRA (o caminho antigo) ainda existe: `apagar=False` deixa o bloco ===")
    b3 = hd / "bloco-20261201-100004.ts"      # o que era o "mais novo" e agora fechou
    b4 = rodada(hd / "bloco-20261201-100006.ts", "640x360", 1.0, "%.3f" % (dur1 + dur2 + 1.0))
    quantos_antes = len(ac.ler_indice(hd, "radar"))
    sombra = gc.anexar_fechados(apagar=False)
    exigir(any(str(it.get("bloco") or "") == b3.name for it in sombra),
           "com `apagar=False` o appender anexou o bloco que fechou (%s)" % b3.name)
    exigir(b3.exists() and b4.exists(),
           "e o bloco anexado FICOU no disco (a sombra: o dobro de disco era o custo da convivencia)")
    exigir(len(ac.ler_indice(hd, "radar")) > quantos_antes, "e o indice cresceu (o trecho entrou no arquivo)")

    print("\n=== C) o anel do acervo e' pela FRENTE ===")
    antes = arq.stat().st_size
    r = gc.manter_anel()
    exigir(isinstance(r, list), "manter_anel() com o acervo respondeu sem estourar")
    exigir(arq.exists() and arq.stat().st_size <= antes, "o arquivo do acervo segue tocavel depois do anel")

    print("\n=== E) com o bloco fora do disco, o trecho vem do ACERVO ===")
    # o que o cliente pede tem de continuar atendido mesmo depois que o bloco saiu do disco
    for p in list(hd.glob("bloco-*.ts")):
        p.unlink()
    exigir(not list(hd.glob("bloco-*.ts")), "nenhum bloco no disco")
    bs = gc.blocos()
    nomes = {b["arquivo"] for b in bs}
    exigir(b1.name in nomes and b2.name in nomes,
           "o catalogo continua vendo os trechos pelo indice do acervo (%d)" % len(bs))
    exigir(gc.bloco_fechado(b1.name), "o trecho que entrou no acervo esta' FECHADO")
    pedaco = gc.pedaco_do_acervo(b1.name)
    exigir(pedaco == orig,
           "o pedaco do acervo e' BYTE A BYTE o bloco que entrou nele (%s B)" % (len(pedaco) if pedaco else 0))
    exigir(gc.pedaco_do_acervo("bloco-20261201-999999.ts") is None,
           "nome que nao esta' no indice nao vira pedaco")

    print("\n=== D) desligado, o produto da 0.42.0 nao mudou ===")
    os.environ.pop("LECSOR_ACERVO", None)
    exigir(gc.anexar_fechados() == [], "com o acervo desligado, o appender nao faz nada")
    exigir("bloco-%Y%m%d-%H%M%S.mp4" in gc.comando_do_gravador()[-1], "e o comando volta ao mp4 de hoje")

    if falhas:
        print("\nRESULTADO: %d falha(s):" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("\nRESULTADO: tudo passou — o acervo ligado no bordo gera UM arquivo (o relogio continua, a "
          "resolucao troca dentro dele, o indice aponta os trechos, o bloco fechado sai do disco) e, "
          "desligado, o produto de hoje fica exatamente como estava.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
