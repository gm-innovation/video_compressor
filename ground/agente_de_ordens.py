#!/usr/bin/env python3
"""Agente de ordens do BORDO: obedece o que o cliente pediu na tela web.

Ligacao (17/11/2026): o CLIENTE inicia a transmissao pela web; a ordem NASCE no lado terra e este
agente, que roda na maquina de captura, pergunta e executa. **Nao ha' tecnico confirmando nada na
embarcacao** (decisao do dono) e **o bordo nao abre porta nenhuma**: quem mantem a ligacao e' este
agente, que segura a resposta do lado terra ate' aparecer ordem (espera longa) e obedece direto.

O que ele faz com cada ordem:
  - `iniciar` -> chama a API LOCAL (`/api/cameras/ligar`) e a camera entra no ar (mesma cadeia do
    "Enviar video": comprime nesta maquina e o fluxo comprimido vai para o lado terra);
  - `parar`   -> chama `/api/cameras/desligar` e a camera sai do ar.
Alem disso, o agente OLHA a CONFIGURACAO publicada por terra (0.8.0): `GET /api/config-desejada` traz as
chaves que o admin publicou (alvo por camera, teto, ...); ele aplica SO' a diferenca pela API local
(`POST /api/config/aplicar`), guarda o que ja' aplicou em disco e confirma em `POST /api/config-aplicada`
— inclusive o que RECUSOU, com o motivo. Sem lado terra novo (404), ele segue so' com a flag.

O agente guarda o que ELE ligou e corta sozinho depois do TETO (`LECSOR_TETO_DO_BORDO` ou o que o admin
publicou em `teto_s`, padrao 2 h): e' a rede de seguranca do envio ORFAO — a ordem foi entregue, o `parar` nunca chegou e a
camera ficaria no ar para sempre. So' mexe no que ele mesmo ligou.
O resultado (abriu? falhou? por que?) volta ao lado terra, e e' isso que aparece no historico do
cliente.

Uso (roda junto com o app de captura):
    python ground/agente_de_ordens.py                 # fica vivo, perguntando o lado terra
    python ground/agente_de_ordens.py --uma-vez       # atende o que existe agora e sai (teste)
    python ground/agente_de_ordens.py --espera 5      # tempo de cada pergunta

Ambiente (o mesmo do envio ao lado terra):
    LECSOR_LADO_TERRA_API   base HTTP do lado terra (senao: host do LECSOR_DESTINO_SRT + porta)
    LECSOR_DESTINO_SRT      host:porta do SRT do lado terra (para descobrir a base HTTP)
    LECSOR_TOKEN_INGESTAO   token do bordo (obrigatorio)
    LECSOR_EMBARCACAO       embarcacao DESTA maquina (obrigatorio: a ordem e' dela)
    LECSOR_PORTA_LOCAL      porta da API local (padrao: LECSOR_PORTA_API ou 8085)
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ground"))
import licenca  # noqa: E402  (a embarcacao vem da LICENCA quando existe; senao, do ambiente)

LOG_DIR = RAIZ / "ordens" / "log"
ESPERA_PADRAO = 20.0
TETO_DO_BORDO_PADRAO = 7200.0      # 2 h: o maior tempo que o produto oferece ao cliente

# O que ESTE agente ligou e ainda nao foi mandado parar: {fluxo: {"camera_id", "desde"}}.
# Fica em DISCO (ground/ordens/ligados.json): se o agente reiniciar (reboot da maquina de captura),
# ele ainda sabe o que estava no ar — sem isso, a camera ficaria ligada para sempre depois do reboot.
LIGADOS: dict[str, dict] = {}


def caminho_do_estado() -> Path:
    """Onde fica o que este agente ligou (LECSOR_ORDENS_ESTADO troca o caminho — usado nos testes)."""
    trocado = (os.environ.get("LECSOR_ORDENS_ESTADO") or "").strip()
    return Path(trocado) if trocado else (LOG_DIR.parent / "ligados.json")


def _carregar_ligados() -> dict:
    """Le do disco o que ja' estava ligado. Arquivo torto/ausente nao derruba o agente."""
    try:
        d = json.loads(caminho_do_estado().read_text(encoding="utf-8"))
        return {str(k): v for k, v in d.items() if isinstance(v, dict)}
    except Exception:
        return {}


def _salvar_ligados() -> None:
    """Guarda o que esta' ligado. Falhar aqui nao pode derrubar o atendimento das ordens."""
    try:
        alvo = caminho_do_estado()
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(json.dumps(LIGADOS, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception as e:
        _log(f"aviso: nao consegui guardar o que liguei ({type(e).__name__}: {e})")


def teto_do_bordo() -> float:
    """Teto LOCAL do bordo (segundos): a REDE DE SEGURANCA do envio ORFAO.

    Isto NAO e' o teto da transmissao. O teto da transmissao e' do ADMIN e e' POR CAMERA (dono,
    09/12/2026: "isso precisa ser definido por camera, nao por embarcacao e nem por empresa"): e' o
    `teto_s` publicado em terra, aplicado pelo lado terra na sessao daquela camera (e vazio = SEM
    LIMITE — a sessao segue enquanto a tela do cliente estiver aberta).

    Aqui e' so' o que impede uma camera que ESTE agente ligou de ficar no ar para sempre quando o
    `parar` nunca chega (a ordem foi atendida por outro caminho, ou o lado terra sumiu). O valor vem do
    env `LECSOR_TETO_DO_BORDO` (a instalacao que quer apertar); sem ele, o padrao — e o padrao e'
    DELIBERADAMENTE maior que o maior teto que o produto oferece (2 h), para NAO cortar a sessao que o
    cliente renovou ("Continuar conectado"). Valor torto volta ao padrao: o bordo nunca fica sem rede.
    """
    try:
        v = float(os.environ.get("LECSOR_TETO_DO_BORDO") or TETO_DO_BORDO_PADRAO)
    except Exception:
        v = TETO_DO_BORDO_PADRAO
    return v if v > 0 else TETO_DO_BORDO_PADRAO


def _log(linha: str) -> None:
    texto = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {linha}"
    print(texto, flush=True)
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with (LOG_DIR / "agente-de-ordens.log").open("a", encoding="utf-8") as f:
            f.write(texto + "\n")
    except Exception:
        pass


# 075 F10/RN-52 (dono, 29/12/2026 — *"nomeia a instalação de destino também"*): o caminho USADO na ultima
# entrega (anunciado | cache | diretorio) e o NOME da instalacao de destino. Quem declara e' a tela dos
# DOIS lados; aqui fica so' a medida, gravada junto do resultado da entrega.
_ENTREGA_ESCOLHIDA: dict = {}


def base_do_lado_terra() -> str:
    """Onde o bordo ENTREGA — a ordem fechada pelo dono em 29/12/2026 (F10/RN-51..RN-53).

    (1) o TERRA ANUNCIADO para a embarcacao desta chave, resolvido no DIRETORIO com a identidade conferida;
    (2) a QUEDA para o DIRETORIO quando nao ha' anunciado. O endereco que veio DENTRO DA CHAVE **nunca**
    entrega (RN-53 — *"foi ele o fantasma .63 que travou a troca de chave"*). Instalacao antiga sem
    diretorio continua valendo pelo endereco configurado.
    """
    global _ENTREGA_ESCOLHIDA
    try:
        # `memorizar=True`: quem ENTREGA aprende o endereco anunciado (é a queda offline legítima, RN-51/53).
        escolhido = licenca.endereco_de_entrega(memorizar=True)
        if escolhido.get("endereco"):
            _ENTREGA_ESCOLHIDA = escolhido
            return escolhido["endereco"]
    except Exception:  # noqa: BLE001
        pass
    # Ultimo recurso: o endereco da INSTALACAO (nunca o de dentro da chave — RN-53). E' o caso da chave
    # antiga, sem diretorio e sem anuncio: vale o que a instalacao declara, nao o fantasma da chave.
    try:
        da_chave = (licenca.endereco_do_terra() or "").strip().rstrip("/")
        ultimo = (licenca.base_do_terra() or "").strip().rstrip("/")
        if ultimo and ultimo != da_chave:
            _ENTREGA_ESCOLHIDA = {"endereco": ultimo, "caminho": "instalacao", "nome": "", "terra_id": ""}
            return ultimo
    except Exception:  # noqa: BLE001
        pass
    base = (os.environ.get("LECSOR_LADO_TERRA_API") or "").strip().rstrip("/")
    if base:
        return base
    host = (os.environ.get("LECSOR_DESTINO_SRT") or "").split(":")[0].strip()
    porta = (os.environ.get("LECSOR_PORTA_API") or "8085").strip() or "8085"
    return f"http://{host}:{porta}" if host else ""


def base_local() -> str:
    """A API local DESTA maquina — a porta vem da MESMA fonte do servidor (065).

    Medido no bordo (15/12/2026): o `api.py` sobe como `api.py 8765` (`netstat`: `127.0.0.1:8765 LISTENING`) e
    o agente falava com ele em **8085** — que e' o default do LADO TERRA, nao do bordo (`curl 127.0.0.1:8085`
    -> `000`). A porta local passa a vir de `LECSOR_PORTA_LOCAL` -> `LECSOR_PORTA_API` -> **8765** (o mesmo
    default de `ground/ferramentas.py:minha_porta()`); `LECSOR_PORTA_LOCAL` segue vencendo, como valvula.

    NAO usar `minha_porta()` aqui: ela tambem varre `sys.argv` atras de um numero, e neste processo o `argv` e'
    o do AGENTE (`--espera 5` viraria a porta 5).
    """
    porta = (os.environ.get("LECSOR_PORTA_LOCAL") or os.environ.get("LECSOR_PORTA_API") or "8765").strip()
    return f"http://127.0.0.1:{porta or '8765'}"


def _http(metodo: str, url: str, corpo: dict | None = None, token: str = "", timeout: float = 40.0):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    cabecalhos = {"Content-Type": "application/json"} if dados else {}
    if token:
        cabecalhos["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=dados, method=metodo, headers=cabecalhos)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}


def _chave(acao: str) -> str:
    return "/api/cameras/ligar" if acao == "iniciar" else "/api/cameras/desligar"


def atender(ordem: dict, local: str, base: str, token: str) -> dict:
    """Executa UMA ordem e conta o resultado ao lado terra. Nunca inventa sucesso."""
    cam_id = str(ordem.get("camera_id") or "").strip()
    acao = str(ordem.get("acao") or "").strip()
    if not cam_id or acao not in ("iniciar", "parar"):
        return {"ok": False, "motivo": f"ordem invalida ({acao} / {cam_id})"}
    try:
        s, r = _http("POST", local + _chave(acao), {"camera_id": cam_id})
    except Exception as e:
        # a API local fora do ar NAO pode virar "atendida": a ordem falha e o lado terra fica sabendo
        s, r = 0, {"erro": f"nao alcancei a API local ({type(e).__name__}: {e})"}
    if s == 200 and not r.get("erro"):
        detalhe = f"camera {cam_id}: {acao} feito"
    else:
        erro = str(r.get("erro") or f"a API local respondeu {s}")
        detalhe = f"camera {cam_id}: {acao} falhou ({erro})"
        _log(detalhe)
    deu_certo = s == 200 and not r.get("erro")
    corpo = {"estado": "atendida" if deu_certo else "erro",
             "resultado": detalhe, "fluxo_id": str(r.get("fluxo_id") or ordem.get("fluxo_id") or "")}
    if deu_certo and acao == "iniciar":
        fluxo = corpo["fluxo_id"] or cam_id
        LIGADOS[fluxo] = {"camera_id": cam_id, "desde": time.time()}
        _salvar_ligados()
    elif acao == "parar":
        # o lado terra mandou parar: sai da conta do teto (mesmo se a ordem falhou, nao insistimos)
        for f in [f for f, d in LIGADOS.items() if d.get("camera_id") == cam_id or f == corpo["fluxo_id"]]:
            LIGADOS.pop(f, None)
        _salvar_ligados()
    # o resultado volta pelo mesmo lado terra que deu a ordem
    try:
        s2, r2 = _http("POST", f"{base}/api/ordens/{ordem['id']}/resultado", corpo, token=token)
    except Exception as e:
        _log(f"aviso: nao consegui contar o resultado da ordem {ordem['id']} ({type(e).__name__}: {e})")
        return {"ok": False, "resultado": detalhe, "resposta_lado_terra": {}}
    if s2 != 200:
        _log(f"aviso: nao consegui contar o resultado da ordem {ordem['id']} ({s2} {r2.get('erro')})")
    return {"ok": corpo["estado"] == "atendida", "resultado": detalhe, "resposta_lado_terra": r2}


def vigiar_teto(local: str) -> list[dict]:
    """Corta no PROPRIO bordo o envio que passou do teto sem ordem viva (envio orfao).

    O lado terra ja' corta pelo tempo da sessao; isto cobre o caso em que o `parar` nunca chegou
    (a ordem foi atendida por outro caminho). So' mexe no que ESTE agente ligou, e diz na cara quando
    nao conseguiu desligar — nunca finge que cortou.
    """
    agora, teto, cortados = time.time(), teto_do_bordo(), []
    for fluxo, dado in list(LIGADOS.items()):
        passou = agora - float(dado.get("desde") or agora)
        if passou < teto:
            continue
        cam = str(dado.get("camera_id") or fluxo)
        try:
            s, r = _http("POST", local + "/api/cameras/desligar", {"camera_id": cam})
        except Exception as e:
            s, r = 0, {"erro": f"nao alcancei a API local ({type(e).__name__}: {e})"}
        if s == 200 and not r.get("erro"):
            _log(f"teto do bordo: a camera {cam} passou de {teto:g}s sem ordem viva — desliguei")
            LIGADOS.pop(fluxo, None)
            _salvar_ligados()
            cortados.append({"fluxo": fluxo, "camera_id": cam})
        else:
            _log(f"teto do bordo: a camera {cam} passou de {teto:g}s sem ordem viva e eu NAO consegui "
                 f"desligar ({r.get('erro') or s}) — vou tentar de novo")
    return cortados


def ler_flag(base: str, token: str, emb: str):
    """Le a FLAG de terra (dono, 19/11/2026): o desejo por camera, na versao atual.

    Devolve `None` quando o lado terra ainda nao tem a rota (`/api/estado-desejado`) — nesse caso o
    agente cai na pergunta antiga das ordens, para nao parar em pe' com um lado terra mais velho.
    """
    try:
        s, j = _http("GET", f"{base}/api/estado-desejado?embarcacao_id={emb}", token=token, timeout=30)
    except Exception as e:  # noqa: BLE001
        # D14/RN-30(b) (dono, 23/12/2026): CONEXAO RECUSADA nao pode derrubar a rodada inteira — era
        # este o `WinError 10061` medido que impedia a SAUDE (que vem depois) de nascer. O que falhou
        # fica nomeado no log, com o endereco tentado.
        _log(f"aviso: nao alcancei o lado terra em {base} ({type(e).__name__}: {e})")
        return None
    if s == 404 or (s == 422 and "rota" in str(j.get("erro") or "").lower()):
        return None
    if s != 200:
        _log(f"aviso: o lado terra recusou a leitura da flag ({s} {j.get('erro')})")
        return None
    return j


def _ligado(cam_id: str) -> str:
    """Fluxo desta camera se ela esta' MESMO no ar aqui (senao string vazia).

    A memoria do agente nao e' prova: a J10 do smoke (23/11/2026) mediu o caso — a propria LICENCA
    (ou um desligamento feito por fora) para a camera, o agente continua achando que ela esta' no ar e
    fica travado: nem o pedido do cliente a levanta de novo, nem o estado dele conta a verdade. O que
    vale e' o estado GRAVADO (`ingestoes`: quem escreve e' o proprio produto, ao parar/ligar).
    """
    alvo = ""
    for fluxo, dado in list(LIGADOS.items()):
        if str(dado.get("camera_id") or "") == cam_id:
            alvo = fluxo
            break
    if not alvo:
        return ""
    if estado_gravado_do_fluxo(alvo) in ("parado", "fim"):
        LIGADOS.pop(alvo, None)
        _salvar_ligados()
        _log(f"o fluxo {alvo} ja' nao estava no ar (estado gravado): a memoria do agente foi corrigida")
        return ""
    return alvo


def alvo_da_camera(cam_id: str) -> str:
    """O alvo (kbps) GRAVADO nesta camera AQUI NO BORDO — o que o envio usa de verdade.

    A config publicada ja' foi aplicada nesta maquina (`aplicar_config_local` escreve `cameras.alvo`);
    mandar esse numero para o lado terra e' o que faz o menu da qualidade do admin mostrar o valor REAL
    em vez de voltar ao padrao (defeito do dono, 3a vez, 27/11/2026).
    """
    try:
        import sqlite3
        if str(RAIZ / "ground") not in sys.path:
            sys.path.insert(0, str(RAIZ / "ground"))
        from ferramentas import caminho_banco
        c = sqlite3.connect(caminho_banco(), timeout=10)
        c.row_factory = sqlite3.Row
        try:
            linha = c.execute("SELECT alvo FROM cameras WHERE id=? OR fluxo_id=? LIMIT 1",
                              (cam_id, cam_id)).fetchone()
        finally:
            c.close()
        return str(linha["alvo"] or "") if linha else ""
    except Exception:  # noqa: BLE001  (banco ausente/torto: nao derruba o atendimento)
        return ""


def estado_gravado_do_fluxo(fluxo_id: str) -> str:
    """Ultimo estado GRAVADO do fluxo no banco do bordo ("" quando nao da' para ler)."""
    try:
        import sqlite3
        if str(RAIZ / "ground") not in sys.path:
            sys.path.insert(0, str(RAIZ / "ground"))
        from ferramentas import caminho_banco
        c = sqlite3.connect(caminho_banco(), timeout=10)
        c.row_factory = sqlite3.Row
        try:
            linha = c.execute("SELECT estado FROM ingestoes WHERE fluxo_id=? ORDER BY id DESC LIMIT 1",
                              (fluxo_id,)).fetchone()
        finally:
            c.close()
        return str(linha["estado"] or "") if linha else ""
    except Exception:  # noqa: BLE001  (banco ausente/torto: nao derruba o atendimento)
        return ""


def _no_ar_medido(fluxo_id: str):
    """O fluxo esta' REALMENTE publicado no mediamtx DESTA maquina? True/False — ou None sem medida.

    Dono (11/12/2026, verbatim): *"pro cliente também não está subindo a imagem do radar de óleo, é um
    problema crítico!"* e *"cronômetro correndo e tela preta com o aviso novamente"*. A medida do "no ar"
    TEM de ser a PUBLICACAO VIVA, nunca a memoria `LIGADOS`: a API local responder 200 so' diz que o
    processo foi aberto — foi assim que o radar ficou `no_ar` para o admin com a tela preta e nenhum
    publish no terra (medido: `estado_bordo`= `no_ar` as 13:54 e o `path` ausente do mediamtx do terra).

    Medido no bordo (11/12/2026): o vivo publica no mediamtx LOCAL (`srtAddress`/`rtspAddress` em
    `ground/mediamtx.yml`) e e' o `repasse.py` (`runOnAvailable`) que empurra para o terra — o mesmo
    processo que mede "saida 1285 kbps" no `repasse-….log`. Se o vivo morre (o `device already in use` do
    log de 10:54), o `path` desaparece daqui e o repasse perde a entrada: e' ESTA a medida que separa
    "no ar" de "processo aberto e sem imagem". Sem conseguir medir (None) em terra NAO vira "no ar".
    """
    ident = str(fluxo_id or "").strip()
    if not ident:
        return None
    porta = (os.environ.get("LECSOR_PORTA_API_MEDIAMTX") or "9997").strip()
    # 064: um SOLUCO do mediamtx local (medido no bordo em 14/12/2026: `TimeoutError: timed out` a
    # cada rodada, justo na sequencia de uma queda) nao pode virar "sem medida" — a medida ficava cega
    # e o aviso enchia o log. Duas tentativas, com uma espera curta entre elas. O timeout LOCAL e' de
    # 2 s (064/T001, dono em 15/12/2026): com 10 s x2 o pior caso da medida (~21,5 s) nao cabe nos 30 s
    # de recuperacao prometidos.
    itens, ultimo = None, None
    for tentativa in range(2):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/v3/paths/list", timeout=2) as f:
                itens = json.loads(f.read() or b"{}").get("items") or []
            break
        except Exception as e:  # noqa: BLE001  (sem mediamtx nesta maquina: nao derruba o atendimento)
            ultimo = e
            if tentativa == 0:
                time.sleep(1.5)
    if itens is None:
        _log(f"aviso: nao consegui medir o fluxo {ident!r} no mediamtx local "
             f"({type(ultimo).__name__}: {ultimo})")
        return None
    for it in itens:
        if str((it or {}).get("name") or "") != ident:
            continue
        # `ready` = ha' publicador vivo nesta path; as faixas dizem que ha' VIDEO entrando (nao so' um socket).
        return bool(it.get("ready")) and bool(it.get("tracks") or it.get("bytesReceived"))
    return False


AUSENCIA_CONFIRMADA_N = 3        # 064/T001 (dono, 15/12/2026): 3 medicoes seguidas, 1 por ciclo
_FALTA_SEGUIDA: dict[str, int] = {}


def _confirmar_ausencia(fluxo_id: str, medido) -> bool:
    """A serie de ausencias (064/T001): so' `False` conta, e so' vale depois de AUSENCIA_CONFIRMADA_N.

    Um unico `False` — ou um timeout (`None`) — NAO e' queda: `True` e `None` zeram a serie.
    """
    if medido is False:
        _FALTA_SEGUIDA[fluxo_id] = _FALTA_SEGUIDA.get(fluxo_id, 0) + 1
        return _FALTA_SEGUIDA[fluxo_id] >= AUSENCIA_CONFIRMADA_N
    _FALTA_SEGUIDA.pop(fluxo_id, None)
    return False


# 064/T004 (dono, 15/12/2026): o FREIO da reabertura — espera 5/15/30/60 s e teto de 5 por camera em 10
# min. O ciclo e' de 2 s: sem freio, a camera presa era reaberta a cada 2 s (o vai-e-vem que o dono viu).
ESPERA_PROGRESSIVA = (5.0, 15.0, 30.0, 60.0)
TETO_REABERTURAS = 5
JANELA_TETO_S = 600.0
# BUG-20261216-IDLO (medido no bordo em 16/12/2026, relato do Muse): o lado terra pede cameras que o
# cadastro DESTE bordo nao tem (`cam-01`, `cam-02`, `cam-device-...-0408-...`). O agente tentava a
# cada ciclo (~4 s) e enchia o log com `NAO consegui ligar a camera ... (camera nao encontrada)`:
# laco sem freio e sem declarar a divergencia.
DIVERGENCIAS_DE_ID: dict[str, dict] = {}    # camera_id -> {versao, t, motivo} da divergencia declarada
# TTL da declaracao (ajuste do Muse, 16/12/2026): se o cadastro do bordo for corrigido SEM a versao
# do desejo mudar (ou se a versao vier sempre 0), o agente nunca tentaria de novo ate reiniciar. O
# TTL reabre a conferencia sozinho, sem depender de reinicio.
TTL_DIVERGENCIA_S = 600.0
CODIGO_CAMERA_NAO_ENCONTRADA = "camera_nao_encontrada"


def divergencias_de_id() -> list[dict]:
    """As divergencias de ID DECLARADAS agora — o id que o TERRA pede e que NAO existe neste bordo.

    Dono (28/12/2026): *"mostrar a linha NOMEADA como divergencia na grade do terra, sem sessao e sem
    timer"*. Aqui o bordo monta o que sobe no retrato; a grade do terra desenha o nome e o motivo, sem
    abrir sessao nenhuma e sem contador. A declaracao VENCIDA (passou o `TTL_DIVERGENCIA_S`) nao vai para
    a tela: nesse ponto o agente ja' volta a conferir sozinho e a linha seria mentira.
    """
    agora = time.time()
    fora = []
    for cid, d in list(DIVERGENCIAS_DE_ID.items()):
        t0 = float(d.get("t") or 0.0)
        if (agora - t0) >= TTL_DIVERGENCIA_S:
            continue
        fora.append({
            "camera": cid,
            "motivo": str(d.get("motivo") or "camera inexistente neste bordo"),
            "versao": d.get("versao"),
            "em": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
            "reconfere_em_s": int(max(0.0, TTL_DIVERGENCIA_S - (agora - t0))),
        })
    return sorted(fora, key=lambda x: str(x.get("camera") or ""))


def _divergencia_de_id(cam_id: str, versao: int) -> bool:
    """A divergencia deste ID ja' foi declarada e ainda esta' no prazo? (entao nem tenta de novo)

    Reconfere quando a VERSAO do pedido do terra muda ou quando o TTL vence — as duas portas para o
    lado terra (ou o cadastro) se corrigirem sem reiniciar o bordo.
    """
    d = DIVERGENCIAS_DE_ID.get(cam_id)
    if not d or d.get("versao") != versao:
        return False
    return (time.time() - float(d.get("t") or 0.0)) < TTL_DIVERGENCIA_S


def _declarar_divergencia(cam_id: str, versao: int, motivo: str) -> None:
    """Grava a divergencia (uma vez por versao e por TTL) e explica no log.

    ID inexistente nao vira ruido eterno: o motivo sai no log e vai no estado contado ao terra
    (`divergencia: true`), e o agente para de chamar a API local ate' o direito de reconferir voltar.
    """
    d = DIVERGENCIAS_DE_ID.get(cam_id)
    if d and d.get("versao") == versao and (time.time() - float(d.get("t") or 0.0)) < TTL_DIVERGENCIA_S:
        return
    DIVERGENCIAS_DE_ID[cam_id] = {"versao": versao, "t": time.time(), "motivo": motivo}
    _log(f"flag: divergencia de ID — o terra pede '{cam_id}', que NAO existe neste bordo ({motivo}). "
         f"Declaro e reconfiro em {TTL_DIVERGENCIA_S / 60:.0f} min; alinhe os IDs das duas pontas.")


# BUG-20261216-PCAP: o preto CONTINUO que reabre a camera e a janela em que ele conta.
# O 023 reabria com 2 s (`SEM_PRETO_S`) — curto demais para separar a placa DORMINDO de uma cena
# legitimamente escura (noite, lente tampada). Decisao do plano: 30 s CONTINUOS de preto, e so o
# INICIO do preto reabre (nao uma cena escura que ja dura horas). O `blackdetect` do comando do vivo
 # usa `pic_th=0.98` (>=98% do quadro preto) — cena com detalhe escuro nao conta.
_FREIO: dict[str, dict] = {}


def _deixo_reabrir(cam_id: str, agora: float) -> tuple[bool, str]:
    """O freio deixou reabrir agora? (a resposta e o motivo, para o log)."""
    f = _FREIO.setdefault(cam_id, {"tentativas": [], "proxima": 0.0})
    f["tentativas"] = [x for x in f["tentativas"] if agora - x < JANELA_TETO_S]
    if len(f["tentativas"]) >= TETO_REABERTURAS:
        return False, (f"o teto de {TETO_REABERTURAS} reaberturas em {JANELA_TETO_S / 60:.0f} min "
                       f"foi atingido — cooldown")
    if agora < f["proxima"]:
        return False, (f"a espera progressiva da reabertura ainda nao venceu "
                       f"(faltam {f['proxima'] - agora:.0f} s)")
    return True, ""


def _anotar_reabertura(cam_id: str, agora: float) -> None:
    """Registra a reabertura no freio: a proxima espera e' a da serie (5/15/30/60 s)."""
    f = _FREIO.setdefault(cam_id, {"tentativas": [], "proxima": 0.0})
    f["tentativas"].append(agora)
    f["proxima"] = agora + ESPERA_PROGRESSIVA[min(len(f["tentativas"]) - 1, len(ESPERA_PROGRESSIVA) - 1)]


PRETO_CONTINUO_S = 30.0
PRETO_JANELA_S = 120.0


def _quadro_preto_do_fluxo(fluxo_id: str, desde: float) -> bool:
    """A camera DESTE fluxo esta' mandando um quadro PRETO agora? (feature 023; bug BUG-20261216-PCAP)

    A placa de captura que "dorme" continua SUBINDO bytes: nem o vigia de bytes (`SEM_BYTES_S`, que so'
    dispara quando os bytes param) nem a medicao de publicacao (`_no_ar_medido`, que so' olha `ready` e
    faixas) percebem a diferenca. O unico sinal do preto e' o arquivo LATERAL que o `blackdetect` escreve
    (ver `ingestao._comando`), e quem sabia le'-lo era o `enviar_para_vps.py` — que NAO roda no PC de
    captura (medido 16/12/2026: o app sobe api.py, agente_de_ordens.py, gravacao_continua.py e repasse.py).

    Guardas (BUG-20261216-PCAP), na ordem:
      1. o lateral tem de ser DESTA sessao (`mtime >= desde`): um `black_start` antigo, sem `black_end`
         (o ffmpeg morreu no meio do preto, ou o bordo reiniciou), NAO reabre camera saudavel;
      2. so' o INICIO do preto conta (`agora - mtime <= PRETO_JANELA_S`): uma cena legitimamente escura
         que ja dura horas nao fica reabrindo a camera de tempo em tempo;
      3. o preto tem de ser CONTINUO por `PRETO_CONTINUO_S` (30 s) — o mesmo `pic_th=0.98` do comando.
    O caminho do lateral sai da coluna `log` da linha (`<log>.quadro-preto`), sem schema novo.
    """
    try:
        import sqlite3
        if str(RAIZ / "ground") not in sys.path:
            sys.path.insert(0, str(RAIZ / "ground"))
        from ferramentas import caminho_banco
        from ingestao import quadro_preto
        c = sqlite3.connect(caminho_banco(), timeout=10)
        c.row_factory = sqlite3.Row
        try:
            linha = c.execute("SELECT log FROM ingestoes WHERE fluxo_id=? ORDER BY id DESC LIMIT 1",
                              (fluxo_id,)).fetchone()
        finally:
            c.close()
        log = str((linha["log"] if linha else "") or "")
        if not log:
            return False
        caminho = str(Path(log).with_suffix(".quadro-preto"))
        mtime = os.path.getmtime(caminho)
        if mtime < float(desde or 0.0) or (time.time() - mtime) > PRETO_JANELA_S:
            return False
        return quadro_preto(caminho, PRETO_CONTINUO_S)
    except Exception:  # noqa: BLE001  (banco/lateral ausente nao pode derrubar o atendimento)
        return False


def aplicar_flag(cameras: list, local: str, base: str, token: str, emb: str) -> dict:
    """Compara a flag de terra com o que ESTA' no ar aqui e age so' na diferenca. Nunca finge sucesso."""
    acoes, reais = [], []
    for cam in cameras:
        cam_id = str((cam or {}).get("camera_id") or "").strip()
        desejo = str((cam or {}).get("desejo") or "").strip()
        if not cam_id or desejo not in ("ligar", "parar"):
            continue
        fluxo_ligado = _ligado(cam_id)
        reconciliado = False
        # 064/T001 (dono, 15/12/2026): UMA medicao por camera por ciclo — antes o `aplicar_flag` media
        # duas vezes e o pior caso passava de 40 s num ciclo de 2 s.
        medido = _no_ar_medido(fluxo_ligado) if fluxo_ligado else None
        ausente_confirmado = _confirmar_ausencia(fluxo_ligado, medido) if fluxo_ligado else False
        if desejo == "ligar" and fluxo_ligado:
            # 064 (D1 do dono): o `LIGADOS` diz "aberto" — mas quem manda e' a MEDICAO. Se a path do
            # vivo sumiu do `mediamtx` (o `ffmpeg` morreu), reabre: "reconectar o mais rapido possivel".
            # A folga de 20 s evita o vaivem enquanto o vivo novo ainda esta' publicando.
            desde = float((LIGADOS.get(fluxo_ligado) or {}).get("desde") or 0)
            # BUG-20261216-PCAP: a placa que DORME continua `ready` no mediamtx (o
            # `ausente_confirmado` NAO pega). O sinal dela e' o arquivo LATERAL do `blackdetect`:
            # reabre pela AUSENCIA da path OU pelo QUADRO PRETO, com o mesmo freio.
            preto = _quadro_preto_do_fluxo(fluxo_ligado, desde)
            if (time.time() - desde) > 20 and (ausente_confirmado or preto):
                # 064/T004 (dono, 15/12/2026): o FREIO antes de reabrir. Neste ramo o desejo ainda e'
                # "ligar" e o `_ligado` ja' conferiu o estado gravado (a sessao continua valida).
                libero, motivo = _deixo_reabrir(cam_id, time.time())
                if libero:
                    fluxo_ligado = _reconciliar(cam_id, local, fluxo_ligado)
                    reconciliado = bool(fluxo_ligado)
                else:
                    _log(f"reconciliacao: NAO reabri a camera {cam_id} — {motivo}")
        if desejo == "ligar" and not fluxo_ligado:
            # BUG-20261216-IDLO: divergencia de ID ja' declarada (na versao ou no TTL) nao vira tentativa nova.
            versao = int((cam or {}).get("versao") or 0)
            if _divergencia_de_id(cam_id, versao):
                s, r = 0, {"erro": "camera nao encontrada (divergencia de ID ja' declarada)",
                           "codigo": CODIGO_CAMERA_NAO_ENCONTRADA}
            else:
                s, r = _chamar_local(local, "iniciar", cam_id)
            if s == 200 and not r.get("erro"):
                fluxo = str(r.get("fluxo_id") or (cam or {}).get("fluxo_id") or cam_id)
                LIGADOS[fluxo] = {"camera_id": cam_id, "desde": time.time()}
                _salvar_ligados()
                _log(f"flag: o desejo virou LIGAR — abri a camera {cam_id} ({fluxo})")
                acoes.append({"camera_id": cam_id, "acao": "ligar", "ok": True})
            else:
                erro = str(r.get("erro") or f"a API local respondeu {s}")
                # BUG-20261216-IDLO: a divergencia e' PROVADA pelo codigo estruturado que a API local
                # devolve (ajuste do Muse, 16/12/2026: casar por texto e' fragil a mudanca de
                # mensagem). O texto fica so' como rede para uma API local anterior ao codigo.
                codigo = str(r.get("codigo") or "")
                if codigo == CODIGO_CAMERA_NAO_ENCONTRADA or "nao encontrada" in erro:
                    _declarar_divergencia(cam_id, versao, erro)
                    acoes.append({"camera_id": cam_id, "acao": "ligar", "ok": False,
                                  "erro": erro, "divergencia": True})
                else:
                    _log(f"flag: NAO consegui ligar a camera {cam_id} ({erro})")
                    acoes.append({"camera_id": cam_id, "acao": "ligar", "ok": False, "erro": erro})
        elif desejo == "parar" and fluxo_ligado:
            s, r = _chamar_local(local, "desligar", cam_id)
            if s == 200 and not r.get("erro"):
                LIGADOS.pop(fluxo_ligado, None)
                _salvar_ligados()
                _log(f"flag: o desejo virou PARAR — desliguei a camera {cam_id}")
                acoes.append({"camera_id": cam_id, "acao": "parar", "ok": True})
            else:
                erro = str(r.get("erro") or f"a API local respondeu {s}")
                _log(f"flag: NAO consegui desligar a camera {cam_id} ({erro})")
                acoes.append({"camera_id": cam_id, "acao": "parar", "ok": False, "erro": erro})
        # o que eu conto e' o que esta' NO AR aqui, medido por mim (nao o que o lado terra esperava)
        fluxo_agora = _ligado(cam_id)
        # O "no ar" e' a PUBLICACAO VIVA no mediamtx DESTA maquina, nunca a memoria `LIGADOS` (dono,
        # 11/12/2026): a API local responder 200 so' diz que o processo foi aberto — e foi assim que o
        # radar ficou `no_ar` aqui com a tela preta e nenhum publish no terra (medido: 13:54).
        # Recem-reconciliado: a path do vivo novo leva um instante para aparecer no mediamtx — nao
        # medir agora (None) evita contar "erro" no intervalo que separa a reabertura da publicacao.
        # 064/T001: reusa a MEDICAO deste ciclo; so' o fluxo NOVO (recem-reconciliado) mede de novo.
        if reconciliado:
            no_ar_medido = None
        elif fluxo_agora and fluxo_agora == fluxo_ligado:
            no_ar_medido = medido
        elif fluxo_agora:
            no_ar_medido = _no_ar_medido(fluxo_agora)
        else:
            no_ar_medido = None
        ultima = [a for a in acoes if a["camera_id"] == cam_id and not a.get("ok")]
        if fluxo_agora and no_ar_medido is False:
            estado = "erro"
            motivo = ("o envio foi aberto nesta maquina, mas o fluxo NAO esta' publicado neste bordo "
                      "(o mediamtx daqui nao tem o fluxo) — o lado terra nao esta' recebendo imagem")
        elif fluxo_agora:
            estado = "no_ar"
            motivo = ("no ar por ordem de quem assiste" if no_ar_medido
                      else "no ar por ordem de quem assiste (sem medida do fluxo neste bordo)")
        elif ultima:
            estado, motivo = "erro", ultima[-1].get("erro")
        else:
            estado, motivo = "parado", "parada (ninguem assistindo)"
        contado = {"camera_id": cam_id,
                   "estado": estado,
                   "motivo": motivo,
                   "fluxo_id": fluxo_agora,
                   "desde": (time.strftime("%Y-%m-%dT%H:%M:%S",
                                           time.localtime(LIGADOS.get(fluxo_agora, {}).get("desde", time.time())))
                             if fluxo_agora else ""),
                   "alvo": alvo_da_camera(cam_id),
                   "versao_desejo": int((cam or {}).get("versao") or 0),
                   # BUG-20261216-IDLO: a divergencia de ID aparece DECLARADA no estado contado ao terra.
                   "divergencia": bool(ultima and ultima[-1].get("divergencia"))}
        # GRAVANDO A BORDO (dono, 26/11/2026): a medida e' DESTA maquina. Nao consegui medir (None) =
        # a chave NAO vai — em terra isso fica "nao medido", nunca "desligado".
        _grav = _gravando_a_bordo(cam)
        if _grav is not None:
            contado["gravando"] = bool(_grav)
        reais.append(contado)
    if reais:
        try:
            _http("POST", f"{base}/api/estado-real", {"embarcacao_id": emb, "cameras": reais}, token=token)
        except Exception as e:
            _log(f"aviso: nao consegui contar o estado real ao lado terra ({type(e).__name__}: {e})")
    return {"acoes": acoes, "reais": reais}


def _chamar_local(local: str, acao: str, cam_id: str, tentativas: int = 2):
    """Chama a API LOCAL desta maquina (quem captura e' ela). Erro de rede nao pode virar 'feito'.

    064: um timeout isolado da API local NAO pode virar "nao consegui ligar" — medido no bordo em
    14/12/2026 (`flag: NAO consegui ligar a camera … (nao alcancei a API local (TimeoutError: timed
    out))`), justo na sequencia de uma queda do vivo; a camera ficava parada ate' o proximo pedido.
    Tenta de novo, com uma folga — o timeout de um soco so' nao e' a resposta definitiva.
    """
    ultimo = (0, {"erro": "nao tentei"})
    for tentativa in range(max(1, tentativas)):
        try:
            return _http("POST", local + _chave(acao), {"camera_id": cam_id})
        except Exception as e:
            ultimo = (0, {"erro": f"nao alcancei a API local ({type(e).__name__}: {e})"})
            if tentativa + 1 < tentativas:
                time.sleep(2.5)
    return ultimo


def _reconciliar(cam_id: str, local: str, fluxo_ligado: str) -> str:
    """O vivo morreu no bordo mas a memoria `LIGADOS` diz que esta' aberto (064): REABRE.

    Resposta do dono ao D1 (14/12/2026): *"se for por um problema interno, ele tem que se reconectar o
    mais rapido possivel"*. O agente so' olhava o `LIGADOS` e o estado GRAVADO do banco — os dois
    continuam dizendo "aberto" quando o `ffmpeg` do vivo morre (medido: `/v3/paths/list` do bordo so'
    com as paths `gravador-…`, nenhuma `cam-…`, e o `ligados.json` dizendo "aberto"). Quem manda passa
    a ser a MEDICAO (a mesma regra do `_no_ar_medido`): a path sumiu = solta o que sobrou e reabre.
    Devolve o fluxo novo (string vazia quando nao deu para reabrir).
    """
    try:
        _chamar_local(local, "desligar", cam_id)   # solta o que sobrou (o dispositivo pode estar preso)
    except Exception:  # noqa: BLE001
        pass
    s, r = _chamar_local(local, "iniciar", cam_id)
    if s == 200 and not r.get("erro"):
        fluxo = str(r.get("fluxo_id") or cam_id)
        LIGADOS[fluxo] = {"camera_id": cam_id, "desde": time.time()}
        if fluxo != fluxo_ligado:
            LIGADOS.pop(fluxo_ligado, None)
        _salvar_ligados()
        _anotar_reabertura(cam_id, time.time())
        _log(f"reconciliacao: o vivo {fluxo_ligado} nao estava entregando imagem (sem publish no "
             f"mediamtx local ou quadro preto) "
             f"— reabri ({fluxo})")
        return fluxo
    _log(f"reconciliacao: o vivo {fluxo_ligado} morreu e eu NAO consegui reabrir ({r.get('erro') or s})")
    return ""


def _http_bytes(url: str, dados: bytes, token: str):
    """Envia BYTES crus (o bloco do HD) — o mesmo caminho de saida do bordo, nunca uma porta aberta."""
    req = urllib.request.Request(url, data=dados, method="POST",
                                 headers={"Content-Type": "application/octet-stream",
                                          "Content-Length": str(len(dados)),
                                          "Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=300) as f:
            return f.status, json.loads(f.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"erro": f"{type(e).__name__}: {e}"}


def _gravacao_continua():
    """O modulo do HD do radar, se este pacote tiver (guardado: sem ele o agente segue normal)."""
    try:
        import gravacao_continua as g   # noqa: PLC0415
        return g
    except Exception:
        try:
            sys.path.insert(0, str(RAIZ / "ground"))
            import gravacao_continua as g   # noqa: PLC0415
            return g
        except Exception:
            return None


def _gravando_a_bordo(cam: dict):
    """Esta' GRAVANDO A BORDO nesta camera? True/False — ou None quando NAO consegui medir.

    Dono (26/11/2026): "so' preciso no monitoramento saber se esta' sendo gravado a bordo". A medida e' do
    BORDO (o HD e' dele) e a AUSENCIA da chave vira "nao medido" em terra — nunca um zero parecido com
    saude. Quem grava o tempo todo e' o radar (`gravacao_continua`), a mesma camera do radar cadastrado.
    """
    g = _gravacao_continua()
    if not g:
        return None
    try:
        if not g.ligada():
            return False
        alvo = str(g.camera() or "radar").strip()
        cid = str((cam or {}).get("camera_id") or "")
        rotulo = str((cam or {}).get("rotulo") or "")
        tipo = str((cam or {}).get("tipo") or "")
        serve = (alvo in (cid, rotulo)) or (alvo == "radar" and (tipo == "radar" or "radar" in (cid + " " + rotulo).lower()))
        if not serve:
            return False
        return bool(g.gravando_agora())
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: nao consegui medir a gravacao a bordo ({type(e).__name__}: {e})")
        return None


def publicar_catalogo(base: str, token: str, emb: str) -> None:
    """Publica o catalogo do HD de CADA camera em terra: o cliente pesquisa por data e hora (nao sobe video).

    Com mais de uma camera (feature 010, F4) cada uma tem o SEU catalogo — o acervo, o indice e a
    identidade sao DELA. A lista vem da INSTALACAO (`cameras_de_gravacao`); com uma camera so' (o bordo
    instalado) o laco da' uma volta e o comportamento e' o de sempre.
    """
    g = _gravacao_continua()
    if not g or not g.ligada():
        return
    for cam in g.cameras_de_gravacao():
        _publicar_catalogo_da_camera(base, token, emb, cam)


def _publicar_catalogo_da_camera(base: str, token: str, emb: str, cam: str) -> None:
    """O catalogo de UMA camera: os blocos, o indice e a identidade DELA (a camera "radar" e' a de sempre)."""
    g = _gravacao_continua()
    if not g:
        return
    try:
        resumo = g.resumo(cam)
        # O ACERVO INTEIRO (dono, 30/11/2026: "onde estao as gravacoes anteriores?"): o `indice` leva
        # UMA LINHA POR DIA — resposta a "o que o HD tem" com meses de gravacao sem inflar o catalogo —
        # e a lista de blocos vai junto (o dia inteiro) para a linha do tempo. Antes o bordo mandava so'
        # a cauda `[-500:]` (~8 h) e o fim de semana nunca aparecia. O terra corta por ITEM, nunca no
        # meio do JSON.
        blocos = g.blocos(cam)[-2000:]
        indice = g.indice(cam)
        # A CAMERA do catalogo vem do CADASTRO (o id que o admin nomeou em terra), resolvido pelo resumo
        # — na camera nova o dispositivo e' o DELA (o recurso e' exclusivo). Sem cadastro que case, cai
        # no proprio nome da camera da instalacao (e o resumo ja' leva o MOTIVO medido).
        _http("POST", f"{base}/api/hd/catalogo",
              {"embarcacao_id": emb, "camera_id": resumo.get("camera_id") or cam, "resumo": resumo,
               "blocos": blocos, "indice": indice},
              token=token)
    except Exception as e:
        _log(f"aviso: nao consegui publicar o catalogo do HD da camera {cam!r} ({type(e).__name__}: {e})")


def atender_pedidos(base: str, token: str, emb: str, pedidos: list) -> int:
    """Envia ao lado terra os blocos que o cliente pediu. Bloco que ja' saiu do HD volta como motivo."""
    g = _gravacao_continua()
    if not g or not pedidos:
        return 0
    enviados = 0
    for p in pedidos[:5]:
        pid, arquivo = str(p.get("id") or ""), str(p.get("arquivo") or "")
        if not pid or not arquivo:
            continue
        # A CAMERA DO PEDIDO (dono, 08/12/2026: *"selecionei a outra câmera na tela app>Gravações e abre
        # o radar de óleo, não a imagem da outra câmera"*). O NOME do bloco e' o relogio e existe nas
        # duas cameras: procurar na pasta PLANA (`g.diretorio()`, a do radar) entregava o bloco do radar
        # no pedido da 2a camera. A pasta agora e' a MESMA que ESCREVE o bloco
        # (`pasta_dos_blocos(camera)`), com o id do cadastro do pedido traduzido para o nome interno
        # (o radar e' "radar" — a pasta plana de sempre; as outras ficam em `blocos/<slug>`).
        camera = g.nome_da_camera_do_cadastro(str(p.get("camera_id") or ""))
        caminho = g.pasta_dos_blocos(camera) / Path(arquivo).name
        dados = None
        if not caminho.exists() or not caminho.is_file():
            # O ARQUIVO UNICO (010): o bloco pode ja' ter saido do disco e o trecho continuar no acervo
            # — os bytes sao os MESMOS (o bloco foi copiado para la' quando fechou), entao o cliente
            # recebe o trecho do arquivo unico e o lado terra nao precisa saber de nada.
            dados = g.pedaco_do_acervo(arquivo, camera)
            if dados is None:
                _log(f"pedido {pid}: o bloco {arquivo} ja' saiu do HD (anel de disco)")
                _http("POST", f"{base}/api/hd/trecho?id={pid}&motivo=bloco+ja+saiu+do+HD+%28anel+de+disco%29",
                      {}, token=token)
                continue
            _log(f"pedido {pid}: o bloco {arquivo} saiu do disco — envio o trecho do acervo ({len(dados)} B)")
        # O BLOCO ABERTO NAO E' ACERVO (30/11/2026): o bloco da hora ainda esta' sendo escrito e o que
        # sai dele e' um mp4 CORTADO — foi o que chegou ao cliente (2.621.468 B de 11.136.572 B) e virou
        # o "player preto". Fechado = existe bloco mais novo; o da hora espera o minuto virar.
        try:
            if not g.bloco_fechado(arquivo, camera):
                _log(f"pedido {pid}: o bloco {arquivo} ainda esta' gravando — nao envio pedaco")
                _http("POST", f"{base}/api/hd/trecho?id={pid}&motivo=bloco+ainda+em+gravacao",
                      {}, token=token)
                continue
        except Exception as e:  # noqa: BLE001 — nao travar a fila por causa da checagem
            _log(f"pedido {pid}: nao consegui checar se o bloco fechou ({type(e).__name__}: {e})")
        if dados is None:
            try:
                dados = caminho.read_bytes()
            except OSError as e:
                _log(f"pedido {pid}: nao consegui ler {arquivo} ({e})")
                continue
        s, r = _http_bytes(f"{base}/api/hd/trecho?id={pid}&arquivo={arquivo}", dados, token)
        if s == 200 and not r.get("erro"):
            enviados += 1
            _log(f"pedido {pid}: enviei o bloco {arquivo} ({len(dados)} B)")
        else:
            _log(f"pedido {pid}: o lado terra recusou o bloco {arquivo} ({s} {r.get('erro')})")
    return enviados


# ---------------------------------------------------------------------------------------------
# CONFIGURACAO PUBLICADA POR TERRA (0.8.0). O bordo OLHA o que terra publicou, aplica SO' a diferenca
# (guarda o que ja' aplicou em disco) e CONFIRMA — inclusive o que RECUSOU, com o motivo.
# ---------------------------------------------------------------------------------------------
JA_APLICADAS: dict[str, int] = {}
ULTIMA_CONFIG = 0.0


def caminho_da_config() -> Path:
    trocado = (os.environ.get("LECSOR_CONFIG_ESTADO") or "").strip()
    return Path(trocado) if trocado else (LOG_DIR.parent / "config_aplicada.json")


def _carregar_aplicadas() -> dict:
    try:
        dados = json.loads(caminho_da_config().read_text(encoding="utf-8"))
        return {str(k): int(v) for k, v in (dados or {}).items()}
    except Exception:  # noqa: BLE001  (arquivo torto/ausente nao derruba o agente)
        return {}


def _salvar_aplicadas() -> None:
    try:
        caminho_da_config().parent.mkdir(parents=True, exist_ok=True)
        caminho_da_config().write_text(json.dumps(JA_APLICADAS), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: nao guardei o que ja' apliquei ({type(e).__name__}: {e})")


def intervalo_da_config() -> float:
    """De quanto em quanto tempo o bordo OLHA a configuracao (env `LECSOR_ESPERA_DA_CONFIG`, padrao 15 s).

    Configuracao muda raramente: olhar no ritmo da flag (2 s) seria gasto a toa.
    """
    try:
        v = float(os.environ.get("LECSOR_ESPERA_DA_CONFIG") or 15.0)
    except Exception:
        v = 15.0
    return min(600.0, max(2.0, v))


def ler_config(base: str, token: str, emb: str):
    """Le o que terra publicou. `None` quando o lado terra ainda nao tem a rota (compatibilidade)."""
    s, j = _http("GET", f"{base}/api/config-desejada?embarcacao_id={emb}", token=token, timeout=30)
    if s == 404 or (s == 422 and "rota" in str(j.get("erro") or "").lower()):
        return None
    if s != 200:
        _log(f"aviso: o lado terra recusou a leitura da configuracao ({s} {j.get('erro')})")
        return None
    return j


def _aplicar_transmitir(cam: str, valor: str, local: str) -> tuple[bool, str]:
    """`transmitir` ligado/desligado pelo admin EM TERRA: quem age e' este agente, pela API local.

    O admin publica; o bordo nao recebe conexao nenhuma — ele OLHA, age na diferenca e conta o que fez.
    Se a camera nao abrir, o motivo volta para terra em vez de virar "apliquei".
    """
    quer_ligar = str(valor or "").strip().lower() in ("1", "sim", "true", "ligar", "on", "ativo")
    if not cam:
        return False, "transmitir e' por camera: informe camera_id"
    ja_ligado = bool(_ligado(cam))
    if quer_ligar == ja_ligado:
        return True, ("ja' estava no ar" if ja_ligado else "ja' estava parada")
    s, r = _chamar_local(local, "iniciar" if quer_ligar else "desligar", cam)
    if s == 200 and not r.get("erro"):
        if quer_ligar:
            fluxo = str(r.get("fluxo_id") or cam)
            LIGADOS[fluxo] = {"camera_id": cam, "desde": time.time(), "ordem": "admin(terra)"}
        else:
            LIGADOS.pop(_ligado(cam), None)
        _salvar_ligados()
        _log(f"config: transmitir={'ligar' if quer_ligar else 'parar'} — "
             f"{'abri' if quer_ligar else 'desliguei'} a camera {cam} por publicacao do admin")
        return True, ("no ar por publicacao do admin" if quer_ligar else "parada por publicacao do admin")
    return False, str(r.get("erro") or f"a API local respondeu {s}")


def aplicar_config(cfg, local: str, base: str, token: str, emb: str) -> dict:
    """Aplica SO' a diferenca, valida antes (a API local decide) e conta o resultado ao lado terra."""
    global ULTIMA_CONFIG
    ULTIMA_CONFIG = time.time()
    if not cfg:
        return {"aplicadas": [], "recusadas": []}
    aplicadas, recusadas = [], []
    for item in cfg.get("chaves") or []:
        cam = str((item or {}).get("camera_id") or "")
        chave = str((item or {}).get("chave") or "")
        valor = str((item or {}).get("valor") or "")
        if not chave:
            continue
        try:
            versao = int((item or {}).get("versao") or 0)
        except (TypeError, ValueError):
            versao = 0
        marca = f"{cam}|{chave}"
        if versao and versao <= int(JA_APLICADAS.get(marca, 0)):
            continue                                    # ja' apliquei esta versao: nao repito
        if chave == "transmitir":
            # Ligar/desligar a transmissao NAO passa pela rota de configuracao: quem age e' o agente,
            # pelo mesmo caminho local que a flag usa (dono, 19/11/2026: a flag pode ser acionada
            # "pelo usuario ou automatica"). Falhou -> nao congelo a versao, para tentar de novo.
            ok_t, motivo_t = _aplicar_transmitir(cam, valor, local)
            if ok_t:
                JA_APLICADAS[marca] = versao
                aplicadas.append({"camera_id": cam, "chave": chave, "valor": valor, "versao": versao,
                                  "motivo": motivo_t})
            else:
                _log(f"config: NAO apliquei transmitir={valor} ({cam}): {motivo_t}")
                recusadas.append({"camera_id": cam, "chave": chave, "valor": valor, "versao": versao,
                                  "motivo": motivo_t})
            continue
        # `varrer` roda o ffmpeg de verdade (listar dispositivos): cabe em 60s e nao cabe em 40s. Sem
        # esta folga o pedido de refazer-varredura era contado como falha enquanto a varredura ainda
        # estava acontecendo — e o agente tentava de novo a cada volta.
        s, r = _http("POST", local + "/api/config/aplicar",
                     {"camera_id": cam, "chave": chave, "valor": valor},
                     timeout=(90.0 if chave == "varrer" else 40.0))
        if s == 200 and r.get("ok"):
            JA_APLICADAS[marca] = versao
            aplicadas.append({"camera_id": cam, "chave": chave, "valor": valor, "versao": versao,
                              "motivo": str(r.get("motivo") or "")})
            _log(f"config: apliquei {chave}={valor} ({cam or 'embarcacao'}) v{versao}")
        else:
            motivo = str(r.get("motivo") or r.get("erro") or f"a API local respondeu {s}")
            if s == 422:                                # recusa DEFINITIVA desta versao (a tela mostra)
                JA_APLICADAS[marca] = versao
            recusadas.append({"camera_id": cam, "chave": chave, "valor": valor, "versao": versao,
                              "motivo": motivo})
            _log(f"config: RECUSEI {chave}={valor} ({cam or 'embarcacao'}): {motivo}")
    if aplicadas or recusadas:
        _salvar_aplicadas()
        try:
            _http("POST", f"{base}/api/config-aplicada",
                  {"embarcacao_id": emb, "versao": cfg.get("versao"),
                   "aplicadas": aplicadas, "recusadas": recusadas,
                   # A RESPOSTA E POR MAQUINA (dono, 07/12/2026): o mesmo id da licenca, para a
                   # resposta de OUTRA maquina nao passar por cima da do PC de captura.
                   "maquina": licenca.maquina()}, token=token)
        except Exception as e:  # noqa: BLE001
            _log(f"aviso: nao consegui contar ao lado terra o que apliquei ({type(e).__name__}: {e})")
    return {"aplicadas": aplicadas, "recusadas": recusadas}


def intervalo_da_flag() -> float:
    """De quanto em quanto tempo o bordo OLHA a flag (env `LECSOR_ESPERA_DA_FLAG`, padrao 2 s)."""
    try:
        v = float(os.environ.get("LECSOR_ESPERA_DA_FLAG") or 2.0)
    except Exception:
        v = 2.0
    return min(30.0, max(0.5, v))


# ---------------------------------------------------------------------------------------------
# SAUDE DO BORDO (0.8.0, Fase 5). O bordo CONTA como ele esta' (mesmo caminho de saida de sempre) e
# escreve o proprio "estive aqui" — e' a idade desse arquivo que o retrato usa para dizer se o laco
# esta' vivo. Terra so' guarda e classifica.
# ---------------------------------------------------------------------------------------------
ULTIMA_SAUDE = 0.0
RODADAS = 0


def intervalo_da_saude() -> float:
    """De quanto em quanto tempo o bordo reporta a saude (env `LECSOR_ESPERA_DA_SAUDE`, padrao 10 s).

    17/12/2026 (068): era 60 s e o painel andava um minuto atras da maquina ("monitoramento não está em
    tempo real" — o dono conferindo com o bordo ao vivo). O padrao do produto passa a ser 10 s (o piso do
    min/max abaixo) e a env continua mandando para quem precisar afrouxar num link ruim. A regua de
    silencio do lado terra (`LIMIARES_DE_SAUDE['mudo_s']`, em `api.py`) foi ajustada JUNTO: cadencia
    curta com limiar velho esconderia um bordo calado por minutos — verde falso.
    """
    try:
        v = float(os.environ.get("LECSOR_ESPERA_DA_SAUDE") or 10.0)
    except Exception:  # noqa: BLE001
        v = 10.0
    return min(3600.0, max(10.0, v))


# ---------------------------------------------------------------------------------------------
# LICENCA (J10 do smoke, 23/11/2026). O dono (19/11/2026): "revogar/reemitir corta na hora".
#
# O bordo NAO recebe conexao: quem sabe da revogacao e' a rota local `/api/licenca` (ela pergunta ao
# lado terra e, quando a chave caiu, PARA o que esta' no ar). So' que, ate' 23/11/2026, essa rota so'
# era lida quando alguem abria a tela da licenca NAQUELA maquina — ou seja, o corte nao acontecia
# sozinho. Quem PERGUNTA tem de ser o proprio laco de captura. A J10 mediu o defeito (o envio seguia no
# ar 120 s depois da revogacao) e esta e' a correcao.
# ---------------------------------------------------------------------------------------------
ULTIMA_LICENCA = 0.0


def intervalo_da_licenca() -> float:
    """De quanto em quanto tempo o bordo confere a licenca (env `LECSOR_ESPERA_DA_LICENCA`, padrao 300 s)."""
    try:
        v = float(os.environ.get("LECSOR_ESPERA_DA_LICENCA") or 300.0)
    except Exception:  # noqa: BLE001
        v = 300.0
    return min(3600.0, max(5.0, v))


def conferir_licenca(local: str) -> dict:
    """Pergunta a licenca da PROPRIA maquina (a rota local) e conta o que ela disse.

    Le a rota local de proposito: e' ela quem fala com o lado terra, guarda o vinculo e PARA a captura
    quando a chave esta' revogada/vencida. Assim existe UM caminho de conferencia (o mesmo que a tela
    usa) e o laco de captura nao precisa saber regra de licenca nenhuma.
    """
    global ULTIMA_LICENCA
    ULTIMA_LICENCA = time.time()
    try:
        s, j = _http("GET", f"{local}/api/licenca", timeout=30)
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: nao consegui conferir a licenca agora ({type(e).__name__}: {e})")
        return {}
    if s != 200:
        _log(f"aviso: a conferencia da licenca respondeu {s}")
        return {}
    paradas = j.get("paradas") or []
    if paradas:
        _log(f"licenca bloqueada: parei {len(paradas)} camera(s) ({', '.join(str(x) for x in paradas)})")
    return j if isinstance(j, dict) else {}


def caminho_do_vivo() -> Path:
    trocado = (os.environ.get("LECSOR_AGENTE_ESTADO") or "").strip()
    return Path(trocado) if trocado else (LOG_DIR.parent / "agente-vivo.json")


def marcar_vivo() -> None:
    global RODADAS
    RODADAS += 1
    try:
        caminho_do_vivo().parent.mkdir(parents=True, exist_ok=True)
        caminho_do_vivo().write_text(json.dumps({"em": time.strftime("%Y-%m-%dT%H:%M:%S"), "rodadas": RODADAS}),
                                     encoding="utf-8")
    except Exception:  # noqa: BLE001  (nao poder escrever aqui nao pode derrubar a rodada)
        pass


def caminho_da_entrega() -> Path:
    """Onde o bordo grava o RESULTADO da ultima entrega da saude (D14/RN-30(c))."""
    trocado = (os.environ.get("LECSOR_ENTREGA_SAUDE_ESTADO") or "").strip()
    return Path(trocado) if trocado else (LOG_DIR.parent / "entrega-saude.json")


def _registrar_entrega(ok: bool, status: int, motivo: str, base: str) -> None:
    """Grava o resultado da entrega — e' o que a tela do bordo desenha no card de conexao.

    D14/RN-30(c) (dono, 23/12/2026): o card "Bordo -> terra (retrato)" ficava VERDE so' porque o token
    existia, com a entrega nunca tendo saido. Falhar aqui NUNCA derruba a captura.
    """
    try:
        caminho_da_entrega().parent.mkdir(parents=True, exist_ok=True)
        caminho_da_entrega().write_text(json.dumps({
            "em": time.strftime("%Y-%m-%dT%H:%M:%S"), "ok": bool(ok), "status": int(status),
            "motivo": str(motivo or ""), "base": str(base or ""),
            # F10/RN-52: o caminho usado e o nome da instalacao de destino vao JUNTO do resultado.
            "caminho": str((_ENTREGA_ESCOLHIDA or {}).get("caminho") or ""),
            "nome_do_destino": str((_ENTREGA_ESCOLHIDA or {}).get("nome") or ""),
            "terra_id_do_destino": str((_ENTREGA_ESCOLHIDA or {}).get("terra_id") or "")},
            ensure_ascii=False), encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass


def retrato_de_saude() -> dict:
    """O retrato montado NO BORDO. Sem segredo nenhum; import tardio para o agente nao pesar no boot."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import saude_do_bordo
        return saude_do_bordo.retrato()
    except Exception as e:  # noqa: BLE001
        return {"gerado_em": time.strftime("%Y-%m-%dT%H:%M:%S"), "nao_medido": {"retrato": f"{type(e).__name__}: {e}"}}


def _identidade_do_equipamento() -> dict:
    """D12/RN-28: a identidade ESTAVEL deste equipamento (uid + maquina + app). Best-effort: sem ela a
    entrega continua saindo (o terra cai no equipamento legado derivado da maquina do retrato)."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import equipamento
        return equipamento.identidade()
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: identidade do equipamento indisponivel ({type(e).__name__}: {e})")
        return {}


def _declaracao_da_entrega() -> dict:
    """O caminho USADO na última entrega + o NOME da instalação de destino (F10/RN-52, dono 29/12/2026).

    Vai DENTRO do retrato (o payload que o bordo já entrega): é assim que a tela do TERRA declara o caminho
    usado, e a tela do BORDO lê o mesmo dado do seu próprio estado. Nunca leva segredo.
    """
    d: dict = {}
    try:
        d = json.loads(caminho_da_entrega().read_text(encoding="utf-8")) or {}
    except Exception:  # noqa: BLE001
        d = {}
    escolhida = _ENTREGA_ESCOLHIDA or {}
    return {"caminho": str(d.get("caminho") or escolhida.get("caminho") or ""),
            "nome_do_destino": str(d.get("nome_do_destino") or escolhida.get("nome") or ""),
            "terra_id_do_destino": str(d.get("terra_id_do_destino") or escolhida.get("terra_id") or ""),
            "endereco": str(d.get("base") or escolhida.get("endereco") or ""),
            "em": str(d.get("em") or ""), "ok": bool(d.get("ok"))}


def entregar_saude(base: str, token: str, emb: str, retrato: dict) -> tuple[int, dict]:
    """UM POST da saude do bordo. Sem cura, sem politica: e' so' a conversa com o lado terra.

    D12/RN-28: o corpo leva `embarcacao_id` (o valor da licenca) MAIS a identidade do equipamento
    (`equipamento_uid`, `equipamento`, `app`) — o terra casa o sinal pelo uid IMUTAVEL da embarcacao e
    grava a serie POR EQUIPAMENTO."""
    corpo = {"embarcacao_id": emb, "retrato": retrato}
    corpo.update(_identidade_do_equipamento())
    return _http("POST", f"{base}/api/saude-do-bordo", corpo, token=token, timeout=60)


def _descartar_token_recusado() -> None:
    """F15/RN-65 (dono, 30/12/2026 11:43): *"token recusado é descartado na hora"*.

    O token que tomou 401 sai do AMBIENTE e do ARQUIVO (`ambiente.json`), para nao voltar a ser apresentado
    no proximo boot — o cache velho nunca veta nem atrasa a entrega. O VALOR nunca vai para log; so' o fato
    do descarte. A retomada pela chave vem em seguida (`_retomar_token_pela_chave`).
    """
    try:
        os.environ.pop("LECSOR_TOKEN_INGESTAO", None)
        os.environ["LECSOR_TOKEN_ORIGEM"] = "pacote"  # forca a retomada
    except Exception:  # noqa: BLE001
        pass
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import ferramentas as _f  # noqa: PLC0415
        _f.gravar_ambiente({}, remover=["LECSOR_TOKEN_INGESTAO", "LECSOR_TOKEN_ORIGEM"])
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: descartei o token recusado do ambiente, mas nao do arquivo ({type(e).__name__})")
        return
    _log("descartei o token recusado (401): o arquivo nao guarda mais esse token")


def _retomar_token_pela_chave() -> str:
    """D15/RN-34: o token de ingestao DA LICENCA, retomado pela chave — a regra e' UMA (o boot usa a
    MESMA: `api.retomar_token_da_licenca`, D15/RN-33/RN-21). Import tardio: o agente nao depende da API
    para subir. Devolve `""` quando nao ha' o que retomar; o VALOR nunca vai para log."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import api
        return str((api.retomar_token_da_licenca() or {}).get("token") or "")
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: nao consegui retomar o token pela chave ({type(e).__name__}: {e})")
        return ""


def enviar_saude(base: str, token: str, emb: str, curar: bool = True) -> dict:
    """Manda o retrato para o admin. Falha aqui NAO derruba nada: a captura continua.

    D9/RN-25 (dono, 23/12/2026 — *"entrega recusada ou endereco sem escuta dispara nova resolucao no
    diretorio, atualiza endereco/cache e tenta de novo"*): quando o envio NAO chega (conexao recusada —
    `WinError 10061` — sem rota, timeout) ou o lado terra recusa, o endereco guardado e' RE-RE SOLVIDO no
    DIRETORIO (`licenca.curar_endereco_do_terra`) e, se o diretorio apontar outro endereco, a MESMA
    entrega e' tentada DE NOVO — uma vez. O cache velho nunca mais decide sozinho: era ele que deixava o
    bordo entregando na porta fantasma (8085) com o terra de pe' em outra (`8765`).
    """
    global ULTIMA_SAUDE
    ULTIMA_SAUDE = time.time()
    retrato = retrato_de_saude()
    # F10/RN-52: a declaração do caminho usado viaja DENTRO do retrato (o payload que o bordo já entrega).
    if isinstance(retrato, dict):
        retrato["entrega"] = _declaracao_da_entrega()
    # O DASHBOARD DO PROPRIO PC DE CAPTURA (dono, 24/11/2026): a mesma rodada que sobe para o lado terra
    # alimenta o anel local que a pagina `/bordo` desenha como curva. Guardar o ponto NUNCA atrapalha o
    # envio (o erro fica só no log).
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import saude_do_bordo
        guardado = saude_do_bordo.registrar_historico(retrato)
        if not guardado.get("ok"):
            _log(f"aviso: nao guardei o ponto do historico da saude ({guardado.get('motivo')})")
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: historico da saude indisponivel ({type(e).__name__}: {e})")
    # O CONSUMO DE INTERNET DO MES (dono, 11/12/2026: "quanto esta consumindo de internet no mes"): a
    # MESMA rodada soma o DELTA dos contadores de rede no livro-diario (`ground/consumo_de_rede.py`).
    # `registrar` nunca levanta — o aviso fica so' no log e o envio da saude segue igual.
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import consumo_de_rede
        consumo_de_rede.registrar(retrato)
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: consumo de rede nao foi registrado ({type(e).__name__}: {e})")
    # D15/RN-34 (dono, 29/12/2026): `s`/`r` NASCEM aqui (0/{}). Se a entrega levantar (conexao recusada,
    # sem rota, timeout), `s` continuaria SEM valor e o `if s == 401` la' embaixo estourava
    # `UnboundLocalError` — medido na suite em 29/12/2026 (test-084). Sem entrega nao ha' 401: cai no
    # ramo do ENDERECO (D9/RN-25), que e' o certo.
    # F10/RN-51 (dono, 29/12/2026): *"tenta o anunciado com backoff curto e só então cai para o diretório —
    # cair na primeira falha faz o terra local nunca receber em rede instável"*. No caminho `anunciado` a
    # MESMA entrega e' tentada de novo (backoff curto) antes de qualquer queda; nos outros caminhos a
    # rodada continua uma so'. O 401 nao gasta tentativa: e' token, e o ramo dele vem logo abaixo.
    tentativas = 1
    if str((_ENTREGA_ESCOLHIDA or {}).get("caminho") or "") == "anunciado":
        try:
            tentativas = max(1, int(getattr(licenca, "TENTATIVAS_DO_ANUNCIADO", 2)))
        except Exception:  # noqa: BLE001
            tentativas = 1
    s, r = 0, {}
    for _n in range(tentativas):
        try:
            s, r = entregar_saude(base, token, emb, retrato)
            if s == 200:
                _registrar_entrega(True, s, "", base)
                return r if isinstance(r, dict) else {}
            _log(f"aviso: o lado terra recusou a saude do bordo ({s} {r.get('erro')})")
            _registrar_entrega(False, s, str((r or {}).get("erro") or ""), base)
        except Exception as e:  # noqa: BLE001
            _log(f"aviso: nao consegui enviar a saude do bordo em {base} ({type(e).__name__}: {e})")
            _registrar_entrega(False, 0, f"{type(e).__name__}: {e}", base)
        if s == 401:
            break
        if _n + 1 < tentativas:
            _log(f"o terra ANUNCIADO {base} nao aceitou a entrega ({s}); tento de novo em "
                 f"{getattr(licenca, 'BACKOFF_DO_ANUNCIADO_S', 2.0)}s (F10/RN-51)")
            try:
                time.sleep(float(getattr(licenca, "BACKOFF_DO_ANUNCIADO_S", 2.0)))
            except Exception:  # noqa: BLE001
                pass
    # D15/RN-34 (dono, 29/12/2026): *"401 dispara retomada do token e nova tentativa da mesma entrega"*.
    # 401 NAO e' endereco — e' token. A retomada e' a MESMA regra do boot (`api.retomar_token_da_licenca`):
    # o token DA EMBARCACAO DESTA LICENCA, tirado da chave. Nunca se adota o token de outra embarcacao
    # (esse foi descartado na leitura do ambiente, D15/RN-33) e nunca se troca a embarcacao da licenca.
    if s == 401:
        # F15/RN-65 (dono, 30/12/2026 11:43 — *"token recusado é descartado na hora, retomado pela chave no
        # diretório e a mesma entrega é repetida com o token novo"*): o token que tomou 401 e' DESCARTADO
        # (ambiente + arquivo) e a MESMA entrega e' repetida com o token retomado pela chave — inclusive
        # quando o valor retomado coincide com o recusado (a recusa pode ter sido do cache do lado terra).
        _descartar_token_recusado()
        novo = _retomar_token_pela_chave()
        if not novo:
            _log("aviso: o lado terra recusou a saude por token e nao consegui retomar o token pela chave")
        try:
            s2, r2 = entregar_saude(base, novo or token, emb, retrato)
            if s2 == 200:
                _log("entreguei a saude do bordo depois de DESCARTAR o token recusado e retomar pela chave "
                     "(mesma entrega)")
                _registrar_entrega(True, s2, "", base)
                return r2 if isinstance(r2, dict) else {}
            _registrar_entrega(False, s2, str((r2 or {}).get("erro") or ""), base)
        except Exception as e:  # noqa: BLE001
            _registrar_entrega(False, 0, f"{type(e).__name__}: {e}", base)
    if not curar:
        return {}
    curado = curar_o_endereco_do_terra(base, "entrega da saude do bordo recusada")
    if not curado or curado == base:
        return {}
    try:
        s, r = entregar_saude(curado, token, emb, retrato)
        if s == 200:
            _log(f"entreguei a saude do bordo no endereco CURADO {curado} (o antigo era {base})")
            _registrar_entrega(True, s, "", curado)
            return r if isinstance(r, dict) else {}
        _log(f"aviso: o lado terra recusou a saude do bordo no endereco curado ({s} {r.get('erro')})")
        _registrar_entrega(False, s, str((r or {}).get("erro") or ""), curado)
        return r if isinstance(r, dict) else {}
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: tambem nao consegui entregar no endereco curado {curado} "
             f"({type(e).__name__}: {e})")
        _registrar_entrega(False, 0, f"{type(e).__name__}: {e}", curado)
        return {}


def curar_o_endereco_do_terra(endereco_falho: str, motivo: str) -> str:
    """D9/RN-25: pede ao DIRETORIO um endereco novo (o cache velho nao decide) e devolve o que vale agora.

    Devolve `""` quando nao ha' diretorio guardado, quando o diretorio nao responde ou quando ele aponta
    o MESMO endereco que acabou de falhar — nesses casos nao ha' o que tentar de novo. A identidade do
    terra continua sendo conferida dentro da licenca (curar endereco NAO e' adotar outro terra).
    """
    try:
        import licenca  # noqa: PLC0415
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: nao pude resolver o endereco de novo ({type(e).__name__}: {e})")
        return ""
    try:
        curado = licenca.curar_endereco_do_terra(motivo)
        novo = str((curado or {}).get("endereco") or "").strip().rstrip("/")
    except Exception as e:  # noqa: BLE001
        _log(f"aviso: a re-resolucao do endereco no diretorio falhou ({type(e).__name__}: {e})")
        return ""
    if not novo or novo == (endereco_falho or "").strip().rstrip("/"):
        _log(f"aviso: {motivo} em {endereco_falho} e o diretorio nao apontou outro endereco "
             f"({(curado or {}).get('nota') or novo or 'sem endereco'})")
        return ""
    _log(f"entrega recusada em {endereco_falho}: re-resolvi no diretorio -> {novo} ({motivo})")
    return novo


def uma_rodada(base: str, local: str, token: str, emb: str, espera: float) -> int:
    marcar_vivo()
    # A LICENCA E' CONFERIDA ANTES DA FLAG (J10 do smoke, 23/11/2026): se a chave caiu, o corte acontece
    # nesta rodada e o pedido do cliente (a flag) ja' encontra a captura bloqueada — o que a licenca
    # proibe nao sai no ar nem por um instante.
    if time.time() - ULTIMA_LICENCA >= intervalo_da_licenca():
        conferir_licenca(local)
    # D14/RN-30(a) (dono, 23/12/2026 — "a entrega de saude nunca nasce no bordo"): a SAUDE e' entregue
    # ANTES e INDEPENDENTE da conversa da flag/ordens. Antes ela so' saia dentro do ramo `flag is not
    # None` (ou depois de o `/api/ordens` responder 200): com o lado terra mudo a medida nao nascia.
    if time.time() - ULTIMA_SAUDE >= intervalo_da_saude():
        enviar_saude(base, token, emb)
        base = base_do_lado_terra() or base   # a entrega pode ter curado o endereco: a rodada segue nele
    # A FLAG VEM PRIMEIRO (dono, 19/11/2026): o computador de captura nao recebe conexao nenhuma — ele
    # olha para terra. A fila de ordens continua sendo atendida quando existir (lado terra mais velho).
    flag = ler_flag(base, token, emb)
    if flag is None:
        # D9/RN-25: o lado terra nao respondeu — antes de insistir no MESMO endereco guardado, pergunta ao
        # DIRETORIO onde ele esta' agora (o cache velho nao decide sozinho; sem diretorio, nada muda).
        curado = curar_o_endereco_do_terra(base, "sem resposta do lado terra (flag)")
        if curado:
            base = curado
            flag = ler_flag(base, token, emb)
    if flag is not None:
        aplicar_flag(flag.get("cameras") or [], local, base, token, emb)
        atender_pedidos(base, token, emb, flag.get("pedidos") or [])
        publicar_catalogo(base, token, emb)
        if time.time() - ULTIMA_CONFIG >= intervalo_da_config():
            aplicar_config(ler_config(base, token, emb), local, base, token, emb)
        vigiar_teto(local)
        time.sleep(intervalo_da_flag())   # olhar de novo em instantes, sem martelar o lado terra
        return 0
    s, j = _http("GET", f"{base}/api/ordens?embarcacao_id={emb}&espera={espera:g}", token=token,
                 timeout=max(40.0, espera + 20))
    if s != 200:
        _log(f"aviso: o lado terra recusou a pergunta das ordens ({s} {j.get('erro')})")
        return 0
    ordens = j.get("ordens") or []
    if ordens:
        _log(f"recebi {len(ordens)} ordem(ns) do lado terra")
    for ordem in ordens:
        try:
            atender(ordem, local, base, token)
        except Exception as e:   # uma ordem torta nao pode parar as outras
            _log(f"aviso: falha ao atender a ordem {ordem.get('id')} ({type(e).__name__}: {e})")
    vigiar_teto(local)
    return len(ordens)


def principal() -> int:
    args = sys.argv[1:]
    uma_vez = "--uma-vez" in args
    espera = ESPERA_PADRAO
    if "--espera" in args:
        try:
            espera = float(args[args.index("--espera") + 1])
        except Exception:
            espera = ESPERA_PADRAO
    base = base_do_lado_terra()
    local = base_local()
    token = (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip()
    if not base or not token:
        _log("sem lado terra ou sem LECSOR_TOKEN_INGESTAO/LECSOR_EMBARCACAO: o agente nao pergunta "
             "nada (a ordem do cliente nao chega nesta maquina). Configure o mesmo ambiente do envio.")
        return 2
    emb = licenca.embarcacao()   # LICENCA deste PC de captura (dono, 19/11/2026); senao o ambiente
    if not emb:
        # A CHAVE AINDA NAO FOI DIGITADA (dono, 23/11/2026): o app do PC de captura e' autonomo e a
        # chave e' o unico passo do instalador. Em vez de MORRER aqui — o app sobe os filhos uma vez, na
        # abertura, e nao reinicia o agente so' porque a chave chegou depois — o agente ESPERA a chave,
        # olhando a licenca de tempo em tempo. `--uma-vez` (usado nos testes) sai 2 como sempre.
        if uma_vez:
            _log("sem embarcacao (LECSOR_EMBARCACAO/LICENCA): esta maquina ainda nao foi ativada")
            return 2
        _log("sem embarcacao: esta maquina ainda nao foi ativada — aguardando a CHAVE DE LICENCA "
             "(a tela do proprio app)...")
        while not emb:
            time.sleep(20.0)
            emb = licenca.embarcacao()
        _log(f"licenca reconhecida nesta maquina: embarcacao {emb} — entrando no ar")
    LIGADOS.clear()
    LIGADOS.update(_carregar_ligados())
    JA_APLICADAS.clear()
    JA_APLICADAS.update(_carregar_aplicadas())
    _log(f"agente de ordens no ar: embarcacao {emb} · lado terra {base} · API local {local}"
         + (f" · {len(LIGADOS)} envio(s) meu(s) no ar antes de eu comecar" if LIGADOS else ""))
    while True:
        try:
            uma_rodada(base, local, token, emb, espera)
        except Exception as e:
            # 065: dizer QUAL lado falhou. A rodada comeca no TERRA (`ler_flag`); o erro da API LOCAL ja' sai com
            # o proprio rotulo em `_chamar_local`. Sem isto, "falha na rodada" nao dizia de quem era a culpa.
            _log(f"aviso: falha na rodada no LADO TERRA ({base}) — {type(e).__name__}: {e}")
            time.sleep(2)
        if uma_vez:
            return 0


if __name__ == "__main__":
    raise SystemExit(principal())
