#!/usr/bin/env python3
"""Ingestao de video de teste: recebe um ARQUIVO enviado ou um LINK e faz o mesmo
caminho do produto — codifica (libx264/hevc), empacota em MPEG-TS e publica em SRT
no mediamtx, medindo bitrate de entrada x saida (corte) e fps.

Serve para o dono testar compressao e streaming antes das imagens reais das embarcacoes.
Nenhuma credencial de camera entra aqui: a fonte e arquivo local ou link publico.
"""
from __future__ import annotations
import argparse, datetime as dt, json, os, re, shutil, signal, socket, sqlite3, subprocess, sys, threading, time, unicodedata
from pathlib import Path

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
from ferramentas import caminho_banco, caminho_ffmpeg, caminho_ffprobe  # noqa: E402  (embutidos no app)
import segredo_camera  # noqa: E402  (segredo da camera de rede: vive SO' no PC de captura)
import processos  # noqa: E402  (identidade de processo: um pid sozinho NAO e' identidade)
import os as _os, sys as _sys  # noqa: E402  (a pasta do ground no caminho — ver ground/sem_janela.py)
if _os.path.dirname(_os.path.abspath(__file__)) not in _sys.path:
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import sem_janela  # noqa: E402  (nenhuma janela de console no Windows; ver ground/sem_janela.py)


RAIZ = Path(__file__).resolve().parent.parent
BANCO = caminho_banco()
ENVIOS = RAIZ / "ground" / "envios"
LOG_DIR = RAIZ / "ground" / "envios" / "log"
# BUG-20261215-EXPA (15/12/2026): o vivo publica SEMPRE no mediamtx local. O destino terra e trabalho do
# repasse.py, disparado pelo runOnReady do mediamtx - por isso o alvo do vivo e INVARIANTE, nao um
# default que o chamador pode sobrescrever. Ver _comando.
MEDIAMTX_SRT_HOST = "127.0.0.1"
MEDIAMTX_SRT_PORT = 8890
# Enderecos que contam como "esta maquina": o vivo fala com o mediamtx local, nunca com o terra.
_HOSTS_LOCAIS = ("127.0.0.1", "localhost", "::1", MEDIAMTX_SRT_HOST)

def agora() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")

def conexao():
    c = sqlite3.connect(BANCO, timeout=30)
    c.row_factory = sqlite3.Row
    try:
        c.execute("PRAGMA journal_mode=WAL")     # leitura e escrita ao mesmo tempo, sem travar a API
        c.execute("PRAGMA busy_timeout=30000")
    except Exception:
        pass
    return c

def garantir_schema():
    """Aplica o schema de `ingestoes` e as colunas novas (idempotente).

    A coluna que faltar e' acrescentada aqui — e se o `ALTER` falhar por outro motivo (banco travado,
    sem permissao, arquivo somente-leitura) a falha e' DECLARADA, nunca engolida: engolir deixava o
    banco no schema velho e o defeito aparecia longe daqui (medido no PC de bordo em 30/11/2026).
    """
    sql = (RAIZ / "db" / "schema-ingestao.sql").read_text(encoding="utf-8")
    with conexao() as c:
        c.executescript(sql)
        # colunas novas em banco que ja existia (CREATE TABLE IF NOT EXISTS nao altera tabela pronta)
        colunas = {r["name"] for r in c.execute("PRAGMA table_info(ingestoes)")}
        for coluna, tipo in (("srt_host", "TEXT"), ("declarado_em", "TEXT"),
                             ("declarado_por", "TEXT"), ("recebido_em", "TEXT"),
                             # hora de criacao do processo (epoch): e' o que permite provar, antes de
                             # matar, que o pid da linha ainda e' o ffmpeg DESTA ingestao (dono, 27/11/2026)
                             ("pid_criado_em", "REAL")):
            if coluna in colunas:
                continue          # ja' existe: nao e' erro, e' o caso normal
            try:
                c.execute(f"ALTER TABLE ingestoes ADD COLUMN {coluna} {tipo}")
            except sqlite3.OperationalError as e:
                raise RuntimeError(f"nao consegui migrar a coluna {coluna} de ingestoes: {e}") from e


_schema_ok = False

def _migrar_uma_vez():
    """A migracao do banco tem de rodar em TODO caminho que usa a tabela — nao em dois deles.

    DEFEITO DE CAMPO (medido no PC de captura do dono, 30/11/2026, depois de 2 dias gravando): a 0.30.0
    passou a ler a coluna `pid_criado_em`, mas `garantir_schema()` era chamado apenas em `iniciar()` e
    `listar()` — nunca no caminho `ligar_camera -> ao_vivo`, que e' o UNICO que o computador de bordo
    usa. Num banco criado por uma versao anterior o primeiro pedido do cliente estourava com
    `sqlite3.OperationalError: no such column: pid_criado_em` (42.958x no `api-erro.log` do PC real) e o
    handler da API morria sem responder — a tela do agente recebia `RemoteDisconnected` e a camera nunca
    subia ("a maquina de captura nao concluiu o pedido (sem resposta)").

    Aqui a migracao roda uma vez por processo, no primeiro uso — e os dois pontos antigos continuam
    valendo (a funcao e' idempotente).
    """
    global _schema_ok
    if _schema_ok:
        return
    garantir_schema()
    _schema_ok = True

def hw() -> str:
    gpu = "sem nvidia-smi"
    try:
        gpu = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=30).stdout.strip() or gpu
    except Exception:
        pass
    try:
        v = subprocess.run([caminho_ffmpeg(), "-version"], capture_output=True, text=True, timeout=30).stdout.splitlines()[0]
        v = v.split(" Copyright")[0]
    except Exception:
        v = "ffmpeg"
    return f"{gpu} | {v}"

# Link de PAGINA (YouTube, Vimeo...) nao e o video: o ffmpeg nao abre. Resolvemos pelo yt-dlp.
MEDIA_RE = re.compile(r"\.(mp4|mkv|mov|webm|m4v|m3u8|mpd|ts|mts|avi|flv|wmv|mpg|mpeg)(\?|$)", re.I)
CDN_RE = re.compile(r"(googlevideo\.com|vimeocdn\.com|cloudfront\.net|akamai|backblazeb2\.com|blob\.core\.windows\.net)", re.I)


def _yt_dlp() -> str | None:
    achado = shutil.which("yt-dlp")
    if achado:
        return achado
    for c in (Path.home() / ".local" / "bin" / "yt-dlp.exe", Path.home() / ".local" / "bin" / "yt-dlp"):
        if c.exists():
            return str(c)
    return None


def resolver_link(url: str, timeout: int = 240) -> tuple[str, str | None, str]:
    """Devolve (url_do_video, url_do_audio_ou_None, titulo). Link direto de midia passa como esta."""
    if MEDIA_RE.search(url) or CDN_RE.search(url):
        return url, None, ""
    exe = _yt_dlp()
    if not exe:
        raise RuntimeError("esse link e de uma PAGINA (YouTube, Vimeo...), nao do video: o ffmpeg nao abre. "
                           "Use um link direto (.mp4/.m3u8) ou instale o yt-dlp no servidor de captura.")
    r = subprocess.run([exe, "--no-warnings", "--no-playlist",
                        "-f", "bv*[height<=1080]+ba/b[height<=1080]/bv*+ba/b", "-g", url],
                       capture_output=True, text=True, timeout=timeout)
    urls = [l for l in (r.stdout or "").strip().splitlines() if l.startswith("http")]
    if not urls:
        ultimo = ((r.stderr or "").strip().splitlines() or ["o site nao devolveu video"])[-1][:200]
        raise RuntimeError("nao consegui resolver o link: " + ultimo)
    titulo = ""
    try:
        t2 = subprocess.run([exe, "--no-warnings", "--no-playlist", "--print", "title", url],
                            capture_output=True, text=True, timeout=90)
        titulo = (t2.stdout or "").strip().splitlines()[0] if (t2.stdout or "").strip() else ""
    except Exception:
        titulo = ""
    return urls[0], (urls[1] if len(urls) > 1 else None), titulo


def sonda(fonte: str) -> dict:
    """Resolucao, fps e bitrate de entrada (o quanto o video original pesa)."""
    try:
        r = subprocess.run([caminho_ffprobe(), "-v", "error", "-select_streams", "v:0",
                            "-show_entries", "stream=width,height,r_frame_rate,bit_rate,codec_name",
                            "-show_entries", "format=bit_rate,duration,format_name,size",
                            "-of", "json", fonte], capture_output=True, text=True, timeout=45)
        d = json.loads(r.stdout or "{}")
    except Exception as e:
        return {"erro": str(e)}
    st = (d.get("streams") or [{}])[0]
    fm = d.get("format") or {}
    taxa = st.get("r_frame_rate") or "0/1"
    try:
        num, den = taxa.split("/"); fps = round(int(num) / max(1, int(den)), 2)
    except Exception:
        fps = None
    kbps = None
    # bit_rate do ffprobe em fluxo remoto (DASH/AV1 do YouTube) vem errado: o honesto e tamanho/duracao
    try:
        tam, dur = int(fm.get("size") or 0), float(fm.get("duration") or 0)
        if tam > 0 and dur > 0:
            kbps = round(tam * 8 / dur / 1000, 1)
    except Exception:
        kbps = None
    if not kbps:
        for v in (st.get("bit_rate"), fm.get("bit_rate")):
            try:
                kbps = round(int(v) / 1000, 1); break
            except Exception:
                continue
    return {"resolucao": f"{st.get('width')}x{st.get('height')}" if st.get("width") else "",
            "fps": fps, "bitrate_kbps": kbps, "codec_entrada": st.get("codec_name", ""),
            "duracao_s": round(float(fm.get("duration") or 0), 2) if fm.get("duration") else None}

# Ajuste do encoder que VAI PARA A REDE. Fica num lugar so' porque a MEDICAO de qualidade tem que
# medir exatamente este ajuste — antes a medicao usava um comando proprio que nao batia com o do ar.
# `ultrafast` desliga o CABAC e o x264 cai para o perfil **Baseline** (medido no fluxo dos dois
# envios do PC de captura): no mesmo bitrate isso entrega menos qualidade. `veryfast` mantem o CABAC
# (perfil High) com latencia igual, porque `zerolatency` ja zera os quadros B.
PRESET_ENCODE = os.environ.get("LECSOR_PRESET", "veryfast").strip() or "veryfast"


# O ENCODE POR HARDWARE COM VOLTA (feature 063, dono 14/12/2026). O `h264_qsv` (QuickSync do UHD
# Graphics) e' o PADRAO porque foi o que cortou a CPU em 66% com a imagem crua; o `libx264` fica no
# MESMO pacote como FALLBACK. Duas saidas para voltar: `LECSOR_ENCODE=libx264` no ambiente do bordo
# (a "versao anterior" sem trocar o aplicativo) e a SONDA abaixo, que derruba o QSV sozinha se ele
# nao subir nesta maquina — as duas registram o motivo, nunca falham em silencio.
ENCODER_PEDIDO = (os.environ.get("LECSOR_ENCODE") or "h264_qsv").strip().lower()
_qsv_ok: bool | None = None        # None = ainda nao sondado

# 074 (dono, 28/12/2026 — MEDIDO no bordo `DESKTOP-78DSH57`): TIMEOUT DA SONDA NAO E' "QuickSync
# INDISPONIVEL". Na subida do app, sob carga, a sonda do `h264_qsv` estourou timeout UMA vez; o resultado
# ficou cacheado pelo processo inteiro (sem retry), o teto caiu para o do software (2) e o bordo passou a
# RECUSAR envio — a Cam1 foi recusada com Radar e Cam2 no ar e a CPU foi a 100% por software. Rodando a
# MESMA sonda a mao (28/12, 10:41) ela passa em 890 ms (720p em 857 ms), driver Intel UHD 31.0.101.2140:
# o hardware estava bom — quem falhou foi a sonda. Agora: RETRY com espera, RE-SONDA antes de recusar envio
# por teto, e so' declara indisponivel com erro REAL e REPETIDO, nomeado no log.
SONDAGENS_DA_SONDA = max(1, int(os.environ.get("LECSOR_SONDAGENS_QSV") or 3))
ESPERAS_DA_SONDA = tuple(float(x) for x in (os.environ.get("LECSOR_ESPERAS_DA_SONDA") or "0.5,1.5").split(","))
# espera (s) entre as tentativas da sonda (`LECSOR_ESPERAS_DA_SONDA` encurta na prova)
SONDA_TIMEOUT_S = max(5, int(os.environ.get("LECSOR_SONDA_TIMEOUT") or 30))
_qsv_motivo: str = ""              # por que o software esta' no lugar do hardware (nomeado)
_qsv_ultimo_erro: str = ""
_qsv_sondagens: int = 0            # quantas tentativas de sonda ja' rodaram
_qsv_quando: float = 0.0

# O ORCAMENTO DE CARGA DO BORDO (feature 063, Fase 3 — o dono: *"se colocarmos mais duas cameras
# gravando e transmitindo junto com o radar de oleo, provavelmente vai travar tudo"*). O numero NAO e'
# chute: MEDIDO no bordo `DESKTOP-78DSH57` (14/12/2026) com o QuickSync, 7 s de rajada por degrau e o
# gravador do Radar ja' rodando (cpu ocioso 42%) — N=1 -> 51%, N=2 -> 55%, N=4 -> **71%**, N=6 -> **94%**.
# Ou seja: o bordo aguenta **6** envios 720p30 ao vivo junto com a gravacao antes de a CPU estourar
# (~8,7% por fluxo acima dos 42% de base). Acima do teto o bordo RECUSA o envio novo com o motivo, em
# vez de derrubar o que esta' no ar — e a gravacao do HD nao entra nessa conta, entao ela nunca e'
# sacrificada. Sem o QuickSync (fallback `libx264`) a conta e' outra: o teto cai para 2, que e' o que a
# medicao da Fase 1 desta mesma rodada suporta em software. `LECSOR_MAX_ENVIOS` manda em tudo.
MAX_ENVIOS_QSV = max(1, int(os.environ.get("LECSOR_MAX_ENVIOS") or 6))
MAX_ENVIOS_SOFTWARE = max(1, int(os.environ.get("LECSOR_MAX_ENVIOS") or 2))


def max_envios() -> int:
    """O teto de envios ao vivo DESTA maquina: o medido com o QuickSync, ou o do software no fallback."""
    if os.environ.get("LECSOR_MAX_ENVIOS"):
        return max(1, int(os.environ["LECSOR_MAX_ENVIOS"]))
    return MAX_ENVIOS_QSV if _qsv_funciona() else MAX_ENVIOS_SOFTWARE


def _qsv_funciona(forcar: bool = False) -> bool:
    """O `h264_qsv` existe e encoda DE VERDADE nesta maquina? Sonda COM RETRY (074).

    Timeout NAO e' resposta: a sonda roda ate' `SONDAGENS_DA_SONDA` vezes com espera entre as tentativas, e
    so' declara o hardware INDISPONIVEL quando o erro e' REAL e REPETIDO — nomeado no log. Uma tentativa que
    passa (mesmo a ultima) vale: o defeito de 28/12 foi a primeira estourar sob carga e o "nao" ficar
    cacheado pelo processo inteiro.
    """
    global _qsv_ok, _qsv_motivo, _qsv_ultimo_erro, _qsv_sondagens, _qsv_quando
    if _qsv_ok is not None and not forcar:
        return _qsv_ok
    if ENCODER_PEDIDO != "h264_qsv":
        _qsv_ok, _qsv_motivo = False, f"LECSOR_ENCODE={ENCODER_PEDIDO!r} pediu software"
        print(f"[encode] por software: {_qsv_motivo}", flush=True)
        return False
    ultimo = ""
    for n in range(1, SONDAGENS_DA_SONDA + 1):
        _qsv_sondagens += 1
        try:
            p = subprocess.run([caminho_ffmpeg(), "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                                "-i", "testsrc=duration=0.2:size=320x240:rate=10", "-c:v", "h264_qsv",
                                "-f", "null", "-"], capture_output=True, timeout=SONDA_TIMEOUT_S)
            if p.returncode == 0:
                _qsv_ok, _qsv_motivo, _qsv_quando = True, "", time.time()
                print(f"[encode] h264_qsv OK (sonda {n}/{SONDAGENS_DA_SONDA}): uso o QuickSync (hardware)",
                      flush=True)
                return True
            ultimo = f"rc={p.returncode}: {p.stderr.decode(errors='replace')[:200].strip()}"
        except subprocess.TimeoutExpired:
            ultimo = (f"timeout de {SONDA_TIMEOUT_S}s na sonda (sob carga na subida NAO significa "
                      "QuickSync indisponivel)")
        except Exception as e:  # noqa: BLE001
            ultimo = f"{type(e).__name__}: {e}"
        print(f"[encode] sonda do h264_qsv {n}/{SONDAGENS_DA_SONDA} falhou — {ultimo}", flush=True)
        if n < SONDAGENS_DA_SONDA:
            time.sleep(ESPERAS_DA_SONDA[min(n - 1, len(ESPERAS_DA_SONDA) - 1)])
    _qsv_ok = False
    _qsv_ultimo_erro = ultimo
    _qsv_quando = time.time()
    _qsv_motivo = f"sonda do h264_qsv falhou {SONDAGENS_DA_SONDA}x seguidas: {ultimo}"
    print(f"[encode] h264_qsv INDISPONIVEL — {_qsv_motivo}: volto para libx264 (o teto de envios cai)",
          flush=True)
    return False


def resondar_antes_de_recusar() -> dict:
    """Antes de RECUSAR envio por teto, RE-SONDA o hardware (074) e devolve o estado do encode.

    Era o buraco do incidente: com o QuickSync declarado fora por causa de UMA sonda que estourou, o teto
    ficava em 2 pelo resto do processo e o envio era recusado sem segunda chance.
    """
    if _qsv_ok is False:
        print("[encode] recusa por teto: re-sondando o h264_qsv antes de recusar", flush=True)
        _qsv_funciona(forcar=True)
    return estado_do_encode()


def estado_do_encode(sondar: bool = False) -> dict:
    """O ENCODER VIGENTE, o motivo da queda (se houver) e o TETO vigente — o que a tela tem de declarar.

    Pedido do dono (28/12/2026): *"a tela do bordo e a recusa por teto declaram encoder vigente (QuickSync
    ou software), motivo da queda se houver, e teto vigente. 'Teto de 2' nunca aparece sem explicacao."*

    NAO dispara sonda por padrao: quem chama e' a tela (`/api/bordo`) e ela nao pode esperar 30 s de sonda.
    """
    if sondar and _qsv_ok is None:
        _qsv_funciona()
    medido = _qsv_ok is not None
    qsv = bool(_qsv_ok)
    if os.environ.get("LECSOR_MAX_ENVIOS"):
        teto = max(1, int(os.environ["LECSOR_MAX_ENVIOS"]))
    else:
        teto = MAX_ENVIOS_QSV if qsv else MAX_ENVIOS_SOFTWARE
    return {"encoder": "h264_qsv" if qsv else "libx264", "medido": medido,
            "encoder_nome": "QuickSync (hardware)" if qsv else "software (libx264)",
            "hardware": bool(qsv), "encoder_pedido": ENCODER_PEDIDO,
            "teto": teto, "teto_hardware": MAX_ENVIOS_QSV, "teto_software": MAX_ENVIOS_SOFTWARE,
            "motivo": _qsv_motivo or "", "ultimo_erro": _qsv_ultimo_erro,
            "sondagens": _qsv_sondagens, "quando": _qsv_quando,
            "texto": ("encoder vigente: " + ("QuickSync (hardware)" if qsv else "software (libx264)")
                      + ("" if medido else " (sonda ainda nao rodou nesta subida)")
                      + f" — teto de {teto} envio(s) ao vivo ao mesmo tempo"
                      + ("" if qsv else f" · motivo da queda: {_qsv_motivo or 'sonda ainda nao rodou'}"))}


def codec_do_envio(pedido: str = "") -> str:
    """Resolve o codec de fato: hardware (`h264_qsv`) quando da', `libx264` como fallback.

    Vazio (padrao) = automatico. Um codec explicito que nao seja pedido de hardware e' respeitado como
    veio (o `h264` continua sendo o alias do x264 de antes).
    """
    p = (pedido or "").strip().lower()
    if p in ("", "auto"):
        return "h264_qsv" if _qsv_funciona() else "libx264"
    if p in ("h264_qsv", "qsv"):
        return "h264_qsv" if _qsv_funciona() else "libx264"
    return pedido.strip()


def ajuste_encode(bitrate: str, fps: int, codec: str = "libx264") -> list[str]:
    """Argumentos de encode do fluxo que vai para a rede (e da medicao de qualidade)."""
    if codec in ("h264_qsv", "qsv"):
        # O ENCODE POR HARDWARE (feature 063, medido no bordo em 14/12/2026): QuickSync do UHD Graphics.
        # No mesmo alvo ele cortou 66% da CPU com a imagem CRUA (SSIM 0,908 contra 0,926 do x264). O
        # `-pix_fmt nv12` e' o que o QSV come (o ffmpeg converte a entrada sozinho) — NAO usamos `-vf`
        # aqui para nao brigar com o `blackdetect` do lado do envio.
        return ["-c:v", "h264_qsv", "-preset", "veryfast",
                "-b:v", bitrate, "-maxrate", bitrate, "-bufsize", "1M",
                "-r", str(fps), "-g", str(fps), "-pix_fmt", "nv12"]
    if codec in ("libx264", "h264", "x264"):
        return ["-c:v", codec, "-preset", PRESET_ENCODE, "-tune", "zerolatency",
                "-profile:v", "high", "-bf", "0",
                "-b:v", bitrate, "-maxrate", bitrate, "-bufsize", "1M",
                "-r", str(fps), "-g", str(fps), "-pix_fmt", "yuv420p"]
    # outro codec: mantem o ajuste antigo, sem preset/profile do x264
    return ["-c:v", codec, "-preset", "ultrafast", "-tune", "zerolatency",
            "-b:v", bitrate, "-maxrate", bitrate, "-bufsize", "1M",
            "-r", str(fps), "-g", str(fps), "-pix_fmt", "yuv420p"]


def _registrar_destino_recusado(fluxo_id: str, host: str, porta: int) -> None:
    """Registra o destino EXTERNO que o vivo recusou (BUG-20261215-EXPA). Vira dado da tela.

    Nunca guarda segredo: sao host:porta do destino, so. Nao levanta se o log falhar.
    """
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with (LOG_DIR / f"destino-recusado-{fluxo_id}.log").open("a", encoding="utf-8") as f:
            f.write(f"{agora()} destino {host}:{porta} RECUSADO: o vivo publica no mediamtx local "
                    f"({MEDIAMTX_SRT_HOST}:{MEDIAMTX_SRT_PORT}); o terra e do repasse\n")
    except Exception:
        pass


def _comando(fonte: str, fluxo_id: str, bitrate: str, codec: str, repetir: bool, tipo: str,
             srt_host: str, srt_port: int, audio: bool = False, fonte2: str | None = None,
             fps: int = 30, arquivo_saida: str | None = None, copiar: bool = False,
             dispositivo: str | None = None, resolucao: str = "1920x1080",
             camera_id: str | None = None, sidecar_preto: str | None = None) -> list[str]:
    # BUG-20261215-EXPA: o alvo do vivo e' o mediamtx LOCAL. Um `srt_host` que nao seja ENDERECO DESTA
    # MAQUINA (o registro antigo gravou o IP do terra) e' RECUSADO: fica registrado e o alvo e' forcado
    # para o mediamtx local. Sem isto o vivo nasce apontado para o terra, a path cam-... nunca nasce no
    # mediamtx local e o repasse (que o mediamtx dispara por runOnReady) nunca e' chamado.
    if str(srt_host) not in _HOSTS_LOCAIS:
        if str(srt_host or "").strip():
            _registrar_destino_recusado(fluxo_id, str(srt_host), int(srt_port))
        srt_host, srt_port = MEDIAMTX_SRT_HOST, MEDIAMTX_SRT_PORT
    destino = (f"srt://{srt_host}:{srt_port}"
               f"?mode=caller&latency=200&pkt_size=1316&streamid=publish:{fluxo_id}")
    cmd = [caminho_ffmpeg(), "-hide_banner", "-nostdin", "-loglevel", "warning"]
    if tipo in ("camera", "sintetica", "radar", "rede"):
        if tipo == "sintetica":
            # O GERADOR sintetico (testsrc2) NAO e' fonte de tempo real: sem `-re` ele produz o mais
            # rapido que a maquina consegue. Medido em 23/11/2026 pelo smoke: 238 quadros em 0,38 s de
            # relogio (a entrega ia a ~630 q/s, o mediamtx enchia o buffer e a latencia do caminho virava
            # NUMERO NEGATIVO). A webcam ja' entrega no tempo real; o gerador precisa ser mandado.
            cmd += ["-re"]
        # FONTE VIVA: a webcam (ou o gerador) entrega no tempo real — nada de laço,
        # o envio e' CONTINUO, igual a operacao. Sem -t: so para quando o dono mandar parar.
        # RADAR entra aqui desde a Fase 3 (17/11/2026): os quadros do radar chegam por `pipe:0`,
        # gerados pelo `radar_drq.quadros_ao_vivo` — mesma cadeia (SRT -> mediamtx -> lado terra).
        # REDE (25/11/2026): camera IP/RTSP cadastrada NO BORDO; a credencial sai do arquivo local.
        cmd += _args_fonte_viva(tipo, dispositivo, resolucao, fps, camera_id)
    else:
        cmd += ["-re"]
        if tipo == "arquivo" and repetir:
            cmd += ["-stream_loop", "-1"]
        cmd += ["-i", fonte]
    if fonte2 and audio:   # yt-dlp entrega video e audio em enderecos separados: junta os dois
        cmd += ["-i", fonte2, "-map", "0:v:0", "-map", "1:a:0?"]
    if copiar:
        # arquivo JA comprimido que vai direto para o ar: sem re-codificar (nao gastar banda a toa)
        cmd += ["-c:v", "copy"]
    else:
        cmd += ajuste_encode(bitrate, fps, codec)   # 30 fps: menos de 30 fica ruim, 60 gasta banda
    if sidecar_preto and not copiar:
        # A CAMERA QUE "DORME" (feature 023, dono 04/12/2026). Depois de muito tempo ociosa a camera
        # passa a entregar um quadro PRETO — e o vigia de hoje (que so' olha BYTES) NAO ve, porque o
        # preto continua gerando bytes. Medido (sonda 032, 04/12/2026): quadro preto = 52.264 B/5 s
        # (~83 kbps) CONTINUOS, contra 697.480 B/5 s de um quadro normal — o `SEM_BYTES_S=30` nunca
        # dispara. Aqui o `blackdetect` anota o inicio do preto num arquivo LATERAL (o `metadata=print`
        # escreve mesmo com o `-loglevel warning` de hoje); quem le e REABRE a camera e' o vigia do
        # remetente (`enviar_para_vps.py`) — o "desliga e liga a energia" feito em software.
        # O caminho vai RELATIVO ao RAIZ (o Popen roda com `cwd=RAIZ`): o `:` de `C:\` NAO pode entrar
        # no valor do filtro — medido em 04/12/2026, ele e' o separador de opcoes e o arquivo nao sai.
        rel = os.path.relpath(sidecar_preto, RAIZ).replace(os.sep, "/")
        cmd += ["-vf", f"blackdetect=d=2:pic_th=0.98,metadata=print:file={rel}"]
    # Audio do clipe de teste pesa mais que o video comprimido (MP2 padrao ~224 kbps): por padrao
    # vai sem audio, para o numero medido ser o do video; quem quiser mantem a 48 kbps mono.
    if copiar:
        cmd += ["-c:a", "copy"]        # arquivo comprimido: audio vai como esta (se houver)
    elif audio:
        cmd += ["-c:a", "aac", "-b:a", "48k", "-ac", "1"]
    else:
        cmd += ["-an"]
    cmd += ["-f", "mpegts", "-progress", "pipe:1", "-nostats", destino]
    if arquivo_saida:
        # guarda o MESMO encode em arquivo (sem recodificar) para o dono baixar e comparar
        cmd += ["-c", "copy", "-f", "mpegts", arquivo_saida]
    return cmd

def alvo_automatico(entrada_kbps: float | None, fator: float = 0.5, piso: int = 250, teto: int = 8000) -> str:
    """Alvo de encode para COMPRIMIR de verdade: fracao do que o video de entrada gasta.
    Clipe leve (0,75 Mbps) recebe alvo abaixo dele; video de camera (8-15 Mbps) cai bem mais."""
    if not entrada_kbps:
        return "1200k"
    return f"{max(piso, min(teto, round(entrada_kbps * fator / 50.0) * 50))}k"

def quadro_preto(caminho: str | None, segundos: float = 2.0) -> bool:
    """A camera esta' entregando um quadro PRETO agora? (feature 023, dono 04/12/2026)

    Le o arquivo LATERAL que o `blackdetect`+`metadata=print` escreve (ver `_comando`). Regra: o
    ULTIMO evento e' um `black_start` SEM `black_end` depois => o preto esta' de pe'; e so' conta se o
    arquivo nao muda ha' `segundos` — um piscar de < 2 s nao pode reabrir a camera. E' o que o
    `enviar_para_vps.py` (o vigia do remetente) consulta para reabrir a camera "dormindo".
    """
    if not caminho:
        return False
    p = Path(caminho)
    try:
        if not p.exists() or time.time() - p.stat().st_mtime < segundos:
            return False
        ultimo = ""
        with p.open("r", encoding="utf-8", errors="replace") as f:
            for linha in f:
                if linha.startswith("lavfi.black_start"):
                    ultimo = "start"
                elif linha.startswith("lavfi.black_end"):
                    ultimo = "end"
        return ultimo == "start"
    except OSError:
        return False


def _alimentar_radar(proc, caminho: str, modo: str, taxa: str, fps: int, fluxo_id: str) -> None:
    """Empurra os quadros do radar no `pipe:0` do ffmpeg, sem parar (Fase 3, 17/11/2026).

    O radar nao e' um dispositivo que o ffmpeg abre: quem le o sinal e desenha a imagem e' o Python
    (`radar_drq.gerador_da_fonte`, que escolhe entre o arquivo `.drq` e o radar por TCP), que devolve
    um quadro cru por vez. Aqui esses quadros vao para o stdin do ffmpeg — a partir dai e' a MESMA
    cadeia da camera (encode -> SRT -> mediamtx -> terra).

    Para sozinho e calado quando o ffmpeg fecha (envio parado pelo dono): `BrokenPipeError` nao e'
    erro do radar, e' o fim normal do fluxo — quem cuida do estado e' o `_bombear`.
    """
    import radar_drq
    quadros = 0
    try:
        for px, _info in radar_drq.gerador_da_fonte(caminho, modo, taxa, fps, repetir=True):
            proc.stdin.write(px)
            quadros += 1
    except (BrokenPipeError, OSError):
        pass
    except Exception as e:
        print(f"[radar] {fluxo_id}: o desenho parou ({type(e).__name__}: {e})", flush=True)
    finally:
        try:
            proc.stdin.close()
        except Exception:
            pass
        print(f"[radar] {fluxo_id}: {quadros} quadro(s) enviados ao ffmpeg ({modo}/{taxa})", flush=True)


def iniciar(fonte: str, *, rotulo: str, fluxo_id: str | None = None, bitrate: str = "auto",
            codec: str = "", repetir: bool = True, tipo: str | None = None, audio: bool = False,
            embarcacao_id: str = "psv-exemplo", srt_host: str = "127.0.0.1", srt_port: int = 8890,
            registrar_camera: bool = True, abrir_log: bool = True, fps: int = 30,
            guardar_arquivo: bool = False, copiar: bool = False,
            dispositivo: str | None = None, resolucao: str = "1920x1080",
            radar_modo: str = "ppi", radar_taxa: str = "30fps",
            camera_id: str | None = None) -> dict:
    """Sobe a ingestao. Devolve o registro (com id) para a tela acompanhar.

    `camera_id` existe para a camera de REDE: e' o id do CADASTRO (o nome do arquivo do segredo local),
    que nao e' sempre igual ao `fluxo_id`.
    """
    _migrar_uma_vez()
    ENVIOS.mkdir(parents=True, exist_ok=True); LOG_DIR.mkdir(parents=True, exist_ok=True)
    if tipo is None:
        tipo = "arquivo" if re.match(r"^[a-zA-Z]:[\\/]|^/|^\.{1,2}[\\/]", fonte) or Path(fonte).exists() else "url"
    if tipo == "radar" and str(fonte).lower().startswith("tcp://"):
        pass                                    # radar AO VIVO pela rede: nao ha arquivo para resolver
    elif tipo in ("arquivo", "radar"):
        p = Path(fonte)
        if not p.exists():
            return {"erro": f"arquivo nao encontrado: {fonte}"}
        fonte = str(p.resolve())
    base_nome = unicodedata.normalize("NFKD", (rotulo or Path(fonte).stem).lower())
    base_nome = "".join(ch for ch in base_nome if not unicodedata.combining(ch))
    slug = re.sub(r"[^a-z0-9]+", "-", base_nome).strip("-")[:38] or "envio"
    fluxo_id = fluxo_id or f"envio-{slug}"
    fluxo_id = re.sub(r"[^a-zA-Z0-9_\-]", "-", fluxo_id)
    camera_id = camera_id or fluxo_id
    fonte2 = None
    origem_pagina = ""
    if tipo == "url" and not MEDIA_RE.search(fonte) and not CDN_RE.search(fonte):
        direto, fonte2, titulo = resolver_link(fonte)
        origem_pagina = fonte       # o que o dono colou (fica na tela e no banco)
        fonte = direto              # endereco do CDN (so vai para o log)
        if titulo and (not rotulo or rotulo == "vídeo por link"):
            rotulo = titulo
    if tipo == "camera" and not (dispositivo or DISPOSITIVO_PADRAO):
        # sem dispositivo nao existe captura: recusar na borda e' melhor que subir um dshow vazio
        return {"erro": "escolha a camera na lista (nenhum dispositivo de captura foi informado)"}
    if tipo == "camera":
        # guarda o seletor unico: a coluna `fonte` e' a identidade da camera (duas cameras de
        # mesmo nome passam a ter linhas distintas e uma nao bloqueia a outra)
        dispositivo = _normalizar_dispositivo(dispositivo)
    if tipo == "rede":
        # CAMERA DE REDE (25/11/2026): o endereco vem do cadastro deste PC e a credencial do arquivo
        # LOCAL. Sem segredo configurado aqui a captura NAO sobe: recusar e dizer o que falta e' melhor
        # que tentar abrir um RTSP sem credencial e pintar "sem sinal" na tela do dono.
        dispositivo = str(dispositivo or "").strip()
        if not dispositivo:
            return {"erro": "informe o endereco da camera de rede (ip ou ip:porta/canal)"}
        if not segredo_camera.configurado(camera_id):
            return {"erro": ("camera de rede sem segredo configurado NESTA maquina: crie o arquivo "
                             f"{segredo_camera.caminho(camera_id)} com uma linha `usuario:senha` "
                             "(o segredo nunca sai do PC de captura)")}
    if tipo == "radar":
        # Fonte viva "de sinal": o radar nao tem resolucao de camera nem negociacao — a imagem e' a
        # PPI/quadro cru 1.024x1.024 do desenhador e vai para o ffmpeg por `pipe:0`. O alvo padrao e'
        # o mesmo das cameras (1500k) e muda pela tela como o das cameras (Fase 3, 17/11/2026).
        s = {"resolucao": "1024x1024", "fps": float(fps or 30), "bitrate_kbps": None,
             "dispositivo": f"radar:{radar_modo}/{radar_taxa}"}
        repetir = False
        if not bitrate or bitrate == "auto":
            bitrate = "1500k"
    elif tipo in ("camera", "sintetica", "rede"):
        # fonte viva: nao ha arquivo para sondar. A resolucao vem do pedido e o alvo e' fixo
        # (o numero medido passa a ser o do envio CONTINUO, lido do -progress do ffmpeg).
        # REDE: a camera negocia o proprio tamanho — o pedido e' so' declaracao ate' o `_sondar_publicado`.
        if tipo == "rede":
            declarado = (dispositivo or "")
        elif tipo == "camera":
            declarado = (dispositivo or DISPOSITIVO_PADRAO)
        else:
            declarado = "testsrc2"
        s = {"resolucao": _resolucao_valida(resolucao, "1920x1080" if tipo != "camera" else "1280x720"),
             "fps": float(fps or 30), "bitrate_kbps": None,
             "dispositivo": declarado}
        repetir = False
        if not bitrate or bitrate == "auto":
            bitrate = "2500k" if tipo == "sintetica" else "1500k"
    else:
        s = sonda(fonte)
        if not bitrate or bitrate == "auto":
            bitrate = alvo_automatico(s.get("bitrate_kbps"))
    # avisa quando o alvo escolhido gasta MAIS que a entrada (o clipe sai maior do que entrou)
    aviso = ""
    ent = s.get("bitrate_kbps")
    alvo_kbps = float(re.sub(r"[^0-9.]", "", bitrate) or 0) * (1 if bitrate.endswith("k") else 1000)
    if ent and alvo_kbps > ent * 1.05:
        aviso = (f"alvo {bitrate} e MAIOR que a entrada ({ent} kbps): a saida vai gastar mais banda que o video enviado. "
                 f"Para comprimir, use alvo abaixo da entrada (ex.: {alvo_automatico(ent)}) — o numero medido e o total do fluxo (video + audio + MPEG-TS).")
    arquivo_saida = str(ENVIOS / "log" / f"{fluxo_id}-{int(time.time())}.ts") if guardar_arquivo else None
    log = LOG_DIR / f"{fluxo_id}-{int(time.time())}.log"
    # o arquivo LATERAL do `blackdetect` (feature 023) fica com o MESMO nome do log, noutra extensao: o
    # vigia do remetente acha o caminho a partir da coluna `log` da linha de `ingestoes`, sem schema novo.
    sidecar_preto = str(log.with_suffix(".quadro-preto")) if tipo in ("camera", "rede") else None
    # O CODEC DE FATO (feature 063): `h264_qsv` quando o QuickSync responde, `libx264` como fallback.
    # Resolvido UMA vez aqui — vale para o comando, para o log e para a coluna `codec` do banco, entao
    # a tela sempre conta qual encoder esta' de verdade no ar.
    codec = codec_do_envio(codec)
    cmd = _comando(fonte, fluxo_id, bitrate, codec, repetir, tipo, srt_host, srt_port, audio=audio,
                   fonte2=fonte2, fps=fps, arquivo_saida=arquivo_saida, copiar=copiar,
                   dispositivo=dispositivo, resolucao=resolucao, camera_id=camera_id,
                   sidecar_preto=sidecar_preto)
    saida = open(log, "ab", buffering=0) if abrir_log else subprocess.DEVNULL
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE if tipo == "radar" else None,
                            stdout=subprocess.PIPE, stderr=saida, cwd=str(RAIZ))
    if tipo == "radar":
        # o radar NAO tem dispositivo para abrir: os quadros sao gerados e empurrados no `pipe:0`
        threading.Thread(target=_alimentar_radar,
                         args=(proc, fonte, radar_modo, radar_taxa, fps, fluxo_id), daemon=True).start()
    with conexao() as c:
        cur = c.execute("""INSERT INTO ingestoes (fluxo_id, camera_id, rotulo, fonte, tipo, repetir, codec,
              bitrate_alvo, resolucao, fps_nativo, bitrate_entrada_kbps, estado, pid, pid_criado_em, log,
              srt_host, criado_em, atualizado_em)
              VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (fluxo_id, camera_id, rotulo or slug,
             origem_pagina or (f"dshow:{dispositivo or DISPOSITIVO_PADRAO}" if tipo == "camera"
                               else f"rtsp:{dispositivo}" if tipo == "rede"
                               else f"lavfi:testsrc2:{resolucao}" if tipo == "sintetica"
                               else f"radar:{fonte}:{radar_modo}:{radar_taxa}" if tipo == "radar"
                               else fonte),
             tipo, 1 if repetir else 0, codec, bitrate,
             s.get("resolucao"), s.get("fps"), s.get("bitrate_kbps"), "iniciando", proc.pid,
             # a hora de criacao e' a IDENTIDADE: um pid sozinho nao basta (o Windows recicla numero)
             processos.criado_em(proc.pid), str(log),
             srt_host, agora(), agora()))
        ident = cur.lastrowid
        if tipo in ("camera", "sintetica", "rede"):
            # a resolucao real da webcam (ou da camera de rede) so se sabe DEPOIS que ela publica:
            # sonda o caminho uma vez
            threading.Thread(target=_sondar_publicado, args=(ident, fluxo_id), daemon=True).start()
        if registrar_camera:
            c.execute("""INSERT INTO cameras (id, embarcacao_id, rotulo, fluxo_id, local, ativo)
                         VALUES (?,?,?,?,?,1)
                         ON CONFLICT(id) DO UPDATE SET rotulo=excluded.rotulo, ativo=1, local='envio'""",
                      (camera_id, embarcacao_id, rotulo or slug, fluxo_id, "envio"))
            # o alvo escolhido no envio fica GRAVADO na camera: e' assim que duas cameras com cenas
            # diferentes passam a ter alvos diferentes (e a tela consegue comparar os dois numeros)
            if tipo in ("camera", "sintetica", "radar", "rede"):
                try:
                    c.execute("UPDATE cameras SET alvo=? WHERE id=?", (str(bitrate), camera_id))
                except sqlite3.OperationalError:
                    pass
    threading.Thread(target=_bombear, args=(ident, proc, log), daemon=True).start()
    # O envio ao vivo tambem precisa EXISTIR para o cliente. Era o furo do "o fluxo chega no lado
    # terra e o app do cliente nao mostra a camera": quem sobe o fluxo por esta tela (envio ao vivo)
    # nunca avisava o lado terra — o anuncio vivia so' no caminho do repasse. Aqui o cadastro desta
    # camera sobe junto com o envio (id/rotulo/fluxo/ativo, nunca endereco nem credencial).
    if registrar_camera:
        try:
            import repasse
            destino = f"{srt_host}:{srt_port}" if srt_host else ""
            r = repasse.publicar_cadastro({"id": camera_id, "fluxo_id": fluxo_id, "rotulo": rotulo or slug,
                                           "embarcacao_id": embarcacao_id, "ativo": 1}, destino=destino)
            recado = ("cadastro publicado no lado terra" if r.get("ok")
                      else f"o lado terra ainda NAO tem esta camera ({r.get('motivo') or r.get('erro')})")
        except Exception as e:
            recado = f"nao publiquei o cadastro no lado terra ({type(e).__name__}: {e})"
        print(f"[envios] {fluxo_id}: {recado}", flush=True)
        aviso = (aviso + " · " if aviso else "") + recado
    # A DECLARACAO do envio sobe JUNTO com o video: kbps de entrada, kbps de saida, corte %, alvo,
    # codec, resolucao e fps. E' o lado "declarado" do atestado do trecho de 1 minuto — antes esses
    # numeros so' existiam nesta maquina e o lado terra respondia "o PC de captura nao informou".
    d = _declarar_envio(ident, "entrada no ar")
    if d is not None:
        recado_envio = ("declaracao do envio publicada no lado terra" if d.get("ok")
                        else f"o lado terra ainda NAO tem o declarado deste envio ({d.get('motivo') or d.get('erro')})")
        print(f"[envios] {fluxo_id}: {recado_envio}", flush=True)
        aviso = (aviso + " · " if aviso else "") + recado_envio
    return {"id": ident, "fluxo_id": fluxo_id, "camera_id": camera_id, "pid": proc.pid,
            "comando": " ".join(cmd), "entrada": s, "alvo": bitrate, "aviso": aviso, "log": str(log),
            "pagina": origem_pagina, "fps_alvo": fps, "arquivo_saida": arquivo_saida,
            "declarado_ao_lado_terra": bool(d and d.get("ok"))}

def _motivo_da_falha(codigo: int, log: Path, r: dict) -> str | None:
    """Motivo curto quando o envio NAO subiu, para a tela poder avisar em vez de so ficar preta.

    O ffmpeg sai com codigo 0 mesmo quando nao codificou nada, entao o codigo sozinho nao serve:
    olhamos o log e o proprio registro (nenhum kbps medido = nenhum quadro saiu).
    """
    try:
        texto = Path(log).read_text(encoding="utf-8", errors="replace") if log else ""
    except Exception:
        texto = ""
    baixo = texto.lower()
    # PRIMEIRO o link: "I/O error" aqui quase sempre vem do muxer/soquete SRT (a rede caiu ou o IP
    # publico mudou), NAO da camera — culpar a camera fazia o dono procurar defeito onde nao tinha.
    if ("wsagetoverlappedresult" in baixo or "error submitting a packet to the muxer" in baixo
            or "error muxing a packet" in baixo or "[srt" in baixo or "srt.ks" in baixo):
        return ("o link com o servidor caiu no meio do envio (a camera esta bem): "
                "tentando reconectar sozinho")
    if "could not run filter" in baixo or "device already" in baixo or "device is not available" in baixo \
            or "unspecified error" in baixo or "i/o error" in baixo:
        return ("a camera nao abriu: pode estar em uso por outro envio ou desconectada — "
                "mande parar o outro envio e ligue de novo")
    if "unknown input format" in baixo or "malformed dshow input" in baixo \
            or ("dshow" in baixo and "invalid argument" in baixo):
        # medido em 19/11/2026: o lado terra (Linux, sem dshow) recebeu `-f dshow` e respondeu
        # "Unknown input format: 'dshow'" + "Error opening input files: Invalid argument" (codigo 234
        # = -22). A tela mostrava a linha crua do ffmpeg; o recado certo e' de ONDE a captura roda.
        return ("esta maquina nao e' a de captura: esta camera abre no PC de bordo — "
                "ligue por ordem para o bordo (a tela do lado terra so' envia a ordem)")
    if "nothing was encoded" in baixo or "no filtered frames" in baixo:
        # o radar nao e' camera: sem quadro do sinal, o recado certo fala do RADAR (fonte/rede), nao
        # de "camera ocupada" — o dono tem de saber onde procurar.
        if (r.get("tipo") or "") == "radar":
            return ("o radar nao entregou nenhum quadro: confira a fonte do sinal "
                    "(arquivo .drq ou a rede ate' o radar) e se o radar esta ligado")
        return "a fonte nao entregou nenhum quadro (camera ocupada ou desconectada)"
    if "no such file" in baixo or "not found" in baixo:
        return "fonte nao encontrada"
    if codigo and codigo != 0:
        ultimas = [x.strip() for x in texto.strip().splitlines() if x.strip()][-1:] or [""]
        return f"ffmpeg saiu com codigo {codigo}: {ultimas[0][:160]}"
    if not r.get("bitrate_saida_kbps"):
        return "o envio terminou sem nenhum dado medido (nenhum quadro foi enviado)"
    return None


def _redigir_log(log) -> None:
    """Tira credencial de camera de REDE do log do ffmpeg.

    A URL com a senha so' existe na linha de comando do processo (limite honesto declarado no plano
    aprovado). Se o ffmpeg imprimir essa URL no stderr (erro de conexao, por exemplo), o log deste PC
    ficaria com a senha em texto — aqui ela sai mascarada. Best-effort: nunca derruba o envio.
    """
    try:
        p = Path(log)
        if not p.exists() or p.stat().st_size == 0 or p.stat().st_size > 5_000_000:
            return
        bruto = p.read_text(encoding="utf-8", errors="replace")
        limpo = segredo_camera.redigir(bruto)
        if limpo != bruto:
            p.write_text(limpo, encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass


def _bombear(ident: int, proc: subprocess.Popen, log: Path):
    """Le o -progress do ffmpeg e mantem a tabela ingestoes atualizada."""
    ultimo, ultima_amostra, inicio, ultima_gravacao = {}, time.time(), time.time(), 0.0
    ultima_declaracao = 0.0
    pendente = {}
    try:
        for linha in proc.stdout:
            k, _, v = linha.decode("utf-8", "replace").strip().partition("=")
            ultimo[k] = v
            if k != "progress":
                continue
            if time.time() - ultima_gravacao < 1.0:
                continue   # grava no banco no maximo 1x por segundo (senao o ffmpeg trava o SQLite)
            ultima_gravacao = time.time()
            try:
                taxa = float(re.sub(r"[^0-9.]", "", ultimo.get("bitrate", "0")) or 0)
                fps = float(ultimo.get("fps", "0") or 0)
                vel = float(re.sub(r"[^0-9.]", "", ultimo.get("speed", "0")) or 0)
                tam = float(ultimo.get("total_size", "0") or 0) / 1e6
                dur = float(ultimo.get("out_time_us", "0") or 0) / 1e6
            except ValueError:
                continue
            # 064/T005 (BUG-20261215-S6IU): um lock transitorio do SQLite NAO pode derrubar o thread
            # do envio — o dano e' perder o ACOMPANHAMENTO (e o registro da queda), nao o vivo.
            try:
                with conexao() as c:
                    ent = c.execute("SELECT bitrate_entrada_kbps FROM ingestoes WHERE id=?", (ident,)).fetchone()
                    ent = (ent or {"bitrate_entrada_kbps": None})["bitrate_entrada_kbps"]
                    corte = round((1 - (taxa / ent)) * 100, 2) if ent and taxa else None
                    c.execute("""UPDATE ingestoes SET estado='no_ar', bitrate_saida_kbps=?, fps=?, velocidade=?,
                                 tamanho_mb=?, duracao_s=?, corte_pct=?, atualizado_em=?, erro=NULL WHERE id=?""",
                              (round(taxa, 1), round(fps, 1), round(vel, 2), round(tam, 1), round(dur, 1),
                               corte, agora(), ident))
            except sqlite3.OperationalError as e:
                print(f"[ingestao] {ident}: o banco travou no acompanhamento ({e})", flush=True)
            if time.time() - ultima_declaracao >= DECLARAR_CADA_S:
                # em thread: a declaracao sai pela rede e o laco do ffmpeg nao pode parar por causa dela
                ultima_declaracao = time.time()
                threading.Thread(target=_declarar_envio, args=(ident, "no ar"), daemon=True).start()
            if time.time() - ultima_amostra >= 10:
                ultima_amostra = time.time()
                with conexao() as c:
                    r = c.execute("SELECT * FROM ingestoes WHERE id=?", (ident,)).fetchone()
                    c.execute("""INSERT INTO ingestoes_amostras (ingestao_id, em, taxa_saida_kbps, fps,
                                 velocidade, tamanho_mb, corte_pct) VALUES (?,?,?,?,?,?,?)""",
                              (ident, agora(), r["bitrate_saida_kbps"], r["fps"], r["velocidade"], r["tamanho_mb"], r["corte_pct"]))
    finally:
        codigo = proc.wait()
        _redigir_log(log)
        # 064/T005 (BUG-20261215-S6IU): o REGISTRO da queda tem de sobreviver — quem, quando e o
        # ultimo erro. O `with conexao()` nao tratava o lock e o thread morria ANTES de gravar.
        try:
            with conexao() as c:
                r = c.execute("SELECT * FROM ingestoes WHERE id=?", (ident,)).fetchone()
                if r and r["estado"] != "parado":
                    motivo = _motivo_da_falha(codigo, log, dict(r) if r is not None else {})
                    # o ffmpeg as vezes sai com codigo 0 sem ter codificado NADA (camera ja em uso, por
                    # exemplo): sem isso a tela pintava um quadro preto e nenhum aviso de erro.
                    # O "AND estado<>'parado'" e' atomico de proposito: quem desligou a camera pela tela
                    # marcou 'parado' e esse recado NAO pode ser sobrescrito por 'erro' (corrida real —
                    # a linha virava 'erro', o remetente achava que foi queda de rede e reabria sozinho).
                    c.execute("UPDATE ingestoes SET estado=?, erro=?, atualizado_em=? WHERE id=? AND estado<>'parado'",
                              ("erro" if motivo else "fim", motivo, agora(), ident))
                if r and (r["duracao_s"] or 0) >= 15:
                    c.execute("""INSERT INTO medicoes (valor, fonte, data, hardware_versao, comando)
                                 VALUES (?,?,?,?,?)""",
                              (f"envio de video: entrada {r['bitrate_entrada_kbps'] or '?'} kbps -> saida "
                               f"{r['bitrate_saida_kbps'] or '?'} kbps; corte {r['corte_pct'] if r['corte_pct'] is not None else '?'}%;"
                               f" fps {r['fps'] or '?'}; {round(time.time()-inicio)} s no ar",
                               f"ground/envios (log {Path(r['log']).name})", dt.date.today().isoformat(), hw(),
                               f"ground/ingestao.py --fonte {r['fonte']} --bitrate {r['bitrate_alvo']}"))
        except sqlite3.OperationalError as e:
            print(f"[ingestao] {ident}: o banco travou no fechamento ({e}) — a queda fica no log", flush=True)
        # ultimo recado ao lado terra: sem isto o lado terra ficaria com o MEIO do envio como se fosse
        # o envio inteiro (ex.: parado por queda do link e o declarado ainda dizendo "no ar")
        _declarar_envio(ident, "fim do envio")

DECLARAR_CADA_S = 30.0   # o envio se declara ao lado terra de tempo em tempo enquanto esta' no ar


def _declarar_envio(ident: int | None, motivo: str = "") -> dict | None:
    """Manda ao lado terra o que ESTA maquina declara do envio que esta' no ar (linha de `ingestoes`).

    E' o lado "declarado" do atestado do trecho de 1 minuto: sem isto o lado terra so' tem o que ele
    proprio mediu no arquivo baixado e o comparativo fica pela metade. Vai por HTTP autenticado pelo
    token de ingestao e NUNCA leva endereco, porta, protocolo ou credencial de camera.

    Best-effort de proposito: declarar e' informacao — nao pode atrasar, travar nem derrubar o envio
    do video. Quem chama decide se espera (aqui no fim do envio) ou dispara em thread (a cada 30 s).
    """
    if not ident:
        return None
    try:
        with conexao() as c:
            r = c.execute("SELECT * FROM ingestoes WHERE id=?", (ident,)).fetchone()
        if not r:
            return None
        d = dict(r)
        import repasse
        destino = str(d.get("srt_host") or "").strip() or (os.environ.get("LECSOR_DESTINO_SRT") or "")
        envio = {k: d.get(k) for k in ("fluxo_id", "camera_id", "rotulo", "tipo", "codec", "resolucao",
                                       "fps", "bitrate_alvo", "bitrate_entrada_kbps", "bitrate_saida_kbps",
                                       "corte_pct", "velocidade", "tamanho_mb", "duracao_s", "estado", "fonte")}
        envio["carimbo"] = d.get("atualizado_em") or agora()
        envio["motivo"] = motivo
        return repasse.publicar_envio(envio, destino=destino)
    except Exception as e:
        print(f"[envios] {ident}: nao declarei o envio ao lado terra ({type(e).__name__}: {e})", flush=True)
        return None


def parar(ident: int, remover_camera: bool = False) -> dict:
    with conexao() as c:
        r = c.execute("SELECT * FROM ingestoes WHERE id=?", (ident,)).fetchone()
        if not r:
            return {"erro": "ingestao nao encontrada"}
        # marca ANTES de matar: o vigia do remetente olha o estado no banco para saber se a queda
        # foi da rede (reabre) ou se foi a tela que desligou (nao reabre). A ordem evita corrida.
        c.execute("UPDATE ingestoes SET estado='parado', parado_em=?, atualizado_em=? WHERE id=?", (agora(), agora(), ident))
        if r["pid"]:
            pid = int(r["pid"])
            # MATAR POR IDENTIDADE (dono, 27/11/2026). O Windows RECICLA numero de pid: este `os.kill`
            # chegou a matar o ffmpeg do GRAVADOR do HD lendo o pid de uma linha VELHA — no PC real
            # sairam 4 blocos de 1 s e o HD parou. Agora so' se mata o processo FFMPEG DESTA ingestao,
            # provado pela hora de criacao; na duvida, NAO se mata nada (e fica registrado no log).
            if processos.mesmo_processo(pid, _criado_em_da_linha(r)):
                try:
                    os.kill(pid, signal.SIGTERM)
                except Exception:
                    try:
                        subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
                    except Exception:
                        pass
            else:
                reciclado = " (o pid foi reciclado pelo Windows)" if processos.vivo(pid) else " (ja' havia morrido)"
                print(f"[envios] {ident}: nao matei o pid {pid}{reciclado}: nao e' o processo desta ingestao",
                      flush=True)
        if remover_camera and r["camera_id"]:
            c.execute("DELETE FROM cameras WHERE id=?", (r["camera_id"],))
        # parar de verdade = soltar o dispositivo: sem isso a webcam ficava presa e o proximo
        # envio respondia "camera em uso", obrigando a desligar/ligar na mao.
        disp = None
        if (r["fonte"] or "").startswith("dshow:"):
            disp = r["fonte"].split("dshow:", 1)[1]
        livre = liberar_camera(disp) if disp else {"liberados": 0}
        saida = {"ok": True, "id": ident, "fluxo_id": r["fluxo_id"], **livre}
    # fora do `with`: a declaracao le a linha JA gravada como 'parado' e abre conexao propria
    d = _declarar_envio(ident, "parado pela tela")
    if d is not None:
        saida["declarado_ao_lado_terra"] = bool(d.get("ok"))
    return saida


def desligar_camera(camera_id: str) -> dict:
    """Desliga a camera pela tela: para o envio vivo dessa camera e solta o dispositivo.

    Ninguem precisa desconectar nada fisicamente — e' o mesmo efeito de "desligar a camera".
    """
    _migrar_uma_vez()      # idem `ligar_camera`: o desligar tambem le' a tabela das ingestoes
    with conexao() as c:
        cam = c.execute("SELECT * FROM cameras WHERE id=?", (camera_id,)).fetchone()
        if not cam:
            return {"erro": "camera nao encontrada"}
        linha = c.execute("""SELECT * FROM ingestoes WHERE fluxo_id=?
                              AND estado IN ('no_ar','no ar','iniciando') ORDER BY id DESC LIMIT 1""",
                          (cam["fluxo_id"],)).fetchone()
        if not linha:
            linha = c.execute("SELECT * FROM ingestoes WHERE fluxo_id=? ORDER BY id DESC LIMIT 1",
                              (cam["fluxo_id"],)).fetchone()
    parados = []
    if linha and linha["estado"] not in ("parado", "fim"):
        parados.append(parar(linha["id"])["id"])
    disp = None
    if linha and (linha["fonte"] or "").startswith("dshow:"):
        disp = linha["fonte"].split("dshow:", 1)[1]
    livre = liberar_camera(disp)
    return {"ok": True, "camera_id": camera_id, "fluxo_id": cam["fluxo_id"], "parados": parados,
            "liberados": livre.get("liberados", 0), "dispositivo": livre.get("dispositivo")}


def _dispositivo_cadastrado(camera_id: str) -> str:
    """O dispositivo local (`dshow:<nome>`) que o cadastro desta maquina guardou para a camera."""
    try:
        with conexao() as c:
            r = c.execute("SELECT valor FROM config_local WHERE camera_id=? AND chave='dispositivo'",
                          (camera_id,)).fetchone()
        return str((r["valor"] if r else "") or "").strip()
    except Exception:  # noqa: BLE001  (banco sem a tabela: cai no caminho antigo, sem mentir)
        return ""


CACHE_DISP_S = 15.0                 # o cache curto da lista de dispositivos (bug REEN, ajuste do Muse)
_CACHE_DISP: dict = {"t": 0.0, "d": None}


def _dispositivos_agora(recarregar: bool = False) -> dict:
    """A lista de dispositivos desta maquina, com um cache CURTO (15 s).

    BUG-20261216-REEN (ajuste do Muse, 16/12/2026): `listar_dispositivos` roda um `ffmpeg` com
    timeout de 60 s e o `ligar_camera` e' chamado DENTRO da API local: sem cache, cada tentativa de
    ligar paga a listagem inteira e o pior caso segura a API por 60 s. O cache de 15 s cobre a
    rajada do mesmo pedido sem esconder uma troca de dispositivo por muito tempo.
    """
    agora = time.time()
    if not recarregar and _CACHE_DISP["d"] is not None and (agora - _CACHE_DISP["t"]) < CACHE_DISP_S:
        return _CACHE_DISP["d"]
    d = listar_dispositivos()
    _CACHE_DISP.update(t=agora, d=d)
    return d


def _seletor_ainda_existe(dispositivo: str) -> bool:
    """O seletor `dshow:` herdado do ultimo envio AINDA existe nesta maquina?

    A placa de captura USB reenumera quando o Windows religa o dispositivo (o sufixo da instancia
    muda: `&0` vira `&1`) e o ULTIMO envio guarda o seletor VELHO. **Medido no bordo (16/12/2026,
    relato do Muse):** o cadastro da Cam2 foi para `&1` e o ligar continuou abrindo `&0`.

    QUEM PROVA A EXISTENCIA (ajuste do Muse, 16/12/2026): o SELETOR (`@device_pnp_...`, unico por
    dispositivo). O NOME AMIGAVEL NAO PROVA: duas placas iguais aparecem com o mesmo nome ("USB
    Video Device") e o nome da outra faria o seletor morto parecer vivo (e' o mesmo risco que o
    `_normalizar_dispositivo` documenta). O nome so' vale quando o proprio heredado e' nome.
    Sem medicao (ffmpeg fora do PATH ou lista vazia) devolve True: nao se troca o seletor no escuro.
    """
    alvo = _normalizar_dispositivo(dispositivo)
    if not alvo:
        return False
    try:
        disp = _dispositivos_agora() or {}
    except Exception:  # noqa: BLE001  (sem a lista nao ha' o que concluir: nao quebra quem funciona)
        return True
    if not disp.get("video"):
        return True
    if alvo.startswith("@"):     # seletor: so' outro seletor prova
        return alvo in {_normalizar_dispositivo(x.get("seletor"))
                        for x in (disp.get("dispositivos") or [])}
    presentes = {str(x.get("video") or "").strip() for x in (disp.get("dispositivos") or [])}
    presentes |= {str(n).strip() for n in (disp.get("video") or [])}
    return alvo in presentes


def licenca_bloqueia_captura() -> str:
    """Motivo pelo qual a LICENCA desta maquina proibe capturar ("" = liberada).

    Dono (19/11/2026): "revogar/reemitir corta na hora". O pedido do cliente (a flag) nao pode desfazer
    o que a licenca proibiu: o bloqueio e' conferido aqui, na UNICA porta de entrada que liga camera —
    assim vale para a tela, para o pedido do cliente e para a varredura. Le do vinculo LOCAL
    (`licenca.json`), entao nao depende de rede: sem internet vale o ultimo estado conhecido.
    """
    try:
        import licenca as _licenca
    except Exception:  # noqa: BLE001  (pacote antigo sem o modulo: nada bloqueia)
        return ""
    try:
        r = _licenca.resumo() or {}
    except Exception:  # noqa: BLE001  (arquivo torto: nao trava a captura)
        return ""
    if r.get("tem") and r.get("bloqueada"):
        return str(r.get("texto") or "licenca revogada ou vencida")
    return ""


def _publicados_do_cadastro(camera_id: str) -> dict:
    """O `fps`/`resolucao` que o ADMIN publicou para esta camera (feature 063, dono 14/12/2026).

    Ficam em `config_local` (a mesma tabela do `teto_s`). E' o que faz a escolha do admin valer no
    ENVIO AO VIVO, e nao so' na gravacao. Nunca derruba a ligacao: qualquer falha devolve vazio e o
    `ligar_camera` cai no ultimo envio / no padrao, como antes.
    """
    cam = str(camera_id or "").strip()
    if not cam:
        return {}
    try:
        with conexao() as c:
            linhas = c.execute("SELECT chave,valor FROM config_local WHERE camera_id=? "
                               "AND chave IN ('fps','resolucao')", (cam,)).fetchall()
        return {r["chave"]: str(r["valor"] or "").strip() for r in linhas}
    except Exception as e:  # noqa: BLE001
        print(f"aviso: nao li fps/resolucao publicados de {cam} ({type(e).__name__}: {e})", flush=True)
        return {}


def ligar_camera(camera_id: str) -> dict:
    """Liga a camera pela tela, reusando o ultimo envio dela (mesmo ajuste, mesma origem).

    A camera volta sozinha: antes de abrir, solta quem estiver segurando o dispositivo.
    """
    _migrar_uma_vez()      # o banco TEM de estar no schema de hoje antes de qualquer leitura (30/11/2026)
    bloqueio = licenca_bloqueia_captura()
    if bloqueio:
        return {"erro": f"captura bloqueada pela licenca: {bloqueio}"}
    with conexao() as c:
        cam = c.execute("SELECT * FROM cameras WHERE id=?", (camera_id,)).fetchone()
        if not cam:
            # BUG-20261216-IDLO (ajuste do Muse, 16/12/2026): a PROVA da divergencia de ID precisa
            # ser um CODIGO, nao um texto - o agente casava a frase "camera nao encontrada".
            return {"erro": "camera nao encontrada", "codigo": "camera_nao_encontrada"}
        ult = c.execute("SELECT * FROM ingestoes WHERE fluxo_id=? ORDER BY id DESC LIMIT 1",
                        (cam["fluxo_id"],)).fetchone()
    if str(cam["ip"] or "").strip():
        # CAMERA DE REDE (dono, 25/11/2026): "o app de captura precisa visualizar esse ip e fazer o
        # apontamento". O endereco vem do cadastro DESTE PC e a credencial, do arquivo local — nunca
        # do lado terra. Sem segredo nesta maquina a ligacao e' recusada com o caminho do arquivo.
        anterior = dict(ult) if ult else {}
        alvo_cam = (cam["alvo"] if "alvo" in cam.keys() else "") or ""
        return ao_vivo(tipo="rede", dispositivo=endereco_da_camera(cam), rotulo=cam["rotulo"],
                       fluxo_id=cam["fluxo_id"], bitrate=alvo_cam or anterior.get("bitrate_alvo") or "1500k",
                       srt_host=MEDIAMTX_SRT_HOST,   # BUG-20261215-EXPA: o alvo do vivo e o mediamtx LOCAL
                       srt_port=MEDIAMTX_SRT_PORT,
                       embarcacao_id=cam["embarcacao_id"], camera_id=cam["id"])
    d = dict(ult) if ult else {}
    # alvo POR CAMERA tem prioridade sobre o ultimo envio: e' o ajuste que o dono fixou nesta camera
    alvo_cam = (cam["alvo"] if "alvo" in cam.keys() else "") or ""
    fonte = d.get("fonte") or ""
    if fonte.startswith("live:sintetica") or d.get("tipo") == "sintetica":
        return ao_vivo(tipo="sintetica", rotulo=cam["rotulo"], fluxo_id=cam["fluxo_id"],
                       bitrate=alvo_cam or d.get("bitrate_alvo") or "auto",
                       srt_host=MEDIAMTX_SRT_HOST,
                       srt_port=MEDIAMTX_SRT_PORT,
                       embarcacao_id=cam["embarcacao_id"])
    if not fonte.startswith("live:camera") and not fonte.startswith("dshow:"):
        # Sem envio anterior: quem MANDA e' o dispositivo gravado no CADASTRO desta maquina (0.8.0).
        # Assim o admin liga a transmissao em terra e o bordo abre a propria camera, sem ninguem
        # encostar nele e sem depender de um envio de teste feito antes.
        cadastrado = _dispositivo_cadastrado(camera_id)
        if not cadastrado:
            return {"erro": "esta camera nunca foi transmitida daqui: use Enviar video para ligar o envio"}
        fonte = f"dshow:{cadastrado}"
        d = dict(d or {})
        d["dispositivo"] = cadastrado
    disp = d.get("dispositivo") or (fonte.split("dshow:", 1)[1] if "dshow:" in fonte else DISPOSITIVO_PADRAO)
    # BUG-20261216-REEN (medido no bordo em 16/12/2026, relato do Muse): o seletor herdado do ULTIMO
    # envio pode ter MORRIDO — a placa USB reenumera (o sufixo da instancia muda: `&0` vira `&1`) e o
    # caminho velho passa a dar `Error opening input files` em laco. O cadastro DESTA maquina
    # (`_dispositivo_cadastrado`, que a varredura atualiza) e' a fonte NOVA: se o seletor herdado nao
    # esta mais na maquina e o cadastro aponta outro, quem manda e' o cadastro.
    _cadastrado = _dispositivo_cadastrado(camera_id)
    if _cadastrado and _cadastrado != disp and not _seletor_ainda_existe(disp):
        print(f"aviso: a camera {camera_id} herdou o seletor morto '{disp}'; "
              f"uso o cadastro '{_cadastrado}'", flush=True)
        disp = _cadastrado
    # O ID DO CADASTRO VAI JUNTO (11/12/2026 — medido no bordo do dono): sem ele o vivo NAO sabia que
    # esta camera e' a do GRAVADOR (`_rele_do_gravador(camera_id)`/`dono_da_camera`) e caia no caminho
    # de abrir o `dshow` + `liberar_camera()` — que e' o que derruba o gravador/relé (log do bordo:
    # `Could not run graph (sometimes caused by a device already in use by other application)` as
    # 10:54, no mesmo minuto em que a saida do relé ao terra virou "?" e nunca voltou).
    # O QUE O ADMIN PUBLICOU MANDA (feature 063, 14/12/2026): o `fps`/`resolucao` de `config_local` —
    # nao o ultimo envio — e' o que o dono escolheu na tela; sem cadastro, cai no ultimo envio/padrao.
    _pub = _publicados_do_cadastro(camera_id)
    return ao_vivo(tipo="camera", dispositivo=disp, rotulo=cam["rotulo"], fluxo_id=cam["fluxo_id"],
                   resolucao=_pub.get("resolucao") or d.get("resolucao") or "1280x720",
                   fps=int(_pub.get("fps") or d.get("fps_alvo") or 30),
                   bitrate=alvo_cam or d.get("bitrate_alvo") or "1500k",
                   srt_host=MEDIAMTX_SRT_HOST, srt_port=MEDIAMTX_SRT_PORT,
                   embarcacao_id=cam["embarcacao_id"], camera_id=cam["id"])

def listar(limite: int = 40) -> list[dict]:
    _migrar_uma_vez()
    with conexao() as c:
        linhas = [dict(x) for x in c.execute("SELECT * FROM ingestoes ORDER BY id DESC LIMIT ?", (limite,)).fetchall()]
    vivos = _pids_vivos()
    for l in linhas:
        l["vivo"] = bool(l["pid"]) and l["pid"] in vivos
        if l["estado"] in ("no_ar", "iniciando") and not l["vivo"]:
            l["estado"] = "encerrado"
    return linhas

_cache_pids: list = [0.0, set()]


def _pids_vivos() -> set:
    """Uma chamada ao sistema por vez, com cache curto: pedir processo por processo
    fazia a lista de envios demorar (e travar a API) com varias ingestões no ar."""
    if time.time() - _cache_pids[0] < 3:
        return _cache_pids[1]
    pids: set[int] = set()
    try:
        r = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=20)
        for linha in r.stdout.splitlines():
            campos = [c.strip('"').strip() for c in linha.split('","')]
            if len(campos) >= 2 and campos[1].isdigit():
                pids.add(int(campos[1]))
    except Exception:
        pids = set()
    _cache_pids[0], _cache_pids[1] = time.time(), pids
    return pids


def _vivo(pid: int) -> bool:
    return bool(pid) and pid in _pids_vivos()

def main() -> int:
    ap = argparse.ArgumentParser(description="Ingestao de video de teste (arquivo ou link) -> SRT")
    ap.add_argument("--fonte", required=True, help="caminho do arquivo ou endereco http(s)")
    ap.add_argument("--rotulo", default="")
    ap.add_argument("--fluxo-id", default=None)
    ap.add_argument("--bitrate", default="auto", help="'auto' = metade da entrada (comprime de verdade) ou ex.: 1200k")
    ap.add_argument("--com-audio", action="store_true", help="mantem o audio do clipe (48 kbps mono)")
    ap.add_argument("--codec", default="libx264")
    ap.add_argument("--sem-repetir", action="store_true")
    ap.add_argument("--embarcacao", default="psv-exemplo")
    a = ap.parse_args()
    r = iniciar(a.fonte, rotulo=a.rotulo or Path(a.fonte).stem, fluxo_id=a.fluxo_id, bitrate=a.bitrate,
                codec=a.codec, repetir=not a.sem_repetir, embarcacao_id=a.embarcacao)
    print(json.dumps(r, ensure_ascii=False, indent=2), flush=True)
    if "erro" in r:
        return 1
    # o CLI fica vivo acompanhando o encode (senao a thread que mede morre com o processo)
    try:
        while _vivo(r["pid"]):
            time.sleep(2)
    except KeyboardInterrupt:
        parar(r["id"])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

# ---------------------------------------------------------------------------
# Fontes SEM camera IP: webcam do proprio notebook (dshow) e fonte sintetica
# (testsrc2). Servem para testar compressao e streaming na bancada sem depender
# de camera de embarcacao e sem credencial nenhuma.
# ---------------------------------------------------------------------------
DISPOSITIVO_PADRAO = os.environ.get("LECSOR_DISPOSITIVO", "").strip()


def _normalizar_dispositivo(nome: str | None) -> str:
    """Devolve o seletor que vai em `video=` do dshow, tirando o prefixo se vier pronto.

    O NOME amigavel nao identifica a camera: duas webcams USB iguais aparecem com o mesmo nome
    ("USB Video Device"), e o registro de "camera em uso" casava por nome — cadastrar a primeira
    fazia a segunda ser recusada como se fosse a mesma. O "Alternative name" (@device_pnp_...) e'
    unico por dispositivo e e' o que identifica de verdade.
    """
    t = (nome or "").strip()
    if t.startswith("video="):
        t = t[len("video="):].strip()
    return t


def listar_dispositivos() -> dict:
    """Webcams e microfones que o ffmpeg enxerga (dshow do Windows).

    NUNCA inventa dispositivo: sem camera a lista volta vazia, com o motivo. O nome padrao so' vem
    de LECSOR_DISPOSITIVO (variavel de ambiente) — antes era um nome fixo no codigo (a webcam da
    bancada) e aparecia em QUALQUER maquina sem camera, como se a camera existisse.
    """
    d = {"video": [], "audio": [], "padrao": "", "maquina": socket.gethostname()}
    try:
        r = subprocess.run([caminho_ffmpeg(), "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
                           capture_output=True, text=True, timeout=60, errors="replace")
    except FileNotFoundError:
        d.update(erro="ffmpeg nao encontrado nesta maquina (PATH)",
                 motivo="instale o ffmpeg e deixe `ffmpeg` no PATH: sem ele nada e' listado nem capturado")
        return d
    except Exception as e:
        d.update(erro=str(e), motivo="nao foi possivel consultar as cameras desta maquina")
        return d
    video, audio, dispositivos = [], [], []
    pendente = None          # (tipo, nome) aguardando o "Alternative name" da linha seguinte
    for linha in (r.stderr or "").splitlines():
        m_alt = re.search(r'Alternative name "([^"]+)"', linha)
        if m_alt:
            # o Alternative name (@device_pnp_...) e' UNICO por dispositivo: e' ele que separa
            # duas webcams de mesmo nome. Antes a linha era descartada e as duas viravam uma so'.
            if pendente and pendente[0] == "video":
                dispositivos.append({"video": pendente[1], "seletor": m_alt.group(1)})
            pendente = None
            continue
        m = re.search(r'"([^"]+)"\s*\((video|audio)\)', linha)
        if m:
            (video if m.group(2) == "video" else audio).append(m.group(1))
            pendente = (m.group(2), m.group(1))
    # duas cameras com o mesmo nome recebem rotulo distinto na tela: "USB Video Device (1)/(2)"
    total = {}
    for x in dispositivos:
        total[x["video"]] = total.get(x["video"], 0) + 1
    visto = {}
    for i, x in enumerate(dispositivos):
        n = x["video"]
        visto[n] = visto.get(n, 0) + 1
        x["rotulo"] = n if total[n] == 1 else f"{n} ({visto[n]})"
        x["indice"] = i
    d.update(video=video, audio=audio, dispositivos=dispositivos,
             padrao=(video[0] if video else DISPOSITIVO_PADRAO),
             padrao_seletor=((dispositivos[0]["seletor"] if dispositivos else "")))
    if not video:
        d["motivo"] = ("o ffmpeg nao encontrou camera nesta maquina: confira o driver, a porta USB "
                       "e se o dispositivo aparece no Gerenciador de Dispositivos")
    return d


def endereco_da_camera(cam) -> str:
    """O endereco de uma camera de REDE, SEM credencial: "10.0.0.7:554/1".

    Dono (25/11/2026): "o app de captura precisa visualizar esse ip e fazer o apontamento". Este texto e'
    a IDENTIDADE do apontamento (vai para a tela, para a coluna `fonte` e para o log); a credencial NAO
    entra aqui — ela e' lida do arquivo local na hora de montar a URL (ver `segredo_camera`).
    """
    if cam is None:
        return ""
    def _pega(k, padrao=""):
        try:
            v = cam[k]
        except Exception:  # noqa: BLE001  (linha sem a coluna)
            return padrao
        return str(v or "").strip() or padrao
    ip = _pega("ip")
    if not ip:
        return ""
    porta = _pega("porta", "554") or "554"
    canal = _pega("canal")
    if canal.startswith("/"):
        caminho = canal[1:]
    elif canal:
        caminho = "Streaming/Channels/" + canal       # convencao Hikvision/Intelbras (a mesma do detalhe)
    else:
        caminho = ""
    if "://" in ip:
        base = ip
    elif re.search(r":\d+$", ip):
        base = ip
    else:
        base = f"{ip}:{porta}"
    return base + ("/" + caminho if caminho else "")


def _args_fonte_viva(tipo: str, dispositivo: str | None, resolucao: str, fps: int,
                     camera_id: str | None = None) -> list[str]:
    if tipo == "sintetica":
        return ["-f", "lavfi", "-i", f"testsrc2=size={resolucao or '1920x1080'}:rate={fps or 30}"]
    if tipo == "rede":
        # CAMERA DE REDE (RTSP): o endereco vem do cadastro do BORDO e a credencial do arquivo LOCAL
        # (nunca do banco, nunca do lado terra). Sem segredo configurado aqui NAO se monta URL: quem
        # chama ja' avisou na tela — melhor recusar do que abrir um RTSP sem credencial.
        url = segredo_camera.url_com_segredo(str(dispositivo or ""), str(camera_id or ""))
        if not url:
            raise RuntimeError("camera de rede sem segredo configurado nesta maquina")
        return ["-rtsp_transport", "tcp", "-rtbufsize", "256M", "-fflags", "nobuffer", "-i", url]
    if tipo == "radar":
        # Os quadros do radar chegam CRUS por `pipe:0` (1 byte por pixel, tons de cinza, 1.024x1.024 =
        # o numero de amostras por radial). Nada de dshow, nada de tamanho pedido: o radar nao negocia
        # resolucao como uma camera — quem manda o tamanho e' o desenhador (PPI 1.024x1.024).
        return ["-f", "rawvideo", "-pix_fmt", "gray", "-s", "1024x1024",
                "-framerate", str(fps or 30), "-i", "pipe:0"]
    # O RELE' DO GRAVADOR (dono, 27/11/2026): a camera do radar e' do GRAVADOR (ele a segura 24h para
    # encher o HD). Se ele esta' de pe', o vivo LE' o fluxo que ele ja' comprimiu no mediamtx local —
    # nunca abre o dispositivo. Era isto que o servidor fazia (abrir o dshow de novo) e o "liberar a
    # camera" acabava matando o gravador: 5 blocos de 1 s e o HD parado (medido no PC real).
    if tipo == "camera" and camera_id:
        try:
            import gravacao_continua as _gc
            if _gc.dono_da_camera(camera_id):
                # O RELE' DESSA camera (08/12/2026): com DUAS cameras gravando, o rele' de uma so'
                # mandava o vivo da segunda ler o fluxo da primeira. Medido no bordo do dono:
                # `envios_mortos` 457 ("USB Video (1)", 17:12:16) — "a camera nao abriu: pode estar
                # em uso". Aqui o vivo passa a receber o rele' do caminho DELA.
                return ["-rtsp_transport", "tcp", "-rtbufsize", "256M", "-fflags", "nobuffer",
                        "-i", _gc.url_do_relay(camera_id)]
        except Exception:
            pass
    # -video_size EXPLICITO quando a camera ACEITA o tamanho pedido: sem ele a webcam entrega o que
    # quiser e o registro ficava SEM resolucao (guardava o nome do dispositivo), o que zerava a
    # entrada/compressao na tela.
    #
    # Defeito medido na bancada (17/11/2026, dono: "resolva isso"): a tela pedia 1920x1080 — o padrao
    # do produto — e a webcam do notebook so aceita 1280x720, 640x480 e 640x360. O ffmpeg respondia
    # "Could not set video options" e o envio morria com "a camera nao abriu"; pelo NOME ou pelo
    # seletor `@device_pnp_...` o erro era o mesmo, logo nao era o seletor. Agora o tamanho sai da
    # lista REAL da camera (`-list_options`), com o pedido como teto; se a lista nao vier, o tamanho
    # nao e' forçado (o ffmpeg negocia) em vez de derrubar a captura.
    disp = _normalizar_dispositivo(dispositivo or DISPOSITIVO_PADRAO)
    largura, altura = _tamanho_pedido(resolucao, "1280x720")
    escolhido, fps_ok = _formato_do_dispositivo(disp, largura, altura, fps or 30)
    base = ["-f", "dshow", "-rtbufsize", "256M"]
    if escolhido:
        base += ["-framerate", str(fps_ok), "-video_size", escolhido]
    return base + ["-i", f"video={disp}"]


def _tamanho_pedido(txt: str | None, padrao: str = "1280x720") -> tuple[int, int]:
    """(largura, altura) pedidos, ou o padrao quando o que veio nao e' uma resolucao."""
    valido = _resolucao_valida(txt, padrao)
    l, a = valido.split("x")
    return int(l), int(a)


# Formatos suportados por dispositivo, lidos UMA vez (`-list_options`). A camera nao muda de
# capacidade durante a sessao e a consulta custa ~1 s; sem cache, cada envio pagaria esse tempo.
_FORMATOS: dict[str, list[tuple[int, int, float]]] = {}


def _formatos_do_dispositivo(disp: str) -> list[tuple[int, int, float]]:
    """Tamanhos e taxas que a CAMERA aceita, lidos do proprio ffmpeg.

    Formato de cada ponto: (largura, altura, fps). Lista vazia = nao deu para perguntar (sem
    ffmpeg, sem camera, driver mudo) — o chamador decide nao forçar tamanho nesse caso.
    """
    if disp in _FORMATOS:
        return _FORMATOS[disp]
    formatos: list[tuple[int, int, float]] = []
    try:
        r = subprocess.run([caminho_ffmpeg(), "-hide_banner", "-f", "dshow", "-list_options", "true",
                            "-i", f"video={disp}"],
                           capture_output=True, text=True, timeout=30, errors="replace")
        for linha in ((r.stderr or "") + (r.stdout or "")).splitlines():
            m = re.search(r"pixel_format=(\S+)\s+min s=(\d+)x(\d+) fps=([\d.]+)\s+max s=(\d+)x(\d+) fps=([\d.]+)", linha)
            if not m:
                continue
            fps_min, fps_max = float(m.group(4)), float(m.group(7))
            for larg, alt in {(int(m.group(2)), int(m.group(3))), (int(m.group(5)), int(m.group(6)))}:
                for taxa in (fps_min, fps_max):
                    if (larg, alt, taxa) not in formatos:
                        formatos.append((larg, alt, taxa))
    except Exception:
        formatos = []
    _FORMATOS[disp] = formatos
    return formatos


def _formato_do_dispositivo(disp: str, largura: int, altura: int,
                            fps: int) -> tuple[str | None, int]:
    """Melhor tamanho/taxa que a camera aceita para o que foi PEDIDO.

    Regra: o maior tamanho suportado que nao passe do pedido; se nenhum couber, o menor disponivel
    (camera que so' faz 1080p tem de entregar 1080p, nao falhar). A taxa fica na mais proxima do
    pedido naquele tamanho, preferindo nao descer. Sem lista: (None, fps) = deixa o ffmpeg negociar.
    """
    formatos = _formatos_do_dispositivo(disp)
    if not formatos:
        return None, fps
    cabem = [f for f in formatos if f[0] * f[1] <= largura * altura]
    if cabem:
        alvo = max(f[0] * f[1] for f in cabem)
        escolhidos = [f for f in cabem if f[0] * f[1] == alvo]
    else:
        alvo = min(f[0] * f[1] for f in formatos)
        escolhidos = [f for f in formatos if f[0] * f[1] == alvo]
    maiores = [f for f in escolhidos if f[2] >= fps]
    taxa = min(maiores, key=lambda f: f[2])[2] if maiores else max(f[2] for f in escolhidos)
    larg, alt = escolhidos[0][0], escolhidos[0][1]
    return f"{larg}x{alt}", int(round(taxa))


def _resolucao_valida(txt: str | None, padrao: str = "1280x720") -> str:
    """Devolve 'LARGURAxALTURA'. Fonte viva nao tem arquivo para sondar: se o que veio nao for
    uma resolucao (ex.: o nome do dispositivo da webcam), usa o padrao pedido."""
    m = re.match(r"^\s*(\d{2,5})\s*[xX]\s*(\d{2,5})\s*$", txt or "")
    return f"{m.group(1)}x{m.group(2)}" if m else padrao


def capturar(*, tipo: str = "camera", dispositivo: str | None = None, resolucao: str = "1920x1080",
             fps: int = 30, segundos: int = 10, rotulo: str | None = None) -> dict:
    """Grava um clipe de teste de uma fonte viva (webcam ou sintetica) para o disco.

    Daqui em diante o clipe segue o MESMO caminho do produto: comprimir -> medir (corte e SSIM)
    -> publicar em SRT. Assim a compressao e o streaming sao testados sem camera de embarcacao.
    """
    if tipo not in ("camera", "sintetica"):
        return {"erro": "tipo de captura invalido: use 'camera' (webcam) ou 'sintetica'"}
    segundos = max(3, min(120, int(segundos or 10)))
    ENVIOS.mkdir(parents=True, exist_ok=True)
    origem_dir = ENVIOS / "originais"; origem_dir.mkdir(parents=True, exist_ok=True)
    base = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", (rotulo or tipo).lower()))
    base = "".join(ch for ch in base if not unicodedata.combining(ch)).strip("-")[:38] or tipo
    destino = origem_dir / f"captura-{base}-{dt.datetime.now().strftime('%H%M%S')}.mp4"
    cmd = ([caminho_ffmpeg(), "-hide_banner", "-nostdin", "-loglevel", "warning", "-y"]
           + _args_fonte_viva(tipo, dispositivo, resolucao, fps)
           + ["-t", str(segundos), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18",
              "-pix_fmt", "yuv420p", "-r", str(fps), "-an", str(destino)])
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=segundos + 120, errors="replace")
    if r.returncode != 0 or not destino.exists() or destino.stat().st_size == 0:
        destino.unlink(missing_ok=True)
        return {"erro": "nao consegui capturar a fonte viva: " + ((r.stderr or "").strip().splitlines() or ["sem detalhe"])[-1][:200]}
    s = sonda(str(destino))
    return {"ok": True, "arquivo": str(destino), "nome": destino.name, "tipo": tipo,
            "dispositivo": (dispositivo or DISPOSITIVO_PADRAO) if tipo == "camera" else "testsrc2",
            "segundos": round(time.time() - t0, 1), "resolucao": s.get("resolucao"), "fps": s.get("fps"),
            "mb": round(destino.stat().st_size / 1e6, 2), "bitrate_kbps": s.get("bitrate_kbps")}


def alvo_da_camera(fluxo_id: str | None) -> str | None:
    """Alvo de bitrate gravado PARA ESTA camera (coluna `alvo` de `cameras`), se houver.

    O alvo deixou de ser um numero unico para toda a tela: duas cameras com cenas diferentes (uma
    com movimento e detalhe, outra parada) nao precisam do mesmo bitrate, e era essa igualdade que
    aparecia como "a cam-02 perde qualidade" sem ninguem conseguir ver o numero.
    """
    if not str(fluxo_id or "").strip():
        return None
    try:
        with conexao() as c:
            r = c.execute("SELECT alvo FROM cameras WHERE fluxo_id=? OR id=? ORDER BY id LIMIT 1",
                          (fluxo_id, fluxo_id)).fetchone()
        return (str(r["alvo"]).strip() or None) if r else None
    except Exception:
        return None


def gravar_alvo_da_camera(camera_id: str | None, alvo: str | None) -> bool:
    """Guarda o alvo usado no envio na linha da camera (o ajuste escolhido nao se perde)."""
    if not str(camera_id or "").strip() or not str(alvo or "").strip():
        return False
    try:
        with conexao() as c:
            c.execute("UPDATE cameras SET alvo=? WHERE id=? OR fluxo_id=?", (str(alvo).strip(), camera_id, camera_id))
        return True
    except Exception:
        return False


def ao_vivo(*, tipo: str = "camera", dispositivo: str | None = None, resolucao: str = "1920x1080",
            fps: int = 30, rotulo: str | None = None, fluxo_id: str | None = None, bitrate: str = "auto",
            embarcacao_id: str = "bancada", srt_host: str = "127.0.0.1", srt_port: int = 8890,
            radar_fonte: str | None = None, radar_modo: str = "ppi", radar_taxa: str = "30fps",
            camera_id: str | None = None) -> dict:
    """Envio CONTINUO de uma fonte viva (webcam do notebook ou fonte sintetica), igual a operacao.

    Sem duracao determinada e sem laço de arquivo: o ffmpeg le a camera e publica em SRT ate
    alguem parar. A imagem e a REAL da webcam (nao ha clipe, nao ha tela preta sintetizada).

    RADAR (`tipo="radar"`, Fase 3 de 17/11/2026): a fonte e' um arquivo `.drq` com sinal de radar, e o
    sinal NAO e' video — o Python le o sinal e desenha a imagem (PPI ou quadro cru, 1 imagem por volta
    ou 30 fps) e empurra no ffmpeg. Dai para a frente e' a MESMA cadeia da camera: o radar aparece como
    mais uma camera, com alvo de bitrate escolhido na tela.
    """
    _migrar_uma_vez()      # todo envio ao vivo passa por aqui: a migracao nao pode depender do chamador
    if tipo not in ("camera", "sintetica", "radar", "rede"):
        return {"erro": ("fonte ao vivo invalida: use 'camera' (webcam), 'rede' (camera IP), "
                         "'sintetica' ou 'radar' (.drq)")}
    # O ORCAMENTO DE CARGA (feature 063, Fase 3). O dono: *"se colocarmos mais duas cameras gravando e
    # transmitindo junto com o radar de oleo, provavelmente vai travar tudo"*. Acima do teto medido o
    # bordo RECUSA o envio NOVO com o motivo — nunca derruba os que ja' estao no ar. A gravacao do HD
    # nao entra nesta conta (`envios_vivos` so' olha envio ao vivo), entao ela tem prioridade sozinha.
    # A propria camera do pedido fica de fora: religar a mesma camera nao pode recusar a si mesma.
    _teto = max_envios()
    _ja = envios_vivos(exceto_camera=str(camera_id or fluxo_id or ""))
    if _ja >= _teto:
        # 074: a recusa por teto e' o ULTIMO recurso. O teto do software (2) so' vale se o hardware
        # REALMENTE nao subiu — entao re-sonda ANTES de recusar (a sonda pode ter falhado sob carga).
        _est = resondar_antes_de_recusar()
        _teto = int(_est.get("teto") or _teto)
        if _ja >= _teto:
            return {"erro": (f"o bordo esta' no teto de carga ({_teto} envios ao vivo ao mesmo tempo, "
                             f"ja' sao {_ja}): pare um envio antes de ligar outro — a gravacao do HD segue "
                             f"normal. Encoder vigente: {_est.get('encoder_nome')} (teto {_teto})"
                             + (f" · motivo do software: {_est.get('motivo')}" if _est.get("motivo") else ""))}
    if tipo == "rede":
        # CAMERA IP: o endereco ja' vem apontado pelo cadastro DESTE PC (dono, 25/11/2026) e a
        # credencial sai do arquivo local. Sem segredo configurado aqui, nao sobe: a tela diz o que falta.
        endereco = str(dispositivo or "").strip()
        if not endereco:
            return {"erro": "camera de rede sem endereco: cadastre o IP no app de captura"}
        if not segredo_camera.configurado(str(camera_id or fluxo_id or endereco)):
            return {"erro": ("camera de rede sem segredo configurado NESTA maquina: crie o arquivo "
                             f"{segredo_camera.caminho(str(camera_id or fluxo_id or endereco))} com uma "
                             "linha `usuario:senha` (o segredo nunca sai do PC de captura)")}
    if tipo == "radar":
        # A fonte do radar e' PLUGAVEL (decisao A do dono): arquivo `.drq` ou o radar da embarcacao por
        # TCP (`tcp://host:porta`). O que NAO esta' medido (protocolo de fio do radar original, placa de
        # aquisicao) segue declarado no plano — aqui so' entra o formato de quadro medido.
        fonte_radar = str(radar_fonte or "").strip()
        if not fonte_radar:
            return {"erro": "escolha a fonte do radar: um arquivo de sinal (.drq) ou tcp://host:porta"}
        if not fonte_radar.lower().startswith("tcp://") and not Path(fonte_radar).exists():
            return {"erro": f"arquivo de sinal do radar nao encontrado: {fonte_radar!r}"}
        if fonte_radar.lower().startswith("tcp://"):
            try:
                import radar_drq as _rd
                _rd.partir_fonte_tcp(fonte_radar)      # valida o endereco antes de subir o envio
            except ValueError as e:
                return {"erro": f"fonte de radar invalida: {e}"}
        if radar_modo not in ("ppi", "cru"):
            return {"erro": "modo de imagem do radar invalido: use 'ppi' (imagem de radar) ou 'cru'"}
        if radar_taxa not in ("volta", "30fps"):
            return {"erro": "taxa do radar invalida: use 'volta' (1 imagem por volta) ou '30fps'"}
    if tipo == "camera" and not (dispositivo or "").strip():
        disp = listar_dispositivos()
        dispositivo = disp.get("padrao_seletor") or disp.get("padrao") or DISPOSITIVO_PADRAO
    if tipo == "camera":
        # identidade pelo seletor unico (@device_pnp_...), nunca pelo nome amigavel: e' o que
        # permite DUAS cameras USB iguais conviverem (a 2a deixava de ser recusada como duplicata)
        dispositivo = _normalizar_dispositivo(dispositivo)
    nome = (rotulo or "").strip() or ("webcam do notebook" if tipo == "camera"
                                      else ("radar (sinal de arquivo)" if tipo == "radar" else "teste sintetico"))
    # a webcam do Windows (dshow) so abre UMA vez: dois envios da mesma camera brigam pelo dispositivo
    # e o segundo fica com quadro preto. Melhor recusar com recado claro do que pintar tela preta.
    if tipo == "camera" and _rele_do_gravador(camera_id):
        # A CAMERA E' A DO GRAVADOR (dono, 27/11/2026): o vivo NAO abre o dispositivo — ele le' o fluxo
        # que o gravador publica no mediamtx local. Assim nao ha' briga pela webcam (dshow abre uma vez)
        # e, principalmente, nao se passa por `liberar_camera()`, que era o que MATAVA o gravador
        # (5 blocos de 1 s e o laco morto — medido no PC real do dono).
        print(f"[envios] a camera {camera_id} e' do gravador (gravacao continua): o vivo le' o rele' "
              f"{_rele_do_gravador(camera_id)}", flush=True)
    elif tipo == "camera" and _camera_do_gravador(camera_id):
        # REGRA DURA (11/12/2026, medido no bordo do dono): a camera do GRAVADOR nao passa por aqui —
        # nem com o laco dele caido. `liberar_camera()` mata quem segura o dispositivo e, no bordo real,
        # derrubou o gravador/rele' (o envio do radar ao terra morreu no MESMO minuto). Se o rele' esta'
        # de pe', quem monta a fonte e' `_args_fonte_viva` (le' o rtsp do mediamtx local); se nao esta',
        # a resposta e' RECUSA com o caminho — quem reergue o gravador e' o supervisor dele.
        return {"erro": (f'a camera "{dispositivo}" e\' do gravador de HD desta maquina: com o gravador '
                         "de pe\' o envio ao vivo LE\' o rele\' (rtsp no mediamtx local) e nao abre o "
                         "dispositivo; com o gravador caido, espere ele voltar — o envio ao vivo NUNCA "
                         "solta o dispositivo do gravador"),
                "do_gravador": True}
    elif tipo == "camera":
        # a webcam do Windows (dshow) so abre UMA vez.
        # ORDEM IMPORTA (medido 18/11/2026): primeiro pergunta se ha' ENVIO VIVO segurando a camera;
        # so' depois de descartar isso e' que se limpa processo PRESO (ffmpeg que morreu sem soltar o
        # dispositivo). Fazendo a limpeza antes, o proprio envio que esta' no ar era morto em silencio
        # e o segundo envio era aceito — a tela preta que esta recusa existe para evitar.
        ocupado = _camera_em_uso(dispositivo)
        if not ocupado:
            # a webcam sempre volta sozinha: se algum processo anterior ficou preso segurando o
            # dispositivo (a rede caiu e o ffmpeg nao soltou a camera), libera ANTES de abrir de novo.
            livre = liberar_camera(dispositivo)
            if livre.get("liberados"):
                print(f"[envios] liberei a webcam \"{livre['dispositivo']}\": {livre['liberados']} processo(s) parado(s)",
                      flush=True)
            ocupado = _camera_em_uso(dispositivo)
        if ocupado:
            return {"erro": (f'a webcam "{dispositivo}" ja esta em uso pelo fluxo "{ocupado["rotulo"]}" '
                             f'(id {ocupado["id"]}). Pare esse envio antes de transmitir de novo.'),
                    "ocupada_por": ocupado}
        # O Windows solta o dshow um instante DEPOIS de o processo morrer: um PARAR/LIGAR rapido (o
        # agente do bordo faz exatamente isso) abria o novo `ffmpeg` antes da hora e ele morria com o
        # `"a camera nao abriu: pode estar em uso"` que o dono viu na 062. Espera a soltura (medida).
        esperou = _esperar_soltura_da_camera(dispositivo)
        if esperou:
            print(f"[envios] esperei {esperou}s o Windows soltar a webcam {dispositivo!r}", flush=True)
    slug_vivo = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", nome.lower())).strip("-")[:30].strip("-")
    ident = fluxo_id or f"vivo-{slug_vivo or tipo}"
    # Alvo do envio: POR CAMERA quando ha alvo gravado nesta camera (a cam-02, de cena mais
    # detalhada, nao tem por que usar o mesmo alvo da cam-01); sem alvo gravado, cai no padrao de
    # sempre — 1500k camera / 2500k sintetica, que e' o que ja' estava no ar. O MESMO numero vai
    # para a medicao E para o ffmpeg: antes a medicao media 3000k e o fluxo subia em 1500k, ou seja
    # o SSIM mostrado era de um ajuste que nao era o que ia para a rede.
    alvo_vivo = str(bitrate or "auto").strip()
    if alvo_vivo in ("", "auto"):
        alvo_vivo = alvo_da_camera(ident) or ("1500k" if tipo in ("camera", "radar", "rede") else "2500k")
    # Mede a QUALIDADE (SSIM) do MESMO ajuste antes de entrar no ar: a fonte ainda esta livre e a
    # tela mostra o numero com a hora. Se a medicao falhar, o envio segue — qualidade e informacao,
    # nao pode impedir a operacao. RADAR nao passa por aqui: a fonte e' SINAL, nao video, e a
    # comparacao de quadros (SSIM) nao tem o que comparar — dizer que mediu seria mentira.
    if tipo == "radar":
        print(f"[qualidade] {ident}: radar nao mede SSIM (a fonte e' sinal, nao video)", flush=True)
    else:
        try:
            import qualidade as _qualidade  # import tardio: qualidade tambem usa a ingestao
            # a fonte VAI junto: a medicao roda ANTES de o ffmpeg subir (a camera precisa estar livre), e
            # nesse instante o fluxo ainda nao existe em `ingestoes` — sem isto a medicao do envio ao vivo
            # respondia "fluxo nao encontrado" e o SSIM nunca aparecia para quem envia pela tela.
            dados_medicao = {"tipo": tipo, "resolucao": resolucao, "fps": fps, "bitrate_alvo": alvo_vivo,
                             "fonte": (f"dshow:{dispositivo}" if tipo == "camera"
                                       else (f"rtsp:{dispositivo}" if tipo == "rede"
                                             else f"lavfi:testsrc2:{resolucao}")),
                             # rede: o endereco identifica a fonte e a credencial sai do arquivo LOCAL
                             "endereco": (str(dispositivo or "") if tipo == "rede" else ""),
                             "camera_id": str(camera_id or ident or ""),
                             "srt_host": srt_host, "srt_port": srt_port}
            m = _qualidade.medir_se_preciso(ident, validade_s=600, segundos=8, bitrate=alvo_vivo,
                                            dados=dados_medicao)
            if m.get("ok") and m.get("ssim") is not None:
                extra = " (medicao reaproveitada)" if m.get("pulado") else f" em {m.get('segundos')}s ajuste {m.get('ajuste')}"
                print(f"[qualidade] {ident}: SSIM {m.get('ssim')}{extra}", flush=True)
            else:
                print(f"[qualidade] {ident}: nao medida: {m.get('erro')}", flush=True)
        except Exception as e:
            print(f"[qualidade] {ident}: nao medida ({type(e).__name__}: {e})", flush=True)
    return iniciar((radar_fonte if tipo == "radar" else f"live:{tipo}"), rotulo=nome, fluxo_id=ident,
                   bitrate=alvo_vivo, tipo=tipo, repetir=False,
                   dispositivo=dispositivo, resolucao=("1024x1024" if tipo == "radar" else resolucao),
                   fps=fps, embarcacao_id=embarcacao_id, srt_host=srt_host, srt_port=srt_port,
                   radar_modo=radar_modo, radar_taxa=radar_taxa,
                   camera_id=str(camera_id or ident or ""))


def _ps_do_liberar(nome: str, rpid: int = 0) -> str:
    """O PowerShell que mata quem segura a webcam — EXCLUINDO o gravador do HD (dono, 27/11/2026).

    Funcao separada `de proposito`: e' este texto que a prova de tela inspeciona. O ffmpeg do
    gravador abre a MESMA camera (tem `video=...` na linha de comando) e sem a exclusao do laco
    (`gravador.pid`), dos filhos dele e de qualquer processo do modulo de gravacao continua esta
    funcao o matava — 5 blocos de 1 s com "received signal 15" e o HD parado (medido no PC real).
    """
    # o seletor @device_pnp_... tem ? e # (curingas do -like): [ ] precisam de escape literal
    literal = str(nome or "").replace("[", "[[]").replace("]", "[]]")
    alvo = "*video=" + literal + "*"
    return ("$r = " + str(int(rpid or 0)) + "; Get-CimInstance Win32_Process | Where-Object { "
            "$_.ProcessId -ne $PID -and $_.ProcessId -ne $r -and $_.ParentProcessId -ne $r -and "
            "$_.CommandLine -and $_.CommandLine -like '" + alvo + "' -and "
            "$_.CommandLine -notlike '*gravacao_continua*' } | ForEach-Object { try { Stop-Process -Id "
            "$_.ProcessId -Force -ErrorAction Stop; $_.ProcessId } catch {} }")


def liberar_camera(dispositivo: str | None = None, espera: float = 1.5) -> dict:
    """Solta a webcam: mata quem estiver segurando o dispositivo (no Windows o dshow abre UMA vez).

    Caso real que motivou isto: a rede caiu, o ffmpeg ficou preso com o soquete SRT morto e
    continuou segurando a camera — o envio seguinte respondia "camera em uso" e a camera
    so voltava desligando e ligando na mao. Aqui ela volta sozinha, sem ninguem mexer no cabo.
    """
    nome = _normalizar_dispositivo(dispositivo or DISPOSITIVO_PADRAO)
    if os.name != "nt" or not nome:
        return {"dispositivo": nome, "liberados": 0, "pids": []}
    # O GRAVADOR DO HD E' O DONO DA CAMERA DO RADAR (dono, 27/11/2026): o texto do PowerShell (abaixo)
    # deixa de fora o proprio laco (`gravador.pid`), os filhos dele e os processos do modulo de gravacao.
    rpid = 0
    try:
        import gravacao_continua as _gc
        rpid = int(_gc.gravador_pid() or 0)
    except Exception:
        rpid = 0
    ps = _ps_do_liberar(nome, rpid)
    pids: list[int] = []
    try:
        bruto = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=30).stdout
        pids = [int(x) for x in (bruto or b"").decode("utf-8", "ignore").split() if x.strip().isdigit()]
    except Exception:
        pids = []
    if pids:
        # RASTRO NO LOG DO GRAVADOR (Fase 4 do plano de 27/11/2026): o kill era INVISIVEL do lado do
        # produto — do lado do gravador so' sobrava o "received signal 15". Agora fica escrito quem
        # liberou a camera, quantos e quais processos. (O gravador nao entra na lista: ele esta'
        # excluido acima e E' o dono da camera do radar.)
        try:
            import gravacao_continua as _gc
            _gc._log(f"o app liberou a camera \"{nome}\": {len(pids)} processo(s) parado(s) {pids}")
        except Exception:
            pass
        time.sleep(espera)  # o Windows leva um instante para soltar o dispositivo apos o kill
    return {"dispositivo": nome, "liberados": len(pids), "pids": pids}


def _camera_do_gravador(camera_id: str | None) -> bool:
    """Esta camera e' de ALGUM gravador desta maquina (`hd_cameras`), esteja o laco de pe' ou nao?

    REGRA DURA (11/12/2026, medido no bordo do dono): a camera do gravador NUNCA pode passar por
    `liberar_camera()` — e' ele que mata quem segura o dispositivo e, no bordo real, derrubou o
    gravador/rele' (gravador.log/`saida ? kbps` no repasse, 10:54, no mesmo minuto do
    `Could not run graph ... device already in use`). Diferente de `_rele_do_gravador`, aqui nao se
    pergunta se o rele' esta' servindo: pergunta-se se a camera e' do gravador — por isso vale
    tambem com o laco caido (quem sobe o gravador de novo e' o supervisor dele, nao o envio ao vivo).
    """
    alvo = str(camera_id or "").strip()
    if not alvo:
        return False
    try:
        import gravacao_continua as gc
        if gc.dono_da_camera(alvo):
            return True
        interno = gc.nome_da_camera_do_cadastro(alvo)
        return bool(interno) and interno in (gc.cameras_de_gravacao() or [])
    except Exception:  # noqa: BLE001 — sem o modulo da gravacao nao ha' camera de gravador
        return False


def _rele_do_gravador(camera_id: str | None) -> str:
    """O endereco do RELE' quando esta camera e' a do GRAVADOR (dono, 27/11/2026).

    O gravador segura a camera do radar 24h; se ele estiver de pe', o vivo tem de LER o fluxo dele
    (mediamtx local) em vez de abrir o mesmo dispositivo — abrir era o que matava o gravador.
    Devolve "" quando nao e' o caso (a camera nao e' a do gravador, ou o gravador nao esta de pe').
    """
    try:
        import gravacao_continua as gc
        if gc.dono_da_camera(camera_id or ""):
            # O RELE' DESSA CAMERA (08/12/2026): com duas cameras gravando (`hd_cameras` desde a 032),
            # o rele' de uma so' fazia o vivo abrir o `dshow` da segunda — e essa estava com o
            # gravador ("a camera nao abriu: pode estar em uso").
            return gc.url_do_relay(camera_id or "")
    except Exception:
        pass
    return ""


def _camera_em_uso(dispositivo: str | None, validade_s: int = 12) -> dict | None:
    """Diz se algum envio VIVO ainda esta segurando a mesma webcam (dshow nao compartilha o dispositivo)."""
    _migrar_uma_vez()      # a leitura da coluna `pid_criado_em` e' o que derrubava: migra antes de ler
    alvo = f"dshow:{_normalizar_dispositivo(dispositivo or DISPOSITIVO_PADRAO)}"
    with conexao() as c:
        for r in c.execute("""SELECT id, fluxo_id, rotulo, estado, atualizado_em, fonte, pid, pid_criado_em
                              FROM ingestoes
                              WHERE tipo='camera' AND fonte=? ORDER BY id DESC LIMIT 10""", (alvo,)):
            d = dict(r)
            if d["estado"] not in ("no_ar", "no ar", "iniciando"):
                continue
            # o processo tem que estar VIVO: depois de reiniciar a API o registro fica 'no_ar' mas o
            # ffmpeg morreu junto, e sem isso a camera parecia ocupada para sempre. E tem que ser o
            # MESMO processo (`_linha_viva`): um pid reciclado faria a camera parecer presa por outro.
            if not _linha_viva(d):
                continue
            try:
                idade = time.time() - dt.datetime.fromisoformat(d["atualizado_em"]).timestamp()
            except Exception:
                idade = 0
            if idade <= validade_s:
                return d
    return None


def envios_vivos(exceto_camera: str = "") -> int:
    """Quantos envios AO VIVO esta maquina esta' mandando agora (a gravacao do HD NAO entra na conta).

    `exceto_camera` tira o envio da propria camera que esta' sendo religada — senao um PARAR→LIGAR da
    mesma camera apareceria como dois envios e o teto recusaria a si mesmo.
    """
    excluir = str(exceto_camera or "").strip()
    try:
        _migrar_uma_vez()
        with conexao() as c:
            linhas = c.execute("""SELECT id, camera_id, estado, atualizado_em, pid, pid_criado_em
                                  FROM ingestoes
                                  WHERE tipo IN ('camera','radar','rede','sintetica')
                                  ORDER BY id DESC LIMIT 40""").fetchall()
    except Exception:  # noqa: BLE001
        return 0                      # sem leitura nao se inventa carga: quem decide e' o que da' para ver
    n = 0
    for r in linhas:
        d = dict(r)
        if d["estado"] not in ("no_ar", "no ar", "iniciando"):
            continue
        if not _linha_viva(d):
            continue                  # registro 'no_ar' de ffmpeg morto nao pesa
        if excluir and str(d.get("camera_id") or "") == excluir:
            continue
        n += 1
    return n


def _esperar_soltura_da_camera(dispositivo: str | None, janela_s: float = 4.0) -> float:
    """Espera o Windows SOLTAR o dispositivo depois de um envio recente da MESMA camera.

    Medido na Fase 4 da 062 (bordo `DESKTOP-78DSH57`, 14/12/2026): num PARAR seguido de LIGAR o `dshow`
    responde `Could not run graph ... device already in use` mesmo com o processo do envio anterior ja'
    morto — `_camera_em_uso` nao o ve' (pid morto), mas o handle UVC so' e' liberado um instante depois
    (e mais devagar com a CPU a 100%). Sem esta espera, o novo `ffmpeg` abre o dispositivo antes da hora
    e o envio morre com o `"em uso"` que o dono viu. Devolve quantos segundos esperou.
    """
    if os.name != "nt":
        return 0.0
    alvo = f"dshow:{_normalizar_dispositivo(dispositivo or DISPOSITIVO_PADRAO)}"
    try:
        with conexao() as c:
            r = c.execute("""SELECT MAX(COALESCE(parado_em, atualizado_em)) AS t FROM ingestoes
                             WHERE tipo='camera' AND fonte=?""", (alvo,)).fetchone()
        t = r["t"] if r is not None else None
        if not t:
            return 0.0
        idade = time.time() - dt.datetime.fromisoformat(t).timestamp()
        faltam = janela_s - idade
        if 0 < faltam:
            time.sleep(min(faltam, janela_s))
            return round(min(faltam, janela_s), 2)
    except Exception:  # noqa: BLE001 — a espera e' defesa: nunca pode impedir o envio
        return 0.0
    return 0.0


def maquina_de_captura() -> bool:
    """Esta maquina E' a de captura? (onde a entrada das cameras esta' plugada).

    Regra, nesta ordem:
      1) FATO FISICO: sem entrada de video que o ffmpeg enxergue NESTA maquina nao ha' captura possivel
         -> nao e' a maquina de captura (a VPS do lado terra carrega o `ground/ambiente.json` do bordo
         por engano e, sem esta regra, se declarava maquina de captura e tentava abrir dshow no Linux;
         medido em 19/11/2026: `ingestoes` 186-191 com "Unknown input format: 'dshow'");
      2) esta maquina E' o lado terra (`LECSOR_LADO_TERRA_API` aponta para ela mesma) -> nao captura;
      3) sobrou: e' a maquina de captura (o bordo ou a bancada com a entrada plugada).

    Sem ser a maquina de captura, quem manda ligar manda ORDEM para o bordo (a tela do lado terra so'
    enfileira a ordem; quem abre a entrada e' o PC de bordo).
    """
    try:
        disp = listar_dispositivos()
    except Exception:  # noqa: BLE001 — ambiente sem ffmpeg nao pode derrubar a checagem
        return False
    if not (disp.get("video") or disp.get("dispositivos")):
        return False
    base_terra = (os.environ.get("LECSOR_LADO_TERRA_API") or "").strip()
    if base_terra:
        try:
            from ferramentas import eh_esta_maquina

            if eh_esta_maquina(base_terra):
                return False
        except Exception:  # noqa: BLE001
            pass
    return True


def prontidao_das_cameras() -> dict:
    """Estado de STAND-BY por camera DESTA maquina, para a tela dizer a verdade ANTES do cliente ativar.

    Regra do produto (dono, 19/11/2026): o sinal chega dividido (split) o tempo todo e o nosso sistema
    transmite so' quando o cliente ativa o canal. Entao, em repouso:

      - nenhum ffmpeg roda e o dispositivo NAO fica aberto (stand-by de verdade);
      - `pronta`   = dispositivo existe nesta maquina e nenhum envio o ocupa;
      - `no_ar`    = ha' envio vivo deste fluxo (pid vivo);
      - `em_uso`   = outro envio vivo esta' segurando o mesmo dispositivo (dshow abre uma vez);
      - `ausente`  = o dispositivo do ultimo envio nao aparece mais na maquina (cabo/USB fora).

    Nao abre camera nenhuma para responder: usa a lista que o ffmpeg ja' entrega (`-list_devices`).
    """
    disp = listar_dispositivos()
    # `dispositivos` vem em LINHAS (dict com video/audio/seletor/rotulo): o nome e' x["video"].
    # Antes eu tratava a lista como se fosse de textos e a rota devolvia
    # "AttributeError: 'dict' object has no attribute 'strip'" (medido no teste).
    locais = {_normalizar_dispositivo(str((x or {}).get("video") or x)) for x in (disp.get("dispositivos") or [])} \
        if disp.get("dispositivos") else set(_normalizar_dispositivo(x) for x in disp.get("video") or [])
    with conexao() as c:
        ultimos = {}
        for r in c.execute("SELECT id, fluxo_id, fonte, pid, estado FROM ingestoes ORDER BY id DESC"):
            ultimos.setdefault(dict(r)["fluxo_id"], dict(r))
        cameras = [dict(x) for x in c.execute("SELECT id, rotulo, fluxo_id, ip, porta, protocolo, canal, "
                                              "ativo FROM cameras ORDER BY rotulo")]
    saida = {"maquina_de_captura": maquina_de_captura(), "dispositivos": sorted(locais),
             "cameras": []}
    for cam in cameras:
        ult = ultimos.get(cam["fluxo_id"]) or {}
        dispositivo = (ult.get("fonte") or "").replace("dshow:", "")
        estado, motivo = "pronta", ""
        endereco = endereco_da_camera(cam)
        if cam.get("ip"):
            # CAMERA DE REDE (25/11/2026): nao ha dispositivo dshow para conferir. A tela precisa saber
            # duas coisas: PARA ONDE o app esta' apontando e se o segredo existe NESTA maquina.
            vivo = _envio_vivo_do_fluxo(cam["fluxo_id"])
            if not segredo_camera.configurado(str(cam["id"])):
                estado, motivo = "sem_segredo", ("falta o segredo nesta maquina: crie o arquivo "
                                                 + str(segredo_camera.caminho(str(cam["id"])))
                                                 + " com uma linha `usuario:senha`")
            elif vivo:
                estado, motivo = "no_ar", f"no ar desde {vivo.get('atualizado_em') or ''}"
            else:
                estado, motivo = "pronta", f"apontando para {endereco}"
        elif not locais:
            estado, motivo = "sem_dispositivo", disp.get("motivo") or "o ffmpeg nao encontrou entrada de video nesta maquina"
        else:
            vivo = _envio_vivo_do_fluxo(cam["fluxo_id"])
            if vivo:
                estado, motivo = "no_ar", f"no ar desde {vivo.get('atualizado_em') or ''}"
            elif dispositivo and _normalizar_dispositivo(dispositivo) not in locais:
                estado, motivo = "ausente", ("o dispositivo do ultimo envio nao esta' nesta maquina: "
                                             "confira o cabo/USB do split")
            else:
                dono = _camera_em_uso(dispositivo or None)
                if dono:
                    estado, motivo = "em_uso", f"em uso pelo envio {dono.get('fluxo_id')}"
        rede = bool(str(cam.get("ip") or "").strip())
        saida["cameras"].append({"id": cam["id"], "rotulo": cam["rotulo"], "fluxo_id": cam["fluxo_id"],
                                 "estado": estado, "motivo": motivo,
                                 "tipo": ("rede" if rede else "usb"),
                                 "aponta_para": (endereco if rede else _normalizar_dispositivo(dispositivo or "")),
                                 "segredo_configurado": (segredo_camera.configurado(str(cam["id"])) if rede else None),
                                 "dispositivo": _normalizar_dispositivo(dispositivo or "")})
    return saida


def _envio_vivo_do_fluxo(fluxo_id: str) -> dict | None:
    """O envio deste fluxo esta' DE PÉ agora? (pid vivo — registro 'no_ar' de ffmpeg morto nao conta)"""
    with conexao() as c:
        linhas = [dict(x) for x in c.execute("SELECT id, fluxo_id, estado, pid, atualizado_em "
                                             "FROM ingestoes WHERE fluxo_id=? ORDER BY id DESC LIMIT 5",
                                             (fluxo_id,))]
    for d in linhas:
        if d.get("estado") in ("no_ar", "no ar", "iniciando") and _processo_vivo(d.get("pid")):
            return d
    return None


def _criado_em_da_linha(linha) -> float:
    """A hora de criacao (epoch) do processo desta ingestao, gravada ao subir. 0.0 = nao sei.

    Linha antiga (sem o campo) devolve 0.0 — e `processos.mesmo_processo` com 0.0 diz "nao da' para
    provar", que e' o certo: nao se derruba processo alheio por causa de linha velha.
    """
    try:
        return float(linha["pid_criado_em"] or 0.0)
    except Exception:
        return 0.0


def _linha_viva(d) -> bool:
    """O processo DESTA linha de `ingestoes` ainda esta' de pe' **e e' o mesmo** (pid nao basta)?

    Sem `pid_criado_em` (linha antiga) cai no `_processo_vivo` de sempre: aqui o lado seguro e' NAO
    declarar a camera livre (soltar por engano derruba um envio vivo), entao um campo ausente nao vira
    "morto". Com o campo, um pid reciclado (a criacao de agora e' muito mais nova) conta como morto.
    """
    pid = d.get("pid")
    if not _processo_vivo(pid):
        return False
    criado = _criado_em_da_linha(d)
    return processos.mesmo_processo(pid, criado) if criado else True


def _processo_vivo(pid) -> bool:
    if not pid:
        return False
    try:
        # texto=False + decodificacao tolerante: a saida do tasklist neste Windows vem na pagina
        # OEM (cp850/cp1252) e o text=True levantava UnicodeDecodeError numa thread interna,
        # sujando o log a cada chamada.
        bruto = subprocess.run(["tasklist", "/FI", f"PID eq {int(pid)}", "/NH"],
                               capture_output=True, timeout=5).stdout
        saida = (bruto or b"").decode("utf-8", "ignore") or (bruto or b"").decode("cp850", "ignore")
        return str(int(pid)) in saida
    except Exception:
        # NAO usar `os.kill(pid, 0)` aqui: MEDIDO em 27/11/2026 que no Windows ele MATA o processo
        # (`TerminateProcess`), nao apenas responde "existe". `processos.vivo` so' OLHA.
        return processos.vivo(pid)


def limpar_vivos_mortos() -> int:
    """Marca como parado o envio que ficou 'no_ar' mas cujo ffmpeg morreu (ex.: reinicio da API).

    Sem isso a camera parecia ocupada para sempre e o proximo envio era recusado sem motivo real.

    RETOMA (dono, 08/12/2026: *"a cam 1 nao transmite mais no player de transmissao ao vivo"*):
    depois de marcar, o MESMO envio e' RELIGADO pela propria receita guardada na linha — o que o
    admin tinha no ar volta sozinho. Marcar e' certo (o registro ficava 'no_ar' com o ffmpeg morto,
    e a camera parecia ocupada), mas so' marcar deixava o fluxo parado para sempre: era preciso
    caca-lo na tela e subir de novo na mao. Quem o usuario PAROU nao entra aqui — o `parar()` grava
    'parado', e esta passada so' olha o que estava 'no_ar'/'iniciando' com o processo ja' morto.
    """
    n = 0
    mortos: list = []
    with conexao() as c:
        # .fetchall() ANTES de escrever: ler e escrever na MESMA conexao com o cursor aberto
        # faz o SQLite tentar subir de leitura para escrita e devolver 'database is locked'
        # na hora, sem respeitar o busy_timeout — era isso que derrubava a API no boot.
        linhas = c.execute("""SELECT id, pid, rotulo, fonte, tipo, resolucao, fps_nativo, bitrate_alvo,
                                     srt_host, camera_id, fluxo_id FROM ingestoes
                               WHERE estado IN ('no_ar','no ar','iniciando')""").fetchall()
        for r in linhas:
            if not _processo_vivo(r["pid"]):
                c.execute("""UPDATE ingestoes SET estado='erro',
                             erro=COALESCE(NULLIF(erro,''),'o envio caiu quando o servico foi reiniciado'),
                             atualizado_em=? WHERE id=?""", (agora(), r["id"]))
                n += 1
                mortos.append(dict(r))
    if n:
        print(f"[envios] {n} envio(s) vivo(s) marcados como parados no inicio (processo morto)", flush=True)
    for d in mortos:
        _retomar_envio(d)
    return n


def _retomar_envio(d: dict) -> dict:
    """Religa UM envio que o reinicio derrubou, pela receita da propria linha (fonte, alvo, rotulo).

    Nao inventa: linha sem receita (tipo desconhecido, ou `fonte` fora dos formatos que o `ao_vivo`
    grava) so' avisa no log. A `fonte` ja' vem no formato da origem: `dshow:<dispositivo>` (camera),
    `rtsp:<endereco>` (camera de rede), `radar:<arquivo>:<modo>:<taxa>` — e o resto e' a MESMA
    chamada do `ao_vivo`, com o mesmo alvo e o mesmo rotulo. Devolve o registro do `ao_vivo`
    (com `erro` quando nao subiu).
    """
    tipo = str(d.get("tipo") or "")
    fonte = str(d.get("fonte") or "")
    try:
        comuns = dict(rotulo=d.get("rotulo"), fluxo_id=d.get("fluxo_id"),
                      bitrate=str(d.get("bitrate_alvo") or "auto"),
                      srt_host=str(d.get("srt_host") or "127.0.0.1"),
                      camera_id=str(d.get("camera_id") or ""),
                      resolucao=str(d.get("resolucao") or "1920x1080"),
                      fps=int(d.get("fps_nativo") or 30))
        if tipo == "camera" and fonte.startswith("dshow:"):
            res = ao_vivo(tipo="camera", dispositivo=fonte[len("dshow:"):], **comuns)
        elif tipo == "rede" and fonte.startswith("rtsp:"):
            res = ao_vivo(tipo="rede", dispositivo=fonte[len("rtsp:"):], **comuns)
        elif tipo == "radar" and fonte.startswith("radar:"):
            partes = fonte[len("radar:"):].rsplit(":", 2)
            res = ao_vivo(tipo="radar", radar_fonte=partes[0], radar_modo=partes[1], radar_taxa=partes[2], **comuns)
        elif tipo == "sintetica":
            res = ao_vivo(tipo="sintetica", **comuns)
        else:
            print(f"[envios] nao retomei {d.get('rotulo')!r}: tipo {tipo!r} nao tem receita de retomada",
                  flush=True)
            return {"erro": f"tipo {tipo!r} sem receita de retomada"}
    except Exception as e:  # noqa: BLE001
        print(f"[envios] nao retomei {d.get('rotulo')!r}: {type(e).__name__}: {e}", flush=True)
        return {"erro": f"{type(e).__name__}: {e}"}
    if res.get("erro"):
        print(f"[envios] nao retomei {d.get('rotulo')!r}: {res['erro']}", flush=True)
    else:
        print(f"[envios] retomei {d.get('rotulo')!r} (id {res.get('id')})", flush=True)
    return res


def _sondar_publicado(ident: int, fluxo_id: str) -> None:
    """Corrige a resolucao/fps do fluxo vivo com o que o mediamtx REALMENTE publicou.

    Sem isso a linha guardava o NOME do dispositivo no lugar da resolucao, e o bruto equivalente
    (usado para dizer compressao e banda economizada) ficava sem base de calculo.
    """
    for espera in (3, 3, 4, 5, 6, 8, 10):
        time.sleep(espera)
        try:
            saida = subprocess.run([caminho_ffprobe(), "-v", "error", "-select_streams", "v:0",
                                    "-show_entries", "stream=width,height,avg_frame_rate", "-of", "json",
                                    f"rtsp://127.0.0.1:8554/{fluxo_id}"],
                                   capture_output=True, text=True, timeout=15).stdout
            st = (json.loads(saida or "{}").get("streams") or [{}])[0]
            if not (st.get("width") and st.get("height")):
                continue
            fps = None
            taxa = st.get("avg_frame_rate") or ""
            if "/" in taxa and taxa != "0/0":
                cima, _, baixo = taxa.partition("/")
                try:
                    fps = round(float(cima) / float(baixo or 1), 2)
                except Exception:
                    fps = None
            with conexao() as c:
                c.execute("UPDATE ingestoes SET resolucao=?, fps_nativo=COALESCE(?, fps_nativo) WHERE id=?",
                          (f"{st['width']}x{st['height']}", fps, ident))
            print(f"[envios] {fluxo_id}: resolucao publicada {st['width']}x{st['height']}@{fps} fps", flush=True)
            return
        except Exception:
            continue
