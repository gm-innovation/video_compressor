#!/usr/bin/env python3
"""GRAVACAO CONTINUA no PC de captura (dono, 19/11/2026).

Palavras do dono:

> "no computador de captura precisamos preparar o app para que em determinados casos termos um hd salvando
> full time as imagens do radar de oleo, as imagens devem ser comprimidas e guardadas para eventuais
> pesquisas, ou seja, mesmo que o cliente nao acione o streaming do radar de oleo, as imagens estarao
> sendo comprimidas e gravadas full time, o cliente pode acessar as imagens a qualquer momento"

> "nao precisaremos mais fazer o trabalho de conversao dos dados do radar de oleo em video, receberemos as
> imagens ja compiladas via hdmi, elas seguem o mesmo protocolo das cameras, recebemos as imagens,
> comprimimos, e enviamos (no caso do radar de oleo, gravamos tambem)"

> "pode ir gravando e quando acabar o espaco comeca a gravar por cima do mais antigo"

E a linha do tempo (para o cliente achar pelo horario):
> escolha do dono: "blocos menores e' o melhor, ate' mesmo pra encontrar os horarios na linha do tempo,
> pois o cliente vai procurar na linha do tempo de acordo com data e hora, podendo ser por filtro ou linha
> do tempo arrastavel"

Como funciona:
  * um ffmpeg proprio (o `gravador`), SEPARADO do streaming, abre a entrada de video (`dshow:<dispositivo>`)
    e grava em BLOCOS CURTOS num diretorio do HD local, com `-segment_atclocktime` (o bloco comeca no
    minuto cheio — e' o que faz a linha do tempo bater com o relogio);
  * o NOME do bloco carrega o inicio (bloco-AAAAMMDD-HHMMSS.mp4): responder "o que existe entre 14:03 e
    14:37" e' filtrar nome de arquivo, sem abrir video nenhum;
  * RETENCAO = ANEL: quando o espaco do volume acaba, o bloco MAIS ANTIGO e' apagado e a gravacao NAO para
    (o dono: "quando acabar o espaco comeca a gravar por cima do mais antigo");
  * nao depende de internet, de sessao nem da flag: e' a memoria local do radar;
  * nasce DESLIGADA — quem liga e' o ADMIN, pelo botao da tela: terra publica a configuracao
    `gravacao_continua` (0/1), o bordo OLHA e aplica, escrevendo o DESEJO no `ligada.txt` do HD
    (`LECSOR_HD_DIR`) — o `LECSOR_GRAVACAO_CONTINUA=1` fica so' como padrao da INSTALACAO.

Uso:
    python ground/gravacao_continua.py                 # fica vivo, garantindo os blocos
    python ground/gravacao_continua.py --uma-vez       # uma passada (teste)
    python ground/gravacao_continua.py --estado        # so' mostra o estado e sai

Ambiente:
    LECSOR_GRAVACAO_CONTINUA   liga/desliga (1/0). Ausente = DESLIGADA.
    LECSOR_HD_DIR              onde os blocos ficam (padrao: ground/hd)
    LECSOR_BLOCO_SEGUNDOS      tamanho do bloco (padrao 60)
    LECSOR_HD_RESERVA_MB       espaco que NAO pode ser usado (padrao 512 MB) — ao bater, o mais antigo sai
    LECSOR_HD_DISPOSITIVO      dispositivo de video (dshow) — o radar no HDMI
    LECSOR_HD_CAMERA           rotulo/camera_id que o bloco serve (padrao: radar)
    LECSOR_HD_BITRATE          perfil de compressao (padrao 1500k)
    LECSOR_HD_RESOLUCAO        resolucao (padrao 1280x720)
    LECSOR_HD_FPS              quadros por segundo (padrao 30)

A ESCOLHA DO ADMIN (dono, 27/11/2026 — "qual disco e quanto dele") NAO usa variavel de ambiente: fica no
arquivo `ground/hd/config.json` (`{"disco": "D:\\", "pasta": "...", "cota_gb": 500}`), gravado pela rota
local quando a config publicada de terra chega. A escolha vence o padrao e perde para o `LECSOR_HD_DIR`
(override de bancada). O arquivo mora em lugar FIXO — trocar de disco nao apaga a escolha.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import processos  # noqa: E402  (identidade de processo: um pid sozinho NAO e' identidade)
import sem_janela  # noqa: E402  (nenhuma janela de console no Windows; ver ground/sem_janela.py)

RAIZ = pathlib.Path(__file__).resolve().parent.parent

# A CAMERA QUE O PRODUTO SEMPRE TEVE (feature 010, F4). O nome dela NAO muda: os arquivos de estado
# (`gravador.pid`, `ligada.txt`) e a pasta plana dos blocos continuam sendo os dela — a atualizacao do
# bordo instalado nao pode perder o desejo que o admin ja' deu nem sumir com o acervo (D-04).
CAMERA_PADRAO = "radar"
NOME_BLOCO = re.compile(r"^bloco-(\d{8})-(\d{6})\.(?:mp4|ts)$")
LOG_DIR = RAIZ / "ground" / "hd"

# ------------------------------------------------------------------ O RELE' (dono, 27/11/2026)
# A camera do radar so' abre UMA vez (dshow) e o GRAVADOR e' quem a segura 24h. Sem isto, quando o
# cliente pedia o vivo da MESMA camera o app "liberava" o dispositivo (matando o gravador — medido em
# 27/11/2026: 5 blocos de 1 s e o laco morto) ou o vivo nao subia. Com o rele', o gravador PUBLICA o
# fluxo que ja' comprimiu no mediamtx DESTA maquina, e o vivo le' dali — ninguem abre a camera duas
# vezes. O caminho do rele' tem prefixo fixo e NAO entra no repasse para o lado terra (senao a banda
# iria embora 24h por dia): quem publica para o mundo e' o envio do vivo, so' quando alguem pede.
PREFIXO_DO_RELAY = "gravador-"
MEDIAMTX_RTSP = "127.0.0.1:8554"     # `rtspAddress` do ground/mediamtx.yml
MEDIAMTX_SRT = "127.0.0.1:8890"      # `srtAddress` do ground/mediamtx.yml


def acervo_ligado() -> bool:
    """O ACERVO CONTINUO nasce DESLIGADO (feature 010, F2).

    Ligado (`LECSOR_ACERVO=1`), o gravador escreve blocos TS com o relogio CONTINUANDO entre blocos e
    cada bloco fechado e' ANEXADO a um arquivo unico (`ground/acervo_continuo.py`) — a decisao D-01 do
    dono (01/12/2026): *"D-01 tem que manter o mesmo arquivo"*. Desligado, tudo fica como na 0.42.0
    (blocos mp4 fragmentados), que e' o que o produto publica ate' esta feature fechar.
    """
    return (os.environ.get("LECSOR_ACERVO") or "").strip().lower() in ("1", "on", "true", "sim", "ligado")


def _acervo():
    """O modulo do acervo continuo — importado SO' quando o acervo esta' ligado (import tardio).

    Assim o produto da 0.42.0 (acervo desligado) nem carrega o modulo, e um erro la' dentro nao derruba
    o gravador de quem nao usa a feature.
    """
    aqui = str(pathlib.Path(__file__).resolve().parent)
    if aqui not in sys.path:
        sys.path.insert(0, aqui)
    import acervo_continuo  # noqa: PLC0415
    return acervo_continuo


def relay_ligado() -> bool:
    """O rele' nasce LIGADO (e' o que deixa o gravador e o vivo conviverem). `LECSOR_HD_RELAY=0` desliga."""
    v = (os.environ.get("LECSOR_HD_RELAY") or "").strip().lower()
    return v not in ("0", "nao", "não", "no", "false", "off")


def _endereco_do_mediamtx(qual: str) -> str:
    if qual == "srt":
        return (os.environ.get("LECSOR_MEDIAMTX_SRT") or "").strip() or MEDIAMTX_SRT
    return (os.environ.get("LECSOR_MEDIAMTX_RTSP") or "").strip() or MEDIAMTX_RTSP


def _id_do_cadastro(cam: str) -> str:
    """O ID do cadastro (`cam-device-...`) de uma camera, dada pelo ID ou pelo `fluxo_id`. "" sem cadastro."""
    alvo = str(cam or "").strip()
    if not alvo:
        return ""
    try:
        db = _modulo_da_api()
        if db:
            with db.conexao() as c:
                r = c.execute("SELECT id FROM cameras WHERE id=? OR fluxo_id=?", (alvo, alvo)).fetchone()
                if r:
                    return str(r["id"] or "").strip()
    except Exception:  # noqa: BLE001 — sem cadastro a comparacao cai nos nomes
        return ""
    return ""


def _da_camera_de_sempre(cam: str) -> bool:
    """Esta camera e' a de SEMPRE (a que o `resolucao()` devolve e que os blocos planos chamam "radar")?"""
    try:
        return bool(cam) and cam == str(resolucao().get("camera") or "").strip()
    except Exception:  # noqa: BLE001
        return False


def _apelidos(cam: str) -> set:
    """Todas as formas de falar DESTA camera: nome interno, id do cadastro e o caminho do rele'.

    A tela do cliente e o agente do bordo falam por id do cadastro; o gravador fala pelo nome interno
    ("radar" para a camera de sempre); o mediamtx fala pelo caminho do rele' ("gravador-..."). O vivo
    pode receber qualquer um dos tres.
    """
    v = {str(cam or "").strip()}
    if cam and _da_camera_de_sempre(cam):
        v.add(CAMERA_PADRAO)
    if str(cam or "").strip() == CAMERA_PADRAO:
        try:
            v.add(str(resolucao().get("camera") or "").strip())
        except Exception:  # noqa: BLE001
            pass
    i = _id_do_cadastro(cam)
    if i:
        v.add(i)
        if _da_camera_de_sempre(i):
            v.add(CAMERA_PADRAO)
    v.discard("")
    v |= {PREFIXO_DO_RELAY + x for x in list(v)}
    return v


def fluxo_do_relay(cam: str = "") -> str:
    """O nome do caminho no mediamtx local: `gravador-<fluxo_id>` DA CAMERA `cam`.

    Sem `cam`, e' a camera desta instancia (`camera_id()`) — o gravador de CADA camera publica o SEU
    caminho (a instancia recebe a camera em `LECSOR_HD_CAMERA`). Usa o `fluxo_id` do cadastro (o mesmo
    nome que o vivo publica) para a tela e o mediamtx falarem a mesma lingua; sem cadastro, cai no id
    e, em ultimo caso, no rotulo do perfil.
    """
    alvo = str(cam or "").strip() or camera_id()
    fluxo = ""
    try:
        db = _modulo_da_api()
        if db:
            with db.conexao() as c:
                r = c.execute("SELECT fluxo_id FROM cameras WHERE id=? OR fluxo_id=?",
                              (alvo, alvo)).fetchone()
                if r:
                    fluxo = str(r["fluxo_id"] or "").strip()
    except Exception:  # noqa: BLE001
        fluxo = ""
    return PREFIXO_DO_RELAY + (fluxo or alvo or "radar")


def url_do_relay(cam: str = "") -> str:
    """Onde o vivo LE' o fluxo do gravador DA CAMERA `cam` (RTSP no mediamtx desta maquina)."""
    return f"rtsp://{_endereco_do_mediamtx('rtsp')}/{fluxo_do_relay(cam)}"


def destino_do_relay(cam: str = "") -> str:
    """Para onde o gravador PUBLICA o rele' DA CAMERA `cam` (SRT no mediamtx desta maquina)."""
    return (f"srt://{_endereco_do_mediamtx('srt')}?mode=caller&latency=200&pkt_size=1316"
            f"&streamid=publish:{fluxo_do_relay(cam)}")


def camera_do_gravador() -> str:
    """A camera cujo dispositivo o gravador segura (para o vivo saber de quem e' a camera)."""
    return camera_id()


def gravador_de_pe(nome: str = "") -> bool:
    """O laco do gravador DESSA camera esta' VIVO agora (a medida, nao o desejo)."""
    return _laco_vivo(nome)


def dono_da_camera(camera_id_ou_fluxo: str) -> bool:
    """Esta camera e' de ALGUM gravador DESTA maquina E o gravador DELA esta' de pe'? (o vivo le' o rele').

    POR CAMERA (dono, 08/12/2026): a feature 032 pos DUAS cameras gravando (`hd_cameras`) e esta funcao,
    escrita para UMA so', nao reconhecia a segunda — o vivo abria o `dshow` direto e morria com "a camera
    nao abriu: pode estar em uso por outro envio". Medido no bordo do dono: `envios_mortos` ingestao 457,
    "USB Video (1)", 17:12:16. Compara por id do cadastro, por `fluxo_id`, pelo nome interno e pelo
    caminho do rele' — a tela, o agente do bordo e o vivo falam dos tres jeitos.
    """
    alvo = str(camera_id_ou_fluxo or "").strip()
    if not alvo or not relay_ligado():
        return False
    alvo = _id_do_cadastro(alvo) or alvo
    candidatas = [c for c in (cameras_de_gravacao() or []) if c]
    # A camera DESTA instancia entra sempre na lista: e' por ela que o gravador de UMA camera responde
    # (a compatibilidade do bordo instalado nao pode depender de a escolha do admin estar preenchida).
    try:
        atual = camera_id()
    except Exception:  # noqa: BLE001
        atual = ""
    if atual and atual not in candidatas:
        candidatas.append(atual)
    for cam in candidatas:
        if alvo in _apelidos(cam):
            return gravador_de_pe(cam)
    return False


def _garantir_uma() -> dict:
    """O gravador DESTA camera TEM de estar de pe' enquanto o desejo do admin for LIGADO.

    Medido em 27/11/2026: o laco morreu calado as 13:20:29 (o `gravador.pid` ficou no disco e ninguem
    o reergueu) — o HD ficou sem blocos novos e a tela so' dizia "nao esta' de pe'". Quem chama isto e'
    o servidor, de tempo em tempo.
    """
    if not ligada():
        return {"ok": True, "ligada": False, "motivo": "desligada pelo desejo"}
    if not dispositivo():
        r = resolucao(recarregar=True)
        return {"ok": False, "ligada": True, "motivo": f"sem dispositivo de video: {r.get('motivo') or ''}"}
    subido = _subir_gravador()   # 0 = ja' estava de pe' (ou nao subiu — conferido logo abaixo)
    if subido:
        _log(f"gravador reerguido (pid {subido}) — o laco anterior tinha morrido com o desejo ligado")
    # O supervisor NAO pode achar que esta' tudo bem so' porque pediu para subir (dono, 27/11/2026: o
    # laco morreu calado e nada o reergueu). Se depois de garantir o laco nao esta' de pe', isto e'
    # falha declarada — e vai com motivo para a tela e para o catalogo de terra.
    if not _laco_vivo():
        motivo = "o laco do gravador nao subiu (veja ground/hd/log/gravacao-continua.log)"
        _log(f"aviso: {motivo}")
        return {"ok": False, "ligada": True, "subido": subido, "pid": gravador_pid(),
                "motivo": motivo, "gravando": False}
    return {"ok": True, "ligada": True, "subido": subido, "pid": gravador_pid(),
            "gravando": gravando_agora()}


def garantir() -> dict:
    """O supervisor de TODAS as cameras da instalacao (feature 010, F4).

    Com UMA camera (a de sempre) o resultado e' o de sempre — o bordo instalado nao muda em nada. Com
    mais de uma (a instalacao declara `LECSOR_HD_CAMERAS=radar,flir`), cada uma tem o seu laco, o seu
    `gravador[-<camera>].pid`, o seu desejo e a sua pasta de blocos: era isto (e so' isto) que o probe
    0203 mediu como vermelho — a segunda camera encontrava o pid da primeira de pe' e nao subia nada, e
    um desejo unico fazia "desligar a flir" desligar o radar.
    """
    # 074/F9: antes de subir gravador nenhum, o app ve' se a ATUALIZACAO preservou acervo — e, se sim,
    # aponta a escolha para ele e declara (log) quantos blocos foram salvos.
    try:
        assumir_acervo_preservado()
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: nao consegui tratar o acervo preservado na atualizacao ({type(e).__name__}: {e})")
    cameras = cameras_de_gravacao()
    if len(cameras) == 1:
        return _garantir_uma()
    anterior = os.environ.get("LECSOR_HD_CAMERA")
    por_camera: dict = {}
    try:
        for cam in cameras:
            os.environ["LECSOR_HD_CAMERA"] = cam
            por_camera[cam] = _garantir_uma()
    finally:
        if anterior is None:
            os.environ.pop("LECSOR_HD_CAMERA", None)
        else:
            os.environ["LECSOR_HD_CAMERA"] = anterior
    return {"ok": all(v.get("ok") for v in por_camera.values()),
            "ligada": any(v.get("ligada") for v in por_camera.values()),
            "cameras": por_camera}


def _arquivo_do_desejo(nome: str = "") -> pathlib.Path:
    """O DESEJO do admin (ligar/desligar) mora em ARQUIVO, dentro do HD da gravacao (dono, 26/11/2026).

    E' o que o botao do admin escreve (config publicada -> o bordo OLHA -> API local -> aqui) e o que o
    laco vivo obedece. Fica junto dos blocos (`LECSOR_HD_DIR`) para nao sujar o pacote e para o teste
    poder apontar para uma pasta temporaria. Sem isso, ligar exigiria mexer em variavel de ambiente e
    reiniciar o servico — e o admin so' tem a tela."""
    return diretorio() / f"ligada{_sufixo_do_estado(nome)}.txt"


def desejo(nome: str = "") -> str:
    """O que o admin pediu: "" (nunca decidido), "0" (desligar) ou "1" (ligar)."""
    try:
        v = _arquivo_do_desejo(nome).read_text(encoding="utf-8").strip()
    except Exception:
        return ""
    return v if v in ("0", "1") else ""


def ligada(nome: str = "") -> bool:
    """A gravacao continua esta' ligada?

    Quem manda e' o DESEJO escrito pela tela (arquivo); sem ele, vale a variavel de ambiente da
    instalacao (LECSOR_GRAVACAO_CONTINUA); ausente = DESLIGADA (nasce desligada)."""
    d = desejo(nome)
    if d == "1":
        return True
    if d == "0":
        return False
    v = (os.environ.get("LECSOR_GRAVACAO_CONTINUA") or "").strip().lower()
    return v in ("1", "sim", "true", "on", "ligada")


def _arquivo_do_pid(nome: str = "") -> pathlib.Path:
    return diretorio() / f"gravador{_sufixo_do_estado(nome)}.pid"


def _pid_vivo(pid: int) -> bool:
    """Existe processo com este pid? (nao diz de QUEM ele e' — para isso ver `_laco_vivo`).

    MEDIDO NESTA MAQUINA em 27/11/2026: `os.kill(pid, 0)` no Windows **MATA** o processo (chama
    `TerminateProcess`), nao apenas "pergunta se existe" como no Linux — conferido com um processo
    de teste: `os.kill(pid, 0)` o fez sair com codigo `0xC000013A`. Era o codigo daqui: entao TODA
    checagem de vida do gravador (o supervisor, a tela, o `gravador_de_pe`) DERRUBAVA o proprio laco
    que estava conferindo — e o `_subir_gravador` respondia "ja' estava de pe'". A checagem passa a
    ser pelo `processos` (psutil/WMI), que so' OLHA.
    """
    return processos.vivo(pid)


def _linhas_do_pid(nome: str = "") -> list[str]:
    try:
        return [x.strip() for x in _arquivo_do_pid(nome).read_text(encoding="utf-8").splitlines() if x.strip()]
    except Exception:
        return []


def gravador_pid(nome: str = "") -> int:
    linhas = _linhas_do_pid(nome)
    try:
        return int(linhas[0]) if linhas else 0
    except ValueError:
        return 0


def gravador_criado_em(nome: str = "") -> float:
    """Quando o laco do gravador nasceu (epoch), gravado na 2a linha do `gravador.pid`.

    Arquivo antigo (so' o pid): vale a hora do ARQUIVO como piso — e' o suficiente para provar que um
    pid nao foi reciclado (um pid reciclado nasceu DEPOIS do arquivo). 0.0 = nao sei.
    """
    linhas = _linhas_do_pid(nome)
    if len(linhas) >= 2:
        try:
            return float(linhas[1])
        except ValueError:
            return 0.0
    try:
        return _arquivo_do_pid(nome).stat().st_mtime
    except OSError:
        return 0.0


def _laco_vivo(nome: str = "") -> bool:
    """O laco do gravador esta' de pe' **E e' o NOSSO** (pid + hora de criacao)?

    Um pid sozinho nao serve (o Windows recicla numero): sem a hora de criacao, um pid reciclado faz
    o supervisor achar que o gravador esta' no ar quando o dono dele ja' morreu.
    """
    pid = gravador_pid(nome)
    if pid <= 0:
        return False
    return processos.mesmo_processo(pid, gravador_criado_em(nome))


def _subir_gravador():
    """Sobe o laco do gravador DESACOPLADO do servidor de captura. 0 = ja' estava de pe'."""
    if _laco_vivo():
        return 0
    diretorio().mkdir(parents=True, exist_ok=True)
    try:
        p = subprocess.Popen([sys.executable, str(pathlib.Path(__file__).resolve())],
                             cwd=str(RAIZ), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=(0x00000008 | 0x00000200) if os.name == "nt" else 0)
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: nao consegui subir o gravador ({e})")
        return 0
    try:
        # (pid, hora de criacao) — e' o que permite, depois, dizer se o pid de agora ainda e' ESTE laco.
        _arquivo_do_pid().write_text(f"{p.pid}\n{processos.criado_em(p.pid)}", encoding="utf-8")
    except Exception:
        pass
    _log(f"gravador subido pelo desejo do admin (pid {p.pid})")
    return p.pid


def _parar_gravador() -> bool:
    pid = gravador_pid()
    if not _laco_vivo():
        # nao e' o nosso laco (ou ja' morreu): NAO se mata nada. O pid gravado pode ter sido reciclado
        # pelo Windows e pertencer a outro processo — apagar o carimbo e' o certo aqui.
        try:
            _arquivo_do_pid().unlink()
        except Exception:
            pass
        return False
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True, check=False)
        else:
            os.kill(pid, 15)
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: nao consegui parar o gravador (pid {pid}): {e}")
        return False
    try:
        _arquivo_do_pid().unlink()
    except Exception:
        pass
    _log(f"gravador parado a pedido (pid {pid})")
    return True


def _ligar_uma(nome: str = "") -> str:
    """LIGA a gravacao DESTA camera: escreve o desejo DELA e garante o laco DELA. O motivo e' o REAL."""
    diretorio().mkdir(parents=True, exist_ok=True)
    _arquivo_do_desejo(nome).write_text("1", encoding="utf-8")
    if not dispositivo():
        r = resolucao(recarregar=True)
        _log(f"gravacao continua LIGADA mas SEM dispositivo de video ({nome or camera()}): {r.get('motivo')}")
        return f"ligada, mas nada sera' gravado: {r.get('motivo') or 'sem dispositivo de video'}"
    pid = _subir_gravador()
    return (f"gravacao continua ligada (gravador no ar, pid {pid})" if pid
            else "gravacao continua ligada (o gravador ja' estava de pe')")


def _desligar_uma(nome: str = "") -> str:
    """DESLIGA ESTA camera: o desejo DELA vira 0 (o laco vivo sai sozinho) e o gravador e' parado agora."""
    _arquivo_do_desejo(nome).write_text("0", encoding="utf-8")
    parado = _parar_gravador()
    return "gravacao continua desligada" + (" e gravador parado" if parado else "")


def _para_as_cameras(fn, padrao: str) -> str:
    """Roda `fn` para CADA camera que grava, com `LECSOR_HD_CAMERA` apontando para ela.

    O INTERRUPTOR DO ADMIN E' UM SO' (a tela tem um botao) e vale para todas as cameras que gravam — cada
    uma e' uma instancia do gravador, com o seu desejo, o seu carimbo de pid e a sua pasta. Era isto que
    faltava (dono, 08/12/2026: *"marquei tambem 'USB Video (1)', mas no bordo so' esta' gravando o radar
    de oleo"*): o desejo ia so' para a camera de sempre e a segunda camera nunca subia o laco.
    """
    cams = [c for c in (cameras_de_gravacao() or [CAMERA_PADRAO]) if c]
    antes = os.environ.get("LECSOR_HD_CAMERA")
    motivos: list[str] = []
    try:
        for cam in cams:
            os.environ["LECSOR_HD_CAMERA"] = cam
            try:
                motivos.append(str(fn(cam)))
            except Exception as e:  # noqa: BLE001 — uma camera nao pode derrubar as outras
                motivos.append(f"{cam}: {type(e).__name__}: {e}")
    finally:
        if antes is None:
            os.environ.pop("LECSOR_HD_CAMERA", None)
        else:
            os.environ["LECSOR_HD_CAMERA"] = antes
    return "; ".join(motivos) if motivos else padrao


def ligar() -> str:
    """LIGA a gravacao continua em TODAS as cameras que gravam (o botao do admin e' um so')."""
    return _para_as_cameras(_ligar_uma, "gravacao continua ligada")


def desligar() -> str:
    """DESLIGA a gravacao continua em TODAS as cameras (nenhuma fica gravando orfa)."""
    return _para_as_cameras(_desligar_uma, "gravacao continua desligada")


def gravando_agora(nome: str = "") -> bool:
    """ESTA' GRAVANDO DE VERDADE? Ligada E gravador de pe' E bloco recente.

    Nao basta o desejo: sem quadro chegando nao ha' bloco novo, e a tela nao pode dizer "gravando"."""
    if not ligada(nome):
        return False
    if not _laco_vivo(nome):
        return False
    bs = blocos(nome)
    if not bs:
        return False
    try:
        ultimo = dt.datetime.fromisoformat(bs[-1]["inicio"])
    except Exception:
        return False
    # `ultimo` vem do NOME do bloco e agora carrega o fuso (0.59.0): o "agora" tambem tem de ser aware,
    # senao a conta explode (`can't subtract offset-naive and offset-aware datetimes`) — medido na prova
    # `test-gravador-com-mais-de-uma-camera.py`.
    return (dt.datetime.now().astimezone() - ultimo).total_seconds() <= 2 * bloco_segundos() + 30


# ---------------------------------------------------------------- ESCOLHA DO DISCO E DA COTA (dono, 27/11/2026)
# Dono: "precisamos definir qual disco e quanto dele será utilizado para gravação" · "D1 sim (o PC mede e
# propõe) · D2 GB · D3 um disco só grava nele, com dois ou mais o admin escolhe" · D4 · D5 · D6.
# O BORDO mede os discos e PROPÕE (vão no retrato e no catálogo); o ADMIN escolhe na tela; o comando volta
# pelo caminho que já existe (config publicada → o bordo olha → a rota local chama `definir_escolha`).
# O ARQUIVO da escolha mora em lugar FIXO — mas FORA da pasta de instalacao. Se morasse NO disco
# escolhido, trocar de disco apagaria a propria escolha; e se morasse na pasta do aplicativo
# (`resources/servidor/...`), a ATUALIZACAO a apagaria: MEDIDO em 27/11/2026, ao passar de 0.28.1 para
# 0.29.0 a escolha de `D:\` sumiu (`origem_da_escolha: padrao`) e a gravacao voltou para a pasta do
# pacote. Por isso a escolha vai para a pasta do USUARIO (`LECSOR_HD_CONFIG`, que o app aponta — mesma
# ideia do banco em `LECSOR_BANCO`); sem a variavel (bancada), vale a pasta do codigo. Nada do que foi
# gravado e' movido (D3).
def _pasta_do_usuario() -> pathlib.Path:
    """A pasta do USUARIO do produto (`%LOCALAPPDATA%\\LECSOR`) — FORA do aplicativo.

    074/F9 (dono, 28/12/2026): e' onde moram a ESCOLHA e o acervo PRESERVADO na atualizacao — a
    instalacao substitui a pasta do aplicativo e nada daqui vai junto.
    """
    if os.name == "nt":
        base = (os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or "").strip()
        if base:
            return pathlib.Path(base) / "LECSOR"
    return pathlib.Path.home() / ".local" / "share" / "lecsor"


def _config_do_hd() -> pathlib.Path:
    """Onde a ESCOLHA (disco, pasta, cota e cameras) e' gravada.

    074/F9 (dono, 28/12/2026): era `RAIZ/ground/hd/config.json` — DENTRO do pacote, e a atualizacao
    substitui a pasta do aplicativo: a escolha do admin ia embora junto com o acervo. Agora mora na pasta
    do USUARIO (`%LOCALAPPDATA%\\LECSOR\\hd-config.json`); o caminho antigo continua sendo LIDO (resgate).
    """
    v = (os.environ.get("LECSOR_HD_CONFIG") or "").strip()
    return pathlib.Path(v) if v else (_pasta_do_usuario() / "hd-config.json")


CONFIG_DO_HD = _config_do_hd()
_PADRAO_DO_PACOTE = RAIZ / "ground" / "hd" / "config.json"   # onde a escolha morava (leitura de resgate)
PASTA_NO_DISCO = "lecsor-radar"
COTA_MINIMA_GB, COTA_MAXIMA_GB = 0.1, 100000.0


def _ler_escolha() -> dict:
    # 074/F9: alem da escolha de agora, sao LIDOS (resgate) o `config.json` que veio junto com o acervo
    # PRESERVADO na atualizacao e o caminho antigo (dentro do pacote) — a escolha do admin nao se perde.
    for caminho in (CONFIG_DO_HD, _pasta_do_acervo() / "config.json", _PADRAO_DO_PACOTE):
        try:
            d = json.loads(caminho.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(d, dict) and d:
            return d
    return {}


def escolha() -> dict:
    """A escolha do admin: o disco (`disco`), a pasta que grava (`pasta`) e a cota (`cota_gb`).

    `origem` diz de onde veio: `admin` (escolhida na tela) ou `padrao` (nada escolhido — o produto usa a
    pasta do aplicativo, como sempre). Sem escolha, `disco`/`cota_gb` são vazios — a tela diz "padrão".
    """
    d = _ler_escolha()
    pasta = str(d.get("pasta") or "").strip()
    bruto = d.get("cota_gb")
    try:
        cota = float(bruto) if bruto not in (None, "") else None
    except (TypeError, ValueError):
        cota = None
    cams = [str(x).strip() for x in (d.get("cameras") or []) if str(x).strip()]
    if not pasta and not cota:
        return {"disco": "", "pasta": "", "cota_gb": None, "origem": "padrao", "em": "", "cameras": cams}
    return {"disco": str(d.get("disco") or ""), "pasta": pasta, "cota_gb": cota,
            "origem": str(d.get("origem") or "admin"), "em": str(d.get("em") or ""), "cameras": cams}


def definir_cameras(lista) -> dict:
    """O ADMIN escolhe QUAIS cameras gravam (dono, 07/12/2026).

    "eu solicitei já há muito tempo essa alteração, o admin pode selecionar as câmeras que serão gravadas
    além do radar de óleo". A lista mora na MESMA escolha do HD (`config.json`) e vence a instalacao
    (`LECSOR_HD_CAMERAS`) na hora de gravar. Lista vazia = a instalacao decide (o padrao do produto).
    """
    cam: list[str] = []
    for x in (lista or []):
        c = str(x).strip()
        if c and c not in cam:
            cam.append(c)
    d = _ler_escolha()
    d["cameras"] = cam
    d["cameras_em"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    d["cameras_origem"] = "admin"
    try:
        CONFIG_DO_HD.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_DO_HD.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "motivo": f"nao consegui gravar as cameras da gravacao ({type(e).__name__}: {e})"}
    return {"ok": True, "cameras": cam, "origem": "admin",
            "motivo": (f"gravacao das cameras do admin: {', '.join(cam)}" if cam
                       else "sem escolha do admin: as cameras que gravam sao as da instalacao")}


def cota_bytes() -> int | None:
    """A cota em BYTES (o espaço que a gravação pode ocupar neste disco) — `None` = sem cota escolhida."""
    c = escolha().get("cota_gb")
    if not c:
        return None
    return int(max(COTA_MINIMA_GB, float(c)) * 1024 * 1024 * 1024)


def _dentro_da_instalacao(p) -> bool:
    """A pasta cai DENTRO do aplicativo instalado (ou de `resources/`/`servidor/` do pacote)?

    074/F8 (dono, 28/12/2026): o instalador substitui `$INSTDIR` inteiro, entao qualquer acervo ali dentro e'
    apagado na atualizacao — foi o que aconteceu no aceite da 0.88.0 (`resources/servidor/ground/hd`, ~19 GB
    de blocos de 26-28/12). Por isso a escolha RECUSA esse caminho, com motivo nomeado, e o padrao sai para a
    pasta do usuario (`_pasta_do_acervo()`).
    """
    try:
        caminho = pathlib.Path(p).resolve()
    except OSError:
        return False
    for raiz in (RAIZ, RAIZ / "resources", RAIZ / "servidor"):
        try:
            r = raiz.resolve()
        except OSError:
            continue
        try:
            caminho.relative_to(r)
            return True
        except ValueError:
            continue
    return False


def definir_escolha(disco: str, cota_gb) -> dict:
    """Grava a escolha do admin (disco + cota em GB) e leva o DESEJO junto para o disco novo.

    O desejo (`ligada.txt`) fica no disco da gravação; se ele mudasse sem acompanhar, "ligada" se perderia
    na troca. Devolve `{"ok", "pasta", "cota_gb", "motivo"}` — e recusa disco que não existe nesta máquina
    (nunca "apliquei" com caminho inventado). Não apaga nem move trecho nenhum (D3).
    """
    antes = diretorio()
    desejo_antes = desejo()
    disco = (disco or "").strip()
    cota: float | None
    try:
        cota = float(str(cota_gb).strip()) if str(cota_gb or "").strip() else None
    except (TypeError, ValueError):
        return {"ok": False, "motivo": f"cota invalida: {cota_gb!r}"}
    if cota is not None and not (COTA_MINIMA_GB <= cota <= COTA_MAXIMA_GB):
        return {"ok": False, "motivo": f"cota fora da faixa do produto ({COTA_MINIMA_GB:g} a {COTA_MAXIMA_GB:g} GB) — veio {cota_gb!r}"}
    if disco:
        raiz = pathlib.Path(disco)
        if not raiz.exists():
            return {"ok": False, "motivo": f"o disco {disco!r} nao existe nesta maquina"}
        pasta = raiz / PASTA_NO_DISCO
    else:
        # 074/F8 (dono, 28/12/2026): a escolha SEM disco caia em `RAIZ/ground/hd`, DENTRO do pacote — e a
        # instalacao/atualizacao substitui essa pasta inteira (MEDIDO no aceite da 0.88.0: ~19 GB de blocos
        # de 26-28/12 apagados e o acervo recomecando do zero as 12:41). Agora vai para FORA do aplicativo.
        pasta = _pasta_do_acervo()
    if _dentro_da_instalacao(pasta):
        return {"ok": False, "motivo": (
            f"recuso gravar o acervo dentro da pasta do aplicativo ({pasta}): a instalacao/atualizacao "
            f"substitui essa pasta e as gravacoes iriam junto — escolha um disco ou uma pasta fora da "
            f"instalacao")}
    try:
        pasta.mkdir(parents=True, exist_ok=True)
        CONFIG_DO_HD.parent.mkdir(parents=True, exist_ok=True)
        # a escolha do DISCO nao apaga a lista de CAMERAS que gravam (sao o mesmo arquivo)
        conjunto = _ler_escolha()
        conjunto.update({"disco": disco, "pasta": str(pasta), "cota_gb": cota, "origem": "admin",
                         "em": dt.datetime.now().astimezone().isoformat(timespec="seconds")})
        CONFIG_DO_HD.write_text(json.dumps(conjunto, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "motivo": f"nao consegui gravar a escolha ({type(e).__name__}: {e})"}
    if desejo_antes in ("0", "1") and pasta != antes:
        try:
            (pasta / "ligada.txt").write_text(desejo_antes, encoding="utf-8")
        except Exception:
            pass
    return {"ok": True, "pasta": str(pasta), "disco": disco, "cota_gb": cota, "origem": "admin",
            "motivo": (f"gravacao vai para {pasta}"
                       + (f", usando no maximo {cota:g} GB deste disco" if cota else ""))}


def discos() -> list[dict]:
    """TODOS os discos fixos desta máquina, medidos — é o que o bordo PROPÕE ao admin (D1).

    O disco onde a gravação está agora vem marcado com `gravando: True`. Sem psutil não se inventa lista:
    sobra o disco do aplicativo, medido por `shutil` (mesma régua do resto do produto).
    """
    saida: list[dict] = []
    partes = []
    try:
        import psutil   # noqa: PLC0415
        partes = list(psutil.disk_partitions(all=False))
    except Exception:
        partes = []
    for p in partes:
        mp = str(getattr(p, "mountpoint", "") or "")
        if not mp or "cdrom" in str(getattr(p, "opts", "") or ""):
            continue
        linha = _medir_volume(mp)
        if linha:
            saida.append(linha)
    if not saida:
        linha = _medir_volume(str(RAIZ), nome="aplicativo")
        if linha:
            saida.append(linha)
    atual = str(diretorio())
    for d in saida:
        d["gravando"] = bool(d.get("caminho")) and atual.lower().startswith(str(d["caminho"]).lower())
        if d["gravando"]:
            d["pasta"] = atual
    return saida


def _medir_volume(caminho: str, nome: str = "") -> dict | None:
    try:
        uso = shutil.disk_usage(caminho)
    except Exception:
        return None
    return {"nome": nome or caminho, "caminho": caminho,
            "total_gb": round(uso.total / 1e9, 1), "livre_gb": round(uso.free / 1e9, 1),
            "usado_pct": round(100.0 * uso.used / uso.total, 1) if uso.total else None}


def _pasta_do_acervo() -> pathlib.Path:
    """Onde o acervo mora por PADRAO — FORA da pasta do aplicativo (dono, 30/11/2026).

    Ate' a 0.34.0 o padrao era `RAIZ/ground/hd`, DENTRO do pacote: a instalacao/atualizacao roda o
    desinstalador antigo e substitui `$INSTDIR`, e o acervo ia junto. MEDIDO em 30/11/2026: o bordo de
    bancada tinha 3.998 blocos (o fim de semana inteiro, de 27/11 16:25 a 30/11 10:46) e o acervo zerou
    nas subidas 0.30.0->0.31.0 (10:46) e 0.31.0->0.34.0 (13:13). Agora o padrao e' a pasta do USUARIO —
    a mesma ideia do `LECSOR_BANCO` e do `LECSOR_HD_CONFIG`, que a atualizacao nao toca.
    """
    if os.name == "nt":
        base = (os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or "").strip()
        if base:
            return pathlib.Path(base) / "LECSOR" / "hd"
    return pathlib.Path.home() / ".local" / "share" / "lecsor" / "hd"


# O padrao ate' a 0.34.0 (DENTRO do pacote). `LECSOR_HD_ANTIGO_DIR` troca o caminho — e' o que permite a
# prova da MIGRACAO declarada sem escrever na pasta do produto (test-091, item 4).
PASTA_ANTIGA_DO_ACERVO = pathlib.Path((os.environ.get("LECSOR_HD_ANTIGO_DIR") or "").strip()
                                      or (RAIZ / "ground" / "hd"))


def diretorio() -> pathlib.Path:
    """Onde os blocos ficam AGORA: o override de bancada, a escolha do admin ou a pasta do usuario.

    074/F9 (RN-19): NUNCA devolve caminho DENTRO da instalacao. Depois de uma atualizacao, uma escolha
    antiga que apontava para dentro da pasta do aplicativo deixava o gravador gravando num caminho que
    nao existe mais — era o freio por erro de I/O medido na bancada em 28/12 13:55. Quando isso acontece,
    o app cai para o acervo PRESERVADO (ou para a pasta do usuario) e declara.
    """
    amb = (os.environ.get("LECSOR_HD_DIR") or "").strip()
    if amb:
        return pathlib.Path(amb)
    p = str(escolha().get("pasta") or "").strip()
    d = pathlib.Path(p) if p else _pasta_do_acervo()
    if _dentro_da_instalacao(d):
        pres = preservado_na_atualizacao()
        if pres.get("existe"):
            return pathlib.Path(str(pres.get("para")))
        return _pasta_do_acervo()
    return d


def acervo_fora_do_aplicativo() -> bool:
    """A pasta do acervo esta' FORA da pasta do aplicativo? (a atualizacao nao apaga o acervo)"""
    try:
        alvo = diretorio().resolve()
        pacote = RAIZ.resolve()
    except OSError:
        return False
    try:
        alvo.relative_to(pacote)
    except ValueError:
        return True
    return False


def migrar_acervo_antigo() -> dict:
    """Move o acervo que ficou na pasta do APLICATIVO (padrao ate' a 0.34.0) — SO' COM DECISAO DECLARADA.

    O dono decidiu em 28/12/2026 (074/RN-02): acervo abandonado ALERTA, nao migra automatico. A migracao
    so' acontece com `LECSOR_MIGRAR_ACERVO_ANTIGO=1` declarado, e fica registrada no log. Sem a variavel,
    o boot MEDE o acervo abandonado e avisa — nada e' movido.
    """
    if not (os.environ.get(_ENV_MIGRAR_ACERVO) or "").strip():
        ab = acervo_abandonado(forcar=True)
        if ab.get("existe"):
            _log("acervo abandonado (alerta, nada movido): %s" % ab.get("texto"))
        return {"ok": True, "moveram": 0, "alerta": bool(ab.get("existe")), "acervo_abandonado": ab,
                "motivo": "sem decisao declarada (%s=1) — so' alerta, nada e' movido (074/RN-02)" % _ENV_MIGRAR_ACERVO}
    alvo = diretorio()
    antigo = PASTA_ANTIGA_DO_ACERVO
    try:
        if alvo.resolve() == antigo.resolve():
            return {"ok": True, "moveram": 0, "motivo": "o acervo ja' esta' no lugar certo"}
    except OSError:
        return {"ok": True, "moveram": 0, "motivo": "nao deu para comparar as pastas"}
    # 074/F8 (dono, 28/12/2026): a migracao so' olhava `bloco-*.mp4` do nivel de cima e deixava para tras
    # as subpastas por camera e os indices — o acervo que sobreviveu no aceite da 0.88.0 NAO pode perder
    # arquivo nenhum. Agora move TUDO o que o acervo antigo tem, preservando a estrutura de pastas.
    try:
        arquivos = sorted(p for p in antigo.rglob("*") if p.is_file())
    except OSError:
        return {"ok": True, "moveram": 0, "motivo": "sem acervo antigo"}
    if not arquivos:
        return {"ok": True, "moveram": 0, "motivo": "sem acervo antigo"}
    try:
        alvo.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return {"ok": False, "moveram": 0, "motivo": f"nao consegui criar {alvo}: {e}"}
    moveram = 0
    for a in arquivos:
        try:
            rel = a.relative_to(antigo)
        except ValueError:
            continue
        destino = alvo / rel
        if destino.exists():
            continue
        try:
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(a), str(destino))
            moveram += 1
        except OSError as e:
            _log(f"aviso: nao consegui mover {rel} do acervo antigo ({e})")
    if moveram:
        _log(f"acervo MIGRADO de {antigo} para {alvo}: {moveram} arquivo(s) — a atualizacao nao apaga mais")
    return {"ok": True, "moveram": moveram, "de": str(antigo), "para": str(alvo), "destino": str(alvo)}


MARCADOR_DA_PRESERVACAO = "preservado-na-atualizacao.txt"


def preservado_na_atualizacao() -> dict:
    """O que o INSTALADOR preservou ANTES de substituir a pasta do aplicativo (074/F9).

    O instalador (NSIS, `customInit`) move `<app>/resources/servidor/ground/hd` para
    `%LOCALAPPDATA%\\LECSOR\\hd` e escreve ao lado o marcador `preservado-na-atualizacao.txt`
    (`de=`, `para=`, `arquivos_antes=`, `arquivos_depois=`). Aqui o app LE' esse marcador, conta o que
    chegou e declara quantos blocos foram preservados — no log e na tela. Sem marcador: `{"existe": False}`
    (nada a declarar; nada e' inventado).
    """
    marcador = _pasta_do_acervo() / MARCADOR_DA_PRESERVACAO
    dados: dict = {}
    try:
        for linha in marcador.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in linha:
                k, v = linha.split("=", 1)
                dados[k.strip()] = v.strip()
    except Exception:  # noqa: BLE001
        return {"existe": False}
    if not dados:
        return {"existe": False}
    destino = pathlib.Path(dados.get("para") or _pasta_do_acervo())
    try:
        arquivos = [p for p in destino.rglob("*") if p.is_file() and p.name != MARCADOR_DA_PRESERVACAO
                    and not p.name.endswith(".log")]
    except OSError:
        arquivos = []
    blocos = [p for p in arquivos if p.suffix.lower() in (".mp4", ".mkv", ".ts", ".flv")]
    bytes_ = sum((p.stat().st_size for p in arquivos if p.exists()), 0)
    quando = ""
    try:
        quando = dt.datetime.fromtimestamp(marcador.stat().st_mtime).astimezone().isoformat(timespec="seconds")
    except OSError:
        pass
    return {"existe": True, "de": dados.get("de") or "", "para": str(destino),
            "arquivos_antes": _inteiro(dados.get("arquivos_antes")), "arquivos": len(arquivos),
            "blocos": len(blocos), "bytes": bytes_, "gb": round(bytes_ / (1024 ** 3), 3), "quando": quando,
            "texto": (f"acervo PRESERVADO na atualizacao: {len(blocos)} bloco(s) / {len(arquivos)} arquivo(s) "
                      f"({round(bytes_ / (1024 ** 3), 3)} GB) em {destino} — o instalador tirou do aplicativo "
                      f"antes de substituir a pasta")}


def _inteiro(v) -> int:
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return 0


def assumir_acervo_preservado() -> dict:
    """Aponta a escolha para o acervo PRESERVADO na atualizacao e DECLARA quantos blocos foram salvos.

    074/F9 (dono, 28/12/2026): *"o app, na subida, encontra o acervo preservado, aponta a escolha para ele e
    declara no painel/log quantos blocos foram preservados na atualizacao"*. Roda na subida (o `garantir()`
    chama). Se nao ha' marcador, nao faz nada e nao inventa nada.
    """
    pres = preservado_na_atualizacao()
    if not pres.get("existe"):
        return pres
    destino = pathlib.Path(str(pres.get("para")))
    atual = str(escolha().get("pasta") or "").strip()
    precisa = (not atual) or _dentro_da_instalacao(atual) or pathlib.Path(atual) != destino
    if precisa:
        try:
            CONFIG_DO_HD.parent.mkdir(parents=True, exist_ok=True)
            conjunto = _ler_escolha()
            disco = destino.drive + "\\" if destino.drive else ""
            conjunto.update({"disco": disco, "pasta": str(destino),
                             "cota_gb": conjunto.get("cota_gb"),
                             "origem": "preservado-na-atualizacao",
                             "em": dt.datetime.now().astimezone().isoformat(timespec="seconds")})
            CONFIG_DO_HD.write_text(json.dumps(conjunto, ensure_ascii=False, indent=1), encoding="utf-8")
            pres["escolha_apontada"] = str(destino)
        except Exception as e:  # noqa: BLE001
            pres["escolha_apontada"] = ""
            pres["aviso"] = f"nao consegui apontar a escolha ({type(e).__name__}: {e})"
    _log("acervo preservado na atualizacao: %s" % pres.get("texto"))
    return pres


# ==================================================================================================
# 074/F10.2 (dono, 28/12/2026) — O ORFAO DA VERSAO ANTERIOR NAO PODE SEGURAR O DISPOSITIVO
#
# MEDIDO na bancada (Muse, 28/12 16:56): instalando a 0.90.0 POR CIMA com o app aberto e gravando, os DOIS
# `gravacao_continua.py` da 0.89.0 (de 13:56) sobreviveram como ORFAOS; o ffmpeg antigo do radar seguiu
# segurando o dispositivo e gravando os blocos, e este gravador NOVO entrou em FREIO (tentativa 93, espera
# 120 s, erro de I/O no muxer morrendo em 2 s). O instalador agora encerra a arvore daquela instalacao antes
# de substituir a pasta (F10.1) — e AQUI, na subida e ANTES de gravar, o app confere o que sobrou e declara.
#
# Os TRES sinais exigidos pelo dono — nada menos que isso encerra processo:
#   (1) pid REGISTRADO num `gravador*.pid` do acervo (o instalador preserva o acervo, o pidfile vai junto);
#   (2) hora de criacao CONFERINDO (`processos.mesmo_processo` — pid RECICLADO nao passa);
#   (3) linha de comando apontando para a pasta DESTA instalacao (`RAIZ` no cmdline + o script do produto).
# Faltando qualquer um: NAO encerra e DECLARA a duvida no log (processo de outra instalacao/usuario nao se
# toca). Depois de encerrar, ha' um respiro para o dshow soltar o dispositivo — nada de freio em laco cego.
# ==================================================================================================
ORFAOS_ESPERA_S = 15.0                 # prazo do orfao morrer + o dshow soltar o dispositivo, por orfao
# 074/F12.3 (dono, 29/12/2026) — o INCERTO nao pode ser terminal. O dono, verbatim: *"re-medicao a cada 30 s —
# gravacao parada e' o dano, nao o custo de medir — e teto de 10 min so' para escalar o alerta nomeado, NUNCA
# para desistir de subir o gravador"*. Os dois numeros ficam aqui (o de teste pode encurtar por ambiente, mas o
# PADRAO e' o do dono).
ORFAOS_REMEDICAO_S = float(os.environ.get("LECSOR_ORFAOS_REMEDICAO_S") or 30.0)
ORFAOS_ALERTA_S = float(os.environ.get("LECSOR_ORFAOS_ALERTA_S") or 600.0)
ARQUIVO_DOS_ORFAOS = "orfaos-da-atualizacao.json"
SELO_DA_SUBIDA = "subida.json"         # quando ESTA versao subiu (074/F12.2): o que e' mais novo e' IRMAO
FOLGA_DO_SELO_S = 5.0                  # o que nasceu ate' 5 s antes do selo ainda e' desta subida


def _linha_de_comando(pid) -> str:
    """A linha de comando COMPLETA do processo ('' quando nao da' para medir — e' o caso honesto)."""
    try:
        import psutil
        return " ".join(psutil.Process(int(pid)).cmdline() or [])
    except Exception:  # noqa: BLE001
        return ""


def _arquivos_de_pid() -> list:
    """Todo `gravador*.pid` do acervo — a lista de pids que o PRODUTO ja' registrou (o radar e as cameras)."""
    try:
        return sorted(p for p in diretorio().glob("gravador*.pid") if p.is_file())
    except OSError:
        return []


def _versao_anterior() -> str:
    """A versao que estava instalada ANTES desta atualizacao (o instalador registra; '' quando nao ha')."""
    try:
        return (_pasta_do_usuario() / "versao-anterior.txt").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def _versao_instalada() -> str:
    """A versao do pacote que esta' rodando agora (o `VERSION` da propria instalacao)."""
    try:
        return (RAIZ / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def _selo_da_subida() -> dict:
    """O instante em que ESTA versao subiu pela primeira vez (074/F12.2 — o defeito da bancada em 29/12).

    MEDIDO nesta maquina (sonda `f12-diagnostico.py`, 29/12 09:56): sem um marco de "quando esta instalacao
    comecou a rodar", o app nao tem como separar o **orfao da versao anterior** (vivo desde ontem, segurando o
    dispositivo — o defeito da F11) do **IRMAO da MESMA versao** (o gravador da OUTRA camera, subido agora).
    E sem essa separacao o gravador de uma camera **encerrava o encoder da outra** e, pior, depois de encerrar o
    que provou ainda declarava DUVIDA com pid vazio e **nao subia** ("a duvida falsa travou a gravacao").

    O selo nasce na primeira subida da versao instalada e sobrevive a ela (mora na pasta do usuario, FORA do
    pacote — a atualizacao nao o leva). Trocou a versao, nasce um selo novo. Devolve `{quando: epoch, versao,
    iso}`; `quando` = 0.0 quando nao da' para medir (nesse caso NINGUEM e' tratado como orfao — o honesto).
    """
    arq = _pasta_do_usuario() / SELO_DA_SUBIDA
    versao = _versao_instalada()
    try:
        d = json.loads(arq.read_text(encoding="utf-8-sig") or "{}")
        if isinstance(d, dict) and float(d.get("quando") or 0.0) > 0.0 and str(d.get("versao") or "") == versao:
            return d
    except (OSError, ValueError):
        pass
    agora = time.time()
    d = {"quando": agora, "iso": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
         "versao": versao, "pid": os.getpid()}
    try:
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    except OSError:
        return {"quando": 0.0, "versao": versao}
    return d


def _do_selo_para_tras(selo: dict, criado_em: float) -> bool:
    """O processo nasceu ANTES desta instalacao subir? (so' o que nasceu antes pode ser orfao — F12.2)."""
    quando = float((selo or {}).get("quando") or 0.0)
    criado = float(criado_em or 0.0)
    if quando <= 0.0 or criado <= 0.0:
        return False                          # sem medida: NINGUEM e' orfao (nunca encerra por suposicao)
    return criado < (quando - FOLGA_DO_SELO_S)


def _arvore_encerrada_pelo_instalador() -> dict:
    """O que o INSTALADOR encerrou antes de substituir a pasta (F10.1): `arvore-encerrada.json`."""
    arq = _pasta_do_usuario() / "arvore-encerrada.json"
    try:
        d = json.loads(arq.read_text(encoding="utf-8-sig") or "{}")
    except Exception:  # noqa: BLE001
        return {}
    return d if isinstance(d, dict) else {}


def _normalizar_linha_do_ffmpeg(t: str) -> str:
    """Desfaz o escape do ffmpeg no argv: `C\\:/Users/...` -> `C:\\Users\\...` (074/F11.2).

    MEDIDO em 29/12/2026 no proprio pacote: o gravador sobe o ffmpeg PELO NOME e o destino do muxer sai
    ESCAPADO no argv (`C\\:/.../hd/blocos/cam1/bloco-%Y%m%d-%H%M%S.ts`). Sem desfazer, a pasta de blocos
    declarada NUNCA casa com o que o processo carrega — era por isso que o neto orfao escapava do casamento.
    """
    if not t:
        return ""
    return t.replace("\\:", ":").replace("/", "\\")


def _pids_registrados() -> set:
    """Os pids que o PRODUTO registrou nos `gravador*.pid` — o sinal "pai registrado" (074/F11.2).

    E' o unico sinal que pega o neto ffmpeg quando o pai JA' MORREU: no Windows o `ParentProcessId` do filho
    continua sendo o pid do pai, mesmo depois de o pai sair — e o pidfile do pai sobrevive a queda (ele so' e'
    apagado quando o laco sai limpo).
    """
    pids = set()
    for arq in _arquivos_de_pid():
        try:
            linhas = arq.read_text(encoding="utf-8", errors="replace").splitlines() or [""]
        except OSError:
            continue
        n = _inteiro(linhas[0]) if linhas else 0
        if n > 0:
            pids.add(n)
    return pids


def orfaos_de_ffmpeg() -> dict:
    """Os ffmpeg/ffprobe NETOS que a versao anterior deixou segurando ESTE dispositivo/pasta (074/F11.2).

    MEDIDO na bancada (29/12/2026 08:44): os DOIS `ffmpeg` gravadores da versao anterior (pids 40332 e 38332,
    criados em 28/12 16:58, PAIS JA' MORTOS) sobreviveram a instalacao por cima, seguiram gravando os blocos e
    o gravador novo entrou em FREIO por erro de I/O. O gravador sobe o ffmpeg PELO NOME (`comuns = ["ffmpeg"]`
    na linha do `comando_do_gravador`), entao a linha de comando NAO carrega a pasta da instalacao — "executavel
    dentro da pasta" sozinho nao pega. Os sinais que pegam sao: PAI REGISTRADO (pidfile), PASTA DE BLOCOS
    DECLARADA (com o escape desfeito) e DISPOSITIVO DECLARADO.

    Devolve `{"orfaos": [...], "duvidas": [...], "segura_o_dispositivo": bool, "motivo": ...}`: `orfaos` =
    identidade PROVADA (mesmo usuario + um dos sinais) — pode encerrar; `duvidas` = cita este dispositivo/
    pasta mas NAO se prova de quem e' — NUNCA se encerra, e o dono exige que isso vire alerta nomeado e estado
    da camera INCERTO (nunca "parado", nunca freio silencioso).
    """
    provados: list = []
    duvidas: list = []
    irmaos: list = []                 # 074/F12.2: ffmpeg da OUTRA camera DESTA instalacao (nunca e' orfao)
    meu_pid = os.getpid()
    selo = _selo_da_subida()          # 074/F12.2: nasceu depois do selo = desta subida, nao se toca
    raiz = str(RAIZ).lower()
    try:
        blocos_dir = _normalizar_linha_do_ffmpeg(str(pasta_dos_blocos())).lower()
    except Exception:  # noqa: BLE001
        blocos_dir = ""
    try:
        dispo = (dispositivo() or "").strip().lower()
    except Exception:  # noqa: BLE001
        dispo = ""
    registrados = _pids_registrados()
    try:
        # O usuario da INSTALACAO. `psutil` devolve o dono como "MAQUINA\\usuario" — o que importa e' o
        # usuario, entao a comparacao e' pelo ultimo pedaco (074/F11.2).
        usuario = (os.environ.get("USERNAME") or os.environ.get("USER") or "").lower()
    except Exception:  # noqa: BLE001
        usuario = ""
    try:
        import psutil
        procs = list(psutil.process_iter(["pid", "name", "cmdline", "ppid", "username", "create_time"]))
    except Exception as e:  # noqa: BLE001
        return {"orfaos": provados, "duvidas": duvidas, "irmaos": irmaos, "segura_o_dispositivo": False,
                "motivo": f"nao consegui medir os processos ({type(e).__name__})"}
    for p in procs:
        info = p.info or {}
        pid = int(info.get("pid") or 0)
        nome = str(info.get("name") or "")
        if pid <= 0 or pid == meu_pid:
            continue
        if ("ffmpeg" not in nome.lower()) and ("ffprobe" not in nome.lower()):
            continue
        cmd = " ".join(info.get("cmdline") or [])
        cmd_min = cmd.lower()
        cmd_norm = _normalizar_linha_do_ffmpeg(cmd).lower()
        sinais = {
            "pai_registrado": int(info.get("ppid") or 0) in registrados,
            "pasta_de_blocos": bool(blocos_dir) and (blocos_dir in cmd_norm),
            "dispositivo_declarado": bool(dispo) and (("video=" + dispo) in cmd_min),
            "pasta_desta_instalacao": raiz in cmd_min,
        }
        segura = bool(sinais["pasta_de_blocos"] or sinais["dispositivo_declarado"])
        if not any(sinais.values()):
            continue                      # nao cita nada desta instalacao: nao e' nosso, nem se declara
        criado = float(info.get("create_time") or 0.0)
        if not criado:
            criado = float(processos.criado_em(pid) or 0.0)
        item = {"pid": pid, "nome": nome, "ppid": int(info.get("ppid") or 0), "sinais": sinais,
                "segura_o_dispositivo": segura, "dono": "", "criado_em": criado,
                "linha_de_comando": cmd[:300]}
        if not _do_selo_para_tras(selo, criado):
            # 074/F12.2 (dono, 29/12/2026): nasceu DEPOIS do selo desta instalacao = IRMAO — o encoder da OUTRA
            # camera DESTA mesma versao (ou o nosso proprio). Nao e' orfao: NAO se encerra e NAO vira duvida.
            item["motivo"] = "irmao desta instalacao (criado depois do selo da subida): nao e' orfao"
            irmaos.append(item)
            continue
        dono = str(info.get("username") or "").lower()
        dono_confere = bool(dono) and bool(usuario) and (dono.split("\\")[-1] == usuario.split("\\")[-1])
        item["dono"] = dono
        if dono_confere:
            provados.append(item)
        else:
            item["motivo"] = (("dono nao medido/outro usuario (%s): nao encerro " % (dono or "ilegivel")) +
                              "(processo VIVO criado antes do selo desta instalacao)")
            duvidas.append(item)
    segura_alguem = any(x.get("segura_o_dispositivo") for x in duvidas)   # 074/F12.2: so' VIVO e nao provado
    return {"orfaos": provados, "duvidas": duvidas, "irmaos": irmaos, "segura_o_dispositivo": segura_alguem,
            "motivo": ("" if (provados or duvidas or irmaos)
                       else "nenhum ffmpeg da versao anterior sobre esta instalacao")}


def _encerrar_processo(pid: int) -> bool:
    """Encerra UM processo (terminate → espera o dshow soltar → kill). True se ele saiu (074/F11.2)."""
    try:
        import psutil
        proc = psutil.Process(int(pid))
        proc.terminate()
        fim = time.time() + ORFAOS_ESPERA_S
        while time.time() < fim and processos.vivo(pid):
            time.sleep(0.25)
        if processos.vivo(pid):
            proc.kill()
            fim = time.time() + 5.0
            while time.time() < fim and processos.vivo(pid):
                time.sleep(0.25)
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: nao consegui encerrar o processo pid {pid} ({type(e).__name__}: {e})")
    return not processos.vivo(pid)


def orfaos_de_outra_versao() -> dict:
    """Quem, dos pids REGISTRADOS, ainda esta' vivo com identidade provada (074/F10.2).

    `{"orfaos": [...], "duvidas": [...], "versao_anterior": ..., "instalador": {...}, "raiz": ...}`.
    `orfaos` = os tres sinais conferem (pode encerrar); `duvidas` = algum sinal falta (NAO encerra).
    """
    orfaos: list = []
    duvidas: list = []
    irmaos: list = []                 # 074/F12.2: o gravador IRMAO desta instalacao (nunca e' orfao)
    mortos = 0                        # 074/F12.1: pid registrado sem processo VIVO = registro velho (expira)
    raiz = str(RAIZ).lower()
    meu_pid = os.getpid()
    selo = _selo_da_subida()
    for arq in _arquivos_de_pid():
        try:
            linhas = [x.strip() for x in arq.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
        except OSError:
            continue
        pid = _inteiro(linhas[0]) if linhas else 0
        criado = 0.0
        if len(linhas) >= 2:
            try:
                criado = float(linhas[1])
            except ValueError:
                criado = 0.0
        if pid <= 0 or pid == meu_pid:
            continue
        if not processos.vivo(pid):
            mortos += 1
            continue
        cmd = _linha_de_comando(pid)
        cmd_min = cmd.lower()
        sinais = {"pid_registrado": True,                       # (1) veio de um pidfile do produto
                  "hora_confere": bool(criado) and processos.mesmo_processo(pid, criado),   # (2)
                  "pasta_desta_instalacao": (raiz in cmd_min) and ("gravacao_continua.py" in cmd_min)}  # (3)
        item = {"pid": pid, "arquivo": arq.name, "criado_em": criado, "sinais": sinais,
                "linha_de_comando": cmd[:300]}
        # 074/F12.2 (dono, 29/12/2026): o processo do IRMAO — a OUTRA camera desta MESMA instalacao, subida
        # agora — nasceu DEPOIS do selo. Nao e' orfao da versao anterior: nao se encerra e nao vira duvida.
        criado_real = float(processos.criado_em(pid) or 0.0) or criado
        if not _do_selo_para_tras(selo, criado_real):
            item["motivo"] = "irmao desta instalacao (criado depois do selo da subida): nao e' orfao"
            irmaos.append(item)
            continue
        (orfaos if all(sinais.values()) else duvidas).append(item)
    return {"orfaos": orfaos, "duvidas": duvidas, "irmaos": irmaos, "mortos": mortos,
            "versao_anterior": _versao_anterior(),
            "instalador": _arvore_encerrada_pelo_instalador(), "raiz": str(RAIZ)}


def encerrar_orfaos_de_outra_versao() -> dict:
    """Encerra os orfaos de OUTRA versao provados e DECLARA (log + arquivo que o painel le). 074/F10.2+F11.2.

    Roda na subida, ANTES do gravador novo abrir. Alem dos lacos `gravacao_continua.py` das versoes anteriores
    (F10.2), aqui morre tambem o NETO ffmpeg/ffprobe que eles deixaram segurando o dispositivo (F11.2): o dono
    (29/12/2026) — *"o encerramento da arvore alcanca os netos [...] sem matar ffmpeg de outra instalacao ou
    outro usuario, com prova negativa"*. O que nao se prova vira DUVIDA declarada, e a subida NAO abre o
    gravador novo sobre dispositivo que pode estar preso: o estado vira `incerto` com motivo NOMEADO
    (`orfaos-em-duda`) — nunca freio silencioso por erro de I/O.
    """
    achado = orfaos_de_outra_versao()
    encerrados: list = []
    teimosos: list = []
    for o in achado["orfaos"]:
        pid = int(o["pid"])
        if _encerrar_processo(pid):
            encerrados.append(pid)
            _log(f"orfao da versao anterior encerrado (pid {pid}, {o['arquivo']}; os tres sinais conferem)")
            try:
                processos.espera_do_sobrou()      # respiro para o dshow soltar o dispositivo
            except Exception:  # noqa: BLE001
                pass
        else:
            teimosos.append(pid)
            _log(f"ORFAO NAO MORREU (pid {pid}, {o['arquivo']}) — o dispositivo pode seguir preso nele")
    for d in achado["duvidas"]:
        _log(f"ORFAO EM DUVIDA (pid {d['pid']}, {d['arquivo']}): sem os tres sinais {d['sinais']} — "
             f"NAO encerrei (processo de outra instalacao/usuario nao se toca)")

    # (F11.2) OS NETOS: o ffmpeg/ffprobe que a versao anterior deixou segurando ESTE dispositivo ou ESTA pasta
    # de blocos. E' o defeito medido na bancada em 29/12/2026 08:44.
    ff = orfaos_de_ffmpeg()
    ff_encerrados: list = []
    ff_teimosos: list = []
    for o in ff["orfaos"]:
        pid = int(o["pid"])
        if _encerrar_processo(pid):
            ff_encerrados.append(pid)
            _log(f"ffmpeg da versao anterior encerrado (pid {pid}, pai {o['ppid']}; sinais {o['sinais']})")
            try:
                processos.espera_do_sobrou()      # respiro para o dshow soltar o dispositivo
            except Exception:  # noqa: BLE001
                pass
        else:
            ff_teimosos.append(pid)
            _log(f"ffmpeg NAO MORREU (pid {pid}) — o dispositivo pode seguir preso nele")
    for d in ff["duvidas"]:
        _log(f"FFMPEG EM DUVIDA (pid {d['pid']}, pai {d['ppid']}): {d.get('motivo')} — NAO encerrei; "
             f"estado da gravacao vai como INCERTO (nunca 'parado')")

    for d in achado["irmaos"]:
        _log(f"IRMAO desta instalacao (pid {d['pid']}, {d['arquivo']}): {d.get('motivo')} — nao se toca")
    for d in ff["irmaos"]:
        _log(f"IRMAO desta instalacao (ffmpeg pid {d['pid']}, pai {d['ppid']}): {d.get('motivo')} — nao se toca")

    # 074/F12.2 (dono, 29/12/2026): `segura_o_dispositivo` SO' por processo VIVO — e so' quando ele SEGURA este
    # dispositivo/pasta (duvida medida) ou nao morreu. Processo que ESTA subida acabou de encerrar NAO segura
    # nada: era esse o defeito da 0.92.0 — depois de encerrar o unico ffmpeg que provou, a subida declarava
    # duvida (com `presos` vazio, texto "pid ") e NAO subia o gravador com ZERO processo no dispositivo.
    segura = bool(teimosos) or bool(ff_teimosos) or any(x.get("segura_o_dispositivo") for x in ff["duvidas"])
    presos = ([str(p) for p in (teimosos + ff_teimosos)] +
              [str(d["pid"]) for d in ff["duvidas"] if d.get("segura_o_dispositivo")] +
              [str(d["pid"]) for d in achado["duvidas"]])
    vivos_medidos = bool(achado["duvidas"] or ff["duvidas"] or teimosos or ff_teimosos)
    # 074/F12.1 (dono, 29/12/2026) — RN-22: a duvida nascida de REGISTRO (pidfile/arquivo) e nao de processo vivo
    # EXPIRA com a medicao de zero processo, e isso fica declarado no log (e o arquivo e' reescrito aqui mesmo).
    velho = orfaos_encerrados()
    registro_expirado = bool((velho.get("duvidas") or velho.get("segura_o_dispositivo") or velho.get("presos"))
                             and not vivos_medidos)
    if not vivos_medidos and (registro_expirado or achado["mortos"]):
        _log("duvida de registro expirada: 0 processo medido segurando o dispositivo/pasta desta instalacao"
             + (f" ({achado['mortos']} pid(s) registrado(s) sem processo vivo)" if achado["mortos"] else ""))
    presos_txt = ", ".join(presos) if presos else "nenhum processo medido"
    versao = achado["versao_anterior"]
    inst = achado["instalador"] or {}
    partes: list = []
    if encerrados:
        partes.append(f"{len(encerrados)} orfao(s) da versao anterior encerrado(s) (pid "
                      + ", ".join(str(x) for x in encerrados) + f") — versao {versao or 'anterior'}")
    if ff_encerrados:
        partes.append(f"{len(ff_encerrados)} ffmpeg neto(s) da versao anterior encerrado(s) (pid "
                      + ", ".join(str(x) for x in ff_encerrados) + ") — seguravam o dispositivo/pasta de blocos")
    if teimosos or ff_teimosos:
        partes.append("NAO morreu/morreram (pid " + ", ".join(str(x) for x in (teimosos + ff_teimosos)) + ")")
    if achado["duvidas"] or ff["duvidas"]:
        partes.append(f"{len(achado['duvidas']) + len(ff['duvidas'])} em DUVIDA (processo VIVO medido, "
                      "sem identidade provada: pid "
                      + ", ".join(str(d['pid']) for d in (achado["duvidas"] + ff["duvidas"])) + ")")
    if achado["irmaos"] or ff["irmaos"]:
        partes.append(f"{len(achado['irmaos']) + len(ff['irmaos'])} IRMAO(s) desta instalacao (pid "
                      + ", ".join(str(d['pid']) for d in (achado["irmaos"] + ff["irmaos"])) +
                      ") — nao sao orfaos e nao se tocam")
    if registro_expirado:
        partes.append("duvida de registro da subida anterior EXPIRADA: 0 processo medido "
                      "(nenhum pid medido segura o dispositivo/pasta desta instalacao)")
    if segura:
        partes.append("ORFAO VIVO segurando o dispositivo (pid " + presos_txt +
                      ") — o gravador novo NAO sobe sobre dispositivo que pode estar preso "
                      "(estado INCERTO com re-medicao, nunca 'parado')")
    elif not vivos_medidos and (encerrados or ff_encerrados):
        partes.append("nada mais vivo segurando o dispositivo/pasta desta instalacao: o gravador novo PODE subir")
    if inst:
        partes.append("o instalador ja' havia declarado: " + str(inst.get("texto") or inst))
    texto = ("; ".join(partes)) if partes else "nenhum orfao de outra versao encontrado"
    resumo = {"quando": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
              "encerrados": encerrados, "teimosos": teimosos,
              "ffmpeg_encerrados": ff_encerrados, "ffmpeg_duvidas": ff["duvidas"],
              "duvidas": achado["duvidas"] + ff["duvidas"],
              "irmaos": achado["irmaos"] + ff["irmaos"],
              "processo_medido": vivos_medidos, "registro_expirado": registro_expirado,
              "registros_mortos": achado["mortos"],
              "segura_o_dispositivo": segura, "presos": presos,
              "motivo_nomeado": ("orfaos-em-duvida" if segura else ""),
              "versao_anterior": versao, "instalador": inst, "texto": texto}
    try:
        (diretorio() / ARQUIVO_DOS_ORFAOS).write_text(json.dumps(resumo, ensure_ascii=False, indent=1),
                                                      encoding="utf-8")
    except OSError:
        pass
    return resumo


def orfaos_encerrados() -> dict:
    """O que a ULTIMA subida declarou sobre orfaos de outra versao — e' o que o painel publica (F10.2)."""
    try:
        d = json.loads((diretorio() / ARQUIVO_DOS_ORFAOS).read_text(encoding="utf-8") or "{}")
    except Exception:  # noqa: BLE001
        return {}
    return d if isinstance(d, dict) else {}


def indice(nome: str = "") -> list[dict]:
    """O ACERVO por DIA — o que o HD tem de verdade, do mais antigo ao mais novo.

    E' o que responde "onde estao as gravacoes anteriores?" (dono, 30/11/2026) sem carregar a lista
    inteira de blocos: uma linha por dia, pequena mesmo com o acervo de meses.
    """
    por_dia: dict[str, dict] = {}
    for b in blocos(nome):
        dia = str(b["inicio"])[:10]
        it = por_dia.setdefault(dia, {"dia": dia, "blocos": 0, "bytes": 0, "primeiro": "", "ultimo": ""})
        it["blocos"] += 1
        it["bytes"] += int(b.get("bytes") or 0)
        if not it["primeiro"]:
            it["primeiro"] = b["inicio"]
        it["ultimo"] = b["inicio"]
    return [por_dia[k] for k in sorted(por_dia)]


def reiniciar_gravador() -> bool:
    """Para e sobe o gravador — usado quando o DISCO da gravação muda (o ffmpeg fica preso no antigo)."""
    parou = _parar_gravador()
    if not ligada() or not dispositivo():
        return parou
    _subir_gravador()
    return True


def bloco_segundos() -> int:
    try:
        v = int(float(os.environ.get("LECSOR_BLOCO_SEGUNDOS") or 60))
    except Exception:
        v = 60
    return max(2, min(3600, v))


def reserva_bytes() -> int:
    try:
        mb = float(os.environ.get("LECSOR_HD_RESERVA_MB") or 512)
    except Exception:
        mb = 512.0
    return int(max(16.0, mb) * 1024 * 1024)


RESOLUCAO_SEGUNDOS = 60.0
# O cache e' POR CAMERA (rodada 032): `resolucao()` pergunta pelo dispositivo da camera do
# ambiente (`camera()`), e um cache unico devolvia o dispositivo do RADAR para a segunda camera —
# o dispositivo de video e' exclusivo, entao a segunda instancia tentava a MESMA camera fisica.
_RESOLUCAO: dict = {}


def _modulo_da_api():
    """O módulo da API: o `__main__` do servidor (`python ground/api.py`) ou o `api` importado.

    Evita importar uma SEGUNDA cópia do módulo dentro do processo do servidor (o `import api` criaria
    outro módulo, com outra conexão, além da que já está rodando).
    """
    m = sys.modules.get("__main__")
    if m is not None and hasattr(m, "dispositivo_do_radar"):
        return m
    # O python EMBUTIDO do pacote (`tools/python/python312._pth`) monta o `sys.path` só com
    # `python312.zip`, `.` e `Lib\site-packages`: a pasta DO SCRIPT não entra. Rodando o laco
    # como processo separado (o caso do app instalado), o `import api` explodia com
    # `ModuleNotFoundError: No module named 'api'` e o gravador saia sem gravar nada.
    aqui = str(pathlib.Path(__file__).resolve().parent)
    if aqui not in sys.path:
        sys.path.insert(0, aqui)
    import api  # noqa: PLC0415  (o gravador rodando sozinho, fora do servidor)
    return api


def _do_cadastro() -> dict:
    """O que o CADASTRO desta máquina diz sobre o radar (a câmera do tipo que o admin escolheu).

    Quem responde é o `api.dispositivo_do_radar()` (leitura pura do banco local + a lista de
    dispositivos). Sem `api` (módulo isolado, teste), devolve vazio COM o motivo.
    """
    try:
        # A CAMERA DA VEZ (feature 010, F4): cada instancia do gravador recebe o dispositivo DELA. Sem
        # isto, a segunda instancia pediria o do radar e tentaria a MESMA camera fisica — o dispositivo
        # de video e' exclusivo. O `TypeError` e' a compatibilidade com um `api` mais antigo (ou com os
        # dobres dos testes), que so' conhece a forma sem argumento.
        api = _modulo_da_api()
        alvo = camera()
        if alvo == CAMERA_PADRAO:
            # A CAMERA DE SEMPRE pede pelo caminho de sempre (o `tipo='radar'` do cadastro, com o
            # `tipo_definido_pelo_admin` decidindo). Passar "radar" como nome de camera mudaria a
            # RESPOSTA quando o admin renomeia — e o motivo de "nenhuma camera de radar" do produto tem
            # de continuar sendo o dele (ha' prova disso: test-o-hd-acha-o-dispositivo-do-radar).
            alvo = ""
        try:
            return dict(api.dispositivo_do_radar(alvo) or {})
        except TypeError:
            return dict(api.dispositivo_do_radar() or {})
    except Exception as e:  # noqa: BLE001
        return {"dispositivo": "", "origem": "",
                "motivo": f"nao consegui ler o cadastro desta maquina ({type(e).__name__}: {e})"}


def resolucao(recarregar: bool = False) -> dict:
    """Qual dispositivo de vídeo serve o HD, de onde ele veio e — quando não há — o MOTIVO.

    Regra do dono (26/11/2026): **o TIPO que o admin escolheu manda** ("ele precisa detectar pelo nome
    que eu crio em terra ou pelo tipo que e' selecionado do app do admin"). Ordem:
      1. `LECSOR_HD_DISPOSITIVO` — override de técnico/bancada (não é exigido);
      2. o cadastro do admin: a câmera de tipo `radar` e o dispositivo dela;
      3. nada casa → VAZIO com o motivo (nunca "ligada" que não grava).
    Fica em cache por 60 s: o laço do gravador pergunta a cada 2 s e a lista de dispositivos custa ~1 s.
    """
    agora = time.time()
    chave = camera()
    guardada = _RESOLUCAO.get(chave) or {}
    if not recarregar and guardada.get("valor") is not None and agora - float(guardada.get("em") or 0) < RESOLUCAO_SEGUNDOS:
        return dict(guardada["valor"])
    ambiente = (os.environ.get("LECSOR_HD_DISPOSITIVO") or "").strip()
    if ambiente:
        r = {"dispositivo": ambiente, "origem": "env", "motivo": "", "camera": "", "rotulo": "", "nome": ""}
    else:
        cadastro = _do_cadastro()
        if cadastro.get("dispositivo"):
            r = {"dispositivo": cadastro["dispositivo"], "origem": cadastro.get("origem") or "cadastro",
                 "motivo": "", "camera": cadastro.get("camera") or "",
                 "rotulo": cadastro.get("rotulo") or "", "nome": cadastro.get("nome") or ""}
        else:
            r = {"dispositivo": "", "origem": "", "camera": cadastro.get("camera") or "",
                 "rotulo": cadastro.get("rotulo") or "", "nome": "",
                 "motivo": cadastro.get("motivo") or "nao ha dispositivo: nenhuma camera de radar no cadastro"}
    _RESOLUCAO[chave] = {"em": agora, "valor": dict(r)}
    return r


def dispositivo() -> str:
    return resolucao()["dispositivo"]


def origem() -> str:
    """De onde veio o dispositivo: `env`, `tipo` (o que o admin escolheu), `nome` ou `cadastro`."""
    return resolucao().get("origem") or ""


def camera() -> str:
    return (os.environ.get("LECSOR_HD_CAMERA") or CAMERA_PADRAO).strip() or CAMERA_PADRAO


def _slug_da_camera(nome: str) -> str:
    """O nome da camera em forma SEGURA para nome de arquivo/pasta (sem `\\ / : * ? " < > |`)."""
    limpo = "".join(ch if (ch.isalnum() or ch in "-_") else "-" for ch in str(nome or "").strip())
    return limpo.strip("-") or CAMERA_PADRAO


def _sufixo_do_estado(nome: str = "") -> str:
    """O sufixo do estado DESTA camera (feature 010, F4). A camera "radar" (a de sempre) fica SEM sufixo.

    MEDIDO no probe0203 (o vermelho da F4): com o nome unico, `gravador.pid` e `ligada.txt` sao UM so'
    para todas as cameras — a segunda encontra o pid da primeira de PE' e nao sobe nada, e desligar uma
    desliga a outra. O sufixo so' aparece nas cameras que vieram DEPOIS: a atualizacao nao pode perder o
    desejo que o admin ja' deu no bordo instalado.
    """
    c = nome or camera()
    return "" if c == CAMERA_PADRAO else "-" + _slug_da_camera(c)


def nome_da_camera_do_cadastro(camera_id: str) -> str:
    """O nome INTERNO da camera a partir do ID do CADASTRO — o que o pedido do cliente traz.

    O pedido do HD chega com o `camera_id` do cadastro (o mesmo que o catalogo publicou). Quem escreve
    o bloco conhece a camera pelo nome interno (o radar e' "radar"); sem esta traducao um pedido do
    radar cairia em `blocos/<id>` e um pedido das outras ficaria com o id — e a pasta tem de ser a
    MESMA nos dois lados (dono, 08/12/2026: *"selecionei a outra câmera ... e abre o radar de óleo"*).
    """
    return _nome_interno(camera_id or "")


def pasta_dos_blocos(nome: str = "") -> pathlib.Path:
    """Onde os BLOCOS desta camera nascem (feature 010, F4).

    O NOME do bloco e' o relogio: duas cameras no MESMO diretorio escreveriam o mesmo nome e uma
    sobrescreveria a outra (a prova vermelha do probe0203). A camera "radar" continua na pasta PLANA de
    hoje — o acervo instalado e a linha do tempo do cliente nao mudam (D-04); as cameras novas vao para
    `blocos/<camera>/`.
    """
    c = nome or camera()
    return diretorio() if c == CAMERA_PADRAO else diretorio() / "blocos" / _slug_da_camera(c)


def _nome_interno(cam: str) -> str:
    """O nome com que ESTE modulo conhece a camera: a camera do radar e' a de sempre ("radar").

    A lista do admin chega do terra pelos IDs do CADASTRO (`cam-device-...`) e um deles E' a camera do
    radar (a que o `resolucao()` devolve). Quem grava de verdade chama essa camera de "radar": e' o nome
    dos arquivos de estado DELA (`ligada.txt`, `gravador.pid` — sem sufixo) e da pasta PLANA dos blocos.
    Sem esta traducao o radar entra na lista como um id qualquer (fica com DUAS identidades: o laco de
    verdade e a linha do catalogo) e o interruptor nunca acha o radar — medido no bordo em 08/12/2026:
    o catalogo do radar subia com `ligada: false` enquanto o laco dele gravava.
    """
    c = str(cam or "").strip()
    if not c:
        return ""
    try:
        alvo = str(resolucao().get("camera") or "").strip()
    except Exception:  # noqa: BLE001 — sem cadastro, a lista vale como veio
        alvo = ""
    return CAMERA_PADRAO if (alvo and c == alvo) else c


def cameras_de_gravacao() -> list[str]:
    """As cameras que ESTA instalacao grava (feature 010, F4).

    A escolha do ADMIN na TELA manda (0.59.0 — dono, 07/12/2026: "o admin pode selecionar as câmeras que
    serão gravadas além do radar de óleo"): ela mora na escolha do HD (`config.json`) e vence tudo. Sem
    escolha do admin, vale a INSTALACAO (`LECSOR_HD_CAMERAS=radar,flir`); sem nenhuma das duas, a camera
    unica de sempre: o bordo instalado nao muda em nada.
    """
    try:
        do_admin = [str(x).strip() for x in (escolha().get("cameras") or []) if str(x).strip()]
    except Exception:  # noqa: BLE001 — a falta da escolha nunca pode impedir a gravacao
        do_admin = []
    if do_admin:
        # A escolha do admin vem em IDs: cada um passa pela traducao da camera de sempre (ver
        # `_nome_interno`) — o radar tem de ser o `radar`, nunca um id com o mesmo dispositivo.
        return [x for x in (_nome_interno(c) for c in do_admin) if x]
    v = (os.environ.get("LECSOR_HD_CAMERAS") or "").strip()
    if v:
        vistas: list[str] = []
        for x in v.split(","):
            c = x.strip()
            if c and c not in vistas:
                vistas.append(c)
        if vistas:
            return vistas
    return [camera()]


def camera_id() -> str:
    """O ID da câmera que os blocos servem: a do radar do cadastro (a que o admin nomeou) ou "radar"."""
    return (resolucao().get("camera") or "").strip() or camera()


def rotulo() -> str:
    """O NOME que o admin deu ao radar em terra (é ele que o bloco carrega). Sem nome, o alvo ("radar")."""
    return (resolucao().get("rotulo") or "").strip() or camera()


def _alvo_do_cadastro() -> str:
    """O `alvo` (a banda que o ADMIN escolheu) da camera que este gravador segura.

    E' o que faz a ORDEM DE QUALIDADE DO ADMIN valer para a GRAVACAO (feature 010, F3) — ate' aqui ela
    so' valia para o envio do vivo (`aplicar_config_local` respondia "vale no proximo inicio do envio")
    e o acervo gravava sempre no `LECSOR_HD_BITRATE`. Sem cadastro (ou sem `api`) devolve vazio e o
    `perfil()` cai no `LECSOR_HD_BITRATE` — que segue sendo a lei da bancada e o padrao do produto.
    """
    cam = camera_id()   # o id do CADASTRO (o `cameras.id`) — o mesmo que o admin publicou de terra
    if not cam:
        return ""
    try:
        api = _modulo_da_api()
        with api.conexao() as c:
            r = c.execute("SELECT alvo FROM cameras WHERE id=?", (cam,)).fetchone()
        return str((r["alvo"] if r else "") or "").strip()
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: nao consegui ler o alvo do cadastro ({type(e).__name__}: {e})")
        return ""


def _config_do_cadastro(chave: str) -> str:
    """O `fps`/`resolucao` que o ADMIN publicou para a camera que este gravador segura (feature 063).

    Ficam em `config_local` (a mesma tabela do `teto_s`), gravados por `api.aplicar_config_local`.
    Sem cadastro — ou num pacote antigo, sem a chave — devolve vazio e o `perfil()` cai no padrao do
    ambiente (`LECSOR_HD_FPS`/`LECSOR_HD_RESOLUCAO`), que segue sendo a lei da bancada.
    """
    cam = camera_id()
    if not cam:
        return ""
    try:
        api = _modulo_da_api()
        with api.conexao() as c:
            r = c.execute("SELECT valor FROM config_local WHERE camera_id=? AND chave=?",
                          (cam, chave)).fetchone()
        return str((r["valor"] if r else "") or "").strip()
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: nao consegui ler {chave} do cadastro ({type(e).__name__}: {e})")
        return ""


def perfil() -> dict:
    """O perfil de compressao do bloco (e do acervo): `-b:v`, `-video_size` e `-framerate`.

    O bitrate vem do ALVO DO ADMIN (`cameras.alvo`, D-03) e o `fps`/`resolucao` do CADASTRO publicado
    (feature 063, `config_local`); sem cadastro, cada um cai no padrao do ambiente
    (`LECSOR_HD_BITRATE`/`LECSOR_HD_RESOLUCAO`/`LECSOR_HD_FPS`) — a lei da bancada.
    """
    return {"bitrate": _alvo_do_cadastro() or (os.environ.get("LECSOR_HD_BITRATE") or "1500k").strip(),
            "resolucao": (_config_do_cadastro("resolucao")
                          or os.environ.get("LECSOR_HD_RESOLUCAO") or "1280x720").strip(),
            "fps": (_config_do_cadastro("fps") or os.environ.get("LECSOR_HD_FPS") or "30").strip()}


def _log(linha: str) -> None:
    texto = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {linha}"
    print(texto, flush=True)
    try:
        (diretorio() / "log").mkdir(parents=True, exist_ok=True)
        with (diretorio() / "log" / "gravacao-continua.log").open("a", encoding="utf-8") as f:
            f.write(texto + "\n")
    except Exception:
        pass


# ------------------------------------------------------------------------------------- blocos no disco
def _quando(nome: str):
    """Inicio do bloco pelo NOME (o nome e' o relogio). Devolve datetime ou None.

    O nome carrega a hora LOCAL da maquina de captura e o fuso vai CARIMBADO (`.astimezone()`): o dono
    (07/12/2026) viu "a hora que ele esta' fornecendo tem um erro de 3h, um deve estar em utc e outro em
    brt, o bloco selecionado e' de minutos atras, nao de horas" — sem o fuso no `inicio`, o lado terra
    (UTC) lia 08:12 como 08:12 UTC e o bloco "de agora" aparecia 3h fora do lugar.
    """
    m = NOME_BLOCO.match(nome)
    if not m:
        return None
    try:
        return dt.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S").astimezone()
    except Exception:
        return None


def trechos_do_acervo(nome: str = "") -> list[dict]:
    """Os trechos do ARQUIVO UNICO como blocos (mesmo nome, mesmo inicio) — o acervo continuo (010).

    E' o que o catalogo e a fita leem quando o bloco ja' nao esta' no disco: com o acervo ligado o
    arquivo de verdade e' o `acervo.ts` e o bloco e' so' a unidade de compressao que entrou nele. O
    nome do trecho e' o nome do bloco, entao o lado terra nao precisa saber de nada disso.
    """
    if not acervo_ligado():
        return []
    try:
        itens = _acervo().ler_indice(diretorio(), nome or camera())
    except Exception as e:  # noqa: BLE001 — o catalogo nao pode cair por causa do acervo
        _log(f"aviso: nao consegui ler o indice do acervo ({type(e).__name__}: {e})")
        return []
    saida = []
    for it in itens:
        nome = pathlib.Path(str(it.get("bloco") or "")).name
        if not nome:
            continue
        inicio = str(it.get("inicio") or "")
        try:
            fim = (dt.datetime.fromisoformat(inicio)
                   + dt.timedelta(seconds=float(it.get("segundos") or 0))).isoformat(timespec="seconds")
        except Exception:  # noqa: BLE001
            fim = inicio
        saida.append({"arquivo": nome, "inicio": inicio, "bytes": int(it.get("bytes") or 0),
                      "fim": fim, "acervo": True})
    return saida


def pedaco_do_acervo(nome: str, camera_: str = "") -> bytes | None:
    """Os BYTES de um trecho do arquivo unico — os MESMOS que o bloco tinha (o bloco foi copiado para la').

    `None` quando o acervo esta' desligado ou o trecho nao esta' no indice: o chamador cai no arquivo
    do bloco, como hoje. E' o que deixa o bordo atender um pedido depois que o bloco saiu do disco.

    `camera_` (dono, 08/12/2026 — o trecho tem de sair da CAMERA do pedido): sem ela o acervo lido e' o
    do radar e um pedido da 2a camera recebia o trecho do radar (o nome do bloco e' o relogio e existe
    nas duas). Vazio = a camera de sempre, como antes.
    """
    if not acervo_ligado():
        return None
    alvo = pathlib.Path(nome).name
    try:
        ac = _acervo()
        cam = camera_ or camera()
        it = next((i for i in ac.ler_indice(diretorio(), cam)
                   if pathlib.Path(str(i.get("bloco") or "")).name == alvo), None)
        if not it:
            return None
        with ac.caminho(diretorio(), cam).open("rb") as f:
            f.seek(int(it["offset"]))
            return f.read(int(it["bytes"]))
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: nao consegui ler o trecho {nome} do acervo ({type(e).__name__}: {e})")
        return None


# O CACHE DO ACERVO (074/F4, dono 28/12/2026). O `/api/bordo` estourava o timeout porque CADA requisicao
# VARRE a pasta de blocos varias vezes — 3 `resumo()` por requisicao e 4 `blocos()` por `resumo` (11,86 s
# MEDIDOS com 24.012 blocos simulados, e 90 s na maquina real). A lentidao deixou de ser so' de tela: em
# 28/12 as 09:47 o RADAR falhou porque "ligar a camera estourou timeout na API local". Agora a varredura e'
# UMA por janela curta e TODOS os chamadores da mesma janela leem dela; `limpar_cache_do_acervo()` invalida
# quando o anel, a gravacao ou o acervo continuo mexem na pasta.
SEGUNDOS_DE_CACHE_DO_ACERVO = 5.0
_CACHE_BLOCOS: dict = {"varreduras": 0}
_CACHE_TOTAL: dict = {"em": 0.0, "dados": None}


def limpar_cache_do_acervo() -> None:
    """Esquece as varreduras do acervo (o anel e a gravacao chamam quando mexem na pasta)."""
    for k in [k for k in _CACHE_BLOCOS if k != "varreduras"]:
        _CACHE_BLOCOS.pop(k, None)
    _CACHE_TOTAL.update({"em": 0.0, "dados": None})


def estatisticas_do_acervo() -> dict:
    """Quantas VARREDURAS da pasta o processo ja' fez (e' o que a prova da F4 mede)."""
    return {"varreduras": int(_CACHE_BLOCOS.get("varreduras") or 0),
            "cache_segundos": SEGUNDOS_DE_CACHE_DO_ACERVO}


def blocos(nome: str = "") -> list[dict]:
    """Os blocos que existem AGORA, do mais antigo para o mais novo (com tamanho e quando fecharam).

    074/F4: a varredura da pasta e' CACHEADa por `SEGUNDOS_DE_CACHE_DO_ACERVO` — o `/api/bordo` chamava
    `blocos()` 12 vezes por requisicao (3 `resumo()` x 4) e cada uma varria a pasta inteira.
    """
    chave = str(pasta_dos_blocos(nome))
    agora = time.time()
    it = _CACHE_BLOCOS.get(chave)
    if it is not None and (agora - float(it.get("em") or 0.0)) < SEGUNDOS_DE_CACHE_DO_ACERVO:
        return [dict(b) for b in (it.get("valores") or [])]
    d = pasta_dos_blocos(nome)
    if not d.exists():
        _CACHE_BLOCOS[chave] = {"em": agora, "valores": []}
        return []
    saida = []
    # os dois conteineres: o `.mp4` (fragmentado, a 0.42.0) e o `.ts` (o acervo continuo da feature 010).
    # 074/F4: UMA leitura de diretorio (`os.scandir`), nao dois `glob` — com 24.012 blocos os dois globs
    # varriam a pasta duas vezes, e o `entry.stat()` do scandir ja' vem do proprio directory read.
    nomes = []
    try:
        with os.scandir(d) as it_:
            for e in it_:
                try:
                    if e.is_file() and e.name.startswith("bloco-") and e.name.endswith((".mp4", ".ts")):
                        nomes.append((e.name, e.stat()))
                except OSError:
                    continue
    except OSError as e:
        _log(f"aviso: nao consegui ler a pasta de blocos {d} ({type(e).__name__}: {e})")
        nomes = []
    for nome_arq, st in sorted(nomes):
        quando = _quando(nome_arq)
        if not quando:
            continue
        saida.append({"arquivo": nome_arq, "inicio": quando.isoformat(timespec="seconds"),
                      "bytes": st.st_size, "fim": dt.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")})
    # O ARQUIVO UNICO (010): o trecho que ja' entrou no acervo continua sendo visto pelo catalogo e
    # pela fita mesmo depois que o bloco saiu do disco (a sombra apaga o bloco depois de anexar).
    vistos = {b["arquivo"] for b in saida}
    for t in trechos_do_acervo(nome):
        if t["arquivo"] not in vistos:
            saida.append(t)
            vistos.add(t["arquivo"])
    saida.sort(key=lambda b: (str(b.get("inicio") or ""), str(b.get("arquivo") or "")))
    _CACHE_BLOCOS[chave] = {"em": agora, "valores": [dict(b) for b in saida]}
    _CACHE_BLOCOS["varreduras"] = int(_CACHE_BLOCOS.get("varreduras") or 0) + 1
    return saida


def bloco_fechado(nome: str, camera_: str = "") -> bool:
    """O bloco JA' FECHOU? O bloco da hora ainda esta' ABERTO — o ffmpeg esta' escrevendo nele.

    Enviar o bloco aberto e' o que entregava ao cliente um mp4 CORTADO (medido em 30/11/2026: chegaram
    2.621.468 B de um bloco que o bordo dizia ter 11.136.572 B) e o player abria preto. Bloco fechado =
    existe um bloco mais NOVO que ele (o `-segment_atclocktime` fecha no minuto cheio) — e, com o
    acervo ligado, o trecho que JA' ENTROU no arquivo unico tambem esta' fechado por definicao.

    `camera_` (dono, 08/12/2026): a checagem e' da PASTA do pedido — sem ela a lista de blocos lida e' a
    da pasta plana (a do radar) e o bloco da 2a camera nunca aparece nela. Vazio = a camera de sempre.
    """
    alvo = pathlib.Path(nome).name
    if acervo_ligado():
        try:
            if _acervo().ja_entrou(diretorio(), camera_ or camera(), alvo):
                return True
        except Exception as e:  # noqa: BLE001
            _log(f"aviso: nao consegui checar o acervo p/ o bloco {alvo} ({type(e).__name__}: {e})")
    bs = blocos(camera_)
    if not bs:
        return False
    return pathlib.Path(str(bs[-1].get("arquivo") or "")).name != alvo


def _com_fuso(v) -> dt.datetime:
    """ISO (com ou sem fuso) como datetime NO FUSO LOCAL — o eixo do tempo do bordo e' UM so' (0.59.0).

    O nome do bloco carrega o fuso; carimbo VELHO nao. Ler os dois lados com o MESMO eixo evita o
    `TypeError: can't subtract offset-naive and offset-aware datetimes` e o erro de 3h do dono.
    """
    t = dt.datetime.fromisoformat(str(v))
    return t if t.tzinfo else t.astimezone()


def blocos_no_intervalo(de: str, ate: str) -> list[dict]:
    """O que existe entre dois horarios (ISO). E' o que a LINHA DO TEMPO do cliente pergunta."""
    try:
        d0 = _com_fuso(de)
        d1 = _com_fuso(ate)
    except Exception:
        return []
    return [b for b in blocos() if d0 <= _com_fuso(b["inicio"]) <= d1]


def _segundos_desde(iso: str) -> float:
    """Segundos inteiros desde um carimbo ISO local; -1.0 se nao der para ler (nunca explode a tela)."""
    try:
        return max(0.0, (dt.datetime.now().astimezone() - _com_fuso(iso)).total_seconds())
    except Exception:
        return -1.0


def _avcc_do_bloco(caminho: pathlib.Path) -> int:
    """O tamanho da caixa `avcC` do mp4 (8 = VAZIO: sem SPS/PPS, nenhum player abre).

    Le o que ESTA' no arquivo (o `avcC` mora dentro do `moov`, que num mp4 fragmentado fica no comeco) —
    nunca supoe pela versao do app: a MEDIDA e' o que vale.
    """
    try:
        with caminho.open("rb") as f:
            bruto = f.read(1_000_000)
    except OSError:
        return 0
    i = bruto.find(b"avcC")
    return int.from_bytes(bruto[i - 4:i], "big") if i >= 4 else 0


def bloco_ilegivel() -> dict | None:
    """O bloco que ACABOU de fechar saiu sem SPS/PPS? Devolve a MEDIDA com o motivo, ou None.

    E' o aviso que o dono pediu em 30/11/2026 ("Sim, entra nesta rodada"): sem ele, o defeito do app de
    captura so' aparece na tela do CLIENTE, quando o cliente tenta tocar e nao abre. Com ele, o bordo
    conta de si mesmo no catalogo e o admin (e a propria tela) sabem antes.

    O bloco da hora ainda esta' ABERTO (o ffmpeg esta' escrevendo): so' um bloco FECHADO pode ser medido.
    """
    bs = blocos()
    if len(bs) < 2:
        return None
    ultimo = bs[-1]
    if not bloco_fechado(ultimo["arquivo"]):
        return None
    avcC = _avcc_do_bloco(pasta_dos_blocos() / ultimo["arquivo"])
    if avcC > 8:
        return None
    return {"arquivo": ultimo["arquivo"], "avcC": avcC, "em": ultimo["inicio"],
            "motivo": ("o computador de captura esta' gravando blocos que NAO ABREM (o `avcC` do mp4 saiu "
                       "vazio, sem SPS/PPS): este app de captura precisa do instalador 0.34.0 — o que ja' "
                       "esta' gravado nao tem conserto")}


def _resolucao_da_camera(nome: str = "") -> dict:
    """A identidade/dispositivo da camera pedida (feature 010, F4).

    Vazio (ou o nome DESTE processo) = a resolucao de sempre. As cameras novas resolvem pela API do
    cadastro: o dispositivo de video e o DELAS (o recurso e exclusivo — cada instancia pega o seu).
    """
    if not nome or nome == camera():
        return resolucao()
    try:
        api = _modulo_da_api()
        r = api.dispositivo_do_radar(nome) or {}
        return {"dispositivo": str(r.get("dispositivo") or ""), "origem": str(r.get("origem") or ""),
                "motivo": str(r.get("motivo") or ""), "nome": str(r.get("nome") or ""),
                "camera": str(r.get("camera") or ""), "rotulo": str(r.get("rotulo") or "")}
    except Exception as e:  # noqa: BLE001 — o catalogo nao pode cair por causa da identidade
        _log(f"aviso: nao consegui resolver a camera {nome!r} ({type(e).__name__}: {e})")
        return {"dispositivo": "", "origem": "", "nome": "", "camera": "", "rotulo": "",
                "motivo": f"nao consegui resolver a camera {nome!r} ({type(e).__name__})"}


def resumo(nome: str = "") -> dict:
    """Estado do HD desta camera: quantos blocos, o primeiro, o ultimo, quanto ocupa, quanto ha' livre."""
    bs = blocos(nome)
    r = _resolucao_da_camera(nome)
    try:
        uso = shutil.disk_usage(diretorio())
        livre, total = uso.free, uso.total
    except OSError:
        livre = total = 0
    # `gravando` e' a MEDIDA, nao o desejo (dono, 27/11/2026: o HD ficou 0 blocos enquanto as telas
    # diziam "gravando"/"ligada"). Vai no resumo para o catalogo de terra e as duas telas: ligada mas
    # sem gravador de pe' tem que aparecer como NAO gravando.
    esc = escolha()
    cota = cota_bytes()
    usado = sum(b["bytes"] for b in bs)
    return {"ligada": ligada(nome), "gravando": gravando_agora(nome),
            "dispositivo": r["dispositivo"], "dispositivo_origem": r.get("origem") or "",
            "motivo": r.get("motivo") or "", "camera": (nome or r.get("camera") or camera()),
            "camera_id": (r.get("camera") or camera_id()),
            "camera_rotulo": (r.get("rotulo") or rotulo()), "nome_dispositivo": r.get("nome") or "",
            "bloco_segundos": bloco_segundos(), "diretorio": str(diretorio()),
            # A ESCOLHA DO ADMIN (dono, 27/11/2026): qual disco, qual pasta e quanto dele. `origem` diz se
            # foi ele quem escolheu ou se é o padrão da instalação — a tela nunca diz "escolhido" sem ser.
            "disco": esc.get("disco") or "", "cota_gb": esc.get("cota_gb"),
            "origem_da_escolha": esc.get("origem") or "padrao",
            "cota_bytes": cota, "cota_usada_pct": (round(100.0 * usado / cota, 1) if cota else None),
            "discos": discos(),
            "blocos": len(bs), "bytes": usado,
            "primeiro": bs[0]["inicio"] if bs else "", "ultimo": bs[-1]["inicio"] if bs else "",
            # O ACERVO DE VERDADE (dono, 30/11/2026: "onde estao as gravacoes anteriores?"): a pasta
            # fica FORA do aplicativo (`acervo_fora_do_app` — a atualizacao nao apaga mais), o `indice`
            # diz o que o HD tem dia a dia (uma linha por dia: cabe no catalogo inteiro) e
            # `acervo_comeca_em` diz onde o acervo comeca — a tela mostra o buraco em vez de fingir.
            "acervo_fora_do_app": acervo_fora_do_aplicativo(),
            "acervo_comeca_em": (bs[0]["inicio"] if bs else ""),
            "indice": indice(nome),
            "livre_bytes": livre, "total_bytes": total,
            # O RELE' (dono, 27/11/2026): com ele a camera que o gravador ja' segura tambem alimenta o
            # vivo — a tela mostra que o vivo NAO esta' abrindo o dispositivo. `de_pe` e' a MEDIDA do
            # laco (o desejo e' `ligada`), e e' o que o `garantir()` usa para reerguer.
            "relay": relay_ligado(), "relay_fluxo": (fluxo_do_relay(nome) if relay_ligado() else ""),
            "relay_url": (url_do_relay(nome) if relay_ligado() else ""), "gravador_de_pe": gravador_de_pe(nome),
            # A IDENTIDADE do laco (dono, 27/11/2026): a tela e o catalogo de terra mostram QUEM e' o
            # gravador — sem isto, um pid sozinho nao diz se o laco de agora e' o mesmo que subiu. Junto
            # vai o que a tela precisava para nao so' dizer "parado": quando foi o ultimo bloco e o
            # motivo declarado de nao estar de pe'.
            "laco_pid": gravador_pid(nome), "laco_criado_em": gravador_criado_em(nome),
            "ultimo_bloco_em": (bs[-1]["fim"] if bs else ""),
            "segundos_sem_bloco": (_segundos_desde(bs[-1]["fim"]) if bs else None),
            "motivo_de_nao_subir": ("desligada" if not ligada(nome)
                                    else ("" if _laco_vivo(nome) else "o laco do gravador nao esta' de pe'")),
            "proximo_bloco_em": (max(0.0, bloco_segundos() - (time.time() % bloco_segundos()))
                                 if ligada(nome) else 0.0),
            # O BORDO AVISA SOZINHO (dono, 30/11/2026 · D4 = sim): mede o `avcC` do ultimo bloco que
            # FECHOU e, se ele saiu vazio, diz no catalogo que o que ele grava nao abre. Vai para o
            # catalogo de terra e para as duas telas — o defeito aparece ANTES de virar "o player nao
            # funciona" na tela do cliente.
            "bloco_ilegivel": bloco_ilegivel()}


def _mais_antigo():
    bs = blocos()
    return (pasta_dos_blocos() / bs[0]["arquivo"]) if bs else None


def anexar_fechados(apagar: bool = True) -> list[dict]:
    """ANEXA ao acervo continuo os blocos que JA' FECHARAM (feature 010 — a D-01 do dono).

    O bloco que o ffmpeg esta' escrevendo AGORA fica de fora (e' o mais novo da lista). O bloco FECHADO e'
    APAGADO depois de anexado (a D-01 pede UM arquivo, nao a sobra dos blocos) — o produto passou a ler o
    acervo (o `blocos()` e o `pedaco_do_acervo` ja' o consultam), entao a sombra cumpriu o papel dela.

    `apagar=False` mantem a SOMBRA (o acervo construido em paralelo, com os blocos no disco): e' o caminho
    antigo, que a bancada usa para provar que os dois jeitos servem o MESMO trecho (medido: anexar contra
    reescrever, F1 — 30,5x menos bytes; o dobro de disco era o custo da convivencia).
    """
    if not acervo_ligado():
        return []
    ac = _acervo()
    d = diretorio()
    bs = blocos()
    if len(bs) < 2:
        return []
    anexados: list[dict] = []
    for b in bs[:-1]:
        if ac.ja_entrou(d, camera(), b["arquivo"]):
            continue
        caminho = pasta_dos_blocos() / b["arquivo"]
        if not caminho.exists():
            continue
        try:
            it = ac.anexar(d, camera(), caminho, b["inicio"], apagar=apagar)
            anexados.append(it)
            _log("acervo: %s anexado (offset %d, %d B)%s"
                 % (b["arquivo"], it["offset"], it["bytes"],
                    "" if apagar else " [sombra: o bloco fica no disco]"))
        except Exception as e:  # noqa: BLE001
            _log("aviso: nao consegui anexar %s ao acervo (%s: %s)" % (b["arquivo"], type(e).__name__, e))
    return anexados


# ============================================================== 074 · A COTA E' DO TOTAL, NAO DA CAMERA
# MEDIDO em 28/12/2026 (ordem do dono): com a cota de 50 GB o produto gravou 95,82 GB — 45,3 GB na pasta
# plana do radar + 50,54 GB em `blocos/cam-...37f` — porque a cota era cobrada POR CAMERA. A cota que o
# admin escolhe vale para a PASTA ESCOLHIDA, somando TODAS as cameras (074/D1 · RN-01).
LIMIAR_DE_AVISO_DE_DISCO = 90.0      # a partir daqui o painel avisa (antes de lotar)
LIMIAR_CRITICO_DE_DISCO = 97.0
TETO_DE_APAGADOS_POR_CHAMADA = 200   # o anel apaga no MESMO passo, mas nunca sem teto


def _gb(bytes_: int | None) -> float:
    return round((int(bytes_ or 0)) / 1e9, 2)


def pastas_de_gravacao() -> list[str]:
    """As CAMERAS que gravam nesta instalacao, sem nome repetido e sem pasta repetida (074)."""
    vistas: list[str] = []
    pastas: set[str] = set()
    for c in (cameras_de_gravacao() or []):
        nome = str(c or "").strip()
        if not nome:
            continue
        try:
            chave = str(pasta_dos_blocos(nome))
        except Exception:  # noqa: BLE001 — camera sem pasta nao some da conta das outras
            continue
        if chave in pastas:
            continue
        pastas.add(chave)
        vistas.append(nome)
    return vistas


def _blocos_de_todas() -> list[dict]:
    """Os blocos de TODAS as cameras que gravam, com `camera` e `caminho` — do mais antigo ao mais novo.

    E' a lista do anel NOVO (074): a regua e' o total gravado, entao quem sai e' o bloco mais antigo de
    QUALQUER camera — nao o da camera que estourou a propria cota (que era o defeito).
    """
    todos: list[dict] = []
    for nome in pastas_de_gravacao():
        try:
            base = pasta_dos_blocos(nome)
            for b in blocos(nome):
                todos.append(dict(b, camera=nome, caminho=str(base / str(b.get("arquivo") or ""))))
        except Exception as e:  # noqa: BLE001
            _log("aviso: nao consegui listar os blocos de %r (%s: %s)" % (nome, type(e).__name__, e))
    todos.sort(key=lambda b: (str(b.get("inicio") or ""), str(b.get("arquivo") or "")))
    return todos


def total_gravado() -> dict:
    """O TOTAL gravado na pasta escolhida, somando TODAS as cameras — a REGUA da cota (074/RN-01).

    074/F4: cacheado por `SEGUNDOS_DE_CACHE_DO_ACERVO` (a mesma janela do `blocos()`), porque o teto e o
    alerta de disco pedem este numero a cada tela e a conta varria todas as cameras de novo.
    """
    _c = _CACHE_TOTAL.get("dados")
    if _c is not None and (time.time() - float(_CACHE_TOTAL.get("em") or 0.0)) < SEGUNDOS_DE_CACHE_DO_ACERVO:
        return json.loads(json.dumps(_c))
    por_camera: dict[str, dict] = {}
    total = 0
    blocos_total = 0
    for nome in pastas_de_gravacao():
        try:
            bs = blocos(nome)
        except Exception as e:  # noqa: BLE001 — uma camera que nao responde nao zera a conta das outras
            por_camera[nome] = {"blocos": 0, "bytes": 0, "erro": f"{type(e).__name__}: {e}"}
            continue
        b = sum(int(x.get("bytes") or 0) for x in bs)
        por_camera[nome] = {"blocos": len(bs), "bytes": b, "pasta": str(pasta_dos_blocos(nome)),
                            "gb": _gb(b)}
        total += b
        blocos_total += len(bs)
    cota = cota_bytes()
    esc = escolha()
    dado = {"bytes": total, "gb": _gb(total), "blocos": blocos_total, "cameras": por_camera,
            "n_cameras": len(por_camera), "pasta": str(diretorio()),
            "cota_bytes": cota, "cota_gb": esc.get("cota_gb"),
            "cota_pct": (round(100.0 * total / cota, 1) if cota else None),
            "excedeu": bool(cota and total > cota),
            "excedeu_gb": (_gb(total - cota) if (cota and total > cota) else 0.0)}
    _CACHE_TOTAL.update({"em": time.time(), "dados": json.loads(json.dumps(dado))})
    return dado


def alerta_de_disco(total: dict | None = None) -> dict:
    """O disco esta' enchendo? Faixas de AVISO (90%) e CRITICO (97%) com o que OCUPA nomeado (074/RN-03).

    Nada de aviso generico: diz quanto e' gravacao (e contra a cota), quanto a cota excedeu e quanto e' de
    FORA da gravacao — o dono pediu "alerta antes de lotar" com o que ocupa nomeado.
    """
    try:
        uso = shutil.disk_usage(diretorio())
    except OSError as e:
        return {"ok": False, "motivo": f"nao consegui medir o disco ({type(e).__name__})"}
    pct = (100.0 * uso.used / uso.total) if uso.total else 0.0
    tot = dict(total) if isinstance(total, dict) and total else total_gravado()
    gravado = int(tot.get("bytes") or 0)
    cota = tot.get("cota_bytes")
    excedeu = int(max(0, gravado - cota)) if cota else 0
    fora = int(max(0, uso.used - gravado))
    nivel = ("critico" if pct >= LIMIAR_CRITICO_DE_DISCO
             else "aviso" if pct >= LIMIAR_DE_AVISO_DE_DISCO else "ok")
    texto = ("disco em %s%% (%s GB livres de %s GB) — gravacao: %s GB%s%s"
             % (round(pct, 1), _gb(uso.free), _gb(uso.total), _gb(gravado),
                (" (a cota e' %s GB)" % tot.get("cota_gb")) if cota else " (sem cota escolhida)",
                (" · %s GB ACIMA da cota" % _gb(excedeu)) if excedeu else ""))
    return {"ok": True, "nivel": nivel, "texto": texto,
            "usado_pct": round(pct, 1), "livre_gb": _gb(uso.free), "total_gb": _gb(uso.total),
            "gravado_bytes": gravado, "gravado_gb": _gb(gravado),
            "cota_gb": tot.get("cota_gb"), "cota_pct": tot.get("cota_pct"),
            "excedeu_bytes": excedeu, "excedeu_gb": _gb(excedeu),
            "fora_da_gravacao_gb": _gb(fora),
            "limiar_aviso": LIMIAR_DE_AVISO_DE_DISCO, "limiar_critico": LIMIAR_CRITICO_DE_DISCO}


# O ACERVO ABANDONADO (074/RN-02, dono em 28/12/2026): acervo que ficou FORA da pasta de gravacao escolhida
# ALERTA (tamanho e caminho na tela do bordo e no admin) e ESPERA decisao. Nao migra automatico e nao
# expurga sem decisao declarada e registrada. Foi o defeito medido: 85,74 GB (30/11 a 07/12) parados em
# `%LOCALAPPDATA%\LECSOR\hd` depois que a pasta mudou para `resources/servidor/ground/hd` — fora da cota,
# fora do painel, sem expurgo e sem alerta, ate' o disco lotar.
_ENV_MIGRAR_ACERVO = "LECSOR_MIGRAR_ACERVO_ANTIGO"   # a DECISAO declarada (migrar). Sem ela, so' alerta.
MIDIAS_DO_ACERVO = {".mp4", ".ts", ".mkv", ".mov"}   # o que e' GRAVACAO (uma pasta so' com log nao e' acervo)
_CACHE_ABANDONADO: dict = {"em": 0.0, "dados": None}
SEGUNDOS_DE_CACHE_DO_ABANDONADO = 60.0


def _pastas_vigiadas_do_acervo() -> list[pathlib.Path]:
    """Onde o acervo pode ter ficado para tras: o padrao antigo (dentro do pacote) e a pasta do usuario."""
    cands: list[pathlib.Path] = [PASTA_ANTIGA_DO_ACERVO, _pasta_do_acervo()]
    try:
        base = (os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or "").strip()
        if base:
            for p in pathlib.Path(base).glob("LECSOR/*hd*"):
                if p.is_dir():
                    cands.append(p)
    except OSError:
        pass
    vistas: list[pathlib.Path] = []
    for c in cands:
        try:
            rc = c.resolve()
        except OSError:
            rc = c
        if rc not in vistas:
            vistas.append(rc)
    return vistas


def _dentro(filho: pathlib.Path, pai: pathlib.Path) -> bool:
    """`filho` esta' DENTRO de `pai` (ou e' o proprio)? Sem levantar excecao para o chamador."""
    try:
        filho.resolve().relative_to(pai.resolve())
        return True
    except (ValueError, OSError):
        return False


def acervo_abandonado(forcar: bool = False) -> dict:
    """Acervo que FICOU PARA TRAS, medido: tamanho, caminho, quantos arquivos e de que datas (074/RN-02).

    NAO move e NAO apaga NADA — quem decide e' o dono (a migracao automatica so' acontece com
    `LECSOR_MIGRAR_ACERVO_ANTIGO=1` declarado, e fica registrada no log). A varredura e' cacheada por
    `SEGUNDOS_DE_CACHE_DO_ABANDONADO` para nao pesar no `/api/bordo` (a meta da Fase 4).
    """
    agora = time.time()
    ant = _CACHE_ABANDONADO.get("dados")
    if not forcar and ant is not None and (agora - float(_CACHE_ABANDONADO.get("em") or 0.0)) < SEGUNDOS_DE_CACHE_DO_ABANDONADO:
        return dict(ant)
    atual = diretorio()
    pastas: list[dict] = []
    for c in _pastas_vigiadas_do_acervo():
        # a pasta escolhida (nem quem esta' dentro dela) nunca conta como abandono; e se a pasta escolhida
        # esta' DENTRO do candidato (a raiz do pacote), o candidato tambem nao e' abandono.
        if _dentro(c, atual) or _dentro(atual, c):
            continue
        try:
            if not c.is_dir():
                continue
        except OSError:
            continue
        arquivos = 0
        midias = 0
        bytes_ = 0
        bytes_midia = 0
        primeiro = ""
        ultimo = ""
        try:
            for p in c.rglob("*"):
                try:
                    if not p.is_file():
                        continue
                    st = p.stat()
                except OSError:
                    continue
                arquivos += 1
                bytes_ += int(st.st_size or 0)
                marca = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(st.st_mtime))
                if not primeiro or marca < primeiro:
                    primeiro = marca
                if marca > ultimo:
                    ultimo = marca
                if p.suffix.lower() in MIDIAS_DO_ACERVO:
                    midias += 1
                    bytes_midia += int(st.st_size or 0)
        except OSError:
            continue
        # SEM MIDIA nao e' acervo (uma pasta com so' `ligada.txt` e log nao e' acervo abandonado).
        if not midias or not bytes_midia:
            continue
        pastas.append({"caminho": str(c), "arquivos": arquivos, "midias": midias, "bytes": bytes_midia,
                       "bytes_no_disco": bytes_, "gb": _gb(bytes_midia),
                       "primeiro": primeiro, "ultimo": ultimo})
    total = sum(int(p["bytes"]) for p in pastas)
    arqs = sum(int(p["arquivos"]) for p in pastas)
    dado: dict = {"ok": True, "existe": bool(pastas), "pastas": pastas, "n_pastas": len(pastas),
                  "arquivos": arqs, "bytes": total, "gb": _gb(total),
                  "pasta_escolhida": str(atual),
                  "decisao_declarada": bool((os.environ.get(_ENV_MIGRAR_ACERVO) or "").strip()),
                  "variavel_da_decisao": _ENV_MIGRAR_ACERVO,
                  "regra": "alerta e espera a decisao do dono — nao migra automatico e nao expurga (074/RN-02)"}
    if pastas:
        dado["texto"] = ("ACERVO ABANDONADO fora da pasta de gravacao: %s GB em %s arquivo(s) — %s. "
                         "Nada foi movido nem apagado: decida migrar (marque %s=1), expurgar ou ignorar."
                         % (_gb(total), arqs,
                            " · ".join("%s (%s GB, %s arq.)" % (p["caminho"], p["gb"], p["arquivos"]) for p in pastas),
                            _ENV_MIGRAR_ACERVO))
    _CACHE_ABANDONADO["em"] = agora
    _CACHE_ABANDONADO["dados"] = dict(dado)
    return dado


# O FREIO DO GRAVADOR (074/F3, dono 28/12/2026): *"Gravador com disco cheio ou SRT recusando nao gera
# milhares de fragmentos nem morre calado: freio com backoff, erro nomeado na tela e no log, e falha de um
# destino do tee nao pode matar a gravacao local sem declarar."* Foi o MEDIDO: **24.012 blocozinhos
# menores que 100 KB** entre 26 e 28/12 porque o laco reerguia o ffmpeg SEM ESPERA NENHUMA — cada subida
# deixava um fragmento e o ffmpeg morto nao aparecia em lugar nenhum.
VIDA_MINIMA_DO_GRAVADOR_S = 30.0          # morreu antes disso = subida doente (freio e motivo)
ESPERAS_DO_FREIO = (2.0, 5.0, 15.0, 30.0, 60.0, 120.0)   # backoff entre as subidas
_ERROS_NOMEADOS = (
    ("No space left on device", "disco cheio: nao ha' espaco para gravar"),
    ("I/O error", "erro de I/O na gravacao (muxer)"),
    ("Connection refused", "o destino recusou a conexao (SRT/mediamtx)"),
    ("Server returned 4", "o destino recusou o envio (HTTP 4xx)"),
    ("Invalid data found", "o dispositivo entregou dado invalido (video)"),
    ("Device or resource busy", "o dispositivo esta' em uso por outro processo"),
    ("Permission denied", "sem permissao para escrever na pasta"),
)
_ESTADO_DO_GRAVADOR: dict = {"estado": "parado", "tentativa": 0, "motivo": "", "espera_s": 0.0,
                             "viveu_s": None, "quando": ""}


def caminho_do_estado_do_gravador(nome: str = "") -> pathlib.Path:
    """Onde o estado do gravador fica gravado (a tela le' por aqui, nao pelo processo do laco).

    074/F11.2 (dono, 29/12/2026): o arquivo e' POR CAMERA (o mesmo sufixo do pidfile, `_sufixo_do_estado`).
    Com o nome unico, dois gravadores (Cam1 e Radar) sobrescreviam o MESMO `gravador-estado.json` — quem
    escrevesse por ultimo apagava o estado do outro, e era essa a medida que o painel lia. O radar (a camera
    de sempre) continua SEM sufixo: a atualizacao nao perde o arquivo que ja' existe.
    """
    return diretorio() / f"gravador-estado{_sufixo_do_estado(nome)}.json"


def _erro_nomeado_no_log(limite_bytes: int = 65536) -> str:
    """O motivo NOMEADO da morte do gravador, lido do proprio log do ffmpeg (nada de 'morreu calado')."""
    try:
        p = diretorio() / "log" / "gravador.log"
        if not p.exists():
            return ""
        with open(p, "rb") as f:
            try:
                f.seek(-min(limite_bytes, p.stat().st_size), os.SEEK_END)
            except (OSError, ValueError):
                f.seek(0)
            texto = f.read().decode(errors="replace")
    except OSError:
        return ""
    for agulha, nomeado in _ERROS_NOMEADOS:
        if agulha in texto:
            return nomeado
    linha = ""
    for l in reversed(texto.splitlines()):
        if l.strip():
            linha = l.strip()[:160]
            break
    return linha


def _mediana(valores: list) -> float:
    """A mediana de uma lista (0.0 quando nao ha' valor) — a referencia do "bloco regular" (074/F13.1)."""
    v = sorted(float(x) for x in valores if x)
    if not v:
        return 0.0
    meio = len(v) // 2
    return v[meio] if len(v) % 2 else (v[meio - 1] + v[meio]) / 2.0


def blocos_regulares_desde(quando: float, nome: str = "", fracao: float = 0.5,
                           referencia: int = 5) -> list:
    """Os blocos NOVOS desta camera desde `quando` — e quais sao REGULARES (074/F13.1, dono 29/12/2026).

    O dono, verbatim: *"O estado de freio limpa quando o gravador mede bloco novo regular da câmera"*. Esta e' a
    MEDIDA que faltava: sem ela o freio ficava colado como estado ATUAL com a camera gravando (o residuo medido no
    aceite da 0.93.0 — card "EM FREIO ... erro de I/O" com blocos regulares saindo).

    REGULAR = o bloco fechou de verdade: nome do relogio (`NOME_BLOCO`), nascido DEPOIS do freio e com tamanho
    >= `fracao` da mediana dos ultimos `referencia` blocos da camera (medido no aceite: radar ~9,0 MB/min,
    Cam1 ~6,0 MB/min). Bloco quebrado/minguado NAO limpa o freio (074/F13, RN-30).
    """
    if not quando:
        return []
    d = pasta_dos_blocos(nome)
    info: list = []
    try:
        for p in d.glob("bloco-*"):
            try:
                if p.is_file() and NOME_BLOCO.match(p.name):
                    st = p.stat()
                    info.append((st.st_mtime, p.name, st.st_size))
            except OSError:
                continue
    except OSError:
        return []
    if not info:
        return []
    info.sort()
    piso = _mediana([i[2] for i in info[-max(1, int(referencia)):]]) * float(fracao)
    saida = []
    for (mtime, nome_arq, tamanho) in info:
        if mtime > float(quando):
            saida.append({"nome": nome_arq, "bytes": int(tamanho), "quando": mtime,
                          "regular": bool(tamanho >= piso) if piso > 0 else bool(tamanho > 0)})
    return saida


def tem_bloco_regular_desde(quando: float, nome: str = "") -> bool:
    """A camera GRAVOU de verdade depois do freio? (um bloco novo regular ja' basta — 074/F13.1)."""
    return any(b.get("regular") for b in blocos_regulares_desde(quando, nome))


def _quando_do_freio(est: dict) -> float:
    """O instante (epoch) em que o freio foi anotado — `quando_s` quando existe, senao o `quando` ISO."""
    try:
        if float(est.get("quando_s") or 0.0) > 0.0:
            return float(est["quando_s"])
    except (TypeError, ValueError):
        pass
    try:
        return dt.datetime.strptime(str(est.get("quando") or ""), "%Y-%m-%dT%H:%M:%S").timestamp()
    except Exception:  # noqa: BLE001 — sem hora medida nao ha' como comparar: o freio nao limpa por suposicao
        return 0.0


def _escrever_estado_do_gravador(cam: str, dados: dict) -> None:
    """Escreve o estado DESTA camera (e mantem a memoria do processo quando e' a camera dele).

    074/F13.2: o estado e' POR CAMERA (RN-29) — quem le' o estado da Cam1 jamais pode escrever no arquivo do
    radar. `anotar_estado_do_gravador` (o processo do gravador) continua sendo o caminho normal dele.
    """
    if str(cam or "") in ("", camera()):
        _ESTADO_DO_GRAVADOR.update(dados)
    try:
        caminho_do_estado_do_gravador(cam).write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def limpar_freio_por_bloco(nome: str = "") -> dict:
    """O freio e' HISTORICO, nao estado (074/F13.2, dono 29/12/2026): medido bloco novo REGULAR, limpa.

    Devolve `{"limpou": bool, "estado": ...}`. A ultima falha NAO se perde: vira `ultima_falha` (hora, motivo,
    tentativa, espera) e o texto passa a declarar "no ar" com ela como HISTORICO.
    """
    cam = nome or camera()
    est = dict(_ESTADO_DO_GRAVADOR)
    caminho = caminho_do_estado_do_gravador(cam)
    try:
        if caminho.exists():
            est.update(json.loads(caminho.read_text(encoding="utf-8") or "{}"))
    except (OSError, ValueError):
        pass
    if est.get("estado") != "freio":
        return {"limpou": False, "estado": est.get("estado") or ""}
    quando = _quando_do_freio(est)
    if not tem_bloco_regular_desde(quando, cam):
        return {"limpou": False, "estado": "freio", "quando": quando}
    ultima = {"quando": est.get("quando"), "quando_s": quando or est.get("quando_s"),
              "motivo": est.get("motivo") or "sem motivo medido",
              "tentativa": est.get("tentativa"), "espera_s": est.get("espera_s"),
              "viveu_s": est.get("viveu_s")}
    novo_est = dict(est)
    novo_est.update({"estado": "no ar", "tentativa": 0, "espera_s": 0.0, "viveu_s": None, "motivo": "",
                     "ultima_falha": ultima, "camera": cam,
                     "quando": time.strftime("%Y-%m-%dT%H:%M:%S"), "quando_s": time.time()})
    novo_est.pop("texto", None)
    _escrever_estado_do_gravador(cam, novo_est)
    _log(f"FREIO LIMPO por MEDIDA ({cam}): bloco novo regular no acervo depois do freio de "
         f"{ultima.get('quando')} ({ultima.get('motivo')}) — estado volta a 'no ar' e a falha fica como historico")
    return {"limpou": True, "estado": "no ar", "ultima_falha": ultima}


def anotar_estado_do_gravador(**campos) -> dict:
    """Grava o estado do gravador (memoria + arquivo) — e' o que a tela do bordo e o admin leem."""
    _ESTADO_DO_GRAVADOR.update(campos)
    _ESTADO_DO_GRAVADOR["quando"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    _ESTADO_DO_GRAVADOR["quando_s"] = time.time()   # 074/F13.1: o epoch para comparar com o bloco novo
    _ESTADO_DO_GRAVADOR["camera"] = _ESTADO_DO_GRAVADOR.get("camera") or camera()
    try:
        caminho_do_estado_do_gravador(camera()).write_text(
            json.dumps(_ESTADO_DO_GRAVADOR, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    return dict(_ESTADO_DO_GRAVADOR)


def estado_do_gravador(nome: str = "") -> dict:
    """O estado do gravador: no ar, em FREIO (tentativa, motivo nomeado, espera) ou parado.

    074/F11.2 (dono, 29/12/2026): quando o orfao de outra versao SEGURA o dispositivo e nao se prova de quem
    ele e', o estado e' `incerto` — o dono: *"o estado da camera marcado como incerto, não como parado, para
    não repetir o '1 gravando' mentiroso"*. `incerto` nunca significa "parada": significa "nao medi quem esta'
    com o dispositivo".
    """
    est = dict(_ESTADO_DO_GRAVADOR)
    caminho = caminho_do_estado_do_gravador(nome)
    try:
        if caminho.exists() and (nome or not est.get("quando")):
            est.update(json.loads(caminho.read_text(encoding="utf-8") or "{}"))
    except (OSError, ValueError):
        pass
    est["freio"] = (est.get("estado") == "freio")
    if est["freio"]:
        # 074/F13.2 (dono, 29/12/2026): "O estado de freio limpa quando o gravador mede bloco novo regular da
        # câmera, e o texto passa a declarar 'no ar' com a hora da última falha como histórico, não como estado
        # atual." A limpeza e' por MEDIDA — nunca por suposicao.
        if limpar_freio_por_bloco(nome).get("limpou"):
            est = dict(_ESTADO_DO_GRAVADOR)
            try:
                caminho2 = caminho_do_estado_do_gravador(nome)
                if caminho2.exists():
                    est.update(json.loads(caminho2.read_text(encoding="utf-8") or "{}"))
            except (OSError, ValueError):
                pass
            est["freio"] = (est.get("estado") == "freio")
    est["incerto"] = (est.get("estado") == "incerto")
    if est["incerto"]:
        est["texto"] = ("gravacao INCERTA — %s (nao e' 'parado': nao medi quem esta' com o dispositivo)"
                        % (est.get("motivo") or "sem motivo medido"))
    elif est["freio"]:
        est["texto"] = ("gravador EM FREIO (tentativa %s, espera %ss) — %s"
                        % (est.get("tentativa"), est.get("espera_s"), est.get("motivo") or "sem motivo medido"))
    else:
        est["texto"] = ("gravador no ar" if est.get("estado") == "no ar" else "gravador parado")
    # 074/F13.2: a ULTIMA FALHA fica no texto como HISTORICO (nunca como estado de agora)
    hist = est.get("ultima_falha") or {}
    if est.get("estado") == "no ar" and hist.get("motivo"):
        _h = str(hist.get("quando") or "")[11:] or "?"
        est["texto"] = (f"gravador no ar (gravando bloco novo regular) — ultima falha {_h}: {hist.get('motivo')}")
    return est


def manter_anel(quantos: int = 0) -> list[str]:
    """Espaco acabou ou a cota estourou? Apaga os blocos mais antigos de TODAS as cameras e segue gravando.

    DUAS REGUAS (074): a COTA e' do TOTAL gravado na pasta escolhida (soma de todas as cameras — RN-01) e o
    espaco LIVRE tem de respeitar a reserva do sistema. `quantos=0` (padrao) = apaga o que precisar ate' o
    alvo caber, com teto por chamada (nao adianta apagar UM bloco por chamada se a escrita e' mais rapida —
    foi assim que o disco lotou, RN-03).
    """
    d = diretorio()
    fora: list[str] = []
    if not d.exists():
        return fora
    teto = TETO_DE_APAGADOS_POR_CHAMADA if not quantos else max(1, int(quantos))
    if acervo_ligado():
        # O ACERVO CONTINUO (010): o anel e' pela FRENTE do arquivo (`recortar`), nao "um bloco". A regua
        # continua sendo o TOTAL: as cameras mais antigas cedem ate' o conjunto caber na cota.
        cota = cota_bytes()
        try:
            uso = shutil.disk_usage(d)
        except OSError:
            return fora
        if not cota and uso.free >= reserva_bytes():
            return fora
        try:
            tot = total_gravado()
        except Exception:  # noqa: BLE001
            return fora
        restante = int(tot.get("bytes") or 0)
        falta_livre = int(max(0, reserva_bytes() - uso.free))
        for nome in sorted(tot.get("cameras") or {}, key=lambda c: str((tot["cameras"][c] or {}).get("pasta"))):
            if restante <= 0:
                break
            if (cota and restante <= int(cota)) or (not cota and falta_livre <= 0):
                break
            b_cam = int((tot.get("cameras") or {}).get(nome, {}).get("bytes") or 0)
            if not b_cam:
                continue
            # a camera mais antiga cede ate o conjunto caber: ela fica com o que sobra depois das outras.
            alvo_cam = (max(0, int(cota) - (restante - b_cam)) if cota
                        else max(0, b_cam - falta_livre))
            try:
                r = _acervo().recortar(d, nome, int(alvo_cam))
                if r.get("soltos"):
                    fora.append("acervo(%s): %d trecho(s) pela frente" % (nome, r["soltos"]))
                    restante = restante - b_cam + int(alvo_cam)
            except Exception as e:  # noqa: BLE001
                _log("aviso: falhei no anel do acervo de %r (%s: %s)" % (nome, type(e).__name__, e))
        return fora
    alvo = 0
    try:
        uso = shutil.disk_usage(d)
    except OSError:
        return fora
    cota = cota_bytes()
    if cota:
        try:
            alvo += max(0, int(total_gravado().get("bytes") or 0) - int(cota))
        except Exception:  # noqa: BLE001
            pass
    if uso.free < reserva_bytes():
        alvo += reserva_bytes() - uso.free
    if alvo <= 0:
        return fora
    for b in _blocos_de_todas():
        if alvo <= 0 or len(fora) >= teto:
            break
        caminho = pathlib.Path(str(b.get("caminho") or ""))
        try:
            tam = int(pathlib.Path(caminho).stat().st_size)
        except OSError:
            continue
        try:
            caminho.unlink()
        except OSError as e:
            _log(f"aviso: nao consegui apagar o bloco {caminho.name} ({e})")
            continue
        alvo -= tam
        fora.append(caminho.name)
        _log("anel: %s — apaguei o bloco mais antigo (%s, camera %s)"
             % ("a cota do total estourou" if cota and alvo >= 0 else "espaco no fim",
                caminho.name, b.get("camera")))
    if fora:
        limpar_cache_do_acervo()      # o anel mexeu na pasta: a proxima leitura varre de novo (074/F4)
    return fora


# ---------------------------------------------------------------------------------------- gravador
def _escapar_no_tee(caminho: "str | pathlib.Path") -> str:
    r"""Caminho do Windows dentro do spec do muxer `tee`: barras normais e `:` escapado.

    Medido no prototipo de 27/11/2026: sem isto o ffmpeg entende o `:` do `C:\` como separador de
    opcao do tee e o destino sai errado. O `\` tambem precisa virar `/`.
    """
    return str(caminho).replace("\\", "/").replace(":", "\\:")


# A PSI DO TS (01/12/2026 — o item de bordo medido na revisao de bitrate): a PAT/PMT repete a cada 0,1 s e
# a SDT a cada 0,5 s por padrao, e isso custa ~28 kbps do bloco. Medido na bancada (testsrc2 1280x720,
# 800 kbps alvo, 30 s, ffmpeg do produto): 907,2 -> 879,6 kbps com as duas opcoes; so' o `pat_period=1` ja'
# devolve 27,1 (a SDT so' 1,5). DENTRO do `tee` o `:` separa opcao e NAO ha' escape para o valor (medido:
# `Unknown option 'sdt_period'`, no contexto do muxer externo) — no tee cabe UM par, entao o tee leva o
# `pat_period` e o ramo sem rele' (que aceita uma lista) leva os dois.
PSI_DO_TS = "pat_period=1"
PSI_DO_TS_COMPLETA = "pat_period=1:sdt_period=1"


def especificacao_do_tee(blocos: pathlib.Path, relay: bool | None = None) -> str:
    """O spec do `tee` do gravador: bloco no HD (primeiro) + relé no mediamtx local (segundo).

    UM encode, DOIS destinos — provado em 27/11/2026 (prototipo): os blocos saem no HD e o fluxo
    aparece no mediamtx local (`gravador-...`), sem reencode e sem custo de CPU dobrado.
    """
    if relay is None:
        relay = relay_ligado()
    segundos = bloco_segundos()
    if acervo_ligado():
        # O ACERVO CONTINUO (F2): o bloco e' TS e o relogio NAO reinicia — e' o que faz um bloco
        # anexado ao outro virar UM arquivo que toca inteiro (medido na F1: com o reset, 20 s de
        # duracao e o tempo volta no meio; sem ele, 40 s e monotono).
        spec = ("[f=segment:segment_time=" + str(segundos) + ":segment_atclocktime=1:reset_timestamps=0:"
                "strftime=1:segment_format=mpegts:segment_format_options=" + PSI_DO_TS + "]"
                + _escapar_no_tee(blocos))
    else:
        spec = ("[f=segment:segment_time=" + str(segundos) + ":segment_atclocktime=1:reset_timestamps=1:"
                "strftime=1:segment_format_options=movflags=+frag_keyframe+empty_moov+default_base_moof]"
                + _escapar_no_tee(blocos))
    if relay:
        # SRT no mediamtx DESTA maquina (mesma forma que o envio do vivo usa). Os `:` do URL entram
        # escapados porque dentro do tee eles separam opcao.
        # 074/F3: `onfail=ignore` no ramo do RELE' — se o mediamtx/SRT recusar, o ramo local (a gravacao)
        # segue vivo; a morte do rele' aparece nomeada no log e no estado, mas nao derruba o HD.
        spec += "|[f=mpegts:onfail=ignore]" + destino_do_relay().replace(":", "\\:")
    return spec


def _encoder_do_gravador() -> tuple[list, str]:
    """Os argumentos do ENCODER do gravador e o `-pix_fmt` (feature 063, dono 14/12/2026).

    O QuickSync (`h264_qsv`) e' o PADRAO porque foi o que cortou 66% da CPU com a imagem crua; o
    `libx264` continua no MESMO pacote como FALLBACK (`LECSOR_ENCODE=libx264` volta para o software
    sem trocar o aplicativo). A sonda e' a do proprio envio (`ingestao._qsv_funciona`) — uma so'
    verdade por maquina, nunca duas.
    """
    try:
        import ingestao as _ing           # import tardio: o gravador sobe sozinho, sem o resto
        if _ing.codec_do_envio("") == "h264_qsv":
            return ["-c:v", "h264_qsv", "-preset", "veryfast"], "nv12"
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: nao consegui decidir o encoder ({(type(e).__name__)}: {e}) — sigo no libx264")
    return ["-c:v", "libx264", "-preset", "veryfast", "-tune", "zerolatency"], "yuv420p"


def comando_do_gravador() -> list:
    p = perfil()
    d = diretorio()           # a raiz do ACERVO (o `acervo.ts` de cada camera mora em `d/<camera>/`)
    db = pasta_dos_blocos()   # onde os BLOCOS desta camera nascem (no radar: a pasta plana de sempre)
    acervo = acervo_ligado()
    # O ACERVO CONTINUO (F2) troca o CONTEINER do bloco: TS em vez de mp4 fragmentado (o mp4 nao aceita
    # a resolucao trocar no meio do MESMO arquivo — medido na F1) e o relogio NAO reinicia a cada bloco,
    # que e' o que faz dois blocos anexados virarem um arquivo que toca inteiro.
    nome_bloco = "bloco-%Y%m%d-%H%M%S.ts" if acervo else "bloco-%Y%m%d-%H%M%S.mp4"
    _enc, _pix = _encoder_do_gravador()      # qsv (padrao) ou libx264 (fallback) — feature 063
    comuns = ["ffmpeg", "-hide_banner", "-nostdin",
              "-rtbufsize", "512M",
              "-f", "dshow", "-framerate", p["fps"], "-video_size", p["resolucao"],
              "-i", f"video={dispositivo()}",
              "-an",
              *_enc,
              "-b:v", p["bitrate"], "-maxrate", p["bitrate"], "-bufsize", "2M",
              "-g", p["fps"],
              # PIXEL FORMAT (01/12/2026 — 007, medido na bancada com o bloco real): o `dshow` entrega
              # 4:2:2 (`yuvj422p`) e o libx264 mantinha o perfil `High 4:4:2`, que Firefox e Safari NAO
              # decodificam (o Chrome tolera, mas errava a duracao: 2,2 s de 60 s no arquivo servido cru).
              # Forcar `yuv420p` aqui NAO re-encoda de novo: e' o proprio encoder que converte.
              # No `h264_qsv` o formato e' `nv12` (`_encoder_do_gravador` decide os dois juntos).
              "-pix_fmt", _pix]
    if acervo:
        # o relogio do ARQUIVO continua de onde parou (o processo anterior pode ter morrido no meio):
        # e' o `-output_ts_offset` que a F1 mediu — 40 s monotonos em vez de 20 s com o tempo voltando.
        comuns += ["-output_ts_offset", _acervo().offset_ts(d, camera())]
    else:
        # CABECALHO GLOBAL (30/11/2026): sem isto o SPS/PPS fica FORA do `avcC` e o bloco nao abre. So'
        # vale para o mp4: no TS (o acervo continuo) o SPS/PPS vai no proprio fluxo, entao o flag SAI.
        comuns += ["-flags", "+global_header"]
    if relay_ligado():
        # COM O RELE': o muxer vira `tee` e o bloco vira o PRIMEIRO destino (o nome e os parametros do
        # segmento moram dentro do spec — ver `especificacao_do_tee`).
        return comuns + ["-f", "tee", "-map", "0:v", especificacao_do_tee(db / nome_bloco)]
    if acervo:
        return comuns + ["-f", "segment", "-segment_time", str(bloco_segundos()),
                         "-segment_atclocktime", "1", "-reset_timestamps", "0",
                         "-segment_format", "mpegts",
                         # sem o rele' a lista dos pares cabe inteira: as duas opcoes de PSI (27,6 kbps)
                         "-segment_format_options", PSI_DO_TS_COMPLETA,
                         "-strftime", "1", str(db / nome_bloco)]
    # MP4 FRAGMENTADO (dono, 27/11/2026, D4: "dar play e ver em tempo real"): o bloco tem de ser
    # decodificavel ANTES de estar inteiro — e' o que deixa o cliente tocar o trecho ENQUANTO ele
    # chega do bordo (`/api/hd/tocar` serve o arquivo que CRESCE). MEDIDO: com o `-movflags` antes
    # do `-f segment` o arquivo sai com o indice NO FIM (ftyp,free,mdat,moov) e o prefixo e'
    # ilegivel; a forma que vale e' `-segment_format_options movflags=...` — o arquivo sai
    # ftyp,moov,moof,mdat e o ffprobe LE quadros do arquivo cortado em 60%.
    return comuns + ["-segment_format_options", "movflags=+frag_keyframe+empty_moov+default_base_moof",
                     "-f", "segment", "-segment_time", str(bloco_segundos()),
                     "-segment_atclocktime", "1", "-reset_timestamps", "1",
                     "-strftime", "1", str(db / nome_bloco)]


def gravar(ficheiro_log=None):
    """Sobe o gravador (bloqueante). Quem chama e' o `rodar()` — que garante que ele volte se cair."""
    d = diretorio()
    d.mkdir(parents=True, exist_ok=True)
    pasta_dos_blocos().mkdir(parents=True, exist_ok=True)   # a pasta DESTA camera (no radar: a de sempre)
    (d / "log").mkdir(parents=True, exist_ok=True)
    log = open(ficheiro_log or (d / "log" / "gravador.log"), "ab")
    return subprocess.Popen(comando_do_gravador(), cwd=str(RAIZ), stdout=log, stderr=subprocess.STDOUT)


def esperar_o_dispositivo_livre(orf: dict, espera: float | None = None) -> dict:
    """O INCERTO NAO E' TERMINAL (074/F12.3, dono 29/12/2026): re-mede em ciclo curto e SOBE quando livre.

    O dono, verbatim: *"re-medicao a cada 30 s — gravacao parada e' o dano, nao o custo de medir — e teto de
    10 min so' para escalar o alerta nomeado, nunca para desistir de subir o gravador"*. Cada ciclo RE-MEDE de
    verdade (`encerrar_orfaos_de_outra_versao`), declara no log e mantem o estado `incerto` com o pid MEDIDO na
    tela; passado o teto do alerta, o alerta vira NOMEADO (e a subida CONTINUA tentando). Quando a medicao der
    0 processo segurando o dispositivo, declara a TRANSICAO e devolve o resumo para o gravador subir.

    Devolve o ultimo resumo medido (`orf` atualizado) — quem chama segue para a subida normal.
    """
    ciclo = float(espera if espera is not None else ORFAOS_REMEDICAO_S)
    t0 = time.time()
    alerta = False
    while True:
        presos = ", ".join(str(p) for p in (orf.get("presos") or [])) or "nenhum processo medido"
        seg = time.time() - t0
        anotar_estado_do_gravador(
            estado="incerto", tentativa=0, espera_s=ciclo, viveu_s=None,
            motivo=(f"orfaos-em-duvida: processo VIVO medido segurando o dispositivo/pasta desta instalacao "
                    f"(pid {presos}) — re-medindo a cada {ciclo:.0f}s (gravacao parada e' o dano)"))
        if seg >= ORFAOS_ALERTA_S and not alerta:
            alerta = True
            _log(f"ALERTA NOMEADO: gravacao INCERTA ha' {seg / 60.0:.0f} min com processo vivo medido "
                 f"(pid {presos}) — a subida CONTINUA tentando, nao desiste")
        try:
            if not ligada():
                _log("gravacao continua DESLIGADA pelo desejo da tela durante a re-medicao: saindo")
                anotar_estado_do_gravador(estado="parado", tentativa=0, espera_s=0.0,
                                          motivo="desligado pelo desejo da tela")
                return {}
        except Exception:  # noqa: BLE001 — sem o desejo medido, seguir tentando e' o certo
            pass
        time.sleep(max(1.0, ciclo))
        orf = encerrar_orfaos_de_outra_versao()
        if not (orf.get("segura_o_dispositivo") or orf.get("teimosos") or orf.get("duvidas")):
            _log(f"re-medicao do incerto ({time.time() - t0:.0f}s): 0 processo segurando o dispositivo/pasta "
                 "desta instalacao — o gravador novo sobe")
            anotar_estado_do_gravador(
                estado="no ar", tentativa=0, espera_s=0.0, viveu_s=None,
                motivo=(f"transicao declarada: orfaos-em-duvida -> gravacao ao vivo "
                        f"(medido 0 processo segurando o dispositivo apos {time.time() - t0:.0f}s de re-medicao)"))
            _log("transicao declarada: INCERTO -> GRAVANDO (o dispositivo ficou livre)")
            return orf
        _log(f"re-medicao do incerto ({time.time() - t0:.0f}s): processo VIVO medido "
             + ", ".join(str(p) for p in (orf.get("presos") or [])) + " — sigo re-medindo")


def rodar(uma_vez: bool = False) -> int:
    """Fica vivo: garante o gravador de pe', mantem o anel e publica o resumo. Nada de internet aqui."""
    if not ligada():
        _log("gravacao continua DESLIGADA (LECSOR_GRAVACAO_CONTINUA): nao ha' o que gravar")
        return 0
    if not dispositivo():
        r = resolucao(recarregar=True)
        _log(f"gravacao continua ligada mas SEM dispositivo de video: {r.get('motivo')} — nada a fazer")
        return 2
    r0 = resolucao()
    _log(f"gravacao continua no ar: camera {rotulo()} ({camera_id()}) · dispositivo {dispositivo()} "
         f"(origem {origem()}{', nome ' + r0['nome'] if r0.get('nome') else ''}) · "
         f"blocos de {bloco_segundos()}s em {diretorio()}")
    # 074/F10.2 (dono, 28/12/2026) — ANTES de gravar: sobrou gravador de OUTRA versao? (a atualizacao com o
    # app aberto deixava dois da versao anterior vivos segurando o dispositivo, e este aqui entrava em freio
    # por erro de I/O). Isto roda ANTES do nosso pidfile: o registro do orfao ainda esta' no disco para ser
    # lido — depois deste ponto ele ja' seria sobrescrito pelo nosso pid.
    _orf = encerrar_orfaos_de_outra_versao()
    if (_orf.get("encerrados") or _orf.get("ffmpeg_encerrados") or _orf.get("teimosos")
            or _orf.get("duvidas")):
        _log("orfaos da versao anterior: %s" % _orf.get("texto"))
    if _orf.get("segura_o_dispositivo") or _orf.get("teimosos") or _orf.get("duvidas"):
        # 074/F11.2 + ressalva do dono (29/12/2026) e 074/F12.3 (dono, 29/12/2026): orfao VIVO segurando o
        # dispositivo nao pode so' ser declarado — e o INCERTO **nao e' terminal**: re-medicao em ciclo curto ate'
        # o dispositivo ficar livre, com a transicao declarada (o teto de 10 min so' escala o alerta nomeado).
        _orf = esperar_o_dispositivo_livre(_orf)
        if _orf == {}:  # a gravacao foi DESLIGADA durante a re-medicao: nao subir
            return 0
    try:
        # (pid, hora de criacao): o laco se identifica — o mesmo par que o supervisor confere depois.
        _arquivo_do_pid().write_text(f"{os.getpid()}\n{processos.criado_em(os.getpid())}", encoding="utf-8")
    except Exception:
        pass
    # O ACERVO ANTIGO NAO PODE FICAR PARA TRAS (dono, 30/11/2026): quem gravou na pasta do aplicativo
    # (o padrao ate' a 0.34.0) tem os blocos MOVIDOS para a pasta fixa ANTES de o gravador subir.
    mig = migrar_acervo_antigo()
    if mig.get("moveram"):
        _log(f"acervo antigo migrado: {mig['moveram']} bloco(s) de {mig.get('de')} para {mig.get('para')}")
    _ab = acervo_abandonado()
    if _ab.get("existe"):
        _log("ACERVO ABANDONADO (alerta): %s" % _ab.get("texto"))
    proc = None
    falhas = 0                 # quantas subidas seguidas morreram cedo (o freio usa esta conta)
    _quando_subiu = 0.0
    while True:
        # O DESEJO manda (dono, 26/11/2026): desligou na tela, o laco sai e o gravador para — sem
        # reiniciar servico e sem ninguem entrar na maquina.
        if not ligada():
            _log("gravacao continua DESLIGADA pelo desejo da tela: saindo")
            anotar_estado_do_gravador(estado="parado", tentativa=0, motivo="desligado pelo desejo da tela",
                                      espera_s=0.0)
            if proc is not None and proc.poll() is None:
                try:
                    proc.terminate()
                except Exception:
                    pass
            try:
                _arquivo_do_pid().unlink()
            except Exception:
                pass
            return 0
        if proc is None or proc.poll() is not None:
            # O FREIO (074/F3): o ffmpeg que morre logo depois de subir NAO pode ser reerguido em laco
            # aberto — era assim que 24.012 fragmentos nasciam em tres dias. Espera crescente, motivo
            # NOMEADO e o estado na tela.
            if proc is not None:
                viveu = time.time() - float(_quando_subiu or 0.0)
                if viveu < VIDA_MINIMA_DO_GRAVADOR_S:
                    falhas += 1
                    motivo = _erro_nomeado_no_log() or "o gravador morreu logo depois de subir (sem erro no log)"
                    espera = ESPERAS_DO_FREIO[min(falhas - 1, len(ESPERAS_DO_FREIO) - 1)]
                    anotar_estado_do_gravador(estado="freio", tentativa=falhas, motivo=motivo,
                                              espera_s=espera, viveu_s=round(viveu, 1))
                    _log(f"FREIO: o gravador morreu em {viveu:.1f}s (tentativa {falhas}) — {motivo}; "
                         f"espero {espera:.0f}s antes de subir de novo")
                    fim = time.time() + espera
                    while time.time() < fim and ligada():
                        time.sleep(min(1.0, max(0.0, fim - time.time())))
                else:
                    falhas = 0
            saida = manter_anel()
            if saida:
                _log(f"anel: saiu {len(saida)} bloco(s) antigo(s)")
            proc = gravar()
            _quando_subiu = time.time()
            # 074/F13.1: o freio ANTERIOR tambem limpa por MEDIDA (bloco novo regular da camera) — o defeito
            # medido no aceite da 0.93.0 era justamente `falhas` nunca zerar com o gravador vivo e gravando.
            _limpou = limpar_freio_por_bloco().get("limpou")
            if (not falhas) or _limpou:
                anotar_estado_do_gravador(estado="no ar", tentativa=0, motivo="", espera_s=0.0, viveu_s=None)
            _log(f"gravador no ar (pid {proc.pid})")
        # O ACERVO CONTINUO (feature 010, D-01): todo bloco que JA' FECHOU e' anexado ao arquivo unico.
        if acervo_ligado():
            anexados = anexar_fechados()
            if anexados:
                _log(f"acervo: {len(anexados)} trecho(s) anexado(s) ao arquivo unico")
        if uma_vez:
            time.sleep(0.5)
            return 0
        # 074/F13.1 (a cada ciclo): o freio limpa por MEDIDA de bloco novo regular — o gravador VIVO e gravando
        # nao pode deixar o estado mentindo "em freio" (residuo do aceite da 0.93.0).
        limpar_freio_por_bloco()
        time.sleep(2.0)


def principal() -> int:
    args = sys.argv[1:]
    if "--estado" in args:
        print(json.dumps(resumo(), ensure_ascii=False, indent=1))
        return 0
    return rodar(uma_vez="--uma-vez" in args)


if __name__ == "__main__":
    raise SystemExit(principal())
