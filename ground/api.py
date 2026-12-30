#!/usr/bin/env python3
"""API do produto (Fase 3 + Fase 4) — banco, modulo de acompanhamento e porta unica do video.

Regras que o codigo tem de garantir:
- medicao sem valor+fonte+data+hardware_versao+comando NAO entra (o banco recusa);
- o navegador do cliente NUNCA recebe credencial de camera nem endereco de servico interno:
  ele fala so com esta API, que decide se pode e encaminha a sessao WebRTC ao mediamtx;
- todo acesso a video fica registrado em auditoria (quem viu qual camera, quando);
- escrita vinda da propria bancada (loopback) e aceita; escrita remota exige sessao e papel.

Uso: python ground/api.py [porta] [--semear-demo]
"""
from __future__ import annotations
import datetime as dt
import hashlib
import hmac
import json
import re
import os
import secrets
import socket
import sqlite3
import subprocess
import time
import sys
import threading
import unicodedata
import urllib.error
import urllib.parse
from urllib.parse import parse_qs, urlparse
import urllib.parse
import urllib.request
from http.cookies import SimpleCookie
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

# ---- captura vista pelo Admin (dono, 16/11/2026)
# O Admin (tela servida pelo lado terra) precisa enxergar as cameras DESTA maquina e repassar o fluxo
# SEM trocar de aplicativo. Para isso o servidor LOCAL responde a origem do lado terra do proprio
# cliente nas rotas de captura. Fechado por padrao: so' as origens declaradas abaixo (ou a lista de
# LECSOR_CORS_ORIGENS) recebem o cabecalho; qualquer outra origem fica sem CORS e o navegador bloqueia.
# Esta lista responde a DUAS perguntas diferentes — quem decide cada uma e' `eh_rota_de_captura`
# (roteamento: a rota e' desta maquina) e `eh_rota_de_captura_cors` (CORS: quem de fora pode chama-la).
ROTAS_CAPTURA = ("/api/dispositivos", "/api/envios", "/api/ingestao", "/api/ingestoes",
                 "/api/compressao", "/api/compressoes", "/api/medicoes", "/api/trecho", "/api/captura",
                 "/api/publicacao", "/api/cameras/publicar",
                 # LIGAR/DESLIGAR e PRONTIDAO sao da MAQUINA DE CAPTURA (dono, 19/11/2026): sem estas
                 # entradas o servidor do bordo encaminhava o clique para o lado terra, que tentava
                 # `-f dshow` no Linux e respondia "Unknown input format: 'dshow'" / codigo 234 —
                 # era ISSO que aparecia na tela do dono ("as cameras nao religam").
                 "/api/cameras/ligar", "/api/cameras/desligar", "/api/cameras/prontidao",
                 # A configuracao que o bordo APLICA e' desta maquina (quem publica e' terra, e a
                 # publicacao chega pelo agente). Sem esta entrada, o servidor do bordo encaminharia o
                 # "aplicar" para o lado terra — que nao tem a camera nem o alvo.
                 "/api/config/aplicar",
                 # A VARREDURA e' desta MAQUINA (plano de 19/11/2026, Fase 2): quem varre os dispositivos
                 # e' o PC de captura. Sem esta entrada o servidor do bordo encaminhava o pedido ao lado
                 # terra e a tela mostrava a varredura — e o banco — de OUTRA maquina (medido: a resposta
                 # vinha com o banco do lado terra e 1 dispositivo, que era o do lado terra).
                 "/api/varredura")

# A ENTREGA DO BORDO E' DESTA MAQUINA (dono, 22/12/2026 — 073 D8: "o terra e o bordo nao estao se
# enxergando"). O bordo ENTREGA a saude, o estado medido das cameras e o catalogo do HD no endereco que o
# TERRA anunciou. Aqui o roteamento e' por ROTA **E METODO**, de proposito: sem isto o TERRA — que tem o
# DIRETORIO (a VPS) como lado terra — PEGAVA a entrega e ENCAMINHAVA para a VPS, que nao tem este bordo nem
# esta camera; a entrega morria no caminho e a tela ficava em "BORDO NUNCA VISTO". Medido na prova
# `tests/test-081-o-terra-anuncia-onde-escuta.py`: o POST no endereco anunciado voltava **401** (era a VPS
# respondendo, sem o token deste bordo). Metodo explicito para NAO mudar o que ja' valia nas leituras: o
# `GET /api/hd/catalogo` continua indo para o lado terra como antes.
ENTREGA_DO_BORDO_LOCAL = {
    "/api/saude-do-bordo": ("GET", "POST"),   # o bordo ESCREVE (POST) e a operacao/tela LE' (GET)
    "/api/estado-real": ("POST",),
    "/api/hd/catalogo": ("POST",),
    "/api/hd/trecho": ("POST",),
}


def eh_entrega_do_bordo(rota: str, metodo: str) -> bool:
    """Esta rota, NESTE metodo, e' uma ENTREGA do bordo — logo e' desta maquina, nao do lado terra."""
    return str(metodo or "").upper() in ENTREGA_DO_BORDO_LOCAL.get(rota, ())

# Rotas de captura que valem por IGUALDADE (nao por prefixo): quem esta' sentado nesta maquina entra
# no sistema AQUI. O plano de 19/11/2026 (Fase 3) mediu que, sem isto, o bordo encaminhava `/api/entrar`
# para terra: a pessoa entrava, mas a sessao so' existia do outro lado e o cadastro local respondia 401 —
# o bordo ficava sem a camera que ele mesmo acabou de cadastrar.
ROTAS_CAPTURA_LOCAIS = ("/api/entrar", "/api/eu", "/api/sair", "/api/cameras",
                        # CHAVE DE LICENCA (dono, 19/11/2026): a tela da chave roda NA PROPRIA maquina
                        # de captura e quem fala com o lado terra e' o bordo — mesmo desenho das rotas
                        # de captura acima. `/api/licencas` (plural) e' do painel do lado terra e NAO
                        # entra aqui: essa e' encaminhada como qualquer rota de administracao.
                        "/api/licenca", "/api/licenca/ativar", "/api/licenca/esquecer", "/api/licenca/trocar", "/licenca",
                        # PAINEL DO BORDO (dono, 23/11/2026): "no pc de captura ninguém precisa abrir
                        # nada, tudo deve ser feito no admin e cliente, o app de captura deve ser
                        # autônomo". A tela de ENTRADA desta máquina é este painel — servido pelo próprio
                        # bordo, sem login — e é ele que diz se a licença, o token, o agente, a varredura
                        # e a publicação estão de pé.
                        "/bordo", "/api/bordo",
                        # A SERIE da saude (dono, 24/11/2026): o historico e' LOCAL desta maquina (e' o
                        # proprio bordo que mede). Sem esta entrada o pedido do grafico era encaminhado
                        # ao lado terra, que nao tem o anel deste PC de captura.
                        "/api/bordo/serie",
                        # DETALHE da camera: e' o cadastro DESTA maquina (com o endereco, que so' existe
                        # aqui). Sem esta entrada o painel do bordo (que mostra as cameras de rede)
                        # encaminhava o pedido ao lado terra e a tela vinha vazia/502.
                        "/api/cameras/detalhe",
                        # O FRONT PROPRIO DO TERRA (073 D7, dono, 22/12/2026): a tela inicial do papel
                        # terra e' servida por ESTE servidor, na propria maquina — nao e' mais o `/admin`.
                        # Sao locais de proposito: quem monta os seis blocos e' `api._dados_do_terra`,
                        # lendo daqui (ou do lado terra, quando ha' um configurado).
                        "/terra", "/terra/dados")
ORIGENS_CAPTURA_PADRAO = ("http://187.127.60.250:8085", "http://127.0.0.1:8085",
                          "http://127.0.0.1:8765", "http://localhost:8765")


def origens_captura() -> tuple:
    bruto = os.environ.get("LECSOR_CORS_ORIGENS")
    if bruto is None:
        return ORIGENS_CAPTURA_PADRAO
    return tuple(o.strip() for o in bruto.split(",") if o.strip())


def eh_rota_de_captura(rota: str) -> bool:
    """Esta rota e' DESTA maquina (roteamento): aqui ela nao vai para o lado terra."""
    if rota in ROTAS_CAPTURA_LOCAIS:
        return True
    # O CRUD DA CAMERA e' DESTA maquina: `/api/cameras/<id>/<acao>` (segredo/editar/remover/nome/ativo).
    # O cadastro da camera vive aqui (o endereco de uma camera de rede so' existe nesta maquina — dono,
    # 25/11/2026: "senha nao pode vazar, tem que tudo ficar no bordo"). Sem estas entradas o painel do
    # bordo encaminhava o pedido ao lado terra (que nao tem o segredo nem o cadastro local) -> 502.
    if rota.startswith("/api/cameras/") and rota.rsplit("/", 1)[-1] in (
            "segredo", "editar", "remover", "nome", "ativo"):
        return True
    return any(rota == r or rota.startswith(r + "/") for r in ROTAS_CAPTURA)


def eh_rota_de_captura_cors(rota: str) -> bool:
    """Rotas que a pagina do LADO TERRA chama AQUI, de outra origem (so' estas levam CORS).

    Duas perguntas DIFERENTES, que ja' estiveram juntas e nao podiam estar (medido em 24/11/2026):

      * "de quem e' esta rota?" (roteamento) -> `eh_rota_de_captura`, que inclui as ROTAS_CAPTURA_LOCAIS
        (entrar/sair/eu/cameras/licenca/bordo): quem esta' sentado nesta maquina entra AQUI;
      * "quem de fora pode chama-la pelo navegador?" (CORS) -> SO' as rotas do Admin que a pagina do
        lado terra chama nesta maquina (a tela "Enviar video"). E' a mesma lista que o front usa em
        `admin/admin.js` (`ROTAS_CAPTURA`).

    A entrada, o cadastro e a licenca sao servidos pela MESMA origem que os usa: nao precisam de CORS
    e nao podem te-lo (uma origem declarada poderia entrar/agir no lugar da pessoa). Com a lista unica,
    `/api/eu` respondia `Access-Control-Allow-Origin` e o pre-voo devolvia 204 — provas 04 e 05 de
    `tests/test_captura_no_admin.py`.
    """
    return any(rota == r or rota.startswith(r + "/") for r in ROTAS_CAPTURA)
from ingestao import iniciar as ing_iniciar, parar as ing_parar, listar as ing_listar  # noqa: E402
from ingestao import desligar_camera as ing_desligar_camera, ligar_camera as ing_ligar_camera  # noqa: E402
from ingestao import capturar as ing_capturar, listar_dispositivos as ing_dispositivos, ao_vivo as ing_ao_vivo
from ingestao import maquina_de_captura as ing_maquina_de_captura  # noqa: E402
from ingestao import prontidao_das_cameras as ing_prontidao  # noqa: E402
import ingestao as ingestao_modulo  # noqa: E402  (endereco_da_camera: o apontamento da camera de rede)
from ingestao import limpar_vivos_mortos as ing_limpar_vivos
from ferramentas import caminho_banco, resumo as resumo_ferramentas  # noqa: E402
from ferramentas import carregar_ambiente  # noqa: E402
import etapas as etapas_pipeline  # noqa: E402
import gravacao as gravacao_modulo  # noqa: E402
import trecho as trecho_modulo  # noqa: E402
import producao as producao_pipeline  # noqa: E402
import licenca as licenca_modulo  # noqa: E402
import segredo_camera  # noqa: E402  (segredo da camera de rede: vive SO' no PC de captura)
import vinculo as vinculo_modulo  # noqa: E402  (o vinculo do terra do cliente: T012/T013)
import atualizacao as atualizacao_modulo  # noqa: E402  (o canal de atualizacao + a trilha: T014/T015)
import terras as terras_modulo  # noqa: E402  (070: lista de terras + diretorio de resolucao)

# --------------------------------------------------------------------------- trilha 067
# A TRILHA DE AUDITORIA (feature 067): a ponte vive dentro do pacote da feature. Se ela
# nao puder ser carregada, a API segue igual — nada registra e nada quebra (stub abaixo).
class _TrilhaDesligada:
    """Substituto silencioso da ponte: qualquer chamada nao faz nada."""

    def __getattr__(self, _nome):
        return lambda *a, **k: None


ponte_trilha = _TrilhaDesligada()
# Caminho montado a partir do proprio arquivo: este bloco roda antes de RAIZ existir.
_RAIZ_TRILHA = Path(__file__).resolve().parent.parent
for _cand in ("_reversa_forward/067-trilha-de-auditoria-de-transmissao-e-gravacao",):
    _dir = _RAIZ_TRILHA / _cand
    if (_dir / "ponte_api.py").exists():
        if str(_dir) not in sys.path:
            sys.path.insert(0, str(_dir))
        try:
            import ponte_api as ponte_trilha  # noqa: E402, F811
        except Exception as _e:  # noqa: BLE001
            print(f"[api] aviso: trilha de auditoria indisponivel ({type(_e).__name__}: {_e})", flush=True)
        break

# O MOTOR da trilha (o pacote da 067 ja' esta no sys.path quando a ponte carregou). Sem ele, as
# rotas /api/trilha* respondem 503 — nunca 500 nem "dados inventados".
try:
    import trilha as trilha_modulo  # noqa: E402
except Exception as _e:  # noqa: BLE001
    trilha_modulo = None
    print(f"[api] aviso: motor da trilha indisponivel ({type(_e).__name__}: {_e})", flush=True)


def trilha_disponivel() -> bool:
    """A trilha de auditoria (feature 067) esta' carregada nesta instalacao?"""
    return trilha_modulo is not None


# ------------------------------------------------------------------ trilha 067: leitura (Fase 9)
def trilha_alertas(lacuna_segundos: int = 900) -> dict:
    """Alertas ativos (chain quebrada, lacunas de tempo, eventos orfaos)."""
    return trilha_modulo.verificar_alertas(db_path=str(BANCO), limite_segundos=int(lacuna_segundos))


def trilha_integridade() -> dict:
    """Estado da cadeia: {ok, total, ultimo_hash, quebras}. Cadeia vazia e' integra."""
    ok, quebras = trilha_modulo.validar_integridade(db_path=str(BANCO))
    return {"ok": ok, "total": trilha_modulo.contar(db_path=str(BANCO)),
            "ultimo_hash": trilha_modulo.ultimo_hash(db_path=str(BANCO)), "quebras": quebras}


def trilha_eventos(embarcacao: str = "", empresa: str = "", camera: str = "",
                   tipo: str = "", limite: int = 300) -> dict:
    """Os eventos da trilha, mais novo primeiro (o que a visao consolidada do /admin mostra)."""
    eventos = trilha_modulo.obter(
        db_path=str(BANCO), tipo=(tipo or None), empresa=(empresa or None),
        embarcacao=(embarcacao or None), camera=(camera or None),
        limite=int(limite), desc=True, tipo_like=bool(tipo and "%" in tipo))
    return {"total": len(eventos), "eventos": eventos}


def trilha_reparar(ate_hash: str | None = None) -> dict:
    """Recalcula a cadeia local (auto-reparo, T026/T029). Registra 'trilha.reparada' na propria trilha."""
    return trilha_modulo.reparar(db_path=str(BANCO), ate_hash=ate_hash)


from urllib.parse import parse_qs, quote, unquote, urlparse
import sem_janela  # noqa: E402  (nenhuma janela de console no Windows; ver ground/sem_janela.py)

RAIZ = Path(__file__).resolve().parent.parent
COMPRIMIDOS = RAIZ / "ground" / "envios" / "comprimido"
BANCO = caminho_banco()
# F15/RN-65: marca do ultimo `retomar_token_da_licenca` disparado por RECUSA de entrega — limita a sonda ao
# diretorio a uma por minuto, para uma ponta insistente nao virar enxurrada de chamadas no diretorio.
_ULTIMA_RETOMADA_POR_RECUSA = 0.0
CAMPOS_OBRIGATORIOS = ("valor", "fonte", "data", "hardware_versao", "comando")
PORTA_WEBRTC, PORTA_HLS, PORTA_API_MEDIAMTX = 8889, 8888, 9997
_CACHE_METRICAS: dict = {}
# O painel do bordo (dono, 23/11/2026) mostra o DESEMPENHO do link: medir isso custa um ping e uma
# consulta ao mediamtx (~5 s). O painel se atualiza a cada 10 s e o link nao muda de segundo em
# segundo — um cache curto evita pagar 5 s toda vez sem mentir sobre o numero (ele e' "ha' quanto
# tempo foi medido" no proprio campo).
_CACHE_DESEMPENHO_BORDO: dict = {}
CACHE_DESEMPENHO_BORDO_S = 25.0
DURACAO_SESSAO_H = 12
INICIADO_EM = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
PAPEL_ADMIN = ("operador", "admin")
# tipo 4 do dono (19/11/2026, Petrobras): enxerga TODAS as embarcacoes de TODAS as empresas e SO'
# LEITURA — nenhuma rota de escrita/operacao aceita este papel (todas checam PAPEL_ADMIN), entao o
# observador nunca opera, nunca configura e nunca cadastra.
PAPEL_OBSERVADOR = "observador"
PAPEIS_VE_TUDO = PAPEL_ADMIN + (PAPEL_OBSERVADOR,)
PAPEIS_DE_USUARIO = ("cliente", "operador", "admin", "tecnico", PAPEL_OBSERVADOR)
# D4 do dono (25/11/2026, verbatim): "D4. so' admin". Vale para o CADASTRO e a EDICAO de
# empresa/embarcacao/camera/usuario. A OPERACAO (desligar, cancelar, escolher qualidade do que esta'
# no ar, enviar video) continua com operador+admin (`PAPEL_ADMIN`) — o dono so' tirou do operador o
# que e' CONFIGURAR. O usuario de captura segue cadastrando a camera NA PROPRIA maquina (regra de
# 19/11/2026), porque no PC de captura nao existe admin logado.
PAPEL_CONFIGURA = ("admin",)


def pode_configurar(u) -> bool:
    """Quem configura (cadastra/edita) — "so' admin", como o dono decidiu em 25/11/2026."""
    try:
        return bool(u and str(u["papel"]) in PAPEL_CONFIGURA)
    except Exception:  # noqa: BLE001
        return False


def _filhos_de(c: sqlite3.Connection, tabela: str, coluna: str) -> list[tuple[str, str]]:
    """(tabela, coluna) que REFERENCIAM `tabela.coluna` — lido do proprio banco (PRAGMA)."""
    achados: list[tuple[str, str]] = []
    for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
        for fk in c.execute(f"PRAGMA foreign_key_list('{t}')"):
            if fk[2] == tabela and str(fk[4] or "") == coluna:
                achados.append((t, fk[3]))
    return achados


# ==================================================================================================
# D12/RN-28 (dono, 23/12/2026): IDENTIDADE ESTAVEL x IDENTIFICADOR EXIBIDO
#
# Medido no cadastro real: embarcacao que virava "Bancada testes 2" ficava "sem retorno do bordo" com o
# front em `nunca_visto` — porque a chave da embarcacao ERA o identificador renomeavel e o sinal era
# casado por ele. Aqui: cada embarcacao tem `uid` IMUTAVEL (nasce igual ao identificador da criacao e
# nunca muda), o identificador exibido continua renomeavel, e o id antigo vira APELIDO para quem ainda
# o usa (bordo ativado com o identificador velho). O sinal e' sempre casado pelo uid.
# ==================================================================================================

_IDENTIDADE_ESTAVEL_OK = False
SEGUNDOS_ATE_CONSIDERAR_MUDO = 900     # mesmo limiar da tela do terra (`front_do_terra`)


def _garantir_identidade_estavel(c) -> None:
    """Coluna `embarcacoes.uid`, tabela `equipamentos`, apelidos e as colunas por equipamento em
    `saude_bordo`. IDEMPOTENTE e chamada no boot e antes de casar qualquer sinal."""
    global _IDENTIDADE_ESTAVEL_OK
    if _IDENTIDADE_ESTAVEL_OK:
        return
    cols = [r[1] for r in c.execute("PRAGMA table_info(embarcacoes)")]
    if cols and "uid" not in cols:
        c.execute("ALTER TABLE embarcacoes ADD COLUMN uid TEXT DEFAULT ''")
        cols = list(cols) + ["uid"]
    if cols:
        # A identidade NASCE igual ao identificador da criacao (migracao determinista) e nunca muda.
        c.execute("UPDATE embarcacoes SET uid=id WHERE uid IS NULL OR uid=''")
        # INDICE PARCIAL de proposito: linha criada direto no banco (semente/bancada) nasce com uid=''
        # e o uid dela e' o proprio id — um indice unico cheio faria a SEGUNDA linha com uid='' ser
        # engolida em silencio por um INSERT OR IGNORE (medido: a embarcacao demo nao entrava e as
        # cameras dela morriam em "FOREIGN KEY constraint failed" no boot).
        c.execute("DROP INDEX IF EXISTS idx_embarcacoes_uid")
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_embarcacoes_uid ON embarcacoes(uid)"
                  " WHERE uid IS NOT NULL AND uid<>''")
        c.execute("""CREATE TABLE IF NOT EXISTS embarcacoes_apelidos (
                       id_antigo TEXT PRIMARY KEY, uid TEXT NOT NULL, em TEXT NOT NULL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS equipamentos (
                   uid            TEXT PRIMARY KEY,
                   embarcacao_uid TEXT NOT NULL,
                   maquina        TEXT DEFAULT '',
                   app            TEXT DEFAULT '',
                   primeira_vez_em TEXT NOT NULL,
                   ultimo_sinal_em TEXT DEFAULT '',
                   versao_app     TEXT DEFAULT '')""")
    c.execute("CREATE INDEX IF NOT EXISTS idx_equipamentos_emb ON equipamentos(embarcacao_uid, ultimo_sinal_em DESC)")
    cols_b = [r[1] for r in c.execute("PRAGMA table_info(saude_bordo)")]
    if cols_b:
        for nome, decl in (("embarcacao_uid", "TEXT DEFAULT ''"), ("equipamento_uid", "TEXT DEFAULT ''"),
                           ("equipamento", "TEXT DEFAULT ''"), ("app", "TEXT DEFAULT ''")):
            if nome not in cols_b:
                c.execute(f"ALTER TABLE saude_bordo ADD COLUMN {nome} {decl}")
        # a serie antiga e' re-atada ao uid (o id era a identidade no nascimento da linha)
        c.execute("UPDATE saude_bordo SET embarcacao_uid=embarcacao_id "
                  "WHERE embarcacao_uid IS NULL OR embarcacao_uid=''")
        c.execute("CREATE INDEX IF NOT EXISTS idx_saude_bordo_eq ON saude_bordo(embarcacao_uid, equipamento_uid, recebido_em DESC)")
    _IDENTIDADE_ESTAVEL_OK = True


def _uid_no_banco(c, chave: str) -> str:
    """O uid da embarcacao a partir do identificador exibido (atual), do proprio uid ou de um APELIDO
    (identificador antigo, de bordo ja' ativado). Sem cadastro, devolve a propria chave: a entrega
    continua sendo a fonte (D10) e o uid sera' o mesmo quando o cadastro chegar."""
    chave = (chave or "").strip()
    if not chave:
        return ""
    _garantir_identidade_estavel(c)
    for sql in ("SELECT uid FROM embarcacoes WHERE id=?",
                "SELECT uid FROM embarcacoes WHERE uid=?",
                "SELECT uid FROM embarcacoes_apelidos WHERE id_antigo=?"):
        linha = c.execute(sql, (chave,)).fetchone()
        if linha and str(linha[0] or "").strip():
            return str(linha[0]).strip()
    return chave


def uid_da_embarcacao(embarcacao_id: str) -> str:
    """A identidade ESTAVEL (uid) desta embarcacao — o que nunca muda quando o identificador muda."""
    with conexao() as c:
        return _uid_no_banco(c, embarcacao_id)


def equipamentos_da_embarcacao(embarcacao_id: str) -> dict:
    """D12/RN-28: os EQUIPAMENTOS do bordo desta embarcacao, cada um com estado, ULTIMO SINAL e versao
    proprios, mais o RESUMO da embarcacao. Uma embarcacao pode ter mais de um equipamento e mais de um
    app do bordo; a chegada de um NAO apaga a leitura do outro (era o defeito: serie unica por
    embarcacao, com o hostname solto no retrato)."""
    agora = dt.datetime.now(dt.timezone.utc)
    with conexao() as c:
        uid = _uid_no_banco(c, embarcacao_id)
        if not uid:
            return {"uid": "", "equipamentos": [], "resumo": {}}
        aprendidos = [dict(x) for x in c.execute(
            "SELECT uid,maquina,app,primeira_vez_em,ultimo_sinal_em,versao_app FROM equipamentos"
            " WHERE embarcacao_uid=? ORDER BY ultimo_sinal_em DESC", (uid,)).fetchall()]
        vistos = {a["uid"] for a in aprendidos}
        for e in [dict(x) for x in c.execute(
                "SELECT equipamento_uid AS uid, MAX(recebido_em) AS ultimo FROM saude_bordo"
                " WHERE embarcacao_uid=? AND equipamento_uid<>'' GROUP BY equipamento_uid", (uid,)).fetchall()]:
            if e["uid"] not in vistos:
                aprendidos.append({"uid": e["uid"], "maquina": "", "app": "", "primeira_vez_em": "",
                                   "ultimo_sinal_em": e["ultimo"] or "", "versao_app": ""})
                vistos.add(e["uid"])
        saida = []
        for a in aprendidos:
            linha = c.execute("""SELECT recebido_em,maquina,versao_app,estado,retrato,equipamento,app
                                 FROM saude_bordo WHERE embarcacao_uid=? AND equipamento_uid=?
                                 ORDER BY recebido_em DESC LIMIT 1""", (uid, a["uid"])).fetchone()
            linha = dict(linha) if linha else {}
            em = str(linha.get("recebido_em") or a.get("ultimo_sinal_em") or "")
            idade = None
            if em:
                try:
                    q = dt.datetime.fromisoformat(em.replace("Z", "+00:00"))
                    if q.tzinfo is None:
                        q = q.replace(tzinfo=dt.timezone.utc)
                    idade = max(0.0, (agora - q).total_seconds())
                except Exception:  # noqa: BLE001
                    idade = None
            if not em:
                estado = "nunca_visto"
            elif idade is None or idade >= SEGUNDOS_ATE_CONSIDERAR_MUDO:
                estado = "sem_sinal"
            else:
                estado = "conectado"
            saida.append({
                "uid": a["uid"],
                "maquina": str(linha.get("maquina") or a.get("maquina") or ""),
                "app": str(linha.get("app") or a.get("app") or ""),
                "estado": estado,
                "estado_classificado": str(linha.get("estado") or ""),
                "ultimo_sinal": em,
                "versao_app": str(linha.get("versao_app") or a.get("versao_app") or ""),
                "primeira_vez_em": str(a.get("primeira_vez_em") or ""),
            })
        ordem = {"ok": 0, "atencao": 1, "alerta": 1, "problema": 2}
        pior = "ok"
        for e in saida:
            pior = max(pior, e["estado_classificado"] or "ok", key=lambda x: ordem.get(x, 0))
        conectados = sum(1 for e in saida if e["estado"] == "conectado")
        ultimo = max((e["ultimo_sinal"] for e in saida), default="")
        return {"uid": uid, "equipamentos": saida,
                "resumo": {"equipamentos": len(saida), "conectados": conectados,
                           "mudos": sum(1 for e in saida if e["estado"] == "sem_sinal"),
                           "nunca_vistos": sum(1 for e in saida if e["estado"] == "nunca_visto"),
                           "pior": pior, "ultimo_sinal": ultimo}}


def renomear_identificador(tabela: str, id_antigo: str, id_novo: str) -> dict:
    """Troca a CHAVE de um cadastro (cliente/embarcacao) numa transacao UNICA.

    Dono (25/11/2026, D3): "renomeavel". Medido no banco: as chaves sao declaradas com `REFERENCES`
    e o banco roda com `PRAGMA foreign_keys=ON`, mas SEM `ON UPDATE CASCADE` — renomear o pai estoura
    se algum filho ainda apontar para o id antigo. Entao: FILHO PRIMEIRO, PAI DEPOIS, tudo numa
    transacao; qualquer falha volta tudo (nunca fica metade com o id antigo e metade com o novo).
    A descoberta da lista de filhos e' dinamica (PRAGMA) de proposito: tabela nova entra sozinha.
    """
    antigo, novo = str(id_antigo or "").strip(), str(id_novo or "").strip()
    if not antigo or not novo:
        return {"ok": False, "erro": "id vazio"}
    if not re.match(r"^[0-9a-zA-Z._\-]{1,64}$", novo):
        return {"ok": False, "erro": "identificador invalido: use letras, numeros, ponto, _ ou -"}
    if novo == antigo:
        return {"ok": True, "id": antigo, "mudou": False}
    with conexao() as c:
        if not c.execute(f"SELECT 1 FROM {tabela} WHERE id=?", (antigo,)).fetchone():
            return {"ok": False, "erro": "cadastro inexistente", "nao_encontrado": True}
        if c.execute(f"SELECT 1 FROM {tabela} WHERE id=?", (novo,)).fetchone():
            return {"ok": False, "erro": "ja existe um cadastro com esse identificador"}
        filhos = _filhos_de(c, tabela, "id")
        campos = [r[1] for r in c.execute(f"PRAGMA table_info({tabela})")]
        if "id" not in campos:
            return {"ok": False, "erro": "cadastro sem chave id"}
        if tabela == "embarcacoes":
            _garantir_identidade_estavel(c)
            c.commit()      # a criacao do esquema abre transacao implicita; o BEGIN IMMEDIATE vem agora
        c.execute("BEGIN IMMEDIATE")
        # D12 (medido 23/12/2026, na prova do pacote INSTALADO): "filho primeiro, pai depois" E'
        # o certo, mas com `foreign_keys=ON` a checagem e' IMEDIATA e o filho apontando para o id
        # novo (que ainda nao existe) estourava `FOREIGN KEY constraint failed` — renomear uma
        # embarcacao que ja' tem cameras nunca funcionou de fato. `defer_foreign_keys` adia a
        # conferencia para o COMMIT, quando o pai ja' tem o id novo. Volta ao normal sozinho no
        # fim da transacao.
        c.execute("PRAGMA defer_foreign_keys = ON")
        try:
            for t, col in filhos:
                c.execute(f"UPDATE {t} SET {col}=? WHERE {col}=?", (novo, antigo))
            if tabela == "embarcacoes":
                # D12/RN-28: o uid NUNCA muda. O identificador antigo vira APELIDO — o bordo ativado
                # com o identificador velho continua resolvendo para a MESMA embarcacao — e a serie ja'
                # gravada acompanha o renomeio (ela nao tem FK, entao o PRAGMA acima nao a alcanca).
                _l = c.execute("SELECT uid FROM embarcacoes WHERE id=?", (antigo,)).fetchone()
                _uid = str(_l[0] or "").strip() if _l else ""
                if _uid:
                    c.execute("INSERT OR REPLACE INTO embarcacoes_apelidos (id_antigo,uid,em) VALUES (?,?,?)",
                              (antigo, _uid, em_iso()))
                c.execute("UPDATE saude_bordo SET embarcacao_id=? WHERE embarcacao_id=?", (novo, antigo))
            c.execute(f"UPDATE {tabela} SET id=? WHERE id=?", (novo, antigo))
            if not c.execute(f"SELECT 1 FROM {tabela} WHERE id=?", (novo,)).fetchone():
                raise RuntimeError("o id novo nao ficou gravado")
            c.execute("COMMIT")
        except Exception as e:  # noqa: BLE001
            try:
                c.execute("PRAGMA defer_foreign_keys = OFF")
            except sqlite3.Error:
                pass
            c.execute("ROLLBACK")
            return {"ok": False, "erro": f"nao renomeei (nada foi alterado): {type(e).__name__}: {e}"}
    return {"ok": True, "id": novo, "de": antigo, "mudou": True,
            "filhos_atualizados": [f"{t}.{col}" for t, col in filhos]}


def estado_do_segredo(camera_id: str) -> dict:
    """O que a tela (e a API) podem saber do segredo da camera de rede: NUNCA o valor.

    Devolve o estado e o CAMINHO do arquivo — o dono precisa saber onde por a senha no PC de captura.
    O caminho e' informacao de operacao; a senha, nao. Por isso este e' o unico recado sobre credencial
    que sai por HTTP (e ele nao tem como vazar porque nao carrega o valor).
    """
    return {"configurado": segredo_camera.configurado(str(camera_id)),
            "arquivo": str(segredo_camera.caminho(str(camera_id))),
            "origem": segredo_camera.origem(str(camera_id)),
            "formato": "uma linha `usuario:senha` no arquivo acima, NO PC DE CAPTURA"}


def conexao() -> sqlite3.Connection:
    c = sqlite3.connect(BANCO, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")     # integridade continua obrigatoria
    c.execute("PRAGMA busy_timeout=30000")
    try:
        c.execute("PRAGMA journal_mode=WAL")  # os medidores de encode escrevem enquanto a tela le
    except sqlite3.Error:
        pass
    return c


# --------------------------------------------------------------------------- senha e sessao
def hash_senha(senha: str, salt: str, interacoes: int = 200_000) -> str:
    return hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(salt), interacoes).hex()


def conferir_senha(usuario: sqlite3.Row, senha: str) -> bool:
    return secrets.compare_digest(hash_senha(senha, usuario["salt"], usuario["interacoes"]), usuario["senha_hash"])


def criar_sessao(usuario_id: str, user_agent: str) -> str:
    token = secrets.token_urlsafe(32)
    expira = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=DURACAO_SESSAO_H)).isoformat(timespec="seconds")
    with conexao() as c:
        c.execute("INSERT INTO sessoes (token,usuario_id,expira_em,user_agent) VALUES (?,?,?,?)",
                  (token, usuario_id, expira, user_agent[:200]))
    return token


def usuario_da_sessao(token: str | None) -> sqlite3.Row | None:
    if not token:
        return None
    with conexao() as c:
        u = c.execute("""SELECT u.* FROM sessoes s JOIN usuarios u ON u.id = s.usuario_id
                         WHERE s.token = ? AND s.expira_em > ? AND u.ativo = 1""",
                      (token, dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))).fetchone()
    return u


# --------------------------------------------------------------------------------------------------
# 073 Bloco B — o painel do TERRA nesta maquina (dono, 22/12/2026: *"ele deveria receber apenas a
# chave da licenca"* e, na aprovacao do plano, *"/admin na propria maquina com sessao local
# dispensada, nao /app. Login de acesso remoto inalterado"*).
# --------------------------------------------------------------------------------------------------

EMAIL_LOCAL_DO_TERRA = "local@esta-maquina"


def sou_o_lado_terra() -> bool:
    """Esta instalacao e' o LADO TERRA? (o papel do pacote — nao confundir com `LECSOR_TERRA_ID`,
    que diz QUAL terra e' e existe tambem no bordo)."""
    return (os.environ.get("LECSOR_PAPEL") or "").strip().lower() == "terra"


def usuario_local_do_terra() -> dict | None:
    """A sessao LOCAL do lado terra — criada na primeira abertura, para o pedido de LOOPBACK.

    Sem ela o painel `/admin` desta maquina respondia 401 (`/api/embarcacoes`) e a tela pedia credencial
    justamente onde o dono disse que NAO se digita nada. A senha nasce aleatoria e nao sai daqui: este
    usuario NAO serve para entrar de outra maquina — a dispensa vale so' para 127.0.0.1/::1.
    """
    try:
        with conexao() as c:
            linha = c.execute("SELECT * FROM usuarios WHERE email=? AND ativo=1",
                              (EMAIL_LOCAL_DO_TERRA,)).fetchone()
            if linha:
                return dict(linha)
            c.execute("""INSERT INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,ativo)
                         VALUES (?,?,?,?,?,?,?,1)""",
                      ("local-" + secrets.token_hex(4), EMAIL_LOCAL_DO_TERRA,
                       "Admin desta maquina (sessao local do lado terra)", "admin", None,
                       hashlib.sha256(secrets.token_bytes(32)).hexdigest(), secrets.token_hex(16)))
        auditar(None, "sessao_local_do_terra", EMAIL_LOCAL_DO_TERRA, "127.0.0.1")
        with conexao() as c:
            linha = c.execute("SELECT * FROM usuarios WHERE email=? AND ativo=1",
                              (EMAIL_LOCAL_DO_TERRA,)).fetchone()
        return dict(linha) if linha else None
    except Exception as e:  # noqa: BLE001
        print("[api] aviso: sessao local do terra:", type(e).__name__, e, flush=True)
        return None


def endereco_anunciavel() -> str:
    """O endereco DESTE lado terra, montado do que a maquina sabe de si (073 Bloco B).

    Ninguem digita endereco: vale `LECSOR_ENDERECO_PUBLICO` quando declarado e, na falta dele, o
    endereco da interface de saida desta maquina com a porta da API. Sem conseguir medir, devolve ""
    — e quem chama trata como PENDENTE (nunca inventa um endereco).
    """
    proprio = (os.environ.get("LECSOR_ENDERECO_PUBLICO") or "").strip().rstrip("/")
    if proprio:
        return proprio
    try:
        porta = int(os.environ.get("LECSOR_PORTA_API") or 8085)
    except Exception:  # noqa: BLE001
        porta = 8085
    s = None
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))          # nao envia pacote: so' descobre a interface de saida
        ip = s.getsockname()[0]
    except Exception:  # noqa: BLE001
        ip = ""
    finally:
        try:
            if s is not None:
                s.close()
        except Exception:  # noqa: BLE001
            pass
    return f"http://{ip}:{porta}" if ip else ""


def escuta_no_endereco(endereco: str, timeout: float = 3.0) -> tuple[bool, str]:
    """O endereco que vai ser ANUNCIADO realmente atende? (D8/RN-20, medido no PC do terra 22/12/2026)

    Anunciar um endereco onde nada escuta e' o que produz "BORDO NUNCA VISTO": o endereco entra no
    diretorio, o bordo entrega ali e nao ha' ninguem. O teste e' do PROPRIO endereco anunciado: conexao
    TCP + `GET /api/saude`. Devolve `(atende, detalhe)` — o detalhe vai para a tela e para a auditoria.
    """
    alvo = (endereco or "").strip().rstrip("/")
    if not alvo:
        return False, "sem endereço para testar"
    try:
        with urllib.request.urlopen(alvo + "/api/saude", timeout=timeout) as r:
            return r.status == 200, f"HTTP {r.status}"
    except Exception as e:  # noqa: BLE001
        return False, f"{type(e).__name__}: {e}"


def token_de_ingestao_da_chave(chave: str, embarcacao_id: str = "") -> dict:
    """O token de ingestao DA EMBARCACAO, tirado da chave (D8/RN-21).

    Nasce aqui na primeira vez e e' sempre o MESMO para aquela embarcacao: e' o que permite o terra (que
    RECEBE a entrega) e o bordo (que ENTREGA) tirarem o token da MESMA chave, sem ninguem editar arquivo
    a mao. A chave e' a credencial — chave que nao existe nao tira token de ninguem.
    """
    ch = licenca_modulo.normalizar(chave) or str(chave or "").strip()
    if not ch:
        return {"ok": False, "erro": "informe a chave da embarcação"}
    with conexao() as c:
        linha = c.execute("SELECT * FROM licencas WHERE chave=? OR chave_hash=?",
                          (ch, hashlib.sha256(ch.encode()).hexdigest())).fetchone()
        if not linha:
            return {"ok": False, "erro": "chave não encontrada"}
        emb = str((dict(linha).get("embarcacao_id") or embarcacao_id) or "").strip()
        if not emb:
            return {"ok": False, "erro": "a chave não aponta embarcação"}
        c.execute("""CREATE TABLE IF NOT EXISTS tokens_ingestao (
                        embarcacao_id TEXT PRIMARY KEY, token TEXT NOT NULL, criado_em TEXT NOT NULL)""")
        reg = c.execute("SELECT token FROM tokens_ingestao WHERE embarcacao_id=?", (emb,)).fetchone()
        if reg and reg["token"]:
            return {"ok": True, "embarcacao_id": emb, "token": reg["token"], "novo": False}
        token = secrets.token_urlsafe(32)
        c.execute("INSERT OR REPLACE INTO tokens_ingestao (embarcacao_id,token,criado_em) VALUES (?,?,?)",
                  (emb, token, em_iso()))
        return {"ok": True, "embarcacao_id": emb, "token": token, "novo": True}


def rotacionar_token_de_ingestao(embarcacao_id: str) -> dict:
    """075 D15/RN-37 — ROTACIONA o token de ingestão da EMBARCAÇÃO.

    Ordem do dono (29/12/2026): *"incluir rotação do token da bancada, porque quem baixa o instalador leva
    essa credencial"*. O registro `tokens_ingestao` é POR EMBARCAÇÃO e o token é o MESMO para sempre
    (`token_de_ingestao_da_chave`); aqui ele é **SUBSTITUÍDO** por um novo — e as duas pontas (quem entrega
    e quem aceita) o retomam **pela chave**, no próximo boot ou no 401 da entrega. É o que faz o token que
    viajou dentro do instalador **parar de valer**.

    O VALOR do token não entra em log, auditoria nem resposta: quem chama recebe só o nome da embarcação.
    """
    emb = str(embarcacao_id or "").strip()
    if not emb:
        return {"ok": False, "erro": "informe a embarcação"}
    with conexao() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS tokens_ingestao (
                        embarcacao_id TEXT PRIMARY KEY, token TEXT NOT NULL, criado_em TEXT NOT NULL)""")
        c.execute("INSERT OR REPLACE INTO tokens_ingestao (embarcacao_id,token,criado_em) VALUES (?,?,?)",
                  (emb, secrets.token_urlsafe(32), em_iso()))
    # Fecha o registro para que NINGUÉM continue aceitando o token antigo desta embarcação.
    return {"ok": True, "embarcacao_id": emb, "rotacionado_em": em_iso()}


def _emb_da_licenca_agora() -> str:
    """O nome/identificador da embarcação DESTA licença (regra única: `ferramentas.embarcacao_da_licenca`)."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from ferramentas import embarcacao_da_licenca

        return str(embarcacao_da_licenca() or "").strip()
    except Exception:  # noqa: BLE001
        return str(os.environ.get("LECSOR_EMBARCACAO") or "").strip()


def _criar_tabela_recusas(c) -> None:
    c.execute("""CREATE TABLE IF NOT EXISTS entregas_recusadas (
                    embarcacao_apresentada TEXT NOT NULL, embarcacao_da_licenca TEXT NOT NULL,
                    motivo TEXT NOT NULL, quando TEXT NOT NULL)""")
    # F15/RN-66 (dono, 30/12/2026 11:43 — *"recusa repetida vira alerta nomeado com a ação que resolve"*):
    # a contagem vive em tabela propria, para o painel dizer QUANTAS recusas e DESDE QUANDO sem varrer o
    # historico a cada tela. A tabela das ultimas 20 linhas continua sendo o detalhe.
    c.execute("""CREATE TABLE IF NOT EXISTS recusas_contagem (
                    embarcacao_apresentada TEXT PRIMARY KEY, embarcacao_da_licenca TEXT NOT NULL,
                    motivo TEXT NOT NULL, n INTEGER NOT NULL, desde TEXT NOT NULL, ultima TEXT NOT NULL)""")


def alerta_de_entrega() -> dict:
    """F15/RN-66 — a recusa REPETIDA vira ALERTA NOMEADO, com a causa e a ação que resolve.

    Dono (30/12/2026 11:43): *"terra e central declaram descasamento com causa e caminho de cura na tela, sem
    laço silencioso de recusa a cada 10 segundos: recusa repetida vira alerta nomeado com a ação que
    resolve."* Nada de valor de token: só nomes, número de recusas, a causa e o que fazer.
    """
    try:
        with conexao() as c:
            _criar_tabela_recusas(c)
            l = c.execute("SELECT * FROM recusas_contagem ORDER BY ultima DESC LIMIT 1").fetchone()
        if not l:
            return {}
        d = dict(l)
        apresentada = str(d.get("embarcacao_apresentada") or "").strip()
        da_licenca = str(d.get("embarcacao_da_licenca") or "").strip()
        motivo = str(d.get("motivo") or "")
        descasa = bool(apresentada) and apresentada != da_licenca
        if "retomando" in motivo or "outra embarcacao" in motivo or "outra embarcação" in motivo:
            nome = "BORDO COM TOKEN RECUSADO"
            acao = ("a instalação do bordo retoma o token pela chave sozinha, na próxima entrega; se a recusa "
                    "repetir, o app dessa máquina é anterior à retomada — instale o instalador novo (0.104.0 "
                    "ou mais) nela e a entrega volta")
        elif "sem token" in motivo or not motivo:
            nome = "BORDO SEM TOKEN VÁLIDO"
            acao = ("troque a chave na tela do terra: a ativação emite o token desta embarcação e o bordo "
                    "passa a entregar")
        else:
            nome = "BORDO RECUSADO NO TERRA"
            acao = ("confira, na tela do terra, a embarcação da chave e a versão do app do bordo; a entrega "
                    "volta quando o token do bordo for o desta embarcação")
        return {"nome": nome, "causa": motivo, "acao": acao, "recusas": int(d.get("n") or 0),
                "desde": d.get("desde") or "", "ultima": d.get("ultima") or "",
                "apresentada": apresentada, "da_licenca": da_licenca, "descasa": descasa}
    except Exception:  # noqa: BLE001
        return {}


def registrar_recusa_de_entrega(embarcacao_do_bordo: str, motivo: str) -> dict:
    """075 D15/RN-39 — registra a entrega que o terra RECUSOU, com o NOME das duas embarcações.

    Dono (29/12/2026): *"as telas nomeiam o descasamento"*. Sem isto o painel do terra ficava só em
    "BORDO NUNCA VISTO / nenhuma entrega chegou" mesmo com o bordo entregando e levando 401 — a entrega
    **chegou** e foi recusada, e é isto que a tela passa a dizer. Nada de valor de token aqui: só nomes.
    """
    emb = str(embarcacao_do_bordo or "").strip()
    da_licenca = _emb_da_licenca_agora()
    when = em_iso()
    try:
        with conexao() as c:
            _criar_tabela_recusas(c)
            c.execute("INSERT INTO entregas_recusadas (embarcacao_apresentada,embarcacao_da_licenca,motivo,quando)"
                      " VALUES (?,?,?,?)", (emb, da_licenca, str(motivo or ""), when))
            c.execute("DELETE FROM entregas_recusadas WHERE rowid NOT IN "
                      "(SELECT rowid FROM entregas_recusadas ORDER BY quando DESC LIMIT 20)")
            # F15/RN-66: a contagem agregada da recusa (o detalhe sao as 20 linhas acima).
            antiga = c.execute("SELECT * FROM recusas_contagem WHERE embarcacao_apresentada=?",
                               (emb,)).fetchone()
            if antiga:
                d_ant = dict(antiga)
                c.execute("UPDATE recusas_contagem SET embarcacao_da_licenca=?, motivo=?, n=?, ultima=? "
                          "WHERE embarcacao_apresentada=?",
                          (da_licenca, str(motivo or ""), int(d_ant.get("n") or 0) + 1, when, emb))
            else:
                c.execute("INSERT INTO recusas_contagem (embarcacao_apresentada,embarcacao_da_licenca,"
                          "motivo,n,desde,ultima) VALUES (?,?,?,?,?,?)",
                          (emb, da_licenca, str(motivo or ""), 1, when, when))
        # A recusa também deixa rastro na auditoria (sem valor de token).
        auditar(None, "entrega_recusada", f"{emb or '(sem nome)'} -> licenca {da_licenca or '(sem embarcacao)'}",
                "")
        return {"ok": True, "apresentada": emb, "da_licenca": da_licenca, "quando": when}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "motivo": f"{type(e).__name__}: {e}"}


def ultima_recusa_de_entrega() -> dict:
    """A última entrega RECUSADA nesta instalação (apresentada x licença) — o que o painel nomeia."""
    try:
        with conexao() as c:
            _criar_tabela_recusas(c)
            l = c.execute("SELECT * FROM entregas_recusadas ORDER BY quando DESC LIMIT 1").fetchone()
            n = c.execute("SELECT COUNT(*) AS n FROM entregas_recusadas").fetchone()
        if not l:
            return {}
        d = dict(l)
        # F15/RN-66: o painel nomeia a recusa COM o caminho de cura e a contagem da recusa repetida.
        _al = alerta_de_entrega()
        return {"apresentada": d["embarcacao_apresentada"], "da_licenca": d["embarcacao_da_licenca"],
                "motivo": d["motivo"], "quando": d["quando"], "total": int((n or {})["n"] if n else 0),
                "acao": str(_al.get("acao") or ""), "alerta": str(_al.get("nome") or ""),
                "recusas": int(_al.get("recusas") or 0), "desde": str(_al.get("desde") or ""),
                "descasa": bool(d["embarcacao_apresentada"]) and
                           d["embarcacao_apresentada"] != d["embarcacao_da_licenca"]}
    except Exception:  # noqa: BLE001
        return {}


def token_do_registro_local() -> str:
    """075 D15/RN-40 — o token do REGISTRO desta instalação para a embarcação da licença (`""` se não há).

    Quando esta máquina É o diretório (é o caso do Servidor 2: quem entrega e quem aceita tiram o token da
    MESMA chave), o registro `tokens_ingestao` é a FONTE do token: aceitar o token do registro faz a
    **ROTAÇÃO valer já na próxima entrega**, sem esperar boot de ninguém. Quando não há registro (a
    instalação só tem a cópia, ou a licença não diz a embarcação), devolve `""` e quem chama mantém o
    token atual — nada muda por causa disto. **Nunca** devolve valor para log/tela.
    """
    emb = _emb_da_licenca_agora()
    if not emb:
        return ""
    try:
        with conexao() as c:
            l = c.execute("SELECT token FROM tokens_ingestao WHERE embarcacao_id=?", (emb,)).fetchone()
        return str((dict(l).get("token") if l else "") or "").strip()
    except Exception:  # noqa: BLE001  (sem tabela/registro: fica o token do ambiente)
        return ""


def base_do_lado_terra() -> str:
    """Endereco do lado terra declarado no ambiente — VAZIO quando ele e' esta propria maquina (D8).

    Mesma regra do metodo `_base_do_lado_terra` do Handler (que passa a chamar esta): sem isso o servidor
    encaminhava as proprias telas para si mesmo (`/admin/` respondia 502, medido 18/11/2026).
    """
    base = (os.environ.get("LECSOR_LADO_TERRA_API") or "").strip().rstrip("/")
    if not base:
        return ""
    try:
        from ferramentas import eh_esta_maquina
        if eh_esta_maquina(base):
            return ""
    except Exception:  # noqa: BLE001
        pass
    return base


def endereco_do_diretorio(lic: dict) -> str:
    """Para ONDE esta maquina FALA quando precisa do lado terra/diretorio (D8, 23/12/2026).

    Nao confundir com `licenca.endereco_do_terra()`: aquele e' o endereco GRAVADO nesta instalacao — na
    maquina do dono ficou o "8085 fantasma" — e usa-lo aqui mandava o pedido do token para uma porta onde
    ninguem escuta. A ordem e' a do resto do produto (RN-22): o DIRETORIO guardado e, sem ele, o lado
    terra que o ambiente declara.
    """
    alvo = str((lic or {}).get("diretorio") or "").strip().rstrip("/")
    return alvo or base_do_lado_terra()


def retomar_token_da_licenca(lic: dict | None = None) -> dict:
    """075 D15/RN-33+RN-21 — o token de ingestão DA EMBARCAÇÃO DESTA LICENÇA, retomado pela chave.

    UMA regra para os três caminhos: (a) o boot do TERRA (`retomar_o_terra_no_boot`), (b) o boot do BORDO
    (`curar_o_bordo_no_boot`) e (c) a entrega que leva 401 (`agente_de_ordens.enviar_saude`).

    De onde ele vem: do DIRETÓRIO — desta própria máquina quando ela É o diretório (é o caso do Servidor
    2: quem entrega e quem aceita tiram o token da MESMA chave), senão pedido ao diretório pela rede.
    **Nunca de outra embarcação**: o token que veio dentro do pacote foi descartado na leitura do
    ambiente (`ferramentas.token_pode_valer_aqui`, D15/RN-33) e o que se retoma é o da CHAVE.

    Devolve `{"token", "embarcacao_id", "fonte", "motivo"}`. O VALOR do token não vai para log, auditoria
    nem tela — só o nome da embarcação e de onde ele veio.
    """
    lic = lic if isinstance(lic, dict) else (licenca_modulo.ler() or {})
    chave = licenca_modulo.normalizar(lic.get("chave", "")) or ""
    emb = str(lic.get("embarcacao_id") or "").strip()
    if not chave:
        return {"token": "", "embarcacao_id": "", "fonte": "", "motivo": "sem licenca ativa nesta maquina"}
    alvo = endereco_do_diretorio(lic)
    fonte = ""
    try:
        eh_eu = False
        try:
            from ferramentas import eh_esta_maquina

            eh_eu = bool(alvo) and eh_esta_maquina(alvo)
        except Exception:  # noqa: BLE001
            eh_eu = False
        if alvo and not eh_eu:
            r = licenca_modulo.pedir_ao_terra("/api/diretorio/token",
                                              {"chave": chave, "embarcacao_id": emb},
                                              base=alvo)
            fonte = "diretorio"
        else:
            r = token_de_ingestao_da_chave(chave, emb)
            fonte = "local"
    except Exception as e:  # noqa: BLE001
        return {"token": "", "embarcacao_id": emb, "fonte": "", "motivo": f"{type(e).__name__}: {e}"}
    token = str((r or {}).get("token") or "").strip()
    emb = str((r or {}).get("embarcacao_id") or emb).strip()
    if not token:
        return {"token": "", "embarcacao_id": emb, "fonte": "",
                "motivo": str((r or {}).get("erro") or "o diretorio nao devolveu token")}
    os.environ["LECSOR_TOKEN_INGESTAO"] = token
    # F15/RN-64: o token retomado/ativado e' o UNICO que vale como credencial — fica marcado como
    # `retomado` no ambiente, para o proximo boot nao confundir com o que veio dentro do pacote.
    os.environ["LECSOR_TOKEN_ORIGEM"] = "retomado"
    if emb:
        os.environ["LECSOR_EMBARCACAO"] = emb
    try:
        import ferramentas as ferramentas_modulo

        ferramentas_modulo.gravar_ambiente({"LECSOR_TOKEN_INGESTAO": token, "LECSOR_EMBARCACAO": emb,
                                            "LECSOR_TOKEN_ORIGEM": "retomado"})
    except Exception as e:  # noqa: BLE001
        print("[api] aviso: token retomado nao gravado no ambiente:", type(e).__name__, e, flush=True)
    # Auditoria SEM o valor do token: so' a embarcacao e a fonte.
    auditar(None, "token_de_ingestao_retomado", f"{emb} (fonte: {fonte})", "127.0.0.1")
    return {"token": token, "embarcacao_id": emb, "fonte": fonte, "motivo": ""}


def curar_o_bordo_no_boot() -> None:
    """073 D9/RN-25 — a instalacao do BORDO JA' ATIVADA com endereco que NAO ESCUTA se cura no boot.

    Espelho do `retomar_o_terra_no_boot()` para o outro lado da entrega. Medido no notebook do dono
    (23/12/2026 11:11): bordo v0.86.1, mesma chave, `terra_id servidor-2`, mas `licenca.json.endereco` e
    `terra_cache_endereco` presos em `http://10.10.100.63:8085` — com o terra de pe' em `:8765` e o
    diretorio respondendo 200 do proprio notebook. Todas as entregas morriam em `WinError 10061`.

    Aqui nao se inventa endereco: o endereco guardado e' MEDIDO (`escuta_no_endereco`), e so' quando
    ninguem atende ali e' que o DIRETORIO e' perguntado de novo (`licenca.curar_endereco_do_terra`, que
    confere a identidade e regrava `endereco` + `terra_cache_endereco`). Best-effort, em segundo plano.
    """
    try:
        if sou_o_lado_terra():
            return                       # o lado terra tem a cura dele (retomar_o_terra_no_boot)
        lic = licenca_modulo.ler() or {}
        # D15/RN-33 (29/12/2026): o BORDO que ficou SEM token — porque o do pacote era de OUTRA
        # embarcacao e foi descartado — retoma o token da PROPRIA licenca aqui, no boot. Sem isto a
        # instalacao migrada entregava com o token do pacote e levava 401 no terra.
        # D15/RN-40: a ROTACAO chega por OUTRO caminho — o terra que tem o registro aceita o token do
        # registro e a entrega leva 401; o 401 entao RETOMA o token pela chave (D15/RN-34). Aqui so' entra
        # o caso da instalacao SEM token (nao se reescreve um token que existe: nada derruba a operacao).
        # F15/RN-64: o token que veio do PACOTE (origem `pacote`) nao vale como credencial — a instalacao
        # retoma o da chave NO BOOT, em vez de esperar a primeira entrega levar 401 no terra.
        if (not (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip()) \
                or (os.environ.get("LECSOR_TOKEN_ORIGEM") or "").strip().lower() == "pacote":
            try:
                r = retomar_token_da_licenca(lic)
                if r.get("token"):
                    print(f"[api] bordo: token de ingestao retomado pela chave "
                          f"({r.get('embarcacao_id')}, fonte {r.get('fonte')})", flush=True)
                else:
                    print(f"[api] bordo: token de ingestao nao retomado ({r.get('motivo')})", flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"[api] aviso: retomada do token no bordo ({type(e).__name__}: {e})", flush=True)
        if not str(lic.get("chave") or "").strip() or not str(lic.get("diretorio") or "").strip():
            return                       # sem chave/diretorio nao ha' de onde resolver — nada a fazer
        aqui = str(lic.get("terra_cache_endereco") or lic.get("endereco") or "").strip()
        if not aqui:
            return
        atende, detalhe = escuta_no_endereco(aqui)
        if atende:
            return                       # o endereco guardado responde: nada a curar
        curado = licenca_modulo.curar_endereco_do_terra("cura no boot (bordo): endereco guardado sem escuta")
        novo = str((curado or {}).get("endereco") or "").strip()
        auditar(None, "endereco_do_bordo_curado_no_boot",
                f"{aqui} -> {novo or 'sem endereco novo'}", detalhe)
        print(f"[api] bordo: endereco guardado {aqui} nao escutava ({detalhe}); "
              f"diretorio aponta {novo or 'nada'}", flush=True)
    except Exception as e:  # noqa: BLE001
        print(f"[api] aviso: cura do endereco do bordo no boot ({type(e).__name__}: {e})", flush=True)


def _anel_da_saude_do_terra_em_loop() -> None:
    """D13/RN-29(c) (dono, 23/12/2026 — "disco não medido"): o ANEL local da saúde só era escrito pelo
    AGENTE DO BORDO; numa instalação com papel TERRA ele ficava vazio e a própria tela do terra dizia
    "não medido" / "sem série" (o `/api/bordo/serie` respondia "o anel local desta maquina ainda nao tem
    ponto nenhum de saude"). Aqui a instalação do terra mede a si mesma — a MESMA função do bordo — e
    guarda o ponto no mesmo anel. Falhar aqui não derruba nada.
    """
    while True:
        try:
            import saude_do_bordo
            r = saude_do_bordo.retrato()
            if not (r.get("nao_medido") or {}).get("retrato"):
                saude_do_bordo.registrar_historico(r)
        except Exception as e:  # noqa: BLE001
            print(f"[api] aviso: nao guardei o ponto da saude desta instalacao ({type(e).__name__}: {e})",
                  flush=True)
        time.sleep(60.0)


def retomar_o_terra_no_boot() -> None:
    """073 D8 — a instalacao do TERRA JA' ATIVADA se cura no boot (RN-20/RN-21/RN-22).

    Por que existe: a ativacao provisiona o token e anuncia, mas quem ativou numa versao anterior (ou com
    o lado terra fora do ar) ficava com a licenca guardada e SEM token, e nada reparava depois —
    `_assentar_no_terra` so' roda na ativacao. Medido no PC do terra do dono (23/12/2026): licenca ativa,
    `sou_o_lado_terra=false`, `de_pe=false` e "falta token de ingestao", com o endereco guardado
    (`10.10.100.63:8085`) numa porta onde ninguem escuta. Ninguem digita nada: o boot faz tres coisas,
    so' quando ESTA maquina e' o lado terra e ha' chave ativa:

      1. o TOKEN que falta e' tirado da chave (aqui, quando eu sou o diretorio; senao pedido ao lado
         terra) e gravado no ambiente da instalacao — o proximo boot ja' le' de la';
      2. o ENDERECO guardado que nao e' onde esta maquina escuta (porta fantasma) e' corrigido;
      3. o proprio endereco e' testado (TCP + `/api/saude`) ANTES de anunciar, e o anuncio e' registrado
         (local, quando eu sou o diretorio; pela rede ao lado terra nos outros casos).

    Best-effort: nada aqui derruba o boot, e cada passo deixa rastro na auditoria.
    """
    if not sou_o_lado_terra():
        return
    try:
        lic = licenca_modulo.ler() or {}
    except Exception:  # noqa: BLE001
        lic = {}
    chave = licenca_modulo.normalizar(lic.get("chave", "")) or ""
    if not chave:
        return                                   # sem licenca ativa nao ha' o que retomar
    emb = str(lic.get("embarcacao_id") or "").strip()
    base = base_do_lado_terra()
    # Para quem FALAR: o DIRETORIO guardado — nunca o `endereco` gravado desta instalacao (foi o
    # "8085 fantasma" que fez o pedido do token ir para o vazio e a instalacao ficar "faltando token").
    alvo = endereco_do_diretorio(lic)

    # 1) o token de ingestao: o que faltou na ativacao — ou o que foi DESCARTADO por ser de OUTRA
    #    embarcacao (D15/RN-33) — entra agora, tirado da CHAVE. Mesma regra do bordo e da entrega.
    #    D15/RN-40 (dono, 29/12/2026 — *"incluir rotação do token da bancada"*): a ROTACAO nao exige
    #    re-escrita no boot — quem TEM o registro (esta maquina, quando ela e' o diretorio) ja' aceita o
    #    token do REGISTRO a cada entrega (`_token_do_bordo`), e quem so' tem a copia leva 401 e RETOMA
    #    pela chave (D15/RN-34). Aqui so' entra o caso da instalacao SEM token.
    try:
        # F15/RN-64: o token que veio do PACOTE (origem `pacote`) nao vale como credencial — a instalacao
        # retoma o da chave NO BOOT, em vez de esperar a primeira entrega levar 401 no terra.
        if (not (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip()) \
                or (os.environ.get("LECSOR_TOKEN_ORIGEM") or "").strip().lower() == "pacote":
            r = retomar_token_da_licenca(lic)
            if not r.get("token"):
                print(f"[api] aviso: token de ingestao nao retomado no boot ({r.get('motivo')})", flush=True)
    except Exception as e:  # noqa: BLE001
        print(f"[api] aviso: retomada do token no boot ({type(e).__name__}: {e})", flush=True)

    # 2) o endereco guardado tem de ser ONDE ESTA MAQUINA ESCUTA (nada de "8085 fantasma")
    try:
        onde = endereco_anunciavel()
    except Exception:  # noqa: BLE001
        onde = ""
    if onde and str(lic.get("endereco") or "").strip().rstrip("/") != onde:
        try:
            licenca_modulo.gravar({**lic, "endereco": onde, "conferida_em": em_iso()})
            auditar(None, "endereco_do_terra_corrigido_no_boot",
                    f"{lic.get('endereco') or '(vazio)'} -> {onde}", "127.0.0.1")
        except Exception as e:  # noqa: BLE001
            print("[api] aviso: correcao do endereco no boot:", type(e).__name__, e, flush=True)

    # 3) medir a escuta e ANUNCIAR (nunca anunciar onde nada escuta)
    try:
        atende, detalhe = escuta_no_endereco(onde) if onde else (False, "sem endereço medido")
        if atende and alvo and alvo != onde:
            # o DIRETORIO e' outra maquina: o anuncio sai pela rede, para ELE (nao para o endereco
            # gravado desta instalacao)
            r = licenca_modulo.pedir_ao_terra("/api/diretorio/anunciar",
                                              {"terra_id": lic.get("terra_id", ""), "chave": chave,
                                               "endereco": onde, "maquina": licenca_modulo.maquina()},
                                              base=alvo)
            levantou = bool((r or {}).get("ok"))
        elif atende:
            with conexao() as c:
                r = terras_modulo.anunciar(c, lic.get("terra_id", ""), "", onde, False, em_iso(), chave,
                                           licenca_modulo.maquina())
            levantou = bool((r or {}).get("ok"))
        else:
            r, levantou = {"motivo": f"nada escuta em {onde} ({detalhe})"}, False
        auditar(None, "terra_anunciou_endereco_no_boot" if levantou else "terra_anuncio_pendente_no_boot",
                f"{lic.get('terra_id','')} {onde or '(sem endereço)'} "
                f"{(r or {}).get('erro') or (r or {}).get('motivo') or ''}", "127.0.0.1")
    except Exception as e:  # noqa: BLE001
        print(f"[api] aviso: anuncio no boot ({type(e).__name__}: {e})", flush=True)


# A IMAGEM DO PRODUTO (rodada 048, dono 10/12/2026: a foto da embarcacao e a logo da empresa). O tipo
# sai da ASSINATURA do arquivo — o que o navegador diz no `Content-Type` nao vale nada (qualquer um
# escreve "image/png" num .exe). Lista fechada: o resto e' recusado com a lista na mensagem.
IMG_TIPOS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
IMG_TETO = 4 * 1024 * 1024            # 4 MB por imagem: e' logo/foto de cartao, nao arquivo de video


def sem_blob(linha) -> dict:
    """A linha de `embarcacoes`/`clientes` SEM os BLOBs da imagem (rodada 048).

    `foto`/`logo` sao BLOB e `json.dumps` NAO aceita bytes: toda rota que devolva a linha inteira
    (`SELECT *`) tem que passar por aqui, senao o `GET` morre com "Object of type bytes is not JSON
    serializable" — foi o que aconteceu com `/api/embarcacoes` no primeiro teste da rodada. No lugar do
    BLOB fica o SINAL que a tela usa (`tem_foto`/`tem_logo`); os bytes saem so' pela rota da imagem.
    """
    d = dict(linha)
    for col, sinal in (("foto", "tem_foto"), ("logo", "tem_logo")):
        if col in d:
            d[sinal] = bool(d.pop(col))
    return d


def tipo_da_imagem(dados: bytes) -> str:
    """O Content-Type MEDIDO na assinatura dos primeiros bytes ("" = nao e' imagem aceita)."""
    if dados[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if dados[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if dados[:4] == b"RIFF" and dados[8:12] == b"WEBP":
        return "image/webp"
    return ""


def auditar(usuario, acao: str, alvo: str, ip: str = "") -> None:
    with conexao() as c:
        c.execute("INSERT INTO auditoria_acesso (usuario_id,email,acao,alvo,ip) VALUES (?,?,?,?,?)",
                  (usuario["id"] if usuario else None, usuario["email"] if usuario else "", acao, alvo, ip))


def licenca_bloqueio(embarcacao_id: str) -> str:
    """Motivo pelo qual a captura desta embarcacao esta' BLOQUEADA pela licenca ("" = liberada).

    Regra do dono (19/11/2026): sem internet o bordo MANTE'M TUDO NORMALMENTE — o corte acontece por
    VENCIMENTO ou REVOGACAO, nunca por falta de rede. Instalacao ANTIGA, sem nenhuma licenca no banco
    para aquela embarcacao, continua liberada: a licenca e' ADICIONAL, nada e' apagado.
    """
    emb = str(embarcacao_id or "").strip()
    if not emb:
        return ""
    try:
        with conexao() as c:
            linhas = c.execute("SELECT * FROM licencas WHERE embarcacao_id=?", (emb,)).fetchall()
    except Exception:  # noqa: BLE001  (banco antigo, sem a tabela: nao bloqueia nada)
        return ""
    if not linhas:
        return ""
    for linha in linhas:
        st = licenca_modulo.estado(linha["validade_tipo"], linha["validade_em"],
                                   linha["status"], linha["motivo"])
        if not st["bloqueada"]:
            return ""
    return licenca_modulo.estado(linhas[0]["validade_tipo"], linhas[0]["validade_em"],
                                 linhas[0]["status"], linhas[0]["motivo"])["texto"]


def parar_por_licenca(origem: str = "127.0.0.1") -> list:
    """Licenca vencida/revogada: PARA DE TRANSMITIR (desliga as cameras que ESTAO no ar) e conta o que fez.

    Para TODA camera habilitada desta maquina (a regra do dono e' "revogar corta na hora") e devolve quais
    foram. Quem chama e' `conferir_licenca_do_terra`, e so' na TRANSICAO (liberada -> bloqueada): repetir a
    parada a cada ciclo nao muda o estado do barco e suja a trilha — a J10 do smoke mediu 8 linhas
    `captura_parada_por_licenca` iguais em ~40 s, em 23/11/2026.
    """
    try:
        with conexao() as c:
            ligadas = [x["id"] for x in c.execute("SELECT id FROM cameras WHERE ativo=1")]
    except Exception:  # noqa: BLE001
        return []
    paradas = []
    for cam in ligadas:
        try:
            if not (ing_desligar_camera(cam) or {}).get("erro"):
                paradas.append(cam)
        except Exception:  # noqa: BLE001
            continue
    if paradas:
        auditar(None, "captura_parada_por_licenca", ", ".join(paradas), origem)
    return paradas


def conferir_licenca_do_terra(origem: str = "127.0.0.1") -> dict:
    """O que ESTA maquina tem guardado — e, com rede, o que o LADO TERRA diz agora.

    E' o miolo da rota local `GET /api/licenca`, e existe como funcao de modulo de proposito (J10 do
    smoke, 23/11/2026): quem PRECISA disso e' o laco de captura (`agente_de_ordens.uma_rodada`), que
    pergunta de tempos em tempos sem ninguem abrir a tela. Se a resposta for "caiu", a transmissao PARA
    aqui — corte visivel, nunca mudo.

    Sem rede nada muda: "mantém tudo normalmente" (o corte e' por vencimento/revogacao, nao por falta
    de rede) — por isso a falta de resposta vira `nota`, nunca desligamento.
    """
    r = licenca_modulo.resumo()
    ja_estava_bloqueada = bool(r.get("bloqueada"))
    if r.get("tem"):
        resp = licenca_modulo.pedir_ao_terra("/api/licenca/validar",
                                             {"chave": r["chave"], "maquina": licenca_modulo.maquina(),
                                              "terra_esperado": r.get("terra_id", "")},
                                             segundos=8)
        nova = dict(resp.get("licenca") or {}) if isinstance(resp.get("licenca"), dict) else {}
        # 070 T008: quem respondeu e' mesmo o terra que a chave espera? Se nao, recusa explicita
        # e auditada, sem adotar nada do que veio (o bordo A nao vira cliente do terra B).
        conferencia = licenca_modulo.conferir_terra_esperado(
            r.get("terra_id", ""), nova.get("terra_id") or resp.get("terra_id", ""))
        if nova and not conferencia["ok"]:
            with conexao() as c:
                terras_modulo.registrar_evento(
                    c, "recusa_identidade_bordo", conferencia["respondido"],
                    r.get("embarcacao_id", ""),
                    f"chave espera {conferencia['esperado']}", em_iso())
            auditar(None, "recusa_identidade_bordo",
                    f"{r.get('embarcacao_id','')} espera {conferencia['esperado']}, "
                    f"respondeu {conferencia['respondido']}", origem)
            r["nota"] = "recusei o lado terra: identidade diferente da que a chave espera"
            r["recusa_identidade"] = conferencia
            nova = {}
        if nova:
            guardado = licenca_modulo.ler()
            for campo in ("validade_tipo", "validade_em", "status", "motivo",
                          "embarcacao_id", "embarcacao_nome", "cliente_id", "cliente_nome"):
                if str(nova.get(campo, "")).strip() or campo in ("validade_em", "motivo"):
                    guardado[campo] = nova.get(campo, guardado.get(campo, ""))
            guardado["conferida_em"] = em_iso()
            licenca_modulo.gravar(guardado)
            r = licenca_modulo.resumo()
            r["conferida_em"] = guardado["conferida_em"]
        else:
            r["sem_rede"] = bool(resp.get("sem_rede"))
            r["nota"] = ("sem falar com o lado terra agora — a captura segue normal (quem corta é "
                         "vencimento ou revogação, não a falta de rede)"
                         if resp.get("sem_rede") else (resp.get("motivo") or "não conferi agora"))
        if r.get("bloqueada") and not ja_estava_bloqueada:
            # TRANSICAO (liberada -> bloqueada): e' agora que a captura tem de parar — uma vez, com a
            # trilha registrando o corte. Nas conferencias seguintes o estado ja' e' este: nao ha o que
            # cortar de novo e nao se escreve outra linha igual.
            r["paradas"] = parar_por_licenca(origem)
        elif r.get("bloqueada"):
            r["paradas"] = []
    # 075 F8/RN-45 (dono, 29/12/2026 — "nome e identidade desta máquina, não o que veio dentro da chave"):
    # o `terra_id` do payload da CHAVE não é a identidade DESTA instalação — na tela do dono ele aparecia
    # como "Este terra: vps-principal" numa máquina `servidor-2` (medido no aceite da 0.97.0). A identidade
    # desenhada passa a ser a desta máquina; o valor da chave fica declarado à parte, e a divergência é
    # NOMEADA (RN-43: declarar, nunca ignorar).
    r["terra_id_da_chave"] = str(r.get("terra_id") or "")
    r["terra_id"] = licenca_modulo.maquina() or r["terra_id_da_chave"]
    r["divergencia_da_chave"] = bool(r["terra_id_da_chave"]) and r["terra_id_da_chave"] != r["terra_id"]
    return r


def token_da_embarcacao(chave: str, embarcacao_id: str) -> tuple[str, dict]:
    """070 correcao 21/12/2026: o que o admin mostra/digita e' a chave CURTA (16).
    Identidade (empresa/embarcacao/terra/endereco) resolve no servidor/diretorio,
    nunca codificada na chave digitada."""
    with conexao() as c:
        terra = terras_modulo.terra_da_embarcacao(c, embarcacao_id)
    return licenca_modulo.normalizar(chave), (terra or {})


def licenca_do_terra(dados: dict, contar: bool = True,
                     deferir_uso: bool = False) -> tuple[int, dict]:
    """(codigo, corpo) do LADO TERRA para ativar/validar uma chave de licenca.

    `contar=True` e' a ATIVACAO (a maquina passa a constar no uso da licenca); `contar=False` e' a
    REVALIDACAO periodica do bordo (nao soma maquina nova so' por perguntar de novo).

    Sem sessao e sem token de ingestao, de proposito: quem esta' ativando um PC de captura recem
    instalado nao tem usuario nem token ainda — a CHAVE e' a credencial (~2^81 de espaco, e chave
    invalida responde igual a chave inexistente, sem revelar se existe).
    """
    chave = licenca_modulo.normalizar(dados.get("chave", ""))
    if not chave:
        return 422, {"erro": "chave incompleta", "formato": "XXXX-XXXX-XXXX-XXXX",
                     "dica": "são 16 caracteres em 4 grupos — confira se copiou tudo"}
    nome_maquina = re.sub(r"[^a-zA-Z0-9_.\-]", "-", str(dados.get("maquina") or "").strip())[:80]
    with conexao() as c:
        terras_modulo.garantir_schema(c)
        linha = c.execute(
            "SELECT * FROM licencas WHERE chave_hash=? OR (chave<>'' AND chave=?)",
            (licenca_modulo.hash_chave(chave), chave)).fetchone()
    if not linha:
        auditar(None, "licenca_recusada", f"pegada {licenca_modulo.pegada(chave)}", "")
        return 404, {"erro": "chave não encontrada",
                     "dica": "confira a chave com quem gerou; ela vale para uma embarcação específica"}
    st = licenca_modulo.estado(linha["validade_tipo"], linha["validade_em"], linha["status"], linha["motivo"])
    licenca = {"chave": chave, "id": linha["id"], "embarcacao_id": linha["embarcacao_id"],
               "validade_tipo": linha["validade_tipo"], "validade_em": linha["validade_em"],
               "status": linha["status"], "motivo": linha["motivo"],
               "maquinas_max": int(linha["maquinas_max"] or 1), **{k: st[k] for k in ("estado", "bloqueada", "texto")}}
    if st.get("bloqueada"):
        return 403, {"ok": False, "erro": "licença não libera esta captura", "licenca": licenca}
    # 070 T007: CONFERENCIA DO LADO TERRA. Esta instalacao sabe quem ela e' (LECSOR_TERRA_ID,
    # gravado na bancada); token de embarcacao amarrada a OUTRO terra e' recusado aqui, com
    # auditoria — o bordo A nunca adota o terra B, mesmo apontado manualmente para ele.
    with conexao() as c:
        terra_da_emb = terras_modulo.terra_da_embarcacao(c, linha["embarcacao_id"])
    terra_esperado = str((terra_da_emb or {}).get("id") or "")
    licenca["terra_id"] = terra_esperado
    eu_sou = (os.environ.get("LECSOR_TERRA_ID") or "").strip()
    apresentado = str(dados.get("terra_esperado") or "").strip()
    if (eu_sou and terra_esperado and eu_sou != terra_esperado) or (
            apresentado and terra_esperado and apresentado != terra_esperado):
        with conexao() as c:
            terras_modulo.registrar_evento(
                c, "recusa_identidade_terra", eu_sou or apresentado,
                linha["embarcacao_id"],
                f"token espera terra {terra_esperado}; esta instalacao e {eu_sou or '?'}", em_iso())
        auditar(None, "recusa_identidade_terra",
                f"{linha['embarcacao_id']} espera {terra_esperado}, aqui e {eu_sou or '?'}", "")
        return 403, {"ok": False, "erro": "esta embarcação não pertence a este lado terra",
                     "terra_id": eu_sou, "licenca": licenca}
    with conexao() as c:
        emb = c.execute("""SELECT e.id, e.nome, e.cliente_id, c.nome AS cliente_nome
                           FROM embarcacoes e LEFT JOIN clientes c ON c.id = e.cliente_id
                           WHERE e.id=?""", (linha["embarcacao_id"],)).fetchone()
        usadas = [r["maquina"] for r in c.execute("SELECT maquina FROM licenca_usos WHERE licenca_id=?",
                                                  (linha["id"],)).fetchall()]
        # D15/F12 (dono, 30/12/2026 09:50): a ATIVAÇÃO que vai ser ASSENTADA (lado terra) conta o uso
        # DEPOIS de a identidade passar — a recusa não pode deixar resíduo na chave nova (medido: a troca
        # recusada já tinha somado uso). `deferir_uso=True` adia o registro para `_assentar_no_terra`.
        if nome_maquina and (contar or nome_maquina in usadas) and not deferir_uso:
            c.execute("""INSERT INTO licenca_usos (licenca_id,maquina) VALUES (?,?)
                         ON CONFLICT(licenca_id,maquina) DO UPDATE SET ultimo_em=datetime('now')""",
                      (linha["id"], nome_maquina))
        # 073 D3 (dono, 22/12/2026, verbatim: "a licença é da embarcação, não por computador. Bordo e terra são
        # pontas do mesmo sistema e a mesma chave pareia todos os equipamentos daquela embarcação com o mesmo
        # terra"): NAO existe porta de computadores na ativacao — aqui morava o `409 "esta licença já está no
        # limite de computadores"`. `licenca_usos` continua sendo o REGISTRO de quem usa a chave (o admin ve os
        # PCs), nao um teto. A protecao e' por IDENTIDADE, acima.
        c.execute("UPDATE licencas SET ultimo_uso_em=? WHERE id=?", (em_iso(), linha["id"]))
    licenca.update({"endereco": str((terra_da_emb or {}).get("endereco") or ""),
                    "diretorio": (os.environ.get("LECSOR_DIRETORIO_URL")
                                  or os.environ.get("LECSOR_LADO_TERRA_API") or "").strip().rstrip("/"),
                    "embarcacao_nome": (emb["nome"] if emb else ""),
                    "cliente_id": (emb["cliente_id"] if emb else ""),
                    "cliente_nome": (emb["cliente_nome"] if emb else "") or "",
                    "maquinas": len(set(usadas) | ({nome_maquina} if nome_maquina else set()))})
    return 200, {"ok": True, "licenca": licenca}


def registrar_uso(licenca_id: str, maquina: str) -> None:
    """D15/F12: o uso da chave é registrado na ATIVAÇÃO ACEITA (uma porta só, e depois da identidade).

    `licenca_usos` continua sendo o REGISTRO de quem usa a chave (o admin vê os PCs) — nunca um teto
    (073/D3). O que muda aqui é o MOMENTO: recusa de identidade não deixa uso na chave nova.
    """
    lic_id = str(licenca_id or "").strip()
    nome = re.sub(r"[^a-zA-Z0-9_.\-]", "-", str(maquina or "").strip())[:80]
    if not lic_id or not nome:
        return
    with conexao() as c:
        c.execute("""INSERT INTO licenca_usos (licenca_id,maquina) VALUES (?,?)
                     ON CONFLICT(licenca_id,maquina) DO UPDATE SET ultimo_em=datetime('now')""",
                  (lic_id, nome))


def pode_ver_embarcacao(usuario, embarcacao_id: str) -> bool:
    """A REGRA UNICA do acesso do cliente (dono, 19/11/2026: os quatro tipos).

    operador/admin veem tudo e operam; `observador` (Petrobras) ve tudo e NAO opera (as rotas de
    escrita checam PAPEL_ADMIN, nao esta funcao). Para o papel `cliente`:
      * com vinculo em `usuario_embarcacoes` -> EXATAMENTE as embarcacoes concedidas (tipos 1 e 2);
      * sem vinculo nenhum -> todas as embarcacoes do proprio `cliente_id` (tipo 3, o que ja' existia:
        instalacao antiga nao perde acesso).
    """
    if usuario is None or not embarcacao_id:
        return False
    if usuario["papel"] in PAPEIS_VE_TUDO:
        return True
    with conexao() as c:
        concedidas = [r["embarcacao_id"] for r in c.execute(
            "SELECT embarcacao_id FROM usuario_embarcacoes WHERE usuario_id=?", (usuario["id"],)).fetchall()]
        if concedidas:
            return embarcacao_id in concedidas
        emb = c.execute("SELECT cliente_id FROM embarcacoes WHERE id = ?", (embarcacao_id,)).fetchone()
    return bool(emb) and emb["cliente_id"] == usuario["cliente_id"]


def embarcacoes_do_parametro(qs: dict) -> list | None:
    """As embarcacoes pedidas na query, separadas por virgula (rodada 045, dono 09/12/2026).

    `None` = TODAS as que o usuario pode ver (sem o parametro, ou com `*`); uma LISTA = o subconjunto
    pedido. Ids de embarcacao sao `[a-z0-9-]` — nem a virgula nem o `*` existem neles, entao o
    separador e' seguro. Quem pede o seletor de embarcacoes e' o cliente (o de UMA, o de VARIAS, o de
    TODAS as de uma empresa): "precisa poder selecionar uma, mais de uma ou todas as embarcacoes".
    """
    bruto = (qs.get("embarcacao", [""])[0] or "").strip()
    if not bruto or bruto == "*":
        return None
    return [x for x in (p.strip() for p in bruto.split(",")) if x]


def endereco_do_terra(embarcacao_id: str = "") -> str:
    """O endereco do lado terra EFETIVO desta embarcacao (rodada 045, dono 09/12/2026: "preciso poder

    definir se o endereco vai ser por embarcacao ou por empresa"). Uma regra so':

        embarcacao -> empresa -> o padrao da instalacao ("" = a nossa VPS / o `ambiente.json`)

    E' o que faz as duas coisas conviverem: quem preenche so' a EMPRESA vale para todas as embarcacoes
    dela; a embarcacao que tiver o proprio endereco manda so' ali. Sem os dois, devolve "" e o bordo cai
    no endereco da instalacao — exatamente o comportamento de antes (nada muda para quem ja' existe).
    """
    if not embarcacao_id:
        return ""
    with conexao() as c:
        # 070: a LISTA manda. Terra pendente devolve "" (pendente explicito, nunca VPS silenciosa);
        # o terra_url legado so' vale para quem ainda nao foi migrado/vinculado.
        terra = terras_modulo.terra_da_embarcacao(c, embarcacao_id)
        if terra is not None:
            return str(terra.get("endereco") or "").strip().rstrip("/")
        linha = c.execute("""SELECT e.terra_url AS da_emb, cl.terra_url AS da_emp
                             FROM embarcacoes e LEFT JOIN clientes cl ON cl.id = e.cliente_id
                             WHERE e.id=?""", (embarcacao_id,)).fetchone()
    if not linha:
        return ""
    da_emb = str(linha["da_emb"] or "").strip().rstrip("/")
    da_emp = str(linha["da_emp"] or "").strip().rstrip("/")
    return da_emb or da_emp


def pode_ver_camera(usuario, camera: sqlite3.Row | None) -> bool:
    """Camera visivel = a embarcacao dela e' visivel (a regra esta em `pode_ver_embarcacao`).

    O papel `observador` (tipo 4, Petrobras — plano de 19/11/2026, Fase 4) tem DUAS condicoes: a
    embarcacao visivel **e** o TIPO da camera (radar de oleo ou FLIR, `pode_o_observador_ver`) — ele ve'
    os radares e as FLIR de todas as empresas, e mais nada.

    A REGRA DE TIPO MORA AQUI (rodada 054, correcao 3 — o dono, 10/12/2026: *"o observador so' pode ver
    radar de oleo e camera flir, mas esta' dando a opcao de camera normal tambem ... essa gravacao so'
    quem tem acesso e' o cliente"*). Antes ela vivia so' no `/api/cameras` (que LISTA) e no
    `/iniciar` (que PEDE): quem PEGA A CAMERA PELO ID (`/api/hd/catalogo?camera_id=`,
    `/api/hd/intervalo`, o player `/whep/<camera>` — o fluxo ao vivo!) passava por fora da checagem e
    entregava a camera comum ao observador. Uma regra, um lugar: quem pergunta "esta camera e' visivel
    para este usuario?" recebe a resposta completa.
    """
    if camera is None:
        return False
    try:
        papel = str(usuario["papel"]) if usuario is not None else ""
    except (KeyError, IndexError, TypeError):
        try:
            papel = str((usuario or {}).get("papel") or "")
        except Exception:  # noqa: BLE001
            papel = ""
    if papel == PAPEL_OBSERVADOR and not pode_o_observador_ver(camera):
        return False
    return pode_ver_embarcacao(usuario, camera["embarcacao_id"])


def pode_ver_trecho(usuario, pedido) -> bool:
    """A REGRA UNICA do ARQUIVO do trecho (feature 069, dono, 18/12/2026) — o arquivo tem UM dono.

    Vale em TODA rota que ENTREGA o arquivo (`/api/hd/baixar`, `/api/hd/tocar`, `/api/hd/intervalo`
    e o batimento): so' o dono do pedido ou quem opera (admin/operador/tecnico). Antes esta mesma
    regra vivia COPiada em tres pontos — assistir/tocar/baixar — e os outros dois pontos que servem
    arquivo (o intervalo e o batimento) nao a tinham; agora e' uma so', aqui.

    A LISTA tem regra propria e mais larga (`pedido_na_lista_do_usuario`): o dono olhou a tela e
    resumiu o Q1 em "cliente ve os pedidos da empresa dele; operador/admin veem tudo; observador so'
    os proprios" — mas o aceite dele pede "teste negativo de acesso direto ao trecho de outro
    usuario". Ler a lista do colega da mesma empresa e' uma coisa; levar o ARQUIVO dele e' outra.
    """
    if not usuario or not pedido:
        return False
    if usuario["papel"] in PAPEL_ADMIN or usuario["papel"] == "tecnico":
        return True
    return (pedido["usuario_email"] or "") == (usuario["email"] or "")


def _pode_reusar_pedido(usuario, pedido) -> bool:
    """O pedido que JA' existe pode ser reusado por quem esta' pedindo? (T009, 069)

    Parecido com `pode_ver_trecho`, mas TOLERANTE: os chamadores internos (o `intervalo_do_hd`, os testes)
    passam um `usuario` magro, nem sempre com `papel` — e um `KeyError` aqui derrubava o pedido inteiro
    (medido 18/12/2026, `tests/test-intervalo-continuo.py`). O que decide e' DE QUEM e' o pedido.
    """
    if not usuario or not pedido:
        return False
    try:
        email = usuario["email"] or ""
    except (KeyError, IndexError, TypeError):
        email = usuario.get("email", "") if isinstance(usuario, dict) else ""
    try:
        papel = usuario["papel"] or ""
    except (KeyError, IndexError, TypeError):
        papel = usuario.get("papel", "") if isinstance(usuario, dict) else ""
    if papel in PAPEL_ADMIN or papel == "tecnico":
        return True
    try:
        dono = pedido["usuario_email"] or ""
    except (KeyError, IndexError, TypeError):
        dono = pedido.get("usuario_email", "") if isinstance(pedido, dict) else ""
    return dono == email


def pedido_na_lista_do_usuario(usuario, pedido, empresa_do_pedido: str = "") -> bool:
    """Quem ve' o PEDIDO na LISTA (a tela "Gravado do HD") — a regra hibrida do Q1 (069, 18/12/2026).

    Dono, verbatim: "Cliente ve os pedidos da EMPRESA dele; operador/admin veem tudo; observador so'
    os PROPRIOS pedidos e so' radar de oleo/FLIR". O observador NAO ganha a lista dos outros nem
    quando a camera e' radar de oleo/FLIR: o que o TIPO da camera limita e' QUAL camera ele enxerga
    (`pode_o_observador_ver`), o que o dono limita aqui e' DE QUEM e' o pedido. Era exatamente este o
    defeito que abriu a 069: a tela dele listava os trechos pedidos por outros usuarios.
    """
    if not usuario or not pedido:
        return False
    # CACHE NAO ENTRA NA LISTA DE NINGUEM, NEM DO DONO (D6/069, aprovado 18/12/2026): a linha do vizinho e'
    # cache de sessao da tela "Gravado do HD". Fica aqui, na regra UNICA da lista, para valer em toda rota.
    if _origem_do_pedido(pedido) == "cache":
        return False
    email = (pedido["usuario_email"] or "")
    meu = email == (usuario["email"] or "")
    if usuario["papel"] in PAPEL_ADMIN or usuario["papel"] == "tecnico":
        return True
    if usuario["papel"] == PAPEL_OBSERVADOR:
        return meu
    if meu:
        return True
    return bool(empresa_do_pedido) and empresa_do_pedido == str(usuario["cliente_id"] or "")


def _pedidos_do_intervalo(chave: str) -> list[dict]:
    """Os PEDIDOS cujos trechos formam o intervalo `chave` (a lista que o ffmpeg usa, `<chave>.txt`).

    E' o unico jeito de saber de QUEM e' o intervalo: a `chave` e' um resumo do (camera, de, minutos)
    (`_intervalo_chave`), nunca do dono — e era por isso que a rota do GET servia o arquivo de
    qualquer camera para quem visse QUALQUER camera (medido no T004 de 18/12/2026). Sem `.txt` (ou sem
    pedido que case com os nomes), a lista volta vazia e quem nao opera nao recebe o arquivo.
    """
    lista = hd_dir() / "intervalos" / f"{chave}.txt"
    try:
        nomes = [Path(linha.split("'")[1]).name
                 for linha in lista.read_text(encoding="utf-8").splitlines() if "'" in linha]
    except OSError:
        return []
    if not nomes:
        return []
    with conexao() as c:
        marcas = ",".join("?" * len(nomes))
        return [dict(x) for x in c.execute(
            f"SELECT id,camera_id,usuario_email,estado,trecho FROM hd_pedidos "
            f"WHERE trecho IN ({marcas})", tuple(nomes)).fetchall()]


def tipo_da_camera(camera) -> str:
    """O TIPO da camera: `camera` | `radar` | `flir`, gravado no cadastro do bordo (coluna `tipo`).
    Para uma linha antiga, sem a coluna, cai no NOME — o criterio que o observador usava antes
    (id/rotulo/fluxo_id/local/alvo dizendo "radar" ou "flir")."""
    if camera is None:
        return ""
    try:
        tipo = str(camera["tipo"] or "").strip().lower()
    except (KeyError, IndexError, TypeError):
        try:
            tipo = str(camera.get("tipo") or "").strip().lower()
        except Exception:  # noqa: BLE001
            tipo = ""
    if tipo in ("camera", "radar", "flir"):
        return tipo
    try:
        partes = [str(camera[k] or "") for k in ("id", "rotulo", "fluxo_id", "local", "alvo")]
    except (KeyError, IndexError, TypeError):
        try:
            partes = [str(camera.get(k) or "") for k in ("id", "rotulo", "fluxo_id", "local", "alvo")]
        except Exception:  # noqa: BLE001
            return "camera"
    nome = " ".join(partes).lower()
    if "flir" in nome:
        return "flir"
    return "radar" if "radar" in nome else "camera"


def pode_o_observador_ver(camera) -> bool:
    """O que o OBSERVADOR (Petrobras/IBAMA, tipo 4 do dono) ve de TODAS as empresas: o radar de oleo e
    a camera FLIR (se houver) — e nada mais. Dono (25/11/2026): "petrobras ou ibama pode acessar todas
    as embarcacoes de todas as empresas, mas apenas do radar de oleo e camera flir se tiver". O
    criterio e' o TIPO gravado no cadastro, nao mais o nome."""
    return tipo_da_camera(camera) in ("radar", "flir")


def eh_camera_de_radar(camera) -> bool:
    """O radar de oleo da embarcacao (tipo `radar`). O observador usa `pode_o_observador_ver`, que
    aceita tambem a FLIR."""
    return tipo_da_camera(camera) == "radar"



# ----------------------------------------------------------------- transmissao a pedido do cliente
# 17/11/2026 (plano .hermes/plans/2026-11-17-transmissao-a-pedido-do-cliente.md):
#  * quem PEDE e' o cliente (tela web `/app`, sem app instalado);
#  * a ORDEM nasce aqui (lado terra) e vai ao bordo — o bordo nao abre porta, ele pergunta e obedece;
#  * o corte e' POR SESSAO: quem fecha a tela derruba a propria sessao; se outro cliente esta' vendo, a
#    transmissao continua para ele;
#  * ao estourar o TEMPO a transmissao para e o cliente inicia de novo — a menos que esteja GRAVANDO;
#  * `transmissoes` e' o historico: nada e' apagado.
TEMPOS_DE_TRANSMISSAO = (300, 900, 1800, 3600, 7200)      # 5, 15, 30, 60 e 120 minutos (lista FECHADA)
TEMPO_MAXIMO_PADRAO = 900
# SAIDA DA TELA AO VIVO (dono, 24/11/2026): ao sair da tela das cameras e voltar em ate' 60 s a sessao
# continua de pe (o cliente ve outras coisas sem reconectar); passando disso a sessao morre sozinha. O
# batimento ("estou aqui") passou a ser mandado SO' pela tela do video — antes ele corria em qualquer tela
# e a sessao nunca expirava. Cobre tambem tela fechada / computador desligado.
SEGUNDOS_SEM_BATIMENTO = 60
# A RECARGA NAO E' SAIDA (dono, 25/11/2026: "quando recarrego a pagina, a transmissao e' interrompida").
# O `pagehide` da tela dispara IGUAL numa recarga (F5 / Ctrl+R) e ao fechar a aba — e o pedido de saida
# encerra a transmissao e apaga o que o cliente gravou. O pedido que vem marcado `pendente` (e' o que a
# tela manda no `pagehide`) fica PENDENTE por esta carencia: a pagina RECARREGADA bate ponto em seguida e
# CANCELA; quem nao volta, sai. A saida PEDIDA pelo cliente (botao "parar transmissao" / "Sair") nao passa
# por aqui — vale na hora, como sempre valeu.
SEGUNDOS_DE_CARENCIA = 8
SAIDAS_PENDENTES: dict[str, dict] = {}   # email -> {"prazo", "tipo", "ids", "embarcacao", "ip"}


def pendurar_saida(email: str, tipo: str, ids: list | None = None, embarcacao_id: str = "",
                   ip: str = "") -> None:
    """Guarda o pedido de saida da tela pela carencia: a recarga volta e cancela."""
    SAIDAS_PENDENTES[email] = {"prazo": time.monotonic() + SEGUNDOS_DE_CARENCIA, "tipo": tipo,
                               "ids": list(ids or []), "embarcacao": embarcacao_id or "", "ip": ip}


def cancelar_saida(email: str) -> bool:
    """A tela voltou (batimento/continuar): o pedido de saida pendente nao vale mais."""
    return SAIDAS_PENDENTES.pop(email, None) is not None


def saidas_vencidas(agora: float | None = None) -> list[dict]:
    """Os pedidos de saida cuja carencia passou sem a tela voltar."""
    t = agora if agora is not None else time.monotonic()
    return [dict(v, email=e) for e, v in list(SAIDAS_PENDENTES.items()) if v["prazo"] <= t]


def _executar_saida(item: dict) -> None:
    """Cumpriu a carencia: a tela NAO voltou — fecha as sessoes e apaga a gravacao (a regra do dono)."""
    email = item["email"]
    if item["tipo"] == "sair":
        sair_da_tela(email, item.get("embarcacao") or "", item.get("ip") or "")
        return
    ip = item.get("ip") or ""
    quem = {"id": None, "email": email}
    for tid in item["ids"]:
        with conexao() as c:
            linha = c.execute("SELECT * FROM transmissoes WHERE id=?", (tid,)).fetchone()
        if not linha:
            continue
        t = dict(linha)
        if fechar_transmissao(tid, "encerrada", "a tela do cliente foi fechada"):
            parar_se_ninguem_vendo(t["embarcacao_id"], t["camera_id"], t["fluxo_id"],
                                   "nao havia mais ninguem vendo")
            auditar(quem, "transmissao_encerrada",
                    f"{t['camera_id']} (a tela nao voltou depois da recarga)", ip)
    # A TELA NAO VOLTOU: ALÉM de fechar a transmissão, o que ele gravou e' APAGADO (a regra do dono,
    # J5: "quando ele desligar o sistema ou sair da tela os arquivos serao apagados"). Este ramo
    # fechava so' a transmissao: o arquivo gravado em terra ficava para tras quando o pedido de saida
    # que sobreviveu na carencia era o do "encerrar" (o `SAIDAS_PENDENTES` guarda UM por e-mail — a
    # tela manda os dois no `pagehide`, e valia o ultimo que chegasse). O caminho do "sair" ja' fazia
    # o servico inteiro; agora os dois fazem.
    feito = apagar_gravacoes_do_cliente(quem, "a tela do cliente nao voltou depois de fechar", ip,
                                        item.get("embarcacao") or "")
    auditar(quem, "cliente_saiu_da_tela",
            f"a tela nao voltou depois de fechar: {len(item['ids'])} transmissao(oes) encerrada(s), "
            f"{len(feito['apagadas'])} gravacao(oes) apagada(s), {feito['bytes']} B", ip)


SEGUNDOS_SEM_RESPOSTA = 30         # a maquina de captura nao respondeu a ordem (nunca foi entregue)
# BORDO MUDO (Fase 6, P0 — dono, 24/11/2026: "acabei de desinstalar o app de captura ... e a transmissao
# continua, como continua transmitindo se eu desinstalei o app?"). O batimento de 60 s acima e' do
# CLIENTE: enquanto o navegador dele estiver aberto a sessao fica de pe, mesmo que a maquina de captura a
# bordo tenha morrido — e a tela mente ("no ar") com a imagem parada. O bordo da' sinal de vida pela
# SAUDE (a cada 60 s) e pelo ESTADO REAL das cameras; silencio maior que isto ENCERRA as sessoes abertas
# daquela embarcacao, com o motivo real. Instalacao sem nenhum sinal conhecido nao conta como silencio.
SEGUNDOS_SEM_BORDO = 180
# AVISO DE 1 MINUTO ANTES DE CORTAR (dono, 24/11/2026, D1/D2): a tela pergunta "quer continuar
# conectado?" no ultimo minuto da sessao; sem o clique em "continuar" a sessao expira no prazo
# normal (o padrao e' desligar; seguir exige a acao do cliente).
AVISO_SEGUNDOS = 60
SEGUNDOS_ENTREGA_LENTA = 90        # a ordem foi entregue e a maquina nunca contou o que houve

# 064/T007 (dono, 15/12/2026): a publicacao isenta a sessao de `sem_sinal` — mas COM JANELA. Sem teto, a
# sessao ficava zumbi (o bordo publicava e ela nunca era encerrada); passada a janela, encerra pela regra.
JANELA_RECUPERACAO_S = 180        # alinhada com SEGUNDOS_SEM_BORDO (o bordo mudo)


def _dentro_da_janela_de_recuperacao(t: dict, agora: dt.datetime) -> bool:
    """A publicacao isenta a sessao de `sem_sinal` por no maximo JANELA_RECUPERACAO_S (064/T007).

    A janela conta da idade da sessao (`criada_em`). Fora dela, a regra de sempre vale: encerra por
    `sem_sinal` e o motivo diz QUAL regra disparou.
    """
    criada = str(t.get("criada_em") or "")
    if not criada:
        return False
    try:
        quando = dt.datetime.fromisoformat(criada.replace("Z", "+00:00"))
    except ValueError:
        return False
    if quando.tzinfo is None:
        quando = quando.replace(tzinfo=dt.timezone.utc)
    return (agora - quando) <= dt.timedelta(seconds=JANELA_RECUPERACAO_S)


def em_iso(quando=None) -> str:
    """Carimbo ISO-8601 UTC (com offset) — o MESMO formato nas tabelas novas."""
    return (quando or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")


def texto_do_tempo(segundos: int) -> str:
    """O tempo como o produto fala (minutos). ZERO = sem limite (o teto da camera esta vazio)."""
    if not segundos:
        return "sem limite"
    return f"{max(1, int(segundos) // 60)} min"


def escopo_do_cliente(u) -> str:
    """O TIPO do cliente (dono, 25/11/2026: "que tipo de cliente é esse?"): um dos quatro.

      * observador          -> todas_as_empresas                (tipo 4: Petrobras/IBAMA)
      * sem vinculo nenhum  -> todas_as_embarcacoes_da_empresa  (tipo 3)
      * um vinculo          -> uma_embarcacao_da_empresa        (tipo 1)
      * mais de um vinculo  -> algumas_embarcacoes_da_empresa   (tipo 2)

    E' a MESMA regra do painel do admin (`/api/usuarios/<id>/embarcacoes`), aqui como funcao para o
    proprio cliente ler o seu tipo em `/api/eu` — a tela mostra o tipo em vez de deixar no escuro.
    """
    if not u or u["papel"] == PAPEL_OBSERVADOR:
        return "todas_as_empresas" if u else ""
    try:
        with conexao() as c:
            r = c.execute("SELECT count(*) AS n FROM usuario_embarcacoes WHERE usuario_id=?",
                          (u["id"],)).fetchone()
        n = int(r["n"] or 0)
    except Exception:
        return ""
    if n == 0:
        return "todas_as_embarcacoes_da_empresa"
    return "uma_embarcacao_da_empresa" if n == 1 else "algumas_embarcacoes_da_empresa"


def tempo_maximo_do_produto() -> int:
    """Teto do PRODUTO (o administrador define). ZERO quer dizer sem teto.

    Sem a tabela (instalacao antiga que ainda nao subiu) ou com valor torto, vale "sem teto" — nunca
    derruba a tela do cliente por causa de configuracao.
    """
    try:
        with conexao() as c:
            r = c.execute("SELECT valor FROM configs_do_produto WHERE chave='tempo_maximo_do_produto'").fetchone()
        v = int(str(r["valor"]).strip()) if r else 0
    except Exception:
        return 0
    return v if v in TEMPOS_DE_TRANSMISSAO else 0


def aplicar_teto_do_produto(segundos: int) -> tuple[int, bool]:
    """Corta o pedido do cliente no teto do produto. Devolve (segundos, foi_cortado)."""
    teto = tempo_maximo_do_produto()
    if teto and int(segundos) > teto:
        return teto, True
    return int(segundos), False


def tempo_do_cliente(usuario_id: str) -> int:
    """O tempo que ESTE cliente tinha configurado no cadastro antigo (a tela saiu do cliente).

    Sobrevive como ULTIMO recurso: quem manda no tempo e' o `teto_s` que o ADMIN publicou para a
    embarcacao (ver `teto_da_embarcacao`). Sem linha no cadastro, vale o padrao do produto.
    """
    with conexao() as c:
        r = c.execute("SELECT tempo_maximo_s FROM configs_do_cliente WHERE usuario_id=?",
                      (usuario_id,)).fetchone()
    return int(r["tempo_maximo_s"]) if r else TEMPO_MAXIMO_PADRAO


def teto_da_camera(embarcacao_id: str, camera_id: str) -> int:
    """O teto de transmissao que o ADMIN publicou para ESTA camera (`teto_s`) — a FONTE UNICA do tempo.

    Dono, 09/12/2026: *"nao tem tempo do proprio cliente, quem define o tempo e' o admin"* e *"isso
    precisa ser definido por camera, nao por embarcacao e nem por empresa"*. E' o MESMO valor que o
    bordo aplica, entao a tela do cliente e o bordo concordam. ZERO = SEM TETO — a transmissao segue
    enquanto a tela do cliente estiver aberta; quem a encerra e' a regra do batimento (60 s fora da
    tela) e o bordo mudo. Vale para a camera que NUNCA publicou e para a que publicou vazio (o campo
    vazio do admin e' "sem limite").
    """
    try:
        with conexao() as c:
            r = c.execute("""SELECT valor FROM config_bordo
                             WHERE embarcacao_id=? AND camera_id=? AND chave='teto_s'""",
                          (embarcacao_id, str(camera_id or "").strip())).fetchone()
        v = int(str(r["valor"]).strip()) if r else 0
    except Exception:
        return 0
    return v if 60 <= v <= 7200 else 0


def duracao_da_transmissao(embarcacao_id: str, camera_id: str, usuario_id: str = "",
                           pedido=None) -> tuple[int | None, bool]:
    """Quanto dura a sessao de transmissao, em UM lugar so'. Devolve (segundos, cortado_pelo_teto).

    ZERO segundos = SEM LIMITE: o teto desta CAMERA esta vazio e a sessao vive enquanto a tela do
    cliente estiver aberta (dono, 09/12/2026) — quem a encerra e' o batimento de 60 s fora da tela ou
    o bordo mudo. `None` = o pedido veio fora da lista do produto (o chamador recusa com 422).

    A ordem: o `teto_s` publicado para a CAMERA manda (dono, 09/12/2026 — "quem define o tempo e' o
    admin"); por cima de tudo, o teto do PRODUTO corta (o produto nunca foi excecao). O pedido do
    cliente NAO manda no tempo — so' e' conferido contra a lista fechada.
    """
    pedido_n = None
    if pedido not in (None, ""):
        try:
            pedido_n = int(pedido)
        except Exception:
            return None, False
        if pedido_n not in TEMPOS_DE_TRANSMISSAO:
            return None, False
    seg = teto_da_camera(embarcacao_id, camera_id)      # 0 = sem teto para esta camera
    cortado = False
    fixado = tempo_maximo_do_produto()
    if fixado:
        if seg and seg != fixado:
            cortado = True
        seg = fixado
    if pedido_n is not None and seg and pedido_n > seg:
        cortado = True
    return seg, bool(cortado)


def enfileirar_ordem(embarcacao_id: str, camera_id: str, fluxo_id: str, acao: str,
                     motivo: str = "", transmissao_id: str = "") -> dict:
    """Poe a ordem na fila do bordo. A acao NASCE no lado terra: o bordo so' obedece (sem tecnico)."""
    with conexao() as c:
        seq = c.execute("SELECT COALESCE(MAX(seq),0)+1 AS s FROM ordens_do_bordo").fetchone()["s"]
        oid = secrets.token_hex(8)
        c.execute("""INSERT INTO ordens_do_bordo
                     (id,seq,embarcacao_id,camera_id,fluxo_id,acao,transmissao_id,motivo,criado_em,estado)
                     VALUES (?,?,?,?,?,?,?,?,?,'pedido')""",
                  (oid, seq, embarcacao_id, camera_id, fluxo_id, acao, transmissao_id,
                   motivo[:200], em_iso()))
        ponte_trilha.depois_de(c, ponte_trilha.inserido(c, 'ordens_do_bordo', 'id=?', (oid,)))
    auditar(None, f"ordem_{acao}", f"{camera_id} ({embarcacao_id})", "")
    return {"id": oid, "seq": seq, "acao": acao, "camera_id": camera_id}


def fechar_transmissao(tid: str, estado: str, motivo: str) -> dict | None:
    """Fecha a sessao UMA vez (None se ja' estava fechada) — e' o que entra no historico."""
    with conexao() as c:
        linha = c.execute("SELECT * FROM transmissoes WHERE id=?", (tid,)).fetchone()
        if not linha or linha["estado"] not in ("pedida", "no_ar"):
            return None
        _bTrFecha = ponte_trilha.antes_de(c, 'transmissoes', 'id=?', (tid,))
        c.execute("UPDATE transmissoes SET estado=?, motivo=?, encerrada_em=? WHERE id=?",
                  (estado, str(motivo)[:200], em_iso(), tid))
        ponte_trilha.depois_de(c, _bTrFecha)
    return dict(linha)


def sessoes_vivas(embarcacao_id: str, camera_id: str) -> int:
    with conexao() as c:
        r = c.execute("""SELECT COUNT(*) AS n FROM transmissoes
                         WHERE embarcacao_id=? AND camera_id=? AND estado IN ('pedida','no_ar')""",
                      (embarcacao_id, camera_id)).fetchone()
    return int(r["n"])


def parar_se_ninguem_vendo(embarcacao_id: str, camera_id: str, fluxo_id: str, motivo: str) -> bool:
    """So' manda PARAR quando nao ha' mais nenhuma sessao viva naquela camera (corte por sessao)."""
    if sessoes_vivas(embarcacao_id, camera_id):
        return False
    enfileirar_ordem(embarcacao_id, camera_id, fluxo_id, "parar", motivo)
    return True


def _desejo_das_cameras(embarcacao_id: str) -> list[dict]:
    """O DESEJO de terra, por camera (dono, 19/11/2026).

    O computador de captura NAO tem porta aberta: a informacao nao sai de terra para o bordo. Quem sabe
    quem esta' assistindo e' terra, entao terra PUBLICA o desejo e o bordo OLHA. A `versao` sobe apenas
    quando o desejo muda — assim o bordo age na diferenca e nunca repete o que ja' esta' feito.
    """
    carimbo = em_iso()
    saida: list[dict] = []
    with conexao() as c:
        cams = [dict(x) for x in c.execute(
            "SELECT id, embarcacao_id, fluxo_id, rotulo, tipo, ativo FROM cameras WHERE embarcacao_id=? ORDER BY id",
            (embarcacao_id,)).fetchall()]
    for cam in cams:
        cid = cam["id"]
        with conexao() as c:
            vivas = [dict(x) for x in c.execute(
                """SELECT id, usuario_email FROM transmissoes
                   WHERE camera_id=? AND estado IN ('pedida','no_ar') ORDER BY criada_em""",
                (cid,)).fetchall()]
            linha_manual = c.execute("SELECT manual FROM desejo_camera WHERE camera_id=?",
                                     (cid,)).fetchone()
        manual = (linha_manual["manual"] or "") if linha_manual else ""
        if not cam["ativo"]:
            desejo, motivo, tid = "parar", "a operacao desativou esta camera", ""
        elif manual == "parar":
            # o boto do operador (stand-by) manda: ele desligou esta camera na mao
            desejo, motivo, tid = "parar", "o operador desligou esta camera na mao", ""
        elif vivas:
            desejo = "ligar"
            quem = ", ".join(sorted({str(v["usuario_email"] or "tela") for v in vivas}))[:150]
            motivo = f"{len(vivas)} sessao(oes) assistindo: {quem}"
            tid = vivas[0]["id"]
        else:
            # D3 do dono (24/11/2026): "nao tem ligar agora do admin, so quem visualiza e' o cliente".
            # NAO existe mais o desejo manual de LIGAR — quem sustenta o `ligar` e' a SESSAO VIVA de quem
            # esta' assistindo (qualquer computador). Sem sessao, o desejo e' parar, sempre. (O
            # `manual=='parar'` acima continua valendo: a operacao pode desligar na mao.)
            # 062 (dono, 14/12/2026): "as cameras estao desligando e informando que nao tem ninguem
            # assistindo" — o campo generico ESCONDIA a causa. A tela e o bordo pintam ESTE motivo,
            # entao ele nomeia a ultima sessao encerrada desta camera (a tela do cliente, o teto de
            # tempo, o bordo mudo). Sem sessao nenhuma na historia, fica o generico.
            desejo, tid = "parar", ""
            with conexao() as c:
                ultima = c.execute(
                    """SELECT motivo FROM transmissoes
                       WHERE camera_id=? AND estado NOT IN ('pedida','no_ar')
                       ORDER BY COALESCE(NULLIF(encerrada_em,''), criada_em) DESC, rowid DESC LIMIT 1""",
                    (cid,)).fetchone()
            motivo = "ninguem esta' assistindo"
            if ultima and (ultima["motivo"] or "").strip():
                motivo = f"ninguem esta' assistindo — {ultima['motivo'].strip()}"
        mudou = False
        with conexao() as c:
            atual = c.execute("SELECT * FROM desejo_camera WHERE camera_id=?", (cid,)).fetchone()
            igual = bool(atual) and atual["desejo"] == desejo and (atual["motivo"] or "") == motivo \
                and (atual["transmissao_id"] or "") == (tid or "")
            if igual:
                versao = int(atual["versao"])
            else:
                versao = (int(atual["versao"]) + 1) if atual else 1
                _bDesejo = ponte_trilha.antes_de(c, 'desejo_camera', 'camera_id=?', (cid,))
                c.execute("""INSERT INTO desejo_camera
                             (camera_id,embarcacao_id,desejo,versao,motivo,transmissao_id,atualizado_em)
                             VALUES (?,?,?,?,?,?,?) ON CONFLICT(camera_id) DO UPDATE SET
                               embarcacao_id=excluded.embarcacao_id, desejo=excluded.desejo,
                               versao=excluded.versao, motivo=excluded.motivo,
                               transmissao_id=excluded.transmissao_id,
                               atualizado_em=excluded.atualizado_em""",
                          (cid, embarcacao_id, desejo, versao, motivo, tid or "", carimbo))
                ponte_trilha.depois_de(c, _bDesejo)
                mudou = True
        if mudou:
            auditar(None, "desejo_camera_mudou", f"{cid} -> {desejo} (v{versao}): {motivo}")
        saida.append({"camera_id": cid, "fluxo_id": cam["fluxo_id"] or "", "desejo": desejo,
                      "versao": versao, "motivo": motivo, "transmissao_id": tid or "",
                      "rotulo": cam["rotulo"] or "", "tipo": tipo_da_camera(cam)})
    return saida


# Estados que o bordo conta no `/api/estado-real` (o que REALMENTE esta' no ar na maquina de captura).
ESTADOS_DO_BORDO = ("no_ar", "parado", "erro", "sem_entrada")

# O que a tela diz quando o bordo conta um estado SEM motivo escrito (11/12/2026). `no_ar` NAO entra:
# com o bordo dizendo "no ar" e a tela preta, quem vale e' a MEDIDA do fluxo, nunca a palavra dele.
_NOME_DO_ESTADO_DO_BORDO = {
    "parado": "parada no bordo (ninguém assistindo)",
    "erro": "o bordo registrou um erro nesta câmera",
    "sem_entrada": "o bordo não achou a entrada desta câmera",
}


def guardar_estado_real(embarcacao_id: str, cameras: list, de=None) -> dict:
    """O bordo conta o que esta' no ar (dono, 19/11/2026). Quem manda no "de verdade" e' ele.

    E' por aqui que a tela do cliente sabe que a transmissao subiu — e, quando o bordo diz que a camera
    entrou no ar, a sessao do cliente vira `no_ar` na hora (sem depender de ordem atendida).
    """
    carimbo = em_iso()
    contados, mudancas = [], []
    for item in (cameras or [])[:80]:
        if not isinstance(item, dict):
            continue
        cid = str(item.get("camera_id") or "").strip()
        if not cid:
            continue
        est = str(item.get("estado") or "").strip().lower()
        if est not in ESTADOS_DO_BORDO:
            est = "desconhecido"
        motivo = str(item.get("motivo") or "")[:300]
        fluxo = str(item.get("fluxo_id") or "")[:80]
        desde = str(item.get("desde") or "")[:40]
        # O ALVO QUE O BORDO REALMENTE USA (defeito do dono, 3a vez, 27/11/2026): `cameras.alvo` e' do
        # lado terra e quem o escreve e' o PC de captura — o terra so' sabia o que o bordo anunciava, e o
        # anuncio nao levava o alvo, entao o campo ficava VAZIO e a tela da qualidade voltava ao padrao.
        # Agora o bordo conta o alvo que tem gravado e o terra guarda (campo vazio NAO apaga o que ha').
        alvo_do_bordo = str(item.get("alvo") or "").strip()[:16]
        gravando_medido = 1 if ("gravando" in item) else 0
        gravando = 1 if item.get("gravando") else 0
        try:
            versao = int(item.get("versao_desejo") or 0)
        except Exception:
            versao = 0
        with conexao() as c:
            antigo = c.execute("SELECT * FROM estado_bordo WHERE camera_id=?", (cid,)).fetchone()
            c.execute("""INSERT INTO estado_bordo
                         (camera_id,embarcacao_id,estado,motivo,fluxo_id,desde,gravando,gravando_medido,versao_desejo,atualizado_em)
                         VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(camera_id) DO UPDATE SET
                           embarcacao_id=excluded.embarcacao_id, estado=excluded.estado,
                           motivo=excluded.motivo, fluxo_id=excluded.fluxo_id, desde=excluded.desde,
                           gravando=excluded.gravando, gravando_medido=excluded.gravando_medido,
                           versao_desejo=excluded.versao_desejo,
                           atualizado_em=excluded.atualizado_em
                         -- 075 F8/RN-41: quem entrega por último NÃO sobrescreve a declaração de outra
                         -- embarcação (era assim que a instalação anterior/outra máquina virava o estado
                         -- desta câmera na tela — medido no aceite da 0.97.0). Linha sem embarcação ('')
                         -- continua sendo adotável.
                         WHERE estado_bordo.embarcacao_id IN ('', excluded.embarcacao_id)""",
                      (cid, embarcacao_id, est, motivo, fluxo, desde, gravando, gravando_medido, versao, carimbo))
            # O ALVO (kbps) que o BORDO usa vira o `cameras.alvo` daqui: e' o que a tela do admin mostra
            # no menu da qualidade. So' quando o bordo manda um alvo — vazio nunca apaga o que ja' ha'.
            if alvo_do_bordo:
                c.execute("UPDATE cameras SET alvo=? WHERE id=? AND (alvo IS NULL OR alvo<>?)",
                          (alvo_do_bordo, cid, alvo_do_bordo))
            mudou = (not antigo) or antigo["estado"] != est or (antigo["motivo"] or "") != motivo
            if est == "no_ar":
                _bTrFlag = ponte_trilha.linhas(c, 'transmissoes',
                                               "camera_id=? AND estado='pedida'", (cid,))
                c.execute("""UPDATE transmissoes SET estado='no_ar',
                             fluxo_id=CASE WHEN ?<>'' THEN ? ELSE fluxo_id END
                             WHERE camera_id=? AND estado='pedida'""", (fluxo, fluxo, cid))
                ponte_trilha.depois_de_todas(c, _bTrFlag)
                # a ordem de iniciar que ficou na fila (lado terra que ainda escreve ordem) esta'
                # ATENDIDA de fato: o bordo contou que a camera esta' no ar. Sem isto o vigia do
                # "sem resposta" mataria a sessao do cliente depois de 30 s, com a camera funcionando.
                _bOrNoAr = ponte_trilha.linhas(
                    c, 'ordens_do_bordo',
                    "camera_id=? AND acao='iniciar' AND estado IN ('pedido','entregue')", (cid,))
                c.execute("""UPDATE ordens_do_bordo SET estado='atendida', atendida_em=?,
                             resultado=CASE WHEN resultado='' THEN 'feito: camera no ar (flag de estado)' ELSE resultado END
                             WHERE camera_id=? AND acao='iniciar' AND estado IN ('pedido','entregue')""",
                          (carimbo, cid))
                ponte_trilha.depois_de_todas(c, _bOrNoAr)
            elif est == "parado":
                _bOrParou = ponte_trilha.linhas(
                    c, 'ordens_do_bordo',
                    "camera_id=? AND acao='parar' AND estado IN ('pedido','entregue')", (cid,))
                c.execute("""UPDATE ordens_do_bordo SET estado='atendida', atendida_em=?,
                             resultado=CASE WHEN resultado='' THEN 'feito: camera parada (flag de estado)' ELSE resultado END
                             WHERE camera_id=? AND acao='parar' AND estado IN ('pedido','entregue')""",
                          (carimbo, cid))
                ponte_trilha.depois_de_todas(c, _bOrParou)
            elif est in ("erro", "sem_entrada"):
                # NAO fecha a sessao do cliente aqui: uma falha passageira (a API local reiniciando, o
                # cabo fora por um instante) nao pode derrubar quem esta' assistindo. A sessao segue
                # `pedida` e o vigia do lado terra a fecha com "sem sinal" se a maquina nao conseguir
                # mesmo — o bordo continua tentando a cada leitura da flag.
                pass
        if mudou:
            auditar(de, "estado_real_do_bordo", f"{cid}: {est} {motivo}"[:250])
            mudancas.append({"camera_id": cid, "estado": est})
        contados.append({"camera_id": cid, "estado": est})
    # 075 F8/RN-44 (dono, 29/12/2026 — "recusa resolve quando a entrega seguinte é aceita"): a entrega
    # ACEITA desta embarcação encerra as recusas DELA. Sem isto a faixa seguia contando recusa já
    # resolvida ("2 recusa(s) registrada(s) na auditoria" subindo para 10, medido no aceite da 0.97.0).
    if embarcacao_id:
        try:
            with conexao() as c:
                _criar_tabela_recusas(c)
                n = c.execute("DELETE FROM entregas_recusadas WHERE embarcacao_apresentada=?",
                              (embarcacao_id,)).rowcount
            if n:
                auditar(None, "entrega_recusa_resolvida",
                        f"{embarcacao_id}: {n} recusa(s) encerrada(s) pela entrega aceita", str(de or ""))
        except Exception:  # noqa: BLE001
            pass
    return {"ok": True, "contados": contados, "mudancas": mudancas, "agora": carimbo}


def hd_dir() -> Path:
    """Onde guardamos os trechos que o BORDO envia do HD do radar (dono, 19/11/2026)."""
    return gravacao_modulo.diretorio() / "hd"


def _json_que_cabe(itens: list, teto: int) -> str:
    """Serializa a lista com o MAIOR sufixo que ainda e' JSON VALIDO (nunca corta o texto no meio).

    O corte antigo era por CARACTERE (`texto[:200000]`): o JSON saia truncado e a tela do cliente nao
    conseguia abrir a lista. Aqui o corte e' por ITEM — se nao couber, o item mais antigo sai e o texto
    continua sendo JSON de verdade.
    """
    if not itens:
        return "[]"
    corte = list(itens)
    while corte:
        texto = json.dumps(corte, ensure_ascii=False)
        if len(texto) <= teto:
            return texto
        corte = corte[max(1, len(corte) // 10):]
    return "[]"


def guardar_catalogo_do_hd(embarcacao_id: str, camera_id: str, resumo: dict, blocos: list,
                           indice: list | None = None) -> dict:
    """Terra guarda o CATALOGO do HD do bordo (o que existe, por horario) — nunca o video inteiro.

    Alem dos blocos (a lista do dia, que a linha do tempo desenha), guarda o `indice` do ACERVO — uma
    linha por dia com quantos blocos aquele dia tem (dono, 30/11/2026: "onde estao as gravacoes
    anteriores?"). E' pequeno e diz o que o HD tem de verdade, mesmo com meses de gravacao.
    """
    with conexao() as c:
        c.execute("""INSERT INTO hd_catalogo (embarcacao_id,camera_id,resumo,blocos,indice,atualizado_em)
                     VALUES (?,?,?,?,?,?) ON CONFLICT(embarcacao_id,camera_id) DO UPDATE SET
                       resumo=excluded.resumo, blocos=excluded.blocos, indice=excluded.indice,
                       atualizado_em=excluded.atualizado_em""",
                  (embarcacao_id, camera_id, json.dumps(resumo or {}, ensure_ascii=False)[:60000],
                   _json_que_cabe(blocos or [], 200000),
                   json.dumps(indice or [], ensure_ascii=False)[:60000], em_iso()))
    return {"ok": True, "camera_id": camera_id, "blocos": len(blocos or []), "dias": len(indice or [])}


def catalogo_do_hd(embarcacao_id: str, camera_id: str = "", usuario=None) -> dict:
    """O catalogo publicado pelo bordo (para a tela pesquisar por data e hora).

    Antes de ler, fecha os pedidos que o bordo NAO respondeu no prazo (dono, 26/11/2026: o "chegando…"
    travado) — assim a tela nunca mostra pedido velho como se estivesse chegando.
    """
    try:
        fechar_pedidos_do_hd_sem_resposta()
    except Exception as e:  # noqa: BLE001  (a limpeza nunca derruba a leitura do catalogo)
        print("[api] aviso: fechar pedidos do HD sem resposta:", type(e).__name__, e, flush=True)
    try:
        # SEM NINGUEM ACOMPANHANDO (feature 018): a leitura da tela tambem fecha o pedido sem batimento —
        # assim o "chegando..." nunca fica de pe sem a tela viva, mesmo sem o vigia rodar.
        fechar_pedidos_do_hd_sem_batimento()
    except Exception as e:  # noqa: BLE001
        print("[api] aviso: fechar pedidos do HD sem batimento:", type(e).__name__, e, flush=True)
    try:
        # A GUARDA DE 7 DIAS (feature 069, Q3): a leitura da tela tambem expurga o trecho vencido — assim
        # o disco nao volta a crescer so' porque ninguem abriu o vigia. Nunca derruba a leitura da lista.
        expurgar_trechos_vencidos()
    except Exception as e:  # noqa: BLE001
        print("[api] aviso: expurgo do trecho do HD:", type(e).__name__, e, flush=True)
    with conexao() as c:
        if camera_id:
            linhas = [dict(x) for x in c.execute(
                "SELECT * FROM hd_catalogo WHERE embarcacao_id=? AND camera_id=?",
                (embarcacao_id, camera_id)).fetchall()]
            pedidos = [dict(x) for x in c.execute(
                """SELECT id,camera_id,arquivo,estado,trecho,bytes,motivo,criado_em,pronto_em,usuario_email,
                          COALESCE(origem,'pedido') AS origem
                   FROM hd_pedidos WHERE COALESCE(origem,'pedido')<>'cache'
                     AND embarcacao_id=? AND camera_id=? ORDER BY criado_em DESC LIMIT 50""",
                (embarcacao_id, camera_id)).fetchall()]
        else:
            linhas = [dict(x) for x in c.execute(
                "SELECT * FROM hd_catalogo WHERE embarcacao_id=?", (embarcacao_id,)).fetchall()]
            pedidos = [dict(x) for x in c.execute(
                """SELECT id,camera_id,arquivo,estado,trecho,bytes,motivo,criado_em,pronto_em,usuario_email,
                          COALESCE(origem,'pedido') AS origem
                   FROM hd_pedidos WHERE COALESCE(origem,'pedido')<>'cache'
                     AND embarcacao_id=? ORDER BY criado_em DESC LIMIT 50""",
                (embarcacao_id,)).fetchall()]
    saida = []
    for l in linhas:
        try:
            l["resumo"] = json.loads(l["resumo"] or "{}")
        except Exception:
            l["resumo"] = {}
        try:
            l["blocos"] = json.loads(l["blocos"] or "[]")
        except Exception:
            l["blocos"] = []
        # O ACERVO por dia (dono, 30/11/2026): a tela mostra os dias que EXISTEM no HD do bordo sem
        # precisar de todos os blocos na memoria — e o cliente acha o fim de semana sem depender da
        # cauda de 500 blocos.
        try:
            l["indice"] = json.loads(l.get("indice") or "[]")
        except Exception:
            l["indice"] = []
        saida.append(l)
    # Cada pedido ganha a IDADE (segundos): a tela escreve "pedido enviado ao barco há X min" em vez de um
    # "chegando…" mudo (dono, 26/11/2026) e sabe quando o pedido caiu por `sem_resposta`.
    for p in pedidos:
        p["ha_segundos"] = _idade_em_segundos(p.get("criado_em"))
        # QUANTO JA' CHEGOU (dono, 27/11/2026, D4): enquanto o bordo envia, o arquivo CRESCE em terra (a
        # rota do trecho grava em blocos de 1 MB). O player toca o que ja' chegou e a tela mostra o
        # progresso — sem prometer tamanho nenhum.
        p["parcial_bytes"] = _bytes_do_trecho_parcial(p)
        # A BANDA MEDIDA (feature 018): kbps medio e o kbps da janela que passou do trecho que esta'
        # chegando — a tela de Gravacoes passa a mostrar o que oHD consome, como o ao vivo mostra.
        p.update(_banda_do_pedido(p))
    if usuario is not None:
        # QUEM VE' O PEDIDO NA LISTA (Q1 da 069, dono, 18/12/2026): o dono, a EMPRESA dele (o cliente
        # ve a empresa) ou operacao; o OBSERVADOR so' os PROPRIOS. Era aqui que a lista dele mostrava
        # os trechos pedidos por outros usuarios — inclusive de OUTRA empresa (medido no T004).
        empresa = ""
        try:
            with conexao() as c:
                linha = c.execute("SELECT COALESCE(cliente_id,'') FROM embarcacoes WHERE id=?",
                                  (embarcacao_id,)).fetchone()
            empresa = str(linha[0]) if linha else ""
        except Exception as e:  # noqa: BLE001  (a lista nunca cai por causa do filtro)
            print("[api] aviso: empresa da embarcacao no catalogo:", type(e).__name__, e, flush=True)
        pedidos = [p for p in pedidos if pedido_na_lista_do_usuario(usuario, p, empresa)]
    return {"embarcacao_id": embarcacao_id, "catalogos": saida, "pedidos": pedidos,
            "limite_sem_resposta_s": int(segundos_sem_resposta_do_hd())}


def catalogo_do_observador(embarcacao_id: str, usuario=None) -> dict:
    """O catalogo do HD como o OBSERVADOR pode ver: SEM as cameras que nao sao radar de oleo nem FLIR.

    Dono (10/12/2026): *"o observador so' pode ver radar de oleo e camera flir, mas esta' dando a opcao de
    camera normal tambem, so' porque a cam1 esta' gravando tambem, mas essa gravacao so' quem tem acesso e'
    o cliente"*. O criterio e' o TIPO do cadastro (`pode_o_observador_ver`, a MESMA regra da transmissao):
    a camera comum NAO chega ao observador — nao se pede a tela para filtrar o que o servidor mandou.
    """
    with conexao() as c:
        cameras = [dict(x) for x in c.execute(
            "SELECT * FROM cameras WHERE embarcacao_id=?", (embarcacao_id,)).fetchall()]
    permitidas = {cam["id"] for cam in cameras if pode_o_observador_ver(cam)}
    # 069: alem do TIPO da camera, o dono do PEDIDO — o observador so' ve os proprios (um pedido de
    # outra empresa aparecia na tela dele, medido no T004 de 18/12/2026).
    r = catalogo_do_hd(embarcacao_id, usuario=usuario)
    r["catalogos"] = [cat for cat in r["catalogos"] if cat.get("camera_id") in permitidas]
    r["pedidos"] = [p for p in r["pedidos"] if p.get("camera_id") in permitidas]
    return r


def _bytes_do_trecho_parcial(p: dict) -> int:
    """Quantos bytes do trecho já estão em terra (0 = ainda não começou a chegar).

    Enquanto o bordo envia, o arquivo se chama `<id>-<bloco>.mp4`; no fim a rota marca o pedido como
    `enviado` e guarda o nome final em `trecho`. Serve a tela para dizer o progresso.
    """
    if (p.get("estado") or "") != "pedido":
        return int(p.get("bytes") or 0)
    try:
        alvo = hd_dir() / f"{p['id']}-{Path(str(p.get('arquivo') or 'trecho.mp4')).name}"
        return int(alvo.stat().st_size) if alvo.exists() else 0
    except Exception:  # noqa: BLE001
        return 0


def _apagar_parcial_do_pedido(p: dict) -> bool:
    """O parcial que JA' chegou a terra SAI quando o pedido e' encerrado (D-1, dono, 03/12/2026).

    A regra do dono: *"so' mantem na vps o que for gravado; ao final da gravacao, precisa avisar ao cliente
    para ele fazer o download do video, quando ele desligar o sistema ou sair da tela os arquivos serao
    apagados"*. O PEDIDO continua no banco (a trilha e' imutavel); o ARQUIVO em terra vai embora — o cliente
    saiu, nao ha' quem acompanhe, e banda de Starlink Maritime nao se guarda por engano.

    ISTO NAO E' A GUARDA DE 7 DIAS. O parcial abandonado sai na hora (o cliente saiu da tela); o trecho
    que ele DESCARREGOU ou guardou tem prazo (`expurgar_trechos_vencidos`, 7 dias — Q3 de 18/12/2026) e
    BAIXAR NAO APAGA: quem baixou fica na auditoria e o arquivo segue ate' o prazo vencer.
    """
    try:
        alvo = hd_dir() / f"{p['id']}-{Path(str(p.get('arquivo') or 'trecho.mp4')).name}"
        if alvo.exists():
            alvo.unlink()
            return True
    except Exception:  # noqa: BLE001
        pass
    return False


DIAS_DE_GUARDA_DO_TRECHO = 7      # a guarda do trecho em terra (Q3 da 069, dono, 18/12/2026)

# O CACHE DO VIZINHO (D6 da 069, aprovado pelo dono em 18/12/2026): e' SO' da tela "Gravado do HD" — a
# transmissao ao vivo nao tem vizinho nem cache. A linha nasce com `origem='cache'`, NUNCA aparece na lista
# de ninguem (nem do dono), NAO tem guarda de 7 dias e sai INTEIRA (arquivo + linha) quando deixa de ser
# vizinho ou quando a tela para de bater ponto. Guardar e' o unico caminho que a promove para a guarda.
LIMITE_DE_CACHE_POR_SESSAO = 3               # o trecho em foco + 1 vizinho para cada lado (1 min cada)
TETO_DO_CACHE_EM_BYTES = 200 * 1024 * 1024   # teto do cache no disco, todas as sessoes juntas (D6/T023)


def _origem_do_pedido(p) -> str:
    """A origem da linha de `hd_pedidos` — `pedido` quando a coluna nao veio (Row/banco antigo)."""
    try:
        return str(p["origem"] or "pedido")
    except (KeyError, IndexError, TypeError):
        return "pedido"


def _apagar_trecho_do_cache(p: dict) -> bool:
    """O ARQUIVO do cache do vizinho sai (a LINHA quem apaga e' quem chama) — D6/069."""
    try:
        alvo = hd_dir() / str(p.get("trecho") or "")
        if p.get("trecho") and alvo.is_file():
            alvo.unlink()
            return True
    except Exception as e:  # noqa: BLE001
        print("[api] aviso: apagar o cache do vizinho", p.get("id"), type(e).__name__, e, flush=True)
    return False


def _soltar_do_cache(usuario_email: str, camera_id: str, manter: int) -> int:
    """Tira do disco E DO BANCO o cache que saiu da JANELA do vizinho (D6/T023, aprovado 18/12/2026).

    A janela e' o trecho em foco + 1 vizinho para cada lado (`LIMITE_DE_CACHE_POR_SESSAO`). O que sai da
    janela sai INTEIRO — arquivo e linha —, porque a linha de cache nao vira historico nem guarda.
    """
    with conexao() as c:
        linhas = [dict(x) for x in c.execute(
            """SELECT id,trecho FROM hd_pedidos WHERE usuario_email=? AND camera_id=?
               AND COALESCE(origem,'pedido')='cache' ORDER BY criado_em DESC""",
            (usuario_email, camera_id)).fetchall()]
    saiu = 0
    for p in linhas[manter:]:
        _apagar_trecho_do_cache(p)
        _apagar_parcial_do_pedido(p)
        with conexao() as c:
            c.execute("DELETE FROM hd_pedidos WHERE id=?", (p["id"],))
        saiu += 1
    return saiu


def limpar_cache_do_hd_no_teto() -> int:
    """O TETO TOTAL do cache no disco (T023): varias sessoes abertas ao mesmo tempo multiplicam o cache."""
    with conexao() as c:
        linhas = [dict(x) for x in c.execute(
            """SELECT id,trecho,bytes FROM hd_pedidos WHERE COALESCE(origem,'pedido')='cache'
               ORDER BY criado_em""").fetchall()]

    def _tamanho(p: dict) -> int:
        try:
            alvo = hd_dir() / str(p.get("trecho") or "")
            if p.get("trecho") and alvo.is_file():
                return alvo.stat().st_size
        except Exception:  # noqa: BLE001
            pass
        return int(p.get("bytes") or 0)

    total = sum(_tamanho(p) for p in linhas)
    saiu = 0
    for p in linhas:
        if total <= TETO_DO_CACHE_EM_BYTES:
            break
        total -= _tamanho(p)
        _apagar_trecho_do_cache(p)
        _apagar_parcial_do_pedido(p)
        with conexao() as c:
            c.execute("DELETE FROM hd_pedidos WHERE id=?", (p["id"],))
        saiu += 1
    if saiu:
        print(f"[api] teto do cache do vizinho: {saiu} arquivo(s) do mais antigo apagado(s)", flush=True)
    return saiu


def expurgar_cache_do_hd_na_subida() -> int:
    """NA SUBIDA da API o cache do vizinho INTEIRO sai (D6/T023, aprovado 18/12/2026).

    Se o lado terra reiniciou, o vizinho que estava na tela nao e' de ninguem: a linha e o arquivo saem.
    """
    with conexao() as c:
        linhas = [dict(x) for x in c.execute(
            "SELECT id,trecho FROM hd_pedidos WHERE COALESCE(origem,'pedido')='cache'").fetchall()]
    for p in linhas:
        _apagar_trecho_do_cache(p)
        _apagar_parcial_do_pedido(p)
        with conexao() as c:
            c.execute("DELETE FROM hd_pedidos WHERE id=?", (p["id"],))
    return len(linhas)


def expurgar_trechos_vencidos(agora: dt.datetime | None = None) -> list[dict]:
    """A GUARDA DE 7 DIAS DO TRECHO — apaga o ARQUIVO, nunca o pedido nem a auditoria (Q3, dono, 18/12/2026).

    Dono, verbatim: *"7 dias corridos, expurgo real do arquivo, download NAO apaga — so' registra na
    auditoria; a auditoria nunca e' apagada"*. Antes desta funcao a guarda era so' ROTULO da tela: o
    diretorio em terra tinha **1049 arquivos / 10,46 GiB**, com blocos de **17,98 dias** (medido no T002,
    18/12/2026) e o `/api/hd/baixar` entregava trecho vencido normalmente.

    O que sai: o arquivo do trecho e o `trecho` do PEDIDO (fica vazio — a tela para de oferecer o download
    e o `/api/hd/baixar` responde "trecho nao esta' pronto em terra"). O que NAO sai: a LINHA do pedido
    (`hd_pedidos`, com a hora e o dono) e a auditoria — a trilha e' imutavel. Baixar nao chama isto e nao
    apaga nada: o download so' entra na auditoria (`trecho_do_hd_baixado`, T008).
    """
    agora = agora or dt.datetime.now(dt.timezone.utc)
    corte = (agora - dt.timedelta(days=DIAS_DE_GUARDA_DO_TRECHO)).isoformat(timespec="seconds")
    try:
        with conexao() as c:
            velhos = [dict(x) for x in c.execute(
                """SELECT id,camera_id,trecho,usuario_email,criado_em,pronto_em FROM hd_pedidos
                   WHERE COALESCE(trecho,'')<>'' AND COALESCE(origem,'pedido')<>'cache'
                     AND COALESCE(NULLIF(pronto_em,''), criado_em) < ?""",
                (corte,)).fetchall()]
    except Exception as e:  # noqa: BLE001  (a limpeza nunca derruba quem a chamou)
        print("[api] aviso: expurgo do trecho (leitura):", type(e).__name__, e, flush=True)
        return []
    vencidos = []
    for p in velhos:
        alvo = hd_dir() / str(p.get("trecho") or "")
        try:
            if not alvo.is_file():
                continue
            alvo.unlink()
        except Exception as e:  # noqa: BLE001
            print("[api] aviso: expurgo do trecho", p.get("id"), type(e).__name__, e, flush=True)
            continue
        vencidos.append(p)
        with conexao() as c:
            c.execute("UPDATE hd_pedidos SET trecho='' WHERE id=?", (p["id"],))
        auditar(None, "trecho_do_hd_expurgado",
                f"{p.get('camera_id','')} {p.get('trecho','')} (pedido de {p.get('criado_em','')}; "
                f"guarda de {DIAS_DE_GUARDA_DO_TRECHO} dias)", "")
    if vencidos:
        print(f"[api] expurgo do trecho do HD: {len(vencidos)} arquivo(s) vencido(s) apagado(s)", flush=True)
    return vencidos


def marcar_ordens_entregues_pela_flag(embarcacao_id: str, carimbo: str = "") -> int:
    """A LEITURA DA FLAG E' A ENTREGA (dono, 30/11/2026 — medido no banco real da VPS).

    O bordo nao recebe conexao: ele OLHA para terra (`/api/estado-desejado`) e age na diferenca. A fila
    de ordens (`/api/ordens`) e' o canal antigo — o bordo novo nunca a pergunta, e o resultado medido foi:
    **12 ordens de `iniciar` paradas em `estado='pedido'`** (a ultima atendida em 27/11 16:21:32Z) e o
    vigia do lado terra fechando a sessao do cliente com *"a maquina de captura nao concluiu o pedido
    (sem resposta)"* 30 s depois do clique, com o computador de bordo VIVO e gravando.

    Aqui a ordem pendente passa a `entregue` no instante em que o bordo le' a flag: a fila para de
    acumular orfa, o vigia ganha dado verdadeiro (a entrega vale como "o bordo recebeu") e a auditoria
    continua inteira — nada e' apagado, a ordem so' muda de estado, com hora.
    """
    carimbo = carimbo or em_iso()
    with conexao() as c:
        _bOrEntrega2 = ponte_trilha.linhas(c, 'ordens_do_bordo',
                                           "embarcacao_id=? AND estado='pedido'", (embarcacao_id,))
        cur = c.execute("""UPDATE ordens_do_bordo SET estado='entregue', entregue_em=?
                           WHERE embarcacao_id=? AND estado='pedido'""", (carimbo, embarcacao_id))
        ponte_trilha.depois_de_todas(c, _bOrEntrega2)
        return cur.rowcount or 0


def pedidos_de_hd(embarcacao_id: str) -> list:
    """Os trechos que o cliente pediu e o bordo ainda nao enviou (vai no corpo da flag)."""
    with conexao() as c:
        return [{"id": x["id"], "camera_id": x["camera_id"], "arquivo": x["arquivo"]}
                for x in c.execute("""SELECT id,camera_id,arquivo FROM hd_pedidos
                                      WHERE embarcacao_id=? AND estado='pedido' ORDER BY criado_em LIMIT 20""",
                                   (embarcacao_id,)).fetchall()]


def pedir_trecho_do_hd(usuario, camera_id: str, arquivo: str, origem: str = "pedido") -> dict:
    """O cliente pede um trecho do HD do radar: vira pedido para o bordo (quem envia e' o bordo).

    `origem='cache'` e' o VIZINHO da tela "Gravado do HD" (D6/069, aprovado 18/12/2026): nasce como cache,
    nunca aparece na lista de ninguem, nao tem guarda de 7 dias e sai inteiro quando deixa de ser vizinho.
    """
    origem = "cache" if str(origem) == "cache" else "pedido"
    nome = Path(str(arquivo or "")).name
    if not re.match(r"^bloco-\d{8}-\d{6}\.mp4$", nome):
        return {"erro": "trecho invalido: informe um bloco (bloco-AAAAMMDD-HHMMSS.mp4)"}
    with conexao() as c:
        cam = c.execute("SELECT id, embarcacao_id FROM cameras WHERE id=?", (camera_id,)).fetchone()
        if not cam:
            return {"erro": "camera nao encontrada"}
        ja = c.execute("""SELECT id,estado,usuario_email FROM hd_pedidos WHERE camera_id=? AND arquivo=?
                          AND estado IN ('pedido','enviado') ORDER BY criado_em DESC""",
                       (camera_id, nome)).fetchone()
        # O PEDIDO DE OUTRO USUARIO NAO SERVE (069/T009, medido 18/12/2026): o arquivo tem UM dono
        # (`pode_ver_trecho`) e reusar o pedido do colega entregava ao cliente um `id` que ele NAO pode
        # baixar (403) — um pedido que termina sem arquivo. Reusa o pedido DELE (ou de quem opera); de
        # outro, cria um novo (custa uma transmissao, mas o cliente recebe o que pediu).
        if ja and ja["estado"] == "enviado" and _pode_reusar_pedido(usuario, ja):
            return {"ok": True, "ja_tinha": True, "id": ja["id"],
                    "recado": "este trecho ja' esta' em terra: baixe pelo historico"}
        if ja and ja["estado"] == "pedido" and _pode_reusar_pedido(usuario, ja):
            # Ja' existe um pedido VIVO deste bloco: repetir criava um pedido duplicado para o bordo
            # (achado de 26/11/2026). O velho e' fechado por `fechar_pedidos_do_hd_sem_resposta`.
            return {"ok": True, "ja_tinha": True, "id": ja["id"],
                    "recado": "este trecho ja' foi pedido: o PC de captura esta' enviando"}
        if origem == "cache":
            # A JANELA DO VIZINHO (T023): o trecho em foco + 1 para cada lado; o que sai da janela sai do
            # disco na hora, e o teto TOTAL do cache (todas as sessoes juntas) e' varrido junto.
            _soltar_do_cache(usuario["email"], camera_id, LIMITE_DE_CACHE_POR_SESSAO - 1)
            limpar_cache_do_hd_no_teto()
        pid = secrets.token_hex(8)
        # O PEDIDO NASCE COM O BATIMENTO DE AGORA (feature 018): se o cliente pedir e nao acompanhar, o
        # vigia cancela em SEGUNDOS_SEM_BATIMENTO s e o bordo para de mandar o que ninguem esta' vendo —
        # a mesma regra do ao vivo. O batimento e' renovado pela tela de Gravacoes enquanto ela viver.
        agora = em_iso()
        c.execute("""INSERT INTO hd_pedidos
                       (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,criado_em,batimento_em,origem)
                     VALUES (?,?,?,?,?,'pedido',?,?,?)""",
                  (pid, cam["embarcacao_id"], camera_id, nome, usuario["email"], agora, agora, origem))
    if origem == "cache":
        # Acao propria na auditoria: "o sistema pediu sozinho o vizinho" NAO e' "o cliente pediu o trecho".
        auditar(usuario, "trecho_do_hd_cache", f"{camera_id} {nome}", "")
        return {"ok": True, "id": pid, "origem": "cache", "recado": "vizinho em cache"}
    auditar(usuario, "trecho_do_hd_pedido", f"{camera_id} {nome}", "")
    return {"ok": True, "id": pid, "recado": "pedido enviado ao PC de captura: o trecho chega em instantes"}


# --------------------------------------------------- O PEDIDO QUE O BORDO NAO RESPONDE (dono, 26/11/2026)
# Dono, com o print da tela: "esse 'chegando...' parece que está travado". Era: o pedido ficava `pedido`
# para sempre e a tela so' sabia escrever "chegando…". Agora o pedido VELHO vira `sem_resposta`, com o
# motivo escrito, e a tela volta a oferecer "pedir" — nada e' apagado (o historico e a auditoria ficam).
SEGUNDOS_SEM_RESPOSTA_DO_HD_PADRAO = 600.0   # 10 min (decisao do dono, 26/11/2026: P1 = sim)


def segundos_sem_resposta_do_hd() -> float:
    """Quanto o pedido de um trecho espera o bordo responder (env `LECSOR_MINUTOS_SEM_RESPOSTA_HD`)."""
    bruto = (os.environ.get("LECSOR_MINUTOS_SEM_RESPOSTA_HD") or "").strip()
    if not bruto:
        return SEGUNDOS_SEM_RESPOSTA_DO_HD_PADRAO
    try:
        minutos = float(bruto)
    except Exception:  # noqa: BLE001
        return SEGUNDOS_SEM_RESPOSTA_DO_HD_PADRAO
    return max(60.0, minutos * 60.0) if minutos > 0 else SEGUNDOS_SEM_RESPOSTA_DO_HD_PADRAO


def _idade_em_segundos(carimbo) -> int | None:
    """Ha' quantos segundos o carimbo ISO (UTC) foi escrito. A tela mostra o pedido ENVELHECENDO."""
    try:
        quando = dt.datetime.fromisoformat(str(carimbo))
        if quando.tzinfo is None:
            quando = quando.replace(tzinfo=dt.timezone.utc)
        return max(0, int((dt.datetime.now(dt.timezone.utc) - quando).total_seconds()))
    except Exception:  # noqa: BLE001
        return None


def fechar_pedidos_do_hd_sem_resposta(agora: dt.datetime | None = None) -> list[dict]:
    """Fecha os pedidos de trecho que o bordo nao respondeu no prazo (padrao 10 min).

    O pedido NAO e' apagado: ele passa a `sem_resposta` com o motivo (e vai para a auditoria). A tela
    volta a oferecer "pedir" e o cliente nunca fica olhando um "chegando…" eterno.
    """
    limite_s = segundos_sem_resposta_do_hd()
    agora = agora or dt.datetime.now(dt.timezone.utc)
    corte = (agora - dt.timedelta(seconds=limite_s)).isoformat(timespec="seconds")
    minutos = int(round(limite_s / 60.0))
    motivo = (f"o computador de captura nao respondeu em {minutos} min — a embarcacao pode estar sem "
              "bordo no ar ou o trecho ja' saiu do HD dela")
    with conexao() as c:
        velhos = [dict(x) for x in c.execute(
            """SELECT id,embarcacao_id,camera_id,arquivo,criado_em FROM hd_pedidos
               WHERE estado='pedido' AND criado_em <> '' AND criado_em < ?""", (corte,)).fetchall()]
        for p in velhos:
            c.execute("UPDATE hd_pedidos SET estado='sem_resposta', motivo=?, pronto_em=? WHERE id=?",
                      (motivo, em_iso(agora), p["id"]))
    for p in velhos:
        auditar(None, "trecho_do_hd_sem_resposta",
                f"{p['camera_id']} {p['arquivo']} (pedido de {p['criado_em']})", "")
    return velhos


def fechar_pedidos_do_hd_sem_batimento(agora: dt.datetime | None = None) -> list[dict]:
    """Ninguem acompanhando: o pedido do trecho do HD e' CANCELADO (feature 018, dono, 03/12/2026).

    A regra do AO VIVO vale igual aqui: a tela de Gravacoes manda o "estou aqui" enquanto esta' aberta (e
    visivel); sem batimento por `SEGUNDOS_SEM_BATIMENTO` (60 s) o pedido e' cancelado — e o bordo PARA de
    enviar sem o app de captura mudar uma linha, porque `pedidos_de_hd()` so' oferece o que esta' em
    `estado='pedido'`. Cobre sair da tela, fechar a aba, fechar o computador e cair a conexao.

    O pedido NAO e' apagado: passa a `cancelado` com o motivo (e vai para a auditoria, que e' imutavel).
    O ARQUIVO parcial que ja' chegou a terra SAI (D-1 — regra do dono: "quando ele desligar o sistema ou sair
    da tela os arquivos serao apagados").
    """
    agora = agora or dt.datetime.now(dt.timezone.utc)
    corte = (agora - dt.timedelta(seconds=SEGUNDOS_SEM_BATIMENTO)).isoformat(timespec="seconds")
    motivo = (f"voce saiu da tela de Gravacoes por mais de {SEGUNDOS_SEM_BATIMENTO} s "
              "(ou a tela foi fechada) — o envio do trecho foi cancelado")
    with conexao() as c:
        velhos = [dict(x) for x in c.execute(
            """SELECT id,embarcacao_id,camera_id,arquivo,usuario_email,criado_em,COALESCE(origem,'pedido') AS origem
               FROM hd_pedidos WHERE estado IN ('pedido','pedindo')
                 AND COALESCE(NULLIF(batimento_em,''), criado_em) < ?""",
            (corte,)).fetchall()]
        for p in velhos:
            if p["origem"] == "cache":
                # O CACHE NAO E' GUARDA (D6/069): a linha do vizinho sai INTEIRA — se ficasse cancelada
                # viraria historico na tela, e o dono foi explicito: cache nao aparece na lista de ninguem.
                c.execute("DELETE FROM hd_pedidos WHERE id=?", (p["id"],))
            else:
                c.execute("UPDATE hd_pedidos SET estado='cancelado', motivo=?, pronto_em=? WHERE id=?",
                          (motivo, em_iso(agora), p["id"]))
    for p in velhos:
        if p["origem"] == "cache":
            _apagar_trecho_do_cache(p)
            _apagar_parcial_do_pedido(p)
            auditar(None, "trecho_do_hd_cache_expirado",
                    f"{p['camera_id']} {p['arquivo']} (sem batimento: a linha e o arquivo sairam)", "")
            continue
        auditar(None, "trecho_do_hd_sem_batimento",
                f"{p['camera_id']} {p['arquivo']} (ninguem acompanhando; pedido de {p['criado_em']})", "")
        _apagar_parcial_do_pedido(p)
    return velhos


# A BANDA QUE O TRECHO DO HD ESTA' USANDO (feature 018, dono, 03/12/2026: "quando estou vendo as gravacoes
# do HD nao estou tendo a medicao da banda utilizada"). A conta e' a MESMA do bloco ja' gravado
# (`bytes x 8 / segundos` em kbps), sobre o que CHEGOU — nunca sobre o alvo declarado pelo admin. O
# `kbps_agora` compara com a medida anterior para a taxa da janela que passou (o numero sobe e desce
# enquanto o arquivo cresce). Guarda, por pedido, a ultima medida e o carimbo dela.
_BANDA_DO_HD: dict[str, tuple] = {}


def _banda_do_pedido(p: dict) -> dict:
    chegados = _bytes_do_trecho_parcial(p)
    segundos = _idade_em_segundos(p.get("criado_em")) or 0
    kbps_medio = round(chegados * 8 / segundos / 1000) if (chegados > 0 and segundos > 0) else 0
    pid = str(p.get("id") or "")
    agora = dt.datetime.now(dt.timezone.utc).timestamp()
    kbps_agora = 0
    anterior = _BANDA_DO_HD.get(pid)
    if anterior and agora > anterior[0] and chegados >= anterior[1]:
        ganho = chegados - anterior[1]
        if ganho > 0:
            kbps_agora = round(ganho * 8 / (agora - anterior[0]) / 1000)
    _BANDA_DO_HD[pid] = (agora, chegados)
    return {"segundos": int(segundos), "bytes_chegados": int(chegados),
            "kbps_medio": kbps_medio, "kbps_agora": kbps_agora}


# --------------------------------------------------------------------------------------------
# CONFIGURACAO PUBLICADA POR TERRA (0.8.0, aprovado em 19/11/2026)
# O dono: "eu configuraria tudo pelo meu usuario admin, pela premissa de nao enviar nada para bordo, o
# app a bordo precisa buscar o tempo todo as atualizacoes". Mesmo desenho da flag: terra PUBLICA (com
# `versao`), o bordo OLHA, aplica SO' a diferenca e CONFIRMA o que aplicou.
# --------------------------------------------------------------------------------------------
CHAVES_DE_CONFIG = ("alvo_kbps", "teto_s", "gravacao_continua", "transmitir", "rotulo", "varrer",
                    "hd_disco", "hd_cota_gb", "hd_cameras", "fps", "resolucao")
# `hd_cameras` (dono, 07/12/2026): "eu solicitei já há muito tempo essa alteração, o admin pode
# selecionar as câmeras que serão gravadas além do radar de óleo". Ate' aqui a lista vinha SO' da
# INSTALACAO (`LECSOR_HD_CAMERAS`) — agora o admin publica e o bordo obedece (`cameras_de_gravacao`).
# `varrer` (dono, 26/11/2026): "nesta tela preciso também de um botão para refazer varredura... o app de
# captura precisa refazer a varredura das câmeras, mas apenas inclui as que não estão aparecendo".
# O pedido viaja pela configuracao publicada (o terra NAO abre conexao para o bordo, o bordo OLHA),
# o bordo roda `varredura_do_bordo.varrer()` — que so' ACRESCENTA — e confirma o que fez.
CHAVE_VARRER = "varrer"
# A PENDENCIA TEM TETO E DECLARA A IDADE (075 F9/RN-47; dono, 29/12/2026: *"varredura expira declarando a
# idade — pedido de 4 dias esperando bordo que não vem é ruído, não pendência"*). Passado o teto, o pedido
# nao e' mais pendencia: e' HISTORICO, e a tela declara a idade em vez de "aguardando o bordo". O teto e'
# declarado aqui e viaja na resposta (`expirada`), para a tela nao inventar regra propria.
TETO_PENDENCIA_S = 24 * 3600
VALORES_DE_ALVO = ("3000", "2500", "2000", "1500", "1200", "1000", "800", "500", "300")   # a banda do produto, fechada (3 / 2,5 / 2 Mbps pedidos pelo dono em 26/11/2026)
# O NOME da camera (dono, 23/11/2026): "a captura pega as informações e replica no app de captura,
# inclusive os nomes das câmeras". É a chave `rotulo` — o admin escreve o nome em terra e o bordo
# APLICA no cadastro local (e a varredura passa a respeitar o nome escolhido, em vez de reescrevê-lo
# com o nome do dispositivo a cada rodada).
LIMITE_NOME_CAMERA = 120
CHAVE_NOME_CAMERA = "rotulo"
# FPS E RESOLUCAO PUBLICADOS PELO ADMIN (feature 063, dono 14/12/2026). Ate' aqui as duas ficavam
# SO' no ambiente do bordo (`LECSOR_HD_FPS`/`LECSOR_HD_RESOLUCAO`) — o admin nao tinha onde escolher e
# o gravador nunca obedecia a tela. O dono: *"precisamos garantir que o que o admin definir sera'
# aplicado no bordo, tanto fps, quanto bitrate..."*. A faixa e' a lei do produto (o proprio
# `ajuste_encode` do envio diz "30 fps: menos de 30 fica ruim, 60 gasta banda"); a resolucao e' a
# lista que as cameras do bordo entregam. O ambiente vira so' o padrao de fabrica.
CHAVE_FPS = "fps"
CHAVE_RESOLUCAO = "resolucao"
FPS_MIN, FPS_MAX = 1, 30
VALORES_DE_RESOLUCAO = ("640x480", "1280x720", "1920x1080")


def versao_do_app() -> str:
    """A versao do app NESTE lado. Ordem: `LECSOR_VERSAO_APP` (o Electron escreve no boot, em
    `desktop/main.js`), depois o arquivo `VERSION` da raiz (que o deploy do lado terra leva junto) e, por
    ultimo, o `desktop/package.json` do repositorio. Se nada existir, devolve "" — nunca chuta.

    Existe por causa do que o dono viu em 26/11/2026: o admin mostrava "gravação contínua: publicada
    LIGADA" e o bordo respondia "nada sera' gravado" **com o texto da versao antiga** — o PC de captura
    estava na 0.25.0 e nada no produto dizia isso. Sem a versao, "nao grava" e' indistinguivel de "nao
    grava porque o app esta' velho".
    """
    v = (os.environ.get("LECSOR_VERSAO_APP") or "").strip()
    if v:
        return v
    for p in (RAIZ / "VERSION", RAIZ / "desktop" / "package.json"):
        try:
            if not p.exists():
                continue
            if p.name == "package.json":
                return str(json.loads(p.read_text(encoding="utf-8")).get("version") or "").strip()
            return p.read_text(encoding="utf-8").strip()
        except Exception:  # noqa: BLE001
            continue
    return ""


def versao_em_trio(versao: str) -> tuple:
    """'0.25.0' -> (0, 25, 0). Devolve () quando nao der para comparar (nada de adivinhar)."""
    partes = [int(p) for p in re.split(r"[^0-9]+", str(versao or "").strip()) if p != ""]
    return tuple(partes)


def comparar_versao(do_bordo: str, publicada: str) -> dict:
    """O app do PC de captura esta' ANTIGO? Devolve `desatualizado` (True/False/None) + o motivo.

    `None` = nao se sabe (o bordo nao informou a versao, ou a versao nao e' comparavel) — e isso NAO
    pode virar um "esta' tudo certo": o silencio de um app velho e' justamente o caso a denunciar.
    """
    b, p = str(do_bordo or "").strip(), str(publicada or "").strip()
    if not b:
        return {"desatualizado": None,
                "motivo": "o bordo ainda nao informou a versao do app (pode ser um app antigo)"}
    if not p:
        return {"desatualizado": None,
                "motivo": f"esta tela nao sabe a versao publicada (o bordo esta' na v{b})"}
    tb, tp = versao_em_trio(b), versao_em_trio(p)
    if not tb or not tp:
        return {"desatualizado": None,
                "motivo": f"nao consegui comparar as versoes (bordo v{b}, publicada v{p})"}
    if tb < tp:
        return {"desatualizado": True,
                "motivo": f"o PC de captura esta' na v{b} e a publicada e' a v{p} — atualizar o app de captura"}
    return {"desatualizado": False, "motivo": ""}


def _versao_do_bordo(embarcacao_id: str) -> str:
    """A ultima versao que o PC de captura contou de si mesmo (`saude_bordo.versao_app`).

    Se ESTA maquina e' a de captura (o app a bordo, `LECSOR_EMBARCACAO_BORDO`), quem sabe a versao e' ela
    mesma — e o retrato local pode nem existir.
    """
    if (os.environ.get("LECSOR_EMBARCACAO_BORDO") or "").strip() == (embarcacao_id or "").strip():
        return versao_do_app()
    with conexao() as c:
        linha = c.execute("""SELECT versao_app FROM saude_bordo WHERE embarcacao_id=?
                             ORDER BY id DESC LIMIT 1""", ((embarcacao_id or "").strip(),)).fetchone()
    return str((linha["versao_app"] if linha else "") or "").strip()


def _maquina_licenciada(embarcacao_id: str) -> str:
    """A maquina de captura que a licenca ATIVA desta embarcacao registrou (o produto permite 1 PC).

    Serve para o painel nao mostrar a resposta de OUTRA maquina (dono, 07/12/2026: um notebook de teste
    com app antigo anunciava como bordo da mesma embarcacao e a resposta dele sobrescrevia a do PC de
    captura). O id e' o mesmo que o bordo manda em `/api/config-aplicada` (`licenca.maquina()`).
    """
    with conexao() as c:
        x = c.execute("""SELECT u.maquina FROM licenca_usos u JOIN licencas l ON l.id=u.licenca_id
                          WHERE l.embarcacao_id=? AND l.status='ativa'
                          ORDER BY u.ultimo_em DESC LIMIT 1""", (embarcacao_id,)).fetchone()
    return str(x["maquina"] or "") if x else ""


def config_publicada(embarcacao_id: str) -> dict:
    """O que TERRA quer (com a versao maxima) + o que o BORDO ja' contou que aplicou.

    Leva junto a **versao do app do bordo** e a **deste lado**: e' o que deixa a tela dizer "publicada
    LIGADA, mas o PC de captura esta' na v0.25.0 (a publicada e' a v0.27.0)" em vez de mostrar um
    "o bordo: nada sera' gravado" que parece defeito do produto.
    """
    with conexao() as c:
        chaves = [dict(x) for x in c.execute(
            """SELECT camera_id,chave,valor,versao,origem,atualizado_em FROM config_bordo
               WHERE embarcacao_id=? ORDER BY camera_id,chave""", (embarcacao_id,)).fetchall()]
        linhas_aplicadas = [dict(x) for x in c.execute(
            """SELECT camera_id,chave,valor,versao,motivo,atualizado_em,maquina FROM config_aplicada_bordo
               WHERE embarcacao_id=? ORDER BY camera_id,chave""", (embarcacao_id,)).fetchall()]
    # A RESPOSTA E POR MAQUINA (dono, 07/12/2026): vale a maquina da licenca (1 PC por embarcacao). O
    # que nao se identifica (app antigo, sem `maquina`) so' entra se a maquina licenciada nao respondeu
    # — e' o que mantem o painel dos bordos que ainda nao atualizaram.
    maq_lic = _maquina_licenciada(embarcacao_id)
    if maq_lic:
        do_pc = {(x["camera_id"], x["chave"]) for x in linhas_aplicadas if x["maquina"] == maq_lic}
        aplicadas = [x for x in linhas_aplicadas
                     if x["maquina"] == maq_lic
                     or (not x["maquina"] and (x["camera_id"], x["chave"]) not in do_pc)]
    else:
        aplicadas = linhas_aplicadas
    local = (os.environ.get("LECSOR_EMBARCACAO_BORDO") or "").strip() == (embarcacao_id or "").strip()
    do_bordo = _versao_do_bordo(embarcacao_id)
    publicada = versao_do_app() if not local else ""
    comp = comparar_versao(do_bordo, publicada)
    # 075 F9/RN-47: cada chave publicada viaja com a IDADE (em segundos, do carimbo de `atualizado_em`) e a
    # ORIGEM (`origem` = o usuario do admin que publicou; o app antigo nao gravava e vem vazio). O pedido de
    # varredura que passou do teto deixa de ser pendencia e vira historico DECLARADO (`expirada`).
    agora = dt.datetime.now(dt.timezone.utc)
    for x in chaves:
        x["idade_s"] = _idade_em_segundos(x.get("atualizado_em"), agora)
        if str(x.get("chave") or "") != CHAVE_VARRER:
            continue
        if x["idade_s"] is None:
            continue
        aplicou_v = next((int(a["versao"]) for a in aplicadas
                          if str(a["chave"]) == CHAVE_VARRER and int(a["versao"] or 0) >= int(x["versao"] or 0)),
                         None)
        x["pendente"] = aplicou_v is None
        x["expirada"] = bool(x["pendente"] and x["idade_s"] > TETO_PENDENCIA_S)
    return {"embarcacao_id": embarcacao_id, "versao": max([int(x["versao"]) for x in chaves], default=0),
            "chaves": chaves, "aplicadas": aplicadas,
            "lado": "bordo" if local else "terra",
            "versao_do_bordo": do_bordo, "versao_publicada": publicada,
            "bordo_desatualizado": comp["desatualizado"], "motivo_da_versao": comp["motivo"]}


def _idade_em_segundos(carimbo, agora=None) -> "int | None":
    """A idade de um carimbo ISO em segundos (o que a tela desenha como "ha N dias"). Sem carimbo legivel,
    devolve None — nunca zero com cara de "agora". """
    if not carimbo:
        return None
    try:
        t = dt.datetime.fromisoformat(str(carimbo).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return max(0, int(((agora or dt.datetime.now(dt.timezone.utc)) - t).total_seconds()))


def limpeza_de_teste(embarcacao_id: str, confirmar: bool = False, usuario=None, ip: str = "") -> dict:
    """A LIMPEZA DO CADASTRO DE TESTE, COM CAMINHO NOMEADO E BACKUP (075 F9/RN-48; dono, 29/12/2026:

        "limpeza de cadastro de teste precisa de caminho nomeado com backup, como a limpeza de 28/12"
        e, na resposta 15: "botão no admin com backup e auditoria".

    O que SAI (e so' isso): as cameras de PROVA desta embarcacao (`id` comecando com `vivo-`) — as que os
    testes de bancada criam — e a DUPLICATA por rotulo (duas linhas para a MESMA entrada de video: fica a que
    tem transmissao; sem transmissao, a primeira por id). O que NAO se toca: transmissoes, auditoria e
    qualquer camera que nao seja `vivo-*` (a regra do dono: "o 'nada e apagado' refere-se a logs de
    historico").

    Backup CONSISTENTE antes (`sqlite3.Connection.backup`, nao copia de arquivo) e UMA linha na auditoria
    (`dados_de_teste_apagados`) — a trilha de quem apagou o que. Nasce em SECO: so' `confirmar=True` apaga.
    """
    emb = (embarcacao_id or "").strip()
    if not emb:
        return {"erro": "informe a embarcacao"}
    with conexao() as c:
        antes = [dict(x) for x in c.execute(
            "SELECT id, rotulo FROM cameras WHERE embarcacao_id=? ORDER BY id", (emb,)).fetchall()]
        prova = [x["id"] for x in antes if str(x["id"]).startswith("vivo-")]
        por_rotulo: dict = {}
        for x in antes:
            por_rotulo.setdefault(str(x["rotulo"] or ""), []).append(x["id"])
        duplicata = []
        for rotulo, ids in por_rotulo.items():
            if len(ids) < 2 or not rotulo:
                continue
            candidatas = [x for x in ids if x not in prova]
            if len(candidatas) < 2:
                continue
            com_trafego = [cid for cid in candidatas if c.execute(
                "SELECT COUNT(*) FROM transmissoes WHERE camera_id=?", (cid,)).fetchone()[0]]
            manter = com_trafego[0] if com_trafego else sorted(candidatas)[0]
            duplicata += [cid for cid in candidatas if cid != manter]
    sair = sorted(set(prova) | set(duplicata))
    r = {"ok": True, "embarcacao_id": emb, "seco": not confirmar, "cameras_antes": len(antes),
         "prova": sorted(prova), "duplicata": sorted(duplicata), "sair": sair,
         "mantidas": [x["id"] for x in antes if x["id"] not in sair]}
    if not confirmar:
        return r
    if not sair:
        r["motivo"] = "nada a limpar nesta embarcacao"
        return r
    carimbo = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")
    backup = f"{BANCO}.antes-limpeza-{carimbo}"
    origem_db = sqlite3.connect(BANCO)
    try:
        destino = sqlite3.connect(backup)
        try:
            origem_db.backup(destino)          # CONSISTENTE (a API do sqlite, nao copia de arquivo)
        finally:
            destino.close()
    finally:
        origem_db.close()
    with conexao() as c:
        for cid in sair:
            c.execute("DELETE FROM cameras WHERE id=? AND embarcacao_id=?", (cid, emb))
    r["backup"] = backup
    r["apagadas"] = sair
    auditar(usuario, "dados_de_teste_apagados",
            f"{emb}: {len(sair)} camera(s) de prova/duplicata fora do cadastro "
            f"({', '.join(sair)}); backup {backup}", ip or "")
    return r


def publicar_config(embarcacao_id: str, camera_id: str, chave: str, valor: str, origem: str = "") -> dict:
    """Publica (ou muda) UMA chave para o bordo. A `versao` sobe a cada publicacao — e' o que faz o
    bordo distinguir "nova" de "ja' tenho". Valida na borda: chave conhecida e valor dentro do produto."""
    emb = (embarcacao_id or "").strip()
    cam = (camera_id or "").strip()
    chave = (chave or "").strip()
    valor = str(valor if valor is not None else "").strip()
    if not emb:
        return {"erro": "informe a embarcacao"}
    if chave not in CHAVES_DE_CONFIG:
        return {"erro": f"chave desconhecida: {chave!r} (conhecidas: {', '.join(CHAVES_DE_CONFIG)})"}
    if chave == "alvo_kbps":
        if not cam:
            return {"erro": "alvo_kbps e' por camera: informe camera_id"}
        if valor not in VALORES_DE_ALVO:
            return {"erro": f"alvo fora da lista do produto: {valor!r} (use {', '.join(VALORES_DE_ALVO)})"}
    if chave in (CHAVE_FPS, CHAVE_RESOLUCAO):
        # FPS E RESOLUCAO (feature 063, dono 14/12/2026): a mesma faixa do produto que o bordo aplica,
        # validada TAMBEM aqui — o admin ve a recusa na hora de publicar, nao so' o bordo engolindo.
        if not cam:
            return {"erro": f"{chave} e' por camera: informe camera_id"}
        if chave == CHAVE_FPS:
            try:
                n = int(float(valor or 0))
            except (TypeError, ValueError):
                return {"erro": f"fps nao e' numero: {valor!r}"}
            if not FPS_MIN <= n <= FPS_MAX:
                return {"erro": f"fps fora da faixa do produto ({FPS_MIN} a {FPS_MAX}) — veio {valor!r}"}
            valor = str(n)
        elif valor not in VALORES_DE_RESOLUCAO:
            return {"erro": f"resolucao fora da lista do produto: {valor!r} "
                            f"(use {', '.join(VALORES_DE_RESOLUCAO)})"}
    if chave == "gravacao_continua":
        # GRAVACAO CONTINUA DO RADAR (dono, 26/11/2026: "sim, botao ligar/desligar + indicador"). E' da
        # EMBARCACAO (quem grava e' o PC de captura dela) e o valor e' 0/1. O bordo OLHA, aplica e confirma
        # — o terra nunca abre conexao para o bordo.
        if cam:
            return {"erro": "gravacao_continua e' da embarcacao: a gravacao e' do HD da maquina (sem camera_id)"}
        if valor not in ("0", "1"):
            return {"erro": f"gravacao_continua aceita 0 (desligar) ou 1 (ligar) — veio {valor!r}"}
    if chave == "hd_disco":
        # QUAL DISCO (dono, 27/11/2026 — D1: "o PC mede e propoe", D3: um disco grava nele, com dois ou
        # mais o admin escolhe). E' da EMBARCACAO (os discos sao do PC de captura) e o valor e' a RAIZ do
        # volume que o proprio bordo mediu (`C:\` ... e `""` = a pasta do aplicativo, o padrao). Nao passa
        # caminho de arquivo, nem camera, nem credencial.
        if cam:
            return {"erro": "hd_disco e' da embarcacao: quem tem os discos e' o PC de captura (sem camera_id)"}
        if "\n" in valor or "\r" in valor or len(valor) > 120:
            return {"erro": "o disco vem em uma linha de ate 120 caracteres"}
    if chave == "hd_cota_gb":
        # QUANTO DO DISCO (dono, 27/11/2026 — D2: GB). Vazio = sem cota escolhida (o produto usa o padrao).
        if cam:
            return {"erro": "hd_cota_gb e' da embarcacao: a cota e' do disco da gravacao (sem camera_id)"}
        if valor:
            try:
                cota = float(valor)
            except (TypeError, ValueError):
                return {"erro": f"hd_cota_gb precisa ser um numero em GB — veio {valor!r}"}
            if not 0.1 <= cota <= 100000:
                return {"erro": "hd_cota_gb fora da faixa do produto (0,1 a 100000 GB)"}
            valor = f"{cota:g}"
    if chave == "hd_cameras":
        # QUAIS CAMERAS GRAVAM (dono, 07/12/2026): "o admin pode selecionar as câmeras que serão gravadas
        # além do radar de óleo". E' da EMBARCACAO e vem numa linha, ids separados por virgula — vazio =
        # a instalacao decide (o padrao do produto). NUNCA passa IP, senha, caminho ou credencial: so' id.
        if cam:
            return {"erro": "hd_cameras e' da embarcacao: quem grava e' o PC de captura (sem camera_id)"}
        if any(ch in valor for ch in (chr(10), chr(13))) or len(valor) > 500:
            return {"erro": "as cameras vem em uma linha de ate 500 caracteres"}
    if chave == "transmitir":
        # Ligar/desligar a transmissao de UMA camera: e' o que o dono chama de "quais cameras transmitem".
        if not cam:
            return {"erro": "transmitir e' por camera: informe camera_id"}
        if valor not in ("0", "1"):
            return {"erro": f"transmitir aceita 0 ou 1 (veio {valor!r})"}
    if chave == "teto_s":
        # O TETO DA TRANSMISSAO e' POR CAMERA (dono, 09/12/2026: "isso precisa ser definido por camera,
        # nao por embarcacao e nem por empresa"). VAZIO = SEM LIMITE: a transmissao segue enquanto a
        # tela do cliente estiver aberta — quem a encerra e' a regra do batimento de 60 s fora da tela
        # e o bordo mudo.
        if not cam:
            return {"erro": "teto_s e' por camera: informe camera_id"}
        valor = valor or "0"
        try:
            n = int(float(valor))
        except (TypeError, ValueError):
            return {"erro": "teto_s precisa ser um numero de segundos (0 = sem limite)"}
        if n and not 60 <= n <= 7200:
            return {"erro": "teto_s fora da faixa do produto (0 = sem limite, ou 60 a 7200 s)"}
        valor = str(n)
    if chave == CHAVE_VARRER:
        # "REFAZER VARREDURA" (dono, 26/11/2026): a chave e' da EMBARCACAO (quem varre e' o PC de
        # captura dela) e o valor e' so' uma MARCA (a hora do pedido, para a tela e o bordo verem que
        # este pedido e' novo). O trabalho e' do bordo: ele roda a varredura, que so' ACRESCENTA.
        if cam:
            return {"erro": "varrer e' da embarcacao: a varredura olha a maquina toda (sem camera_id)"}
        if not valor:
            valor = em_iso()
        if "\n" in valor or "\r" in valor or len(valor) > 40:
            return {"erro": "marca do pedido invalida (uma linha de ate 40 caracteres)"}
    if chave == CHAVE_NOME_CAMERA:
        # O nome vai para o cadastro da camera NO BORDO: recusa o que nao e' nome (vazio, quebra de
        # linha, grande demais) aqui, na borda de quem publica — nunca "achei que apliquei".
        if not cam:
            return {"erro": "o nome e' por camera: informe camera_id"}
        if "\n" in valor or "\r" in valor or "\t" in valor:
            return {"erro": "o nome de uma linha so' (sem quebra de linha nem tabulacao)"}
        if not valor:
            return {"erro": "o nome nao pode ficar vazio"}
        if len(valor) > LIMITE_NOME_CAMERA:
            return {"erro": f"o nome cabe em {LIMITE_NOME_CAMERA} caracteres (veio com {len(valor)})"}
    with conexao() as c:
        if not c.execute("SELECT 1 FROM embarcacoes WHERE id=?", (emb,)).fetchone():
            return {"erro": f"embarcacao inexistente: {emb}"}
        if cam and not c.execute("SELECT 1 FROM cameras WHERE id=?", (cam,)).fetchone():
            return {"erro": f"camera inexistente nesta embarcacao: {cam}"}
        # O SELECT traz a linha inteira (nao so' a versao): o hook da trilha compara o VALOR
        # para nao registrar "publicada" quando o valor nao mudou (feature 067, T041).
        _bConfig = ponte_trilha.antes_de(
            c, 'config_bordo', "embarcacao_id=? AND camera_id=? AND chave=?", (emb, cam, chave))
        linha = c.execute("""SELECT * FROM config_bordo
                             WHERE embarcacao_id=? AND camera_id=? AND chave=?""", (emb, cam, chave)).fetchone()
        versao = int(linha["versao"]) + 1 if linha else 1
        c.execute("""INSERT INTO config_bordo (embarcacao_id,camera_id,chave,valor,versao,origem,atualizado_em)
                     VALUES (?,?,?,?,?,?,?)
                     ON CONFLICT(embarcacao_id,camera_id,chave) DO UPDATE SET valor=excluded.valor,
                       versao=excluded.versao, origem=excluded.origem, atualizado_em=excluded.atualizado_em""",
                  (emb, cam, chave, valor, versao, origem or "", em_iso()))
        ponte_trilha.depois_de(c, _bConfig)
    return {"ok": True, "embarcacao_id": emb, "camera_id": cam, "chave": chave, "valor": valor,
            "versao": versao}


def _modulo_da_gravacao_continua():
    """O modulo do HD do radar (`ground/gravacao_continua.py`), se este pacote tiver. Guardado."""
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


def _sem_acento_curto(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode().strip().lower()


def _dispositivo_da_camera_do_radar(cam: dict) -> dict:
    """O dispositivo de VÍDEO desta máquina que serve a câmera do radar do cadastro.

    O casamento é pelo ID (o mesmo que a varredura dá a cada dispositivo) e, se não casar, pelo NOME que
    o admin deu. Sem casar, devolve VAZIO com o motivo — nunca um dispositivo "mais ou menos".
    """
    try:
        import ingestao
        import varredura_do_bordo as v
    except Exception as e:  # noqa: BLE001
        return {"dispositivo": "", "origem": "",
                "motivo": f"nao consegui ler os dispositivos desta maquina ({type(e).__name__}: {e})"}
    try:
        d = ingestao.listar_dispositivos()
    except Exception as e:  # noqa: BLE001
        return {"dispositivo": "", "origem": "",
                "motivo": f"nao consegui listar os dispositivos desta maquina ({type(e).__name__}: {e})"}
    dispositivos = list(d.get("dispositivos") or [])
    if not dispositivos:
        return {"dispositivo": "", "origem": "",
                "motivo": d.get("motivo") or d.get("erro")
                or "o ffmpeg nao encontrou dispositivo de video nesta maquina"}
    for x in dispositivos:
        try:
            if v._id_da_camera(x, set()) == cam["id"]:      # o MESMO dispositivo (id estavel)
                return {"dispositivo": (x.get("seletor") or x.get("video") or "").strip(), "origem": "tipo",
                        "nome": (x.get("video") or "").strip()}
        except Exception:  # noqa: BLE001
            continue
    nome = _sem_acento_curto(cam.get("rotulo") or "")
    if nome:
        for x in dispositivos:                              # o NOME que o admin criou em terra
            alvo = _sem_acento_curto(x.get("video") or "")
            if alvo and (nome == alvo or nome in alvo):
                return {"dispositivo": (x.get("seletor") or x.get("video") or "").strip(), "origem": "nome",
                        "nome": (x.get("video") or "").strip()}
    vistos = ", ".join((x.get("video") or "?") for x in dispositivos[:5])
    return {"dispositivo": "", "origem": "",
            "motivo": f"a camera '{(cam.get('rotulo') or cam.get('id'))}' (tipo radar) nao casou com nenhum "
                      f"dispositivo desta maquina; vi: {vistos}"}


def dispositivo_do_radar(camera: str = "") -> dict:
    """O dispositivo de vídeo do radar resolvido pelo CADASTRO desta máquina (dono, 26/11/2026).

    "ele precisa detectar pelo nome que eu crio em terra ou pelo tipo que e' selecionado do app do
    admin": **o TIPO manda** — a câmera marcada como `radar` no app do admin decide o dispositivo do HD.
    Se nada casar, NÃO há dispositivo e a resposta traz o MOTIVO (nunca um "ligada" que não grava).

    Com o nome da câmera da vez (feature 010, F4) o dispositivo é o DELA: cada instância do gravador
    recebe a câmera física que lhe cabe — sem isto, a segunda instância tentaria a MESMA câmera (o
    dispositivo é o recurso exclusivo). Sem o nome, vale o de sempre (o radar do cadastro).
    """
    alvo = str(camera or "").strip()
    try:
        with conexao() as c:
            if alvo:
                radares = [dict(x) for x in c.execute(
                    "SELECT id,embarcacao_id,rotulo,tipo,tipo_definido_pelo_admin,ativo FROM cameras "
                    "WHERE id=? OR tipo=? OR rotulo=? ORDER BY tipo_definido_pelo_admin DESC, ativo DESC, id",
                    (alvo, alvo, alvo)).fetchall()]
                if not radares:
                    return {"dispositivo": "", "origem": "", "camera": "", "rotulo": "",
                            "motivo": f"nao ha' camera '{alvo}' no cadastro desta maquina (a lista de cameras "
                                      f"que gravam vem da instalacao — veja `LECSOR_HD_CAMERAS`)"}
            else:
                radares = [dict(x) for x in c.execute(
                    "SELECT id,embarcacao_id,rotulo,tipo,tipo_definido_pelo_admin,ativo FROM cameras "
                    "WHERE tipo='radar' ORDER BY tipo_definido_pelo_admin DESC, ativo DESC, id").fetchall()]
                if not radares:
                    return {"dispositivo": "", "origem": "", "camera": "", "rotulo": "",
                            "motivo": "nenhuma camera esta marcada como 'radar de óleo' no app do admin"}
            cam = radares[0]
            guardado = c.execute("SELECT valor FROM config_local WHERE camera_id=? AND chave='dispositivo'",
                                 (cam["id"],)).fetchone()
    except Exception as e:  # noqa: BLE001
        return {"dispositivo": "", "origem": "", "camera": "", "rotulo": "",
                "motivo": f"nao consegui ler o cadastro desta maquina ({type(e).__name__}: {e})"}
    base = {"camera": cam["id"], "rotulo": cam.get("rotulo") or ""}
    if guardado and str(guardado["valor"] or "").strip():
        return {**base, "dispositivo": str(guardado["valor"]).strip(), "origem": "cadastro", "motivo": ""}
    achado = _dispositivo_da_camera_do_radar(cam)
    return {**base, **achado, "motivo": achado.get("motivo") or ""}


def aplicar_gravacao_continua(valor) -> dict:
    """Ligar/desligar a GRAVACAO CONTINUA do radar NO BORDO (o botao do admin, 26/11/2026).

    Quem liga de verdade e' o BORDO: aqui se escreve o DESEJO (arquivo local) e se garante que o gravador
    esteja de pe' (ou parado). Sem dispositivo de video configurado a resposta DIZ que nao ha' o que gravar
    — nunca um "ligado" que nao grava nada.
    """
    g = _modulo_da_gravacao_continua()
    if not g:
        return {"ok": False, "motivo": "este pacote nao tem o modulo de gravacao continua (ground/gravacao_continua.py)"}
    v = str(valor if valor is not None else "").strip()
    if v not in ("0", "1"):
        return {"ok": False, "motivo": f"gravacao_continua aceita 0 (desligar) ou 1 (ligar) — veio {v!r}"}
    motivo = g.ligar() if v == "1" else g.desligar()
    ligada = bool(g.ligada())
    if v == "1" and not ligada:
        return {"ok": False, "motivo": "nao consegui ligar a gravacao continua nesta maquina"}
    if v == "0" and ligada:
        return {"ok": False, "motivo": "nao consegui desligar a gravacao continua nesta maquina"}
    gravando = False
    try:
        gravando = bool(g.gravando_agora())
    except Exception:
        gravando = False
    return {"ok": True, "chave": "gravacao_continua", "valor": v, "motivo": motivo,
            "ligada": ligada, "gravando": gravando}


def aplicar_hd_escolhido(chave: str, valor: str) -> dict:
    """A escolha do ADMIN sobre o disco da gravacao (dono, 27/11/2026: "qual disco e quanto dele").

    Chega pela MESMA rota local das outras chaves (o agente do bordo olha a config publicada em terra e
    chama aqui — o terra nunca abre conexao para o bordo). `hd_disco` e `hd_cota_gb` sao aplicados UM a um:
    cada um mexe SO na sua parte e o resto da escolha fica como estava (`definir_escolha` grava o conjunto).
    Trocar de disco REINICIA o gravador (o ffmpeg estava preso no diretorio antigo) — e o que ja' foi
    gravado nao e' movido nem apagado (dono, D3).
    """
    g = _modulo_da_gravacao_continua()
    if not g:
        return {"ok": False,
                "motivo": "este pacote nao tem o modulo de gravacao continua (ground/gravacao_continua.py)"}
    try:
        atual = dict(g.escolha() or {})
    except Exception:
        atual = {}
    disco = str(atual.get("disco") or "")
    cota = atual.get("cota_gb")
    if chave == "hd_disco":
        disco = "" if valor in ("", "aplicativo", "padrao") else valor
    else:
        cota = valor or None
    try:
        antes = str(g.diretorio())
    except Exception:
        antes = ""
    r = g.definir_escolha(disco, cota)
    if not r.get("ok"):
        return {"ok": False, "motivo": r.get("motivo") or "nao consegui aplicar a escolha do HD"}
    mudou = bool(antes) and str(r.get("pasta") or "") != antes
    reiniciou = False
    if mudou:
        try:
            reiniciou = bool(g.reiniciar_gravador())
        except Exception as e:  # noqa: BLE001
            return {"ok": True, "chave": chave, "valor": valor, "reiniciou": False,
                    "motivo": (r.get("motivo") or "") + f" — mas o gravador nao reiniciou ({type(e).__name__}: {e})"}
    gravando = False
    try:
        gravando = bool(g.gravando_agora())
    except Exception:
        gravando = False
    return {"ok": True, "chave": chave, "valor": valor, "motivo": r.get("motivo") or "",
            "pasta": r.get("pasta"), "disco": r.get("disco") or "", "cota_gb": r.get("cota_gb"),
            "reiniciou": reiniciou, "gravando": gravando}


def aplicar_hd_cameras(valor: str) -> dict:
    """O ADMIN escolhe QUAIS cameras GRAVAM (dono, 07/12/2026).

    "eu solicitei já há muito tempo essa alteração, o admin pode selecionar as câmeras que serão gravadas
    além do radar de óleo". Chega pela MESMA rota local das outras chaves (o bordo OLHA a config publicada
    e aplica aqui — o terra nunca abre conexao para o bordo). A lista vira a escolha do HD desta maquina
    (`gravacao_continua.definir_cameras`) e `cameras_de_gravacao()` passa a obedece-la; lista vazia = o
    que a instalacao diz (`LECSOR_HD_CAMERAS`).
    """
    g = _modulo_da_gravacao_continua()
    if not g:
        return {"ok": False, "motivo": "este pacote nao tem o modulo de gravacao continua (ground/gravacao_continua.py)"}
    ids = [x.strip() for x in str(valor or "").split(",") if x.strip()]
    r = g.definir_cameras(ids)
    if not r.get("ok"):
        return {"ok": False, "motivo": r.get("motivo") or "nao consegui aplicar as cameras que gravam"}
    # A CAMERA QUE ENTROU NA LISTA RECEBE O DESEJO E SOBE O LACO AGORA (rodada 032). Dono, 08/12/2026:
    # *"marquei tambem 'USB Video (1)', mas no bordo so' esta' gravando o radar de oleo"* — a lista valia
    # e o dispositivo era resolvido, mas o desejo da camera recem-chegada nunca era escrito (o interruptor
    # so' escrevia o da camera de sempre). Com a gravacao LIGADA, `ligar()` percorre a lista inteira.
    gravacao = ""
    try:
        if g.ligada():
            gravacao = str(g.ligar())
    except Exception as e:  # noqa: BLE001 — a lista ja' valeu; o supervisor reergue na proxima rodada
        gravacao = f"aviso: {type(e).__name__}: {e}"
    return {"ok": True, "chave": "hd_cameras", "valor": ",".join(ids),
            "cameras": r.get("cameras") or [], "motivo": r.get("motivo") or "", "gravacao": gravacao}


def aplicar_config_local(camera_id: str, chave: str, valor: str) -> dict:
    """Aplica UMA chave no banco DESTA maquina (rota local, o agente do bordo chama).

    Valida ANTES de mexer: valor fora do produto, camera inexistente ou chave que esta versao ainda nao
    aplica voltam como recusa explicada — nunca "achei que apliquei", e nada do que esta' no ar cai.
    """
    cam = (camera_id or "").strip()
    chave = (chave or "").strip()
    valor = str(valor if valor is not None else "").strip()
    if chave == "alvo_kbps":
        if valor.rstrip("kK") not in VALORES_DE_ALVO:
            return {"ok": False, "motivo": f"alvo fora da lista do produto ({valor!r})"}
        if not cam:
            return {"ok": False, "motivo": "alvo_kbps e' por camera"}
        # O campo `cameras.alvo` e' o que o ffmpeg recebe cru (`-b:v`), e a convencao do produto nele e'
        # em MILHARES de bits ("1500k" — ver `ingestao.alvo_automatico` e a lista da tela da camera).
        # A lista publicada pelo admin e' o NUMERO em kbps ("500"): sem o sufixo o ffmpeg leria BITS por
        # segundo e o video morreria — medido na J8 (smoke) em 23/11/2026: alvo 500 -> 0,0 Mbps e ZERO
        # quadro. A conversao numero -> banda acontece AQUI, na borda de quem escreve no campo.
        banda = valor if valor.endswith(("k", "K")) else f"{valor}k"
        with conexao() as c:
            if not c.execute("SELECT 1 FROM cameras WHERE id=?", (cam,)).fetchone():
                return {"ok": False, "motivo": f"a camera {cam} nao existe nesta maquina"}
            c.execute("UPDATE cameras SET alvo=? WHERE id=?", (banda, cam))
            c.execute("""INSERT INTO config_local (camera_id,chave,valor,versao,atualizado_em)
                         VALUES (?,?,?,0,?)
                         ON CONFLICT(camera_id,chave) DO UPDATE SET valor=excluded.valor,
                           atualizado_em=excluded.atualizado_em""", (cam, chave, valor, em_iso()))
        # A GRAVACAO SEGUE A MESMA ORDEM (feature 010, F3): o `alvo` do cadastro e' o que o gravador
        # usa de `-b:v`, entao a ordem do admin vale para o ACERVO e nao so' para o envio. A troca vale
        # A PARTIR DE AGORA (D-02): o gravador sobe de novo e o novo processo continua o MESMO arquivo
        # (o `-output_ts_offset` do acervo) — nada e' transcodado e nada e' reescrito para tras.
        reiniciou = False
        try:
            g = _modulo_da_gravacao_continua()
            if g and g.camera() == cam and g.gravando_agora():
                reiniciou = bool(g.reiniciar_gravador())
        except Exception as e:  # noqa: BLE001
            print(f"aviso: o alvo foi gravado mas o gravador nao reiniciou ({type(e).__name__}: {e})",
                  file=sys.stderr, flush=True)
        return {"ok": True, "reiniciou": reiniciou,
                "motivo": ("alvo aplicado — o gravador reiniciou e a nova banda vale a partir de agora"
                           if reiniciou else "alvo aplicado (vale na gravacao e no envio; o gravador "
                           "nao estava de pe')"),
                "camera_id": cam, "chave": chave, "valor": valor}
    if chave == "teto_s":
        # O TETO DA TRANSMISSAO e' POR CAMERA (dono, 09/12/2026: "isso precisa ser definido por camera")
        # e o bordo aplica NAQUELA camera. VAZIO = sem limite: a transmissao segue enquanto a tela do
        # cliente estiver aberta. A rede de seguranca do bordo (envio orfao) e' outra coisa — ver
        # `teto_do_bordo` em `agente_de_ordens`.
        if not cam:
            return {"ok": False, "motivo": "teto_s e' por camera"}
        try:
            n = int(float(valor or 0))
        except (TypeError, ValueError):
            return {"ok": False, "motivo": "teto_s nao e' numero"}
        if n and not 60 <= n <= 7200:
            return {"ok": False, "motivo": "teto fora da faixa do produto (0 = sem limite, 60 a 7200 s)"}
        with conexao() as c:
            c.execute("""INSERT INTO config_local (camera_id,chave,valor,versao,atualizado_em)
                         VALUES (?,?,?,0,?)
                         ON CONFLICT(camera_id,chave) DO UPDATE SET valor=excluded.valor,
                           atualizado_em=excluded.atualizado_em""", (cam, chave, str(n), em_iso()))
        motivo = (f"teto local da camera {cam} em {n} s" if n
                  else f"camera {cam} sem teto (a transmissao segue enquanto a tela estiver aberta)")
        return {"ok": True, "motivo": motivo, "camera_id": cam, "chave": chave, "valor": str(n)}
    if chave in (CHAVE_FPS, CHAVE_RESOLUCAO):
        # O FPS E A RESOLUCAO que o admin publica (feature 063, dono 14/12/2026). Por CAMERA, como o
        # `teto_s`, e guardados em `config_local` — e' de la' que o gravador (`gravacao_continua.perfil()`)
        # e o envio ao vivo leem AGORA, no lugar do ambiente do bordo. O valor so' entra depois da
        # validacao: fora da faixa do produto volta como recusa explicada e nada do que esta' no ar cai.
        if not cam:
            return {"ok": False, "motivo": f"{chave} e' por camera"}
        if chave == CHAVE_FPS:
            try:
                n = int(float(valor or 0))
            except (TypeError, ValueError):
                return {"ok": False, "motivo": "fps nao e' numero"}
            if not FPS_MIN <= n <= FPS_MAX:
                return {"ok": False, "motivo": f"fps fora da faixa do produto ({FPS_MIN} a {FPS_MAX})"}
            valor = str(n)
        else:
            if valor not in VALORES_DE_RESOLUCAO:
                return {"ok": False,
                        "motivo": f"resolucao fora da lista do produto ({valor!r}: "
                                  f"{', '.join(VALORES_DE_RESOLUCAO)})"}
        with conexao() as c:
            if not c.execute("SELECT 1 FROM cameras WHERE id=?", (cam,)).fetchone():
                return {"ok": False, "motivo": f"a camera {cam} nao existe nesta maquina"}
            c.execute("""INSERT INTO config_local (camera_id,chave,valor,versao,atualizado_em)
                         VALUES (?,?,?,0,?)
                         ON CONFLICT(camera_id,chave) DO UPDATE SET valor=excluded.valor,
                           atualizado_em=excluded.atualizado_em""", (cam, chave, valor, em_iso()))
        # A GRAVACAO SEGUE A MESMA ORDEM: o gravador sobe de novo e continua o MESMO arquivo (nada e'
        # transcodado para tras) — a troca vale a partir de agora, igual ao `alvo_kbps`.
        reiniciou = False
        try:
            g = _modulo_da_gravacao_continua()
            if g and g.camera() == cam and g.gravando_agora():
                reiniciou = bool(g.reiniciar_gravador())
        except Exception as e:  # noqa: BLE001
            print(f"aviso: {chave} gravado mas o gravador nao reiniciou ({type(e).__name__}: {e})",
                  file=sys.stderr, flush=True)
        return {"ok": True, "reiniciou": reiniciou, "camera_id": cam, "chave": chave, "valor": valor,
                "motivo": (f"{chave}={valor} aplicado na camera {cam}"
                           + (" (o gravador reiniciou e vale a partir de agora)" if reiniciou else ""))}
    if chave == CHAVE_VARRER:
        # "REFAZER VARREDURA" (dono, 26/11/2026): o pedido publicado em terra e' aplicado AQUI, na
        # propria maquina de captura (a dona das cameras). `varrer()` so' ACRESCENTA: o id nasce do
        # dispositivo (nao duplica), camera que ja' existe nao tem `alvo`/`ativo`/transmissao tocados
        # (e o rotulo so' acompanha quando o admin nunca nomeou) e camera que sumiu NAO e' apagada.
        try:
            import varredura_do_bordo
            r = varredura_do_bordo.varrer()
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "motivo": f"a varredura falhou: {type(e).__name__}: {e}"}
        if not r.get("ok"):
            return {"ok": False, "motivo": f"a varredura nao rodou: {r.get('motivo') or 'sem motivo'}"}
        novas = list(r.get("cadastradas") or [])
        ja = list(r.get("atualizadas") or [])
        falhas = list(r.get("falhas_de_publicacao") or [])
        motivo = (f"varredura feita: {len(novas)} camera(s) nova(s), {len(ja)} ja' cadastrada(s)"
                  + (f", {len(falhas)} falha(s) de publicacao" if falhas else ""))
        return {"ok": True, "chave": chave, "valor": valor, "motivo": motivo,
                "cadastradas": novas, "atualizadas": ja, "falhas_de_publicacao": falhas}
    if chave == CHAVE_NOME_CAMERA:
        # O NOME que o admin escolheu em terra, aplicado no CADASTRO LOCAL desta maquina. Fica em
        # `config_local` de proposito: e' o que faz a varredura respeitar o nome (ver
        # `varredura_do_bordo.varrer()`), em vez de reescrever o rotulo com o nome do dispositivo.
        if not valor or "\n" in valor or len(valor) > LIMITE_NOME_CAMERA:
            return {"ok": False, "motivo": "nome invalido (vazio, com quebra de linha ou grande demais)"}
        if not cam:
            return {"ok": False, "motivo": "o nome e' por camera"}
        with conexao() as c:
            if not c.execute("SELECT 1 FROM cameras WHERE id=?", (cam,)).fetchone():
                return {"ok": False, "motivo": f"a camera {cam} nao existe nesta maquina"}
            c.execute("UPDATE cameras SET rotulo=? WHERE id=?", (valor, cam))
            c.execute("""INSERT INTO config_local (camera_id,chave,valor,versao,atualizado_em)
                         VALUES (?,?,?,0,?)
                         ON CONFLICT(camera_id,chave) DO UPDATE SET valor=excluded.valor,
                           atualizado_em=excluded.atualizado_em""", (cam, chave, valor, em_iso()))
        return {"ok": True, "motivo": "nome aplicado no cadastro desta maquina",
                "camera_id": cam, "chave": chave, "valor": valor}
    if chave == "gravacao_continua":
        # O BOTAO DO ADMIN chega por aqui (o agente chama esta rota local): a gravacao continua do radar
        # liga/desliga NA MAQUINA DE CAPTURA — o HD, o dispositivo e o anel sao locais (dono, 26/11/2026).
        return aplicar_gravacao_continua(valor)
    if chave == "hd_cameras":
        # QUAIS CAMERAS GRAVAM (dono, 07/12/2026): a lista publicada pelo admin vira a escolha DESTA
        # maquina e a gravacao passa a obedece-la; lista vazia = a instalacao decide.
        return aplicar_hd_cameras(valor)
    if chave in ("hd_disco", "hd_cota_gb"):
        # QUAL DISCO E QUANTO DELE (dono, 27/11/2026): a escolha do admin, aplicada NA MAQUINA (e' ela que
        # tem os discos). Trocar de disco reinicia o gravador; nada gravado e' movido.
        return aplicar_hd_escolhido(chave, valor)
    if chave == "transmitir":
        # `transmitir` NAO passa por aqui de proposito: ligar/desligar a transmissao de UMA camera e' do
        # AGENTE, pelo mesmo caminho local que a flag usa (ver `_aplicar_transmitir` em agente_de_ordens).
        return {"ok": False, "motivo": "transmitir e' aplicado pelo agente (flag de estado)"}
    return {"ok": False, "motivo": f"chave desconhecida: {chave}"}


def guardar_config_aplicada(embarcacao_id: str, versao, aplicadas: list, recusadas: list,
                            maquina: str = "") -> dict:
    """O que o BORDO conta que aplicou (ou recusou): fecha o ciclo desejo -> realidade.

    `maquina` e' o id da maquina de captura (o mesmo da licenca): a resposta e POR MAQUINA, senao a
    resposta de OUTRA maquina passa por cima da do PC de captura (dono, 07/12/2026).
    """
    emb = (embarcacao_id or "").strip()
    if not emb:
        return {"erro": "informe a embarcacao"}
    try:
        v = int(versao or 0)
    except (TypeError, ValueError):
        v = 0
    maq = (maquina or "").strip()
    gravadas = 0
    with conexao() as c:
        for item in (aplicadas or []) + (recusadas or []):
            cand = str(item.get("camera_id") or "").strip()
            chk = str(item.get("chave") or "").strip()
            if not chk:
                continue
            c.execute("""INSERT INTO config_aplicada_bordo
                           (embarcacao_id,camera_id,chave,valor,versao,motivo,atualizado_em,maquina)
                         VALUES (?,?,?,?,?,?,?,?)
                         ON CONFLICT(embarcacao_id,camera_id,chave,maquina) DO UPDATE SET
                           valor=excluded.valor, versao=excluded.versao, motivo=excluded.motivo,
                           atualizado_em=excluded.atualizado_em""",
                      (emb, cand, chk, str(item.get("valor") or ""), v,
                       str(item.get("motivo") or ""), em_iso(), maq))
            gravadas += 1
    return {"ok": True, "gravadas": gravadas, "versao": v}


# ---------------------------------------------------------------------------------------------
# A ARVORE DO ADMIN (0.12.0, aprovado em 23/11/2026): EMPRESA -> EMBARCACAO -> CAMERAS.
# O dono: "preciso poder configurar cada cliente/embarcacao/cameras de forma unificada e simples, hoje
# eu tenho muitas paginas: clientes/embarcacoes/cameras/licencas/producao/tempo real/enviar
# videos/usuarios/configuracoes do bordo, tudo isso poderia ser uma area so, de configuracao por
# cliente e de embarcacoes pra baixo tudo vinculado ao cliente". E: "tempo real, producao e cameras e'
# a mesma coisa, nao precisa dividir". Uma leitura so, com o que a tela precisa para desenhar tudo —
# sem endereco, porta, protocolo ou credencial de camera (a regra de sempre).
# ---------------------------------------------------------------------------------------------
def e_camera_da_varredura(camera_id: str) -> bool:
    """A camera que a VARREDURA do PC de captura criou (o id nasce do dispositivo).

    A varredura monta o id a partir do caminho do dispositivo (`cam-device-pnp-usb-vid-...`), entao o
    proprio id diz de onde a camera veio — e' o que a tela usa para marcar "achada pela varredura" e
    separar do que foi cadastrado na mao.
    """
    cid = (camera_id or "").lower()
    return "-device-pnp-" in cid or cid.startswith("cam-device")


def _licenca_da_embarcacao(embarcacao_id: str) -> dict:
    """A licenca que vale hoje para esta embarcacao (a ultima), SEM a chave: a tela mostra os 4
    ultimos digitos e o admin copia a chave inteira pelo fluxo proprio (`GET /api/licencas`)."""
    with conexao() as c:
        x = c.execute("""SELECT id,validade_tipo,validade_em,maquinas_max,status,ultimo_uso_em,revogada_em
                         FROM licencas WHERE embarcacao_id=? ORDER BY rowid DESC LIMIT 1""",
                      (embarcacao_id,)).fetchone()
    return dict(x) if x else {}


def _maquinas_da_embarcacao(embarcacao_id: str) -> list:
    """Quantos PCs de captura usaram a licenca desta embarcacao (e quando) — o dono cobra "quantos
    PCs usam a mesma licenca"; e' ajustavel e isto e' o medido, nao o combinado.

    A CHAVE NUNCA SAI INTEIRA (regra do produto: "a chave nao circula"): sai so' os 4 ultimos digitos
    (`licenca_ultimos4`), como no resto do produto. A chave completa so' pelo fluxo proprio do admin
    (`GET /api/licencas`, que exige admin). Ate' 24/11/2026 esta funcao devolvia a chave inteira, e o
    papel `observador` (Petrobras) ve a area -> vazava a chave de todos os barcos.
    """
    with conexao() as c:
        linhas = [dict(x) for x in c.execute(
            """SELECT l.chave AS chave, u.maquina, u.primeiro_em, u.ultimo_em
               FROM licenca_usos u JOIN licencas l ON l.id=u.licenca_id
               WHERE l.embarcacao_id=? ORDER BY u.ultimo_em DESC""", (embarcacao_id,)).fetchall()]
    for x in linhas:
        x["licenca_ultimos4"] = licenca_modulo.ultimos4(x.pop("chave") or "")
    return linhas


def _terra_efetivo(emb: dict) -> dict:
    """070: o terra efetivo da embarcacao para a tela — pendente e' estado visivel."""
    with conexao() as c:
        terra = terras_modulo.terra_da_embarcacao(c, emb.get("id") or "")
    if terra is None:
        return {"id": "", "nome": "", "estado": "pendente", "endereco": "",
                "endereco_pendente": True, "caminho": "pendente"}
    return terra


def arvore_do_painel(usuario) -> dict:
    """Empresa -> embarcacoes -> cameras, com o que cada camera e' e o que da' para fazer com ela."""
    mt = caminhos_do_mediamtx()
    with conexao() as c:
        # `terra_url` PRECISA vir (rodada 045): e' o endereco do lado terra PADRAO das embarcacoes da
        # empresa — a tela de Empresas o mostra e o "editar empresa" o reenvia.
        # `tem_logo`/`tem_foto` (rodada 048) dizem a tela se ha' imagem — o BLOB em si NUNCA entra no
        # JSON (a rota da imagem entrega os bytes). Sem isso o `SELECT *` arrastaria a imagem inteira
        # para dentro da area do cliente a cada leitura.
        clientes = [dict(x) for x in c.execute(
            "SELECT id,nome,ativo,terra_url,terra_id,logo_em,(logo IS NOT NULL) AS tem_logo "
            "FROM clientes ORDER BY nome")]
        embs = [sem_blob(x) for x in c.execute("SELECT * FROM embarcacoes ORDER BY nome")]
        # `tipo` PRECISA vir no SELECT (dono, 26/11/2026: "aplico novo tipo a camera e nao esta
        # persistindo"): sem a coluna, `tipo_da_camera` caia no fallback pelo NOME e devolvia "camera",
        # entao o cartao repintava "camera comum" para uma camera que o banco ja' tinha como radar.
        linhas_cam = c.execute("""SELECT id,embarcacao_id,rotulo,fluxo_id,local,ativo,alvo,tipo
                                  FROM cameras ORDER BY rotulo""").fetchall()
        estados = {x["camera_id"]: dict(x) for x in c.execute(
            """SELECT camera_id,estado,motivo,fluxo_id,desde,gravando,gravando_medido,atualizado_em
               FROM estado_bordo""")}
        desejos = {x["camera_id"]: dict(x) for x in c.execute(
            """SELECT camera_id,desejo,versao,motivo,manual,atualizado_em FROM desejo_camera""")}
        desejada: dict = {}
        for x in c.execute("""SELECT embarcacao_id,camera_id,chave,valor,versao,origem,atualizado_em
                              FROM config_bordo"""):
            desejada.setdefault((x["embarcacao_id"], x["camera_id"]), []).append(dict(x))
        # A RESPOSTA E POR MAQUINA (dono, 07/12/2026): so' a resposta do PC de captura da embarcacao
        # entra no painel; a de outra maquina (notebook de teste com app antigo) e' DESCARTADA. O que
        # nao se identifica (bordo que ainda nao atualizou) so' vale quando a maquina licenciada nao
        # respondeu aquela chave.
        licenciadas = {r["embarcacao_id"]: (r["maquina"] or "") for r in c.execute(
            """SELECT l.embarcacao_id AS embarcacao_id, u.maquina AS maquina
                 FROM licenca_usos u JOIN licencas l ON l.id=u.licenca_id
                WHERE l.status='ativa' ORDER BY u.ultimo_em ASC""")}
        do_pc_de_captura = {(x["embarcacao_id"], x["camera_id"], x["chave"])
                            for x in c.execute("""SELECT embarcacao_id,camera_id,chave,maquina
                                                    FROM config_aplicada_bordo""")
                            if licenciadas.get(x["embarcacao_id"])
                            and x["maquina"] == licenciadas.get(x["embarcacao_id"])}
        aplicada: dict = {}
        for x in c.execute("""SELECT embarcacao_id,camera_id,chave,valor,versao,motivo,atualizado_em,maquina
                              FROM config_aplicada_bordo"""):
            lic = licenciadas.get(x["embarcacao_id"])
            if lic and x["maquina"] and x["maquina"] != lic:
                continue                                              # resposta de OUTRA maquina
            if (not x["maquina"]
                    and (x["embarcacao_id"], x["camera_id"], x["chave"]) in do_pc_de_captura):
                continue                                              # legado nao sobre o PC de captura
            aplicada.setdefault((x["embarcacao_id"], x["camera_id"]), []).append(dict(x))

    por_embarcacao: dict = {}
    for linha in linhas_cam:
        if not pode_ver_camera(usuario, linha):
            continue
        if usuario is not None and usuario["papel"] == PAPEL_OBSERVADOR and not pode_o_observador_ver(linha):
            continue  # o observador (Petrobras/IBAMA) ve o radar de oleo e a FLIR, e so' eles
        cam = dict(linha)
        p = mt.get(cam["fluxo_id"], {})
        est = estados.get(cam["id"], {})
        por_embarcacao.setdefault(cam["embarcacao_id"], []).append({
            "id": cam["id"], "rotulo": cam["rotulo"], "fluxo_id": cam["fluxo_id"],
            "tipo": tipo_da_camera(cam),
            "ativo": cam["ativo"], "alvo": cam["alvo"], "local": cam["local"],
            "achada_pela_varredura": e_camera_da_varredura(cam["id"]),
            "no_ar": bool(p.get("ready")) and bool(p.get("tracks")),
            "leitores": len(p.get("readers", [])),
            "encoder": perfil_encoder(cam["fluxo_id"]),
            "estado": {"estado": est.get("estado") or "sem retorno",
                       "motivo": est.get("motivo") or "", "desde": est.get("desde") or "",
                       "gravando": est.get("gravando") or "0",
                       "gravando_medido": est.get("gravando_medido") or 0,
                       "atualizado_em": est.get("atualizado_em") or ""},
            "desejo": desejos.get(cam["id"], {}),
            "config": {"desejada": desejada.get((cam["embarcacao_id"], cam["id"]), []),
                       "aplicada": aplicada.get((cam["embarcacao_id"], cam["id"]), [])},
        })

    def embarcacao_completa(emb: dict) -> dict:
        cams = por_embarcacao.get(emb["id"], [])
        achadas = [x for x in cams if x["achada_pela_varredura"]]
        saude_emb = _saude_resumida(emb["id"])
        return {
            "id": emb["id"], "nome": emb["nome"], "cliente_id": emb["cliente_id"],
            "imo": emb.get("imo") or "", "estado": emb.get("estado") or "",
            # O ENDERECO DO LADO TERRA desta embarcacao (rodada 030): a tela mostra o que esta' guardado.
            "terra_url": emb.get("terra_url") or "",
            "terra_id": emb.get("terra_id") or "",
            "terra": _terra_efetivo(emb),
            # A FOTO DA EMBARCACAO (rodada 048): so' o sinal e a HORA da troca (a tela usa a hora como
            # "versao" no src); os bytes saem por `GET /api/embarcacoes/<id>/foto` (o BLOB nunca viaja
            # no JSON).
            "tem_foto": bool(emb.get("tem_foto")), "foto_em": emb.get("foto_em") or "",
            "radar": {"fonte": emb.get("radar_fonte") or "", "modo": emb.get("radar_modo") or "",
                      "taxa": emb.get("radar_taxa") or "", "alvo": emb.get("radar_alvo") or ""},
            "licenca": _licenca_da_embarcacao(emb["id"]),
            "maquinas": _maquinas_da_embarcacao(emb["id"]),
            "saude": saude_emb,
            "cameras": cams,
            "resumo": {"cameras": len(cams), "no_ar": len([x for x in cams if x["no_ar"]]),
                       "ativas": len([x for x in cams if x["ativo"]]),
                       "envios_mortos": int(saude_emb.get("envios_mortos_n") or 0),
                       "achadas_pela_varredura": len(achadas),
                       "com_config_desejada": len([x for x in cams if x["config"]["desejada"]])},
        }

    empresas = []
    for cl in clientes:
        minhas = [embarcacao_completa(e) for e in embs if e["cliente_id"] == cl["id"]]
        empresas.append({"id": cl["id"], "nome": cl["nome"], "ativo": cl["ativo"],
                         # O ENDERECO DO LADO TERRA DA EMPRESA (rodada 045): o padrao das embarcacoes.
                         "terra_url": cl.get("terra_url") or "",
                         "terra_id": cl.get("terra_id") or "",
                         # A LOGO DA EMPRESA (rodada 048): so' o sinal e a HORA da troca (a tela usa a
                         # hora como "versao" no src, senao o navegador guardaria a imagem velha por 60 s);
                         # os bytes saem por `GET /api/clientes/<id>/logo`.
                         "tem_logo": bool(cl.get("tem_logo")), "logo_em": cl.get("logo_em") or "",
                         "embarcacoes": minhas,
                         "resumo": {"embarcacoes": len(minhas),
                                    "cameras": sum(e["resumo"]["cameras"] for e in minhas),
                                    "no_ar": sum(e["resumo"]["no_ar"] for e in minhas),
                                    "achadas_pela_varredura": sum(e["resumo"]["achadas_pela_varredura"]
                                                                  for e in minhas)}})
    # Embarcacao sem empresa nao pode sumir da tela: a hierarquia manda, mas o dado e' do dono.
    sem_empresa = [embarcacao_completa(e) for e in embs
                   if not any(e["cliente_id"] == cl["id"] for cl in clientes)]
    with conexao() as c:
        lista_terras = terras_modulo.listar(c)
    return {"empresas": empresas, "embarcacoes_sem_empresa": sem_empresa,
            "terras": lista_terras, "agora": em_iso()}


def _tem_saude(embarcacao_id: str) -> bool:
    with conexao() as c:
        return bool(c.execute("SELECT 1 FROM saude_bordo WHERE embarcacao_id=? LIMIT 1",
                              (embarcacao_id,)).fetchone())


# A JANELA DO ALERTA (dono, 11/12/2026 — "qual o alerta?"): o painel nao pode piscar. Um sinal que passou
# do limiar UMA vez fica de pe' pela janela inteira, mesmo que o retrato seguinte volte ao 'ok' — o CPU do
# bordo oscila em volta do limiar e o cartao de causa ligava e desligava a cada ~1 min.
JANELA_ALERTA_S = 300.0


def _sinais_com_janela(embarcacao_id: str, janela_s: float = JANELA_ALERTA_S) -> list:
    """Os sinais do painel com a JANELA: funde os retratos dos ultimos `janela_s` segundos, por sinal.

    O retrato de REFERENCIA e' o mais novo (define a ordem); dos anteriores dentro da janela, o que estiver
    PIOR em cada sinal sobe. A identidade do sinal e' `nome#indice` (o `disco_pct` sai um por volume, entao
    so' o nome colapsaria os discos). Devolve lista vazia quando nao ha' retrato.
    """
    agora = dt.datetime.now(dt.timezone.utc)
    with conexao() as c:
        # D12/RN-28: a janela e' lida na identidade ESTAVEL (uid) — o renomeio nao parte a serie.
        uid = _uid_no_banco(c, embarcacao_id) or embarcacao_id
        linhas = [dict(x) for x in c.execute(
            "SELECT recebido_em, retrato FROM saude_bordo "
            "WHERE embarcacao_uid=? OR (embarcacao_uid='' AND embarcacao_id=?) "
            "ORDER BY recebido_em DESC LIMIT 30", (uid, embarcacao_id)).fetchall()]
    ordem = {"ok": 0, "atencao": 1, "alerta": 1, "problema": 2}
    saida: list = []
    posicao: dict = {}
    for i, linha in enumerate(linhas):
        quando = None
        if linha["recebido_em"]:
            try:
                quando = dt.datetime.fromisoformat(linha["recebido_em"])
                if quando.tzinfo is None:
                    quando = quando.replace(tzinfo=dt.timezone.utc)
            except (TypeError, ValueError):
                quando = None
        if i > 0 and (quando is None or (agora - quando).total_seconds() > janela_s):
            break                                              # fora da janela: para de fundir
        # A idade so' vale para o retrato MAIS NOVO (quem esta' calado); os anteriores, dentro da janela,
        # chegaram a seu tempo — classificar o antigo pela idade de HOJE inventaria um "mudo_s" falso.
        if i == 0:
            idade = max(0.0, (agora - quando).total_seconds()) if quando is not None else None
        else:
            idade = 0.0
        try:
            retrato = json.loads(linha["retrato"] or "{}")
        except (TypeError, ValueError):
            retrato = {}
        contagem: dict = {}
        for s in classificar_saude(retrato, idade).get("sinais", []):
            nome = s.get("sinal") or ""
            chave = f"{nome}#{contagem.get(nome, 0)}"
            contagem[nome] = contagem.get(nome, 0) + 1
            if chave not in posicao:
                posicao[chave] = len(saida)
                saida.append(s)
            elif ordem.get(s.get("estado"), 0) > ordem.get(saida[posicao[chave]].get("estado"), 0):
                saida[posicao[chave]] = s
    return saida


def _divergencia_de_id_do_bordo(embarcacao_id: str, camera_id: str) -> str:
    """A camera que o TERRA tem no cadastro e o BORDO nao publica (074/F5, dono 28/12/2026).

    Devolve o MOTIVO (texto para a tela) quando ha' BASE MEDIDA para afirmar a divergencia, e "" quando
    nao ha' (ai' o pedido segue: nao se inventa divergencia) ou quando a camera esta' no bordo. O que o
    bordo publica: o cadastro dele (`banco.camera_ids`), as publicadas da varredura e as ingestoes por
    camera (`individual`). A regua e' o ULTIMO RETRATO — o dono: *"a grade so' pede camera que existe e
    esta' publicada"* (pedir o que nao existe e' o que estourava timeout na API local do bordo, 09:47).
    """
    try:
        at = (saude_de(embarcacao_id, pontos=1) or {}).get("atual") or {}
        r = at.get("retrato") or {}
    except Exception:  # noqa: BLE001
        return ""
    if not r:
        return ""
    ids = {str(x) for x in ((r.get("banco") or {}).get("camera_ids") or [])}
    ids |= {str(x) for x in ((r.get("varredura") or {}).get("publicadas") or [])}
    ids |= {str(x.get("camera_id") or "") for x in (r.get("individual") or []) if isinstance(x, dict)}
    ids.discard("")
    if not ids:
        return ""      # o bordo nao declarou camera nenhuma: sem base para recusar (nao se inventa)
    if str(camera_id) in ids:
        return ""
    return (f"divergencia de ID: a maquina de captura ({at.get('maquina') or 'sem nome'}) nao publica a "
            f"camera '{camera_id}' — o cadastro das duas pontas esta' desalinhado, entao NADA foi pedido "
            f"ao bordo (era assim que 'ligar' estourava timeout na API local). Ela publica: "
            + ", ".join(sorted(ids)))


def _saude_resumida(embarcacao_id: str) -> dict:
    """A saude do bordo DAQUELA embarcacao, para a area unica (sem a serie inteira).

    Vai o SEMAFORO **com os motivos** (`sinais`, do `classificar_saude`) e os NUMEROS do ultimo retrato
    (cpu, memoria, disco, ffmpeg, mediamtx, dispositivos, varredura) — o dono pediu "saude E desempenho"
    (24/11/2026) e a tela so' mostrava o estado e a hora. Nada de caminho de arquivo no corpo: o retrato
    inteiro continua em `/api/saude-do-bordo` (a tela propria), aqui vai o que a area desenha.
    """
    if not _tem_saude(embarcacao_id):
        return {}
    at = (saude_de(embarcacao_id, pontos=1) or {}).get("atual") or {}
    r = at.get("retrato") or {}
    discos = [d for d in (r.get("discos") or []) if isinstance(d, dict)]
    hd = next((d for d in discos if d.get("nome") == "hd do radar"), None)
    ff = r.get("ffmpeg") or {}
    dispo = r.get("dispositivos_video") or {}
    varre = r.get("varredura") or {}
    # A JANELA (dono, 11/12/2026): o painel mostra os sinais dos ultimos `JANELA_ALERTA_S` (o alerta nao
    # pisca) e o ESTADO do bordo passa a ser o pior deles — assim o cartao da embarcacao, o KPI e o cartao
    # de causa contam a MESMA historia.
    sinais_janela = _sinais_com_janela(embarcacao_id) or (at.get("sinais") or [])
    _ordem = {"ok": 0, "atencao": 1, "alerta": 1, "problema": 2}
    estado_janela = max((s.get("estado") or "ok" for s in sinais_janela),
                        key=lambda e: _ordem.get(e, 0), default=(at.get("estado") or ""))
    # D12/RN-28: alem do retrato da embarcacao vao os EQUIPAMENTOS (cada um com estado, ultimo sinal e
    # versao proprios) e o RESUMO — "uma embarcacao pode ter mais de um equipamento", e a chegada de um
    # nao pode apagar a leitura do outro.
    _eq = equipamentos_da_embarcacao(embarcacao_id)
    return {
        "estado": estado_janela, "em": at.get("recebido_em") or "",
        "maquina": at.get("maquina") or "", "versao_app": at.get("versao_app") or "",
        "embarcacao_uid": _eq.get("uid") or "",
        "equipamentos": _eq.get("equipamentos") or [],
        "resumo_equipamentos": _eq.get("resumo") or {},
        "so": r.get("so") or "", "gerado_em": r.get("gerado_em") or "",
        "uptime_s": r.get("uptime_s"),
        "cpu_pct": r.get("cpu_pct"), "memoria_pct": r.get("memoria_pct"),
        "memoria_livre_mb": r.get("memoria_livre_mb"),
        "discos": [{"nome": d.get("nome"), "usado_pct": d.get("usado_pct"),
                    "livre_gb": d.get("livre_gb"), "total_gb": d.get("total_gb"),
                    # O VOLUME (letra/raiz) sobe para o admin poder ESCOLHER o disco da gravacao: e' um
                    # volume da maquina, nao um caminho de arquivo nem segredo (dono, 27/11/2026, D1 — "o
                    # PC mede e propoe"). Junto vao a cota escolhida e a origem dela.
                    "caminho": d.get("caminho") or "", "gravando": bool(d.get("gravando")),
                    "cota_gb": d.get("cota_gb"), "origem_da_escolha": d.get("origem_da_escolha") or "",
                    "blocos": d.get("blocos"), "bytes": d.get("bytes")} for d in discos],
        "hd_radar_usado_pct": (hd or {}).get("usado_pct"), "hd_radar_livre_gb": (hd or {}).get("livre_gb"),
        "hd_radar_total_gb": (hd or {}).get("total_gb"), "hd_escolha_cota_gb": (hd or {}).get("cota_gb"),
        "hd_escolha_origem": (hd or {}).get("origem_da_escolha") or "",
        # O USO DA GRAVACAO EM GB (dono, 09/12/2026: "preciso saber quanto está sendo utilizado pela
        # gravação, não apenas em porcentagem, mas também em GB"). O `hd_radar_usado_pct` acima e' do
        # DISCO INTEIRO (66,2% do C:) e nao responde a pergunta: a gravacao tem medida propria — o
        # `bytes` da PASTA e a `cota_gb` que o admin escolheu (as duas ja' vinham no retrato do bordo).
        "hd_radar_bytes": (hd or {}).get("bytes"), "hd_radar_blocos": (hd or {}).get("blocos"),
        "ffmpeg": ff.get("presente"), "ffmpeg_versao": ff.get("versao") or ff.get("erro") or "",
        "mediamtx": bool((r.get("mediamtx") or {}).get("ativo")),
        "mediamtx_caminhos": (r.get("mediamtx") or {}).get("caminhos"),
        "dispositivos": dispo.get("quantos"), "dispositivos_nomes": dispo.get("nomes") or [],
        "varredura": varre.get("vistos"), "varredura_ok": varre.get("ok"),
        # TELEMETRIA INDIVIDUAL E GLOBAL (dono, 24/11/2026): a rede da maquina e a lista POR CAMERA
        # (o `individual` do retrato) sobem para o painel do admin junto com o resto. Campo ausente
        # (bordo antigo) sai como None/[] — a tela diz "nao medido" em vez de mostrar zero.
        "memoria_disponivel_mb": r.get("memoria_disponivel_mb", r.get("memoria_livre_mb")),
        "memoria_total_mb": (r.get("global") or {}).get("memoria_total_mb"),
        "rede": (r.get("rede") or {}).get("total") or (r.get("global") or {}).get("rede") or {},
        "individual": r.get("individual") or [],
        # ENVIOS MORTOS (rodada 031): a lista com motivo + a contagem — o painel para de fingir que a
        # linha caida esta' "no ar" e passa a dizer quantos envios morreram e por que.
        # A DIVERGENCIA DE ID (074/F5, dono): a grade do terra mostra a linha NOMEADA da camera que o
        # terra pede e o bordo NAO tem — sem sessao e sem timer. Vem no retrato do bordo.
        "divergencias_de_id": r.get("divergencias_de_id") or [],
        "envios_mortos": r.get("envios_mortos") or [],
        "envios_mortos_n": (r.get("banco") or {}).get("envios_mortos") or 0,
        "nao_medido": r.get("nao_medido") or {},
        "sinais": sinais_janela,
    }


# ---------------------------------------------------------------------------------------------
# DASHBOARD DO ADMIN (plano único 0.20.0, 25/11/2026 — a linguagem do Dock Check). O dono: "tanto o
# dashboard do admin quanto o do app de captura continuam horríveis, precisa ser algo mais próximo
# desse do Dock Check". Aqui mora o que o dashboard desenha: KPI, lista com o pior estado, diagnóstico
# de conexões, a DISPONIBILIDADE MEDIDA (7 dias) e os alertas. NADA é estimado: cada número sai de
# `saude_bordo` (o retrato que o PC de captura manda), do mediamtx (câmera no ar) ou das tabelas de
# estado. Onde não há medida, a tela escreve "não medido" — não inventa zero nem verde.
# ---------------------------------------------------------------------------------------------
def disponibilidade_7d(embarcacao_id: str, dias: int = 7) -> dict:
    """A disponibilidade MEDIDA do bordo nos últimos `dias`.

    Definição (a mesma que a tela escreve, para não haver número sem régua): cada retrato recebido é
    classificado pelo MESMO `classificar_saude` que o painel usa. Por dia sai quantos retratos chegaram
    e quantos foram 'problema'/'alerta'/'ok' (o silêncio do bordo conta como 'problema', é a regra do
    semáforo). Daí: `cobertura_pct` = dias com pelo menos um retrato ÷ dias (a máquina esteve viva e
    alcançável) e `incidentes` = dias com pelo menos um retrato 'problema'.
    """
    emb = (embarcacao_id or "").strip()
    agora = dt.datetime.now(dt.timezone.utc)
    inicio = (agora - dt.timedelta(days=dias)).replace(hour=0, minute=0, second=0, microsecond=0)
    retratos: dict[str, int] = {}
    problemas: dict[str, int] = {}
    alertas_do_dia: dict[str, int] = {}
    oks: dict[str, int] = {}
    if emb:
        with conexao() as c:
            linhas = c.execute("""SELECT recebido_em, estado, retrato FROM saude_bordo
                                  WHERE embarcacao_id=? AND recebido_em>=?
                                  ORDER BY recebido_em DESC LIMIT 4000""",
                               (emb, inicio.isoformat(timespec="seconds"))).fetchall()
        for linha in linhas:
            dia = (linha["recebido_em"] or "")[:10]
            if not dia:
                continue
            # O ESTADO DO DIA É O QUE O PAINEL MOSTROU QUANDO O RETRATO CHEGOU (`estado` gravado por
            # `receber_saude_do_bordo`) — classificar de novo AQUI, dias depois, diria "mudo" de um
            # bordo que falou na hora. Sem a coluna (retrato antigo/inserido direto) classifica como
            # recém-chegado (idade 0): é o mesmo semáforo, na hora em que o dado existiu.
            estado = (linha["estado"] or "").strip()
            if not estado:
                try:
                    retrato = json.loads(linha["retrato"] or "{}")
                except Exception:  # noqa: BLE001
                    retrato = {}
                estado = (classificar_saude(retrato, 0.0) or {}).get("estado") or ""
            retratos[dia] = retratos.get(dia, 0) + 1
            # o vocabulário do semáforo é ok / atencao / problema (o campo do dia chama 'alerta')
            if estado == "problema":
                problemas[dia] = problemas.get(dia, 0) + 1
            elif estado in ("atencao", "alerta"):
                alertas_do_dia[dia] = alertas_do_dia.get(dia, 0) + 1
            elif estado == "ok":
                oks[dia] = oks.get(dia, 0) + 1
    dias_saida = []
    for i in range(dias - 1, -1, -1):
        dia = (agora - dt.timedelta(days=i)).date().isoformat()
        dias_saida.append({"dia": dia, "retratos": retratos.get(dia, 0),
                           "problema": problemas.get(dia, 0), "alerta": alertas_do_dia.get(dia, 0),
                           "ok": oks.get(dia, 0)})
    com_retrato = len([d for d in dias_saida if d["retratos"] > 0])
    return {"dias": dias_saida, "janela_dias": dias, "dias_com_retrato": com_retrato,
            "cobertura_pct": round(100.0 * com_retrato / dias),
            "incidentes": len([d for d in dias_saida if d["problema"] > 0]),
            "retratos": sum(d["retratos"] for d in dias_saida)}


def auto_correcoes(dias: int = 7, embarcacao_id: str = "", empresa_id: str = "") -> dict:
    """Quantas vezes a imagem caiu (o encode caiu / a câmera mandou quadro preto) e o SISTEMA CORRIGIU.

    Dono (11/12/2026): "quantas vezes a tela ficou preta e o nosso sistema conseguiu corrigir". A prova
    já existia — o bordo REINICIA o encode que cai (`board/agent.py`) e REABRE a câmera quando ela "dorme"
    mandando quadro preto (`enviar_para_vps.py`), e cada reinício vira uma linha na telemetria
    (`medicoes.valor` = "cam-01: reinicio #7 apos queda…"). Aqui a telemetria vira número: `caiu` = cada
    evento detectado; `corrigidas` = os que o sistema reiniciou/reabriu sozinho. Nada é estimado — onde não
    houve medição, sai 0 com `medido: False` (a tela escreve "não medido").

    RECORTE POR EMBARCAÇÃO/EMPRESA (dono, 11/12/2026: "um para cada empresa e para cada embarcação"): a
    telemetria de reinício do bordo (`medicoes`) NÃO tem embarcação — é do conjunto. Quando um recorte é
    pedido, a prova passa a ser a QUEDA DO ENVIO medida no lado terra (`ingestoes`, que TEM `camera_id`):
    `caiu` = um envio daquela câmera terminou em `erro`; `corrigidas` = a câmera voltou ao ar sozinha
    depois. É a mesma história (a imagem caiu e o sistema reabriu), medida no terra, por embarcação.
    """
    dias = max(1, int(dias))
    agora = dt.datetime.now(dt.timezone.utc)
    inicio = (agora - dt.timedelta(days=dias)).replace(hour=0, minute=0, second=0, microsecond=0)
    if embarcacao_id or empresa_id:
        try:
            with conexao() as c:
                if embarcacao_id:
                    cams = [r["id"] for r in c.execute(
                        "SELECT id FROM cameras WHERE embarcacao_id=?", (embarcacao_id,))]
                else:
                    cams = [r["id"] for r in c.execute(
                        "SELECT id FROM cameras WHERE embarcacao_id IN "
                        "(SELECT id FROM embarcacoes WHERE cliente_id=?)", (empresa_id,))]
                if not cams:
                    return {"medido": False, "escopo": "envio", "motivo": "sem câmeras no escopo",
                            "caiu": 0, "corrigidas": 0, "hoje": 0, "pct": None, "por_dia": []}
                marcadores = ",".join("?" * len(cams))
                linhas = c.execute(
                    f"SELECT camera_id, estado, atualizado_em FROM ingestoes WHERE camera_id IN ({marcadores}) "
                    "AND atualizado_em >= ? ORDER BY camera_id, atualizado_em",
                    (*cams, inicio.isoformat(timespec="seconds"))).fetchall()
        except Exception as e:  # noqa: BLE001
            return {"medido": False, "escopo": "envio", "motivo": f"{type(e).__name__}: {e}",
                    "caiu": 0, "corrigidas": 0, "hoje": 0, "pct": None, "por_dia": []}
        por_dia_rec: dict[str, dict] = {}
        pendente: dict[str, str] = {}
        caiu_r = corrigidas_r = 0
        for r in linhas:
            cam = r["camera_id"]
            est = (r["estado"] or "").lower()
            quando = r["atualizado_em"] or ""
            if est == "erro":
                dia = quando[:10]
                alvo = por_dia_rec.setdefault(dia, {"dia": dia, "caiu": 0, "corrigidas": 0})
                alvo["caiu"] += 1
                caiu_r += 1
                pendente[cam] = quando
            elif est in ("no_ar", "iniciando") and cam in pendente:
                dia = (pendente[cam] or quando)[:10]
                alvo = por_dia_rec.setdefault(dia, {"dia": dia, "caiu": 0, "corrigidas": 0})
                alvo["corrigidas"] += 1
                corrigidas_r += 1
                pendente.pop(cam, None)
        hoje = agora.date().isoformat()
        return {"medido": True, "escopo": "envio", "janela_dias": dias, "caiu": caiu_r,
                "corrigidas": corrigidas_r, "hoje": (por_dia_rec.get(hoje) or {}).get("corrigidas", 0),
                "pct": (round(100.0 * corrigidas_r / caiu_r) if caiu_r else None),
                "por_dia": sorted(por_dia_rec.values(), key=lambda x: x["dia"])}
    por_dia: dict[str, dict] = {}
    caiu = corrigidas = 0
    try:
        with conexao() as c:
            linhas = c.execute("SELECT valor, data FROM medicoes WHERE data >= ?", (inicio.isoformat(timespec="seconds"),)).fetchall()
    except Exception as e:  # noqa: BLE001
        return {"medido": False, "motivo": f"{type(e).__name__}: {e}", "caiu": 0, "corrigidas": 0, "por_dia": []}
    for linha in linhas:
        v = (linha["valor"] or "").lower()
        evento = any(t in v for t in ("reinici", "reiniciado", "quadro preto", "tela preta", "reabr", "apos queda"))
        if not evento:
            continue
        dia = (linha["data"] or "")[:10]
        alvo = por_dia.setdefault(dia, {"dia": dia, "caiu": 0, "corrigidas": 0})
        alvo["caiu"] += 1
        caiu += 1
        # o sistema corrigiu: reiniciou o encode / reabriu a camera sozinho
        if "reinici" in v or "reabr" in v:
            alvo["corrigidas"] += 1
            corrigidas += 1
    hoje = agora.date().isoformat()
    dias_saida = sorted(por_dia.values(), key=lambda x: x["dia"])
    return {"medido": True, "janela_dias": dias, "caiu": caiu, "corrigidas": corrigidas,
            "hoje": (por_dia.get(hoje) or {}).get("corrigidas", 0),
            "pct": (round(100.0 * corrigidas / caiu) if caiu else None), "por_dia": dias_saida}


def _disco_do_radar(s: dict) -> dict:
    """O disco onde a gravacao do radar acontece, do jeito que o retrato mediu.

    A regua e' o rotulo `hd do radar` do retrato do bordo (`saude_do_bordo._discos()`, que ja' aponta para o
    diretorio de gravacao de verdade) e, sem ele, o primeiro disco medido. Nada de disco inventado: sem
    retrato, volta `{}` e a tela diz "nao medido".
    """
    discos = [d for d in (s.get("discos") or []) if isinstance(d, dict)]
    return next((d for d in discos if (d.get("nome") or "") == "hd do radar"),
                discos[0] if discos else {})


def resumo_da_frota(usuario, empresa: str = "", embarcacao: str = "") -> dict:
    """O corpo do dashboard do admin, montado de uma vez (a tela não faz 6 chamadas).

    O MESMO corpo responde aos TRÊS NÍVEIS (dono, 11/12/2026: "o dashboard geral e um para cada empresa e
    para cada embarcação"): sem recorte = a frota; `empresa=<id>` = só aquela empresa; `embarcacao=<id>` =
    só aquela embarcação. O recorte é do SERVIDOR (KPIs, alertas, auto-correções e listas saem restritos) —
    a tela só desenha. O campo `nivel` diz à tela qual desenho montar e `escopo` traz os nomes para a trilha.
    """
    empresa = (empresa or "").strip()
    embarcacao = (embarcacao or "").strip()
    arv = arvore_do_painel(usuario)
    agora = em_iso()
    with conexao() as c:
        ult_ingestao = c.execute("SELECT max(atualizado_em) AS em FROM ingestoes").fetchone()
        ult_ingestao = dict(ult_ingestao)["em"] if ult_ingestao else ""
    fluxos_no_ar = len([p for p in caminhos_do_mediamtx().values() if p.get("ready")])
    embarcacoes: list = []
    alertas: list = []
    # O RESUMO DAS EMPRESAS vai SEMPRE (sem recorte): é o que o nível "frota" usa para os cartões e o que
    # mostra, numa olhada, qual empresa puxa a frota para baixo. Conta pelo `saude.estado` de cada bordo.
    empresas_resumo: list = []
    for e in (arv.get("empresas") or []):
        minhas = e.get("embarcacoes") or []
        cams = [c for x in minhas for c in (x.get("cameras") or [])]
        o = len([x for x in minhas if ((x.get("saude") or {}).get("estado") or "") == "ok"])
        a = len([x for x in minhas if ((x.get("saude") or {}).get("estado") or "") in ("atencao", "alerta")])
        p = len([x for x in minhas if ((x.get("saude") or {}).get("estado") or "") == "problema"])
        empresas_resumo.append({
            "id": e.get("id") or "", "nome": e.get("nome") or "", "tem_logo": bool(e.get("tem_logo")),
            "embarcacoes": len(minhas), "cameras": len(cams),
            "no_ar": len([c for c in cams if c.get("no_ar")]), "ok": o, "atencao": a, "problema": p,
            "estado": ("problema" if p else ("atencao" if a else ("ok" if minhas else "")))})
    sem = arv.get("embarcacoes_sem_empresa") or []
    if sem:
        cams = [c for x in sem for c in (x.get("cameras") or [])]
        empresas_resumo.append({
            "id": "", "nome": "(sem empresa)", "tem_logo": False, "embarcacoes": len(sem),
            "cameras": len(cams), "no_ar": len([c for c in cams if c.get("no_ar")]),
            "ok": len([x for x in sem if ((x.get("saude") or {}).get("estado") or "") == "ok"]),
            "atencao": len([x for x in sem if ((x.get("saude") or {}).get("estado") or "") in ("atencao", "alerta")]),
            "problema": len([x for x in sem if ((x.get("saude") or {}).get("estado") or "") == "problema"]),
            "estado": ""})
    empresas_resumo.sort(key=lambda e: ({"problema": 0, "atencao": 1, "ok": 2, "": 3}.get(e["estado"], 3),
                                        e["nome"]))
    # O RECORTE: monta os grupos (empresa_id, nome, embarcações) e filtra pelo nível pedido.
    grupos = [(e.get("id") or "", e.get("nome") or "", e.get("embarcacoes") or [])
              for e in (arv.get("empresas") or [])]
    grupos.append(("", "(sem empresa)", sem))
    if empresa:
        grupos = [(gid, gnome, ge) for (gid, gnome, ge) in grupos if gid == empresa]
    if embarcacao:
        grupos = [(gid, gnome, [x for x in ge if x.get("id") == embarcacao])
                  for (gid, gnome, ge) in grupos]
    for _gid, nome_empresa, embs_do_grupo in grupos:
        for emb in embs_do_grupo:
            s = emb.get("saude") or {}
            r = emb.get("resumo") or {}
            disp = disponibilidade_7d(emb["id"])
            item = {"id": emb["id"], "nome": emb["nome"], "empresa": nome_empresa,
                    "estado_da_embarcacao": emb.get("estado") or "",
                    "estado": s.get("estado") or "", "em": s.get("em") or "",
                    "maquina": s.get("maquina") or "", "versao_app": s.get("versao_app") or "",
                    "cpu_pct": s.get("cpu_pct"), "memoria_pct": s.get("memoria_pct"),
                    "hd_radar_usado_pct": s.get("hd_radar_usado_pct"),
                    "hd_radar_livre_gb": s.get("hd_radar_livre_gb"),
                    "hd_radar_total_gb": s.get("hd_radar_total_gb"),
                    "hd_escolha_cota_gb": s.get("hd_escolha_cota_gb"),
                    "hd_escolha_origem": s.get("hd_escolha_origem") or "",
                    # TELEMETRIA EVIDENTE (dono, 27/11/2026: "note que não tem disco e nem rede"): o disco
                    # da gravacao e a rede da maquina vao NO ITEM da embarcacao, com a mesma regua do
                    # retrato do bordo. Campo que o bordo nao mediu sai None e a tela diz "nao medido".
                    "disco_nome": _disco_do_radar(s).get("nome") or "",
                    "disco_livre_gb": _disco_do_radar(s).get("livre_gb"),
                    "disco_total_gb": _disco_do_radar(s).get("total_gb"),
                    "disco_usado_pct": _disco_do_radar(s).get("usado_pct"),
                    "discos": s.get("discos") or [],
                    "rede_envio_mbps": (s.get("rede") or {}).get("enviado_mbps"),
                    "rede_recebimento_mbps": (s.get("rede") or {}).get("recebido_mbps"),
                    "rede_taxa_mbps": (s.get("rede") or {}).get("taxa_mbps"),
                    "nao_medido": s.get("nao_medido") or {},
                    "cameras": r.get("cameras") or 0, "no_ar": r.get("no_ar") or 0,
                    "achadas_pela_varredura": r.get("achadas_pela_varredura") or 0,
                    # a telemetria POR CÂMERA/ENCODER continua subindo para o dashboard (o dono pediu
                    # "informações de telemetria do computador", 24/11/2026) — agora na gaveta de cada
                    # embarcação, ao lado do KPI, em vez de uma tabela solta.
                    "individual": s.get("individual") or [],
                    "envios_mortos": s.get("envios_mortos_n") or 0,
                    "disponibilidade": disp}
            # GRAVANDO A BORDO (dono, 26/11/2026): "so' preciso no monitoramento saber se esta' sendo
            # gravado a bordo, nao preciso ver as imagens". A fonte e' o que o BORDO conta (estado_bordo)
            # — e `gravacao_medida` separa "nao esta' gravando" de "nao foi medido", para a tela nunca
            # mostrar um zero com cara de saude.
            gravando, medido = 0, False
            for c in (emb.get("cameras") or []):
                e = c.get("estado") or {}
                try:
                    contou = int(e.get("gravando_medido") or 0)
                    esta = int(e.get("gravando") or 0)
                except (TypeError, ValueError):
                    continue
                if contou:
                    medido = True
                    if esta:
                        gravando += 1
            item["gravando_a_bordo"] = gravando
            item["gravacao_medida"] = bool(medido)
            embarcacoes.append(item)
            # AS CAUSAS POR EMBARCAÇÃO (dono, 11/12/2026): o cartão de cada bordo mostra quantos alertas
            # são do sistema, do equipamento e da internet — o mesmo recorte da faixa, agora por embarcação.
            causas_emb = {"sistema": 0, "equipamento": 0, "internet": 0}
            for sinal in (s.get("sinais") or []):
                if (sinal.get("estado") or "ok") == "ok":
                    continue
                causa = sinal.get("causa") or "sistema"
                if causa in causas_emb:
                    causas_emb[causa] += 1
                alertas.append({"embarcacao_id": emb["id"], "embarcacao": emb["nome"],
                                "empresa": nome_empresa,
                                "sinal": sinal.get("sinal") or "", "estado": sinal.get("estado") or "",
                                "valor": sinal.get("valor"), "unidade": sinal.get("unidade") or "",
                                "causa": causa,
                                "o_que_fazer": sinal.get("o_que_fazer") or "",
                                "em": s.get("em") or ""})
            item["causas"] = causas_emb
    ordem = {"problema": 0, "alerta": 1, "atencao": 1, "ok": 2, "": 3}
    embarcacoes.sort(key=lambda e: (ordem.get(e["estado"], 3), e["nome"]))
    alertas.sort(key=lambda a: (ordem.get(a["estado"], 3), a["embarcacao"]))
    total_cams = sum(e["cameras"] for e in embarcacoes)
    total_no_ar = sum(e["no_ar"] for e in embarcacoes)
    reportando = len([e for e in embarcacoes if e["em"]])
    ok = len([e for e in embarcacoes if e["estado"] == "ok"])
    # o vocabulário do semáforo é ok / atencao / problema (a tela escreve "Atenção" para 'atencao')
    atencao = len([e for e in embarcacoes if e["estado"] in ("atencao", "alerta")])
    problema = len([e for e in embarcacoes if e["estado"] == "problema"])
    # O NÍVEL e o ESCOPO (para a trilha e para a tela escolher o desenho) + as CÂMERAS da embarcação
    # selecionada (o nível 3 desenha a grade de câmeras do bordo).
    nivel = "embarcacao" if embarcacao else ("empresa" if empresa else "frota")
    escopo = {"empresa_id": empresa, "empresa_nome": "", "embarcacao_id": embarcacao,
              "embarcacao_nome": ""}
    cameras: list = []
    todos_grupos = [("", "(sem empresa)", sem)] + [(e.get("id") or "", e.get("nome") or "",
                                                    e.get("embarcacoes") or [])
                                                   for e in (arv.get("empresas") or [])]
    for gid, gnome, embs in todos_grupos:
        for x in embs:
            achou_emp = (gid and gid == empresa) or (embarcacao and x.get("id") == embarcacao)
            if achou_emp and not escopo["empresa_nome"]:
                escopo["empresa_nome"] = gnome
            if embarcacao and x.get("id") == embarcacao:
                escopo["embarcacao_nome"] = x.get("nome") or ""
                cameras = [{"id": c.get("id") or "", "rotulo": c.get("rotulo") or c.get("nome") or "",
                            "fluxo_id": c.get("fluxo_id") or "", "no_ar": bool(c.get("no_ar")),
                            "ativo": bool(c.get("ativo")), "tipo": c.get("tipo") or "",
                            # O ESTADO DO BORDO (dono, 11/12/2026): sem ele a grade do nivel 3 nao
                            # distingue "parada" (ninguem assistindo) de "erro" — e pintava TODA camera
                            # que nao estava ao vivo de "Critico". O `no_ar` e' a prontidao do mediamtx;
                            # o `estado` e' o que o PROPRIO bordo conta (estado_bordo).
                            "estado": (c.get("estado") or {}).get("estado") or "",
                            "motivo": (c.get("estado") or {}).get("motivo") or ""}
                           for c in (x.get("cameras") or [])]
            elif gid and gid == empresa and not escopo["empresa_nome"]:
                escopo["empresa_nome"] = gnome
    return {"agora": agora, "nivel": nivel, "escopo": escopo, "kpis": {
                "embarcacoes": len(embarcacoes), "cameras": total_cams, "cameras_no_ar": total_no_ar,
                "bordo_reportando": reportando, "fluxos_no_ar": fluxos_no_ar, "alertas": len(alertas),
                "ok": ok, "atencao": atencao, "problema": problema},
            "embarcacoes": embarcacoes, "alertas": alertas,
            # As empresas só fazem sentido no nível de cima; nos recortes vão restritas (a tela não usa).
            "empresas": (empresas_resumo if not (empresa or embarcacao) else []),
            "cameras": cameras,
            "conexoes": {
                # TERRA -> BORDO: quem fala é o bordo (o terra nunca abre conexão para o PC de captura).
                # BORDO -> TERRA: o caminho de vídeo — a última ingestão e os fluxos vivos no mediamtx.
                "ultimo_retrato_em": max([e["em"] for e in embarcacoes if e["em"]] or [""]),
                "ultima_ingestao_em": ult_ingestao or "",
                "fluxos_no_ar": fluxos_no_ar},
            # AS AUTO-CORREÇÕES (dono, 11/12/2026): quantas vezes a imagem caiu / a câmera mandou quadro
            # preto e o sistema reiniciou/reabriu sozinho. Sem recorte, vem da telemetria `medicoes` do
            # conjunto; com recorte, da queda de envio medida no lado terra para as câmeras do escopo.
            "auto_correcoes": auto_correcoes(7, embarcacao_id=embarcacao, empresa_id=empresa)}


# ---------------------------------------------------------------------------------------------
# SAUDE DO BORDO NO PAINEL (0.8.0, Fase 5). O bordo ENVIA; terra guarda e classifica. Cada sinal tem
# LIMIAR DECLARADO e o "o que fazer" — o painel nao precisa saber regra nenhuma e o teste prova a regra
# pelo mesmo caminho que a tela ve. Sem dado recente NAO e' "ok": bordo mudo e' PROBLEMA (silencio nao
# pode parecer saude).
# ---------------------------------------------------------------------------------------------
LIMIARES_DE_SAUDE = {
    "cpu_pct": {"atencao": 75.0, "problema": 90.0, "unidade": "%"},
    "memoria_pct": {"atencao": 80.0, "problema": 92.0, "unidade": "%"},
    "disco_pct": {"atencao": 88.0, "problema": 95.0, "unidade": "% usado"},
    # 17/12/2026 (068): a cadencia do retrato no bordo caiu de 60 s para 10 s
    # (`agente_de_ordens.intervalo_da_saude`). Os limiares de silencio ACOMPANHAM a cadencia: 60 s = 6
    # retratos perdidos (atencao) e 180 s = 18 (problema). Sem esta correcao o painel ficaria verde com o
    # computador de captura calado por 3 min — verde falso e' pior que lentidao.
    "mudo_s": {"atencao": 60.0, "problema": 180.0, "unidade": "s sem reportar"},
    "erros_24h": {"atencao": 20.0, "problema": 100.0, "unidade": "erros nas ultimas 24 h"},
}


# A CAUSA de cada sinal (dono, 11/12/2026): "o que e' problema do sistema, o que e' problema de
# equipamento, o que e' problema de internet (cliente)". E' o que deixa o operador saber DE QUEM e' o
# problema batendo o olho — sem isso, "fora do limiar" nao diz se ele corre atras ou se e' o cliente.
#   sistema    = software/servico da LECSOR (ffmpeg, agente, mediamtx, erros de envio, pedidos do HD)
#   equipamento= o computador de captura a bordo (CPU, memoria, disco) — hardware do barco
#   internet   = o enlace bordo<->terra (o bordo parar de reportar e' rede/conexao)
CAUSA_DE_SAUDE = {
    "mudo_s": "internet", "cpu_pct": "equipamento", "memoria_pct": "equipamento",
    "disco_pct": "equipamento", "ffmpeg": "sistema", "agente": "sistema",
    "mediamtx": "sistema", "erros_24h": "sistema", "pedidos": "sistema",
}


def _sinal(nome: str, valor, estado: str, o_que_fazer: str) -> dict:
    lim = LIMIARES_DE_SAUDE.get(nome, {})
    regra = (f"atenção a partir de {lim['atencao']:g} / problema a partir de {lim['problema']:g} "
             f"{lim.get('unidade', '')}".strip() if lim else "sinal binário: precisa estar ativo")
    return {"sinal": nome, "valor": valor, "estado": estado, "limiar": regra,
            # A unidade sobe junto (dono, 11/12/2026): o cartao de causa escreve "CPU 79%" e nao "CPU 79".
            "unidade": lim.get("unidade", ""),
            "causa": CAUSA_DE_SAUDE.get(nome, "sistema"), "o_que_fazer": o_que_fazer}


def classificar_saude(retrato: dict | None, idade_s: float | None) -> dict:
    """Semáforo por sinal: verde=ok, amarelo=atencao, vermelho=problema. O pior manda no retrato.

    `idade_s` e' a idade do ULTIMO retrato recebido: sem dado fresco a resposta e' "problema" — o
    silencio do computador de captura e' exatamente o que o admin precisa ver.
    """
    sinais: list[dict] = []
    if not retrato:
        sinais.append(_sinal("mudo_s", None, "problema",
                             "este computador de captura nunca reportou: verifique se o app está aberto "
                             "e se ele alcança o lado terra (rede/VPN)"))
        return {"estado": "problema", "sinais": sinais, "pior": "problema"}

    def numero(*caminho, padrao=None):
        atual = retrato
        for p in caminho:
            if not isinstance(atual, dict):
                return padrao
            atual = atual.get(p)
        return atual if isinstance(atual, (int, float)) else padrao

    # 1) o bordo esta' reportando?
    if idade_s is None:
        sinais.append(_sinal("mudo_s", None, "problema", "sem hora de recebimento registrada"))
    else:
        lim = LIMIARES_DE_SAUDE["mudo_s"]
        estado = "ok" if idade_s < lim["atencao"] else ("atencao" if idade_s < lim["problema"] else "problema")
        sinais.append(_sinal("mudo_s", round(idade_s), estado,
                             "ok" if estado == "ok" else
                             "o computador de captura parou de reportar: confira o app aberto, a energia e a "
                             "conexão; nada de sair da sala sem olhar isso"))

    # 2) CPU e memoria (quando o bordo conseguiu medir)
    for nome, caminho, fazer in (("cpu_pct", ("cpu_pct",), "CPU no limite: reduza o alvo de banda de alguma "
                                                      "câmera na tela Configuração do bordo ou feche programas"),
                                 ("memoria_pct", ("memoria_pct",), "memória cheia: reinicie o app de captura "
                                                                   "no fim do dia de operação")):
        v = numero(*caminho)
        if v is None:
            sinais.append(_sinal(nome, None, "atencao",
                                 "não medido pelo bordo (instalar psutil no computador de captura)"))
            continue
        lim = LIMIARES_DE_SAUDE[nome]
        estado = "ok" if v < lim["atencao"] else ("atencao" if v < lim["problema"] else "problema")
        sinais.append(_sinal(nome, round(float(v), 1), estado, "ok" if estado == "ok" else fazer))

    # 3) disco (por volume; o HD do radar mostra o anel)
    for d in (retrato.get("discos") or []):
        nome = str(d.get("nome") or "disco")
        pct = d.get("usado_pct")
        if pct is None:
            sinais.append(_sinal("disco_pct", None, "atencao",
                                 f"{nome}: não consegui medir ({d.get('erro') or 'sem número'})"))
            continue
        lim = LIMIARES_DE_SAUDE["disco_pct"]
        estado = "ok" if pct < lim["atencao"] else ("atencao" if pct < lim["problema"] else "problema")
        anel = f" · anel: {d.get('blocos')} bloco(s), mais antigo em {d.get('mais_antigo') or '—'}" if "blocos" in d else ""
        sinais.append(_sinal("disco_pct", pct, estado,
                             f"{nome}: livre {d.get('livre_gb')} GB{anel}" if estado == "ok" else
                             f"{nome} com {pct}% usado ({d.get('livre_gb')} GB livres): o anel começa a gravar "
                             f"por cima do mais antigo — libere espaço{anel}"))

    # 4) captura viva: ffmpeg presente e o laco do agente vivo
    if not (retrato.get("ffmpeg") or {}).get("presente"):
        sinais.append(_sinal("ffmpeg", False, "problema",
                             "o ffmpeg não foi encontrado no computador de captura: sem ele não há captura — "
                             "reinstale o app"))
    else:
        sinais.append(_sinal("ffmpeg", True, "ok",
                             (retrato.get("ffmpeg") or {}).get("versao", "")[:60]))
    ag = retrato.get("agente") or {}
    if ag.get("laco_vivo"):
        sinais.append(_sinal("agente", True, "ok", f"última rodada há {ag.get('idade_s')} s"))
    else:
        sinais.append(_sinal("agente", False, "problema",
                             f"o laço de captura não está rodando ({ag.get('motivo') or ag.get('erro') or 'sem sinal'}"
                             f"): abra o app de captura nesta máquina"))
    if "producao" in retrato.get("nao_medido", {}):
        pass

    # 5) mediamtx (o que entrega o vídeo para terra)
    mt = retrato.get("mediamtx") or {}
    sinais.append(_sinal("mediamtx", bool(mt.get("ativo")), "ok" if mt.get("ativo") else "atencao",
                         f"{mt.get('caminhos', 0)} caminho(s) publicado(s)" if mt.get("ativo") else
                         "o mediamtx não respondeu: sem ele o vídeo não sai do bordo — reinicie o serviço"))
    if "mediamtx" in (retrato.get("nao_medido") or {}):
        pass

    # 6) o trabalho do bordo: erros de 24 h e pedidos pendentes
    b = retrato.get("banco") or {}
    erros = b.get("erros_24h")
    if erros is None:
        sinais.append(_sinal("erros_24h", None, "atencao", "não consegui ler o banco do bordo"))
    else:
        lim = LIMIARES_DE_SAUDE["erros_24h"]
        estado = "ok" if erros < lim["atencao"] else ("atencao" if erros < lim["problema"] else "problema")
        sinais.append(_sinal("erros_24h", erros, estado,
                             "sem erros nas últimas 24 h" if estado == "ok" else
                             f"{erros} erro(s) de envio nas últimas 24 h: abra o app de captura e veja quais "
                             f"câmeras falharam"))
    pend = b.get("pedidos_pendentes")
    if pend:
        sinais.append(_sinal("pedidos", pend, "atencao",
                             f"{pend} pedido(s) de trecho do HD ainda não enviados: o bordo envia sozinho na "
                             f"próxima rodada — se persistir, veja o disco"))

    ordem = {"ok": 0, "atencao": 1, "problema": 2}
    pior = max((s["estado"] for s in sinais), key=lambda e: ordem.get(e, 0), default="ok")
    return {"estado": pior, "pior": pior, "sinais": sinais}


def receber_saude_do_bordo(embarcacao_id: str, retrato: dict,
                           equipamento_uid: str = "", equipamento: str = "", app: str = "") -> dict:
    """Grava o retrato do bordo (ultima + serie) e aplica a retencao de 30 dias.

    D12/RN-28 (dono, 23/12/2026): a serie e' POR EQUIPAMENTO e o casamento e' pelo UID IMUTAVEL da
    embarcacao — renomear o identificador nao pode mais fazer o sinal sumir da tela, e duas maquinas
    na mesma embarcacao nao se sobrescrevem. Bordo antigo (que so' manda `embarcacao_id`) continua
    aceito: cai no equipamento derivado da maquina do retrato, marcado como legado.
    """
    emb = (embarcacao_id or "").strip()
    if not emb:
        return {"erro": "informe a embarcacao"}
    if not isinstance(retrato, dict) or not retrato:
        return {"erro": "retrato vazio"}
    # nada de segredo: o retrato sobe como veio, mas nunca com token/senha (defesa em profundidade)
    sujo = [k for k in ("token", "senha", "password", "key", "authorization") if k in retrato]
    for k in sujo:
        retrato.pop(k, None)
    # o estado que fica gravado e' o MESMO que o painel mostra: classificacao do proprio terra, feita
    # agora (acabou de chegar, logo nao esta' mudo). Assim a serie tem semaforo para comparar depois.
    estado = classificar_saude(retrato, 0.0).get("estado", "")
    agora = em_iso()
    uid = ""
    eq = (equipamento_uid or "").strip()
    maquina = (equipamento or str(retrato.get("maquina") or "")).strip()
    if not eq:
        # bordo ANTIGO (so' manda `embarcacao_id`): o equipamento e' derivado da maquina do retrato e
        # fica marcado como legado — nada de inventar identidade nova a cada rodada.
        eq = "legado:" + (maquina.lower() or "sem-maquina")
    with conexao() as c:
        uid = _uid_no_banco(c, emb) or emb
        ant = c.execute("SELECT estado FROM saude_bordo WHERE embarcacao_uid=? AND equipamento_uid=?"
                        " ORDER BY id DESC LIMIT 1", (uid, eq)).fetchone()
        anterior = str(ant[0] or "") if ant else ""
        c.execute("""INSERT INTO saude_bordo
                       (embarcacao_id,recebido_em,maquina,versao_app,estado,retrato,
                        embarcacao_uid,equipamento_uid,equipamento,app)
                     VALUES (?,?,?,?,?,?,?,?,?,?)""",
                  (emb, agora, maquina, str(retrato.get("versao_app") or ""), estado,
                   json.dumps(retrato, ensure_ascii=False), uid, eq, maquina, (app or "").strip()))
        # o equipamento fica APRENDIDO nesta embarcacao (a tela lista mesmo quando ele ficar mudo)
        _ja = c.execute("SELECT 1 FROM equipamentos WHERE uid=?", (eq,)).fetchone()
        if _ja:
            c.execute("UPDATE equipamentos SET embarcacao_uid=?, maquina=?, app=?, ultimo_sinal_em=?, "
                      "versao_app=? WHERE uid=?", (uid, maquina, (app or "").strip(), agora,
                                                    str(retrato.get("versao_app") or ""), eq))
        else:
            c.execute("INSERT INTO equipamentos (uid,embarcacao_uid,maquina,app,primeira_vez_em,"
                      "ultimo_sinal_em,versao_app) VALUES (?,?,?,?,?,?,?)",
                      (eq, uid, maquina, (app or "").strip(), agora, agora,
                       str(retrato.get("versao_app") or "")))
        # retencao: a serie guarda 30 dias; o corte fica registrado (nada some sem explicacao)
        corte = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)).isoformat(timespec="seconds")
        cur = c.execute("DELETE FROM saude_bordo WHERE recebido_em < ?", (corte,))
        if cur.rowcount:
            c.execute("INSERT OR REPLACE INTO saude_bordo_corte (cortado_em,quantos,regra) VALUES (?,?,?)",
                      (agora, int(cur.rowcount), "serie de saude: 30 dias"))
    if anterior != estado:
        # P2: a trilha guarda a VIRADA (ficou vermelho / voltou ao normal), que e' o que o admin precisa
        # acompanhar depois — o numero cru ele ve' na hora, a historia ele so' ve' aqui.
        auditar(None, "saude_do_bordo_mudou", f"{emb}: {anterior or 'sem leitura'} -> {estado}",
                "computador de captura")
    return {"ok": True, "embarcacao_id": emb, "embarcacao_uid": uid, "equipamento_uid": eq,
            "recebido_em": agora, "estado": estado, "estado_anterior": anterior}


def saude_de(embarcacao_id: str, pontos: int = 60) -> dict:
    """O que o painel mostra: a ULTIMA saude (classificada) e a serie recente, por embarcacao.

    D12/RN-28: o casamento e' pelo UID (imutavel); linhas antigas (sem uid) continuam achadas pelo
    identificador. Renomear o identificador nao faz mais o sinal sumir da tela.
    """
    emb = (embarcacao_id or "").strip()
    with conexao() as c:
        uid = _uid_no_banco(c, emb) or emb
        linhas = [dict(x) for x in c.execute(
            """SELECT recebido_em,maquina,versao_app,retrato FROM saude_bordo
               WHERE embarcacao_uid=? OR (embarcacao_uid='' AND embarcacao_id=?)
               ORDER BY recebido_em DESC LIMIT ?""", (uid, emb, max(1, int(pontos)))).fetchall()]
        cortes = [dict(x) for x in c.execute(
            "SELECT cortado_em,quantos,regra FROM saude_bordo_corte ORDER BY cortado_em DESC LIMIT 5").fetchall()]
    serie = []
    for i, linha in enumerate(linhas):
        try:
            retrato = json.loads(linha["retrato"] or "{}")
        except Exception:  # noqa: BLE001
            retrato = {}
        idade = None
        if i == 0 and linha["recebido_em"]:
            try:
                quando = dt.datetime.fromisoformat(linha["recebido_em"])
                if quando.tzinfo is None:
                    quando = quando.replace(tzinfo=dt.timezone.utc)
                idade = max(0.0, (dt.datetime.now(dt.timezone.utc) - quando).total_seconds())
            except Exception:  # noqa: BLE001
                idade = None
        if i == 0:
            atual = classificar_saude(retrato, idade)
            atual.update({"recebido_em": linha["recebido_em"], "maquina": linha["maquina"],
                          "versao_app": linha["versao_app"], "retrato": retrato})
        serie.append({"recebido_em": linha["recebido_em"], "maquina": linha["maquina"]})
    return {"embarcacao_id": emb, "atual": (atual if linhas else classificar_saude(None, None)),
            "serie": serie, "cortes": cortes}


def _trecho_inteiro(caminho: Path) -> tuple[bool, str]:
    """O trecho que o bordo mandou FECHA? (medido 30/11/2026)

    O bordo enviava o bloco lido no instante do pedido — inclusive o bloco da hora, ainda aberto — e o
    que chegava era um mp4 CORTADO (2.621.468 B de um bloco de 11.136.572 B): o player abria preto. Aqui
    anda-se pelas caixas do mp4: se uma caixa passa do fim do arquivo, o trecho veio pela metade. E, sem
    SPS/PPS no `avcC` (bloco gravado antes da correcao 0.32.0), nao ha' decodificador que abra.
    """
    try:
        tam = caminho.stat().st_size
        with caminho.open("rb") as f:
            pos, avcC = 0, 0
            while pos < tam:
                f.seek(pos)
                cab = f.read(8)
                if len(cab) < 8:
                    return False, f"o trecho chegou cortado (faltam {tam - pos} bytes)"
                sz = int.from_bytes(cab[:4], "big")
                typ = cab[4:8]
                if sz == 1:
                    sz = int.from_bytes(f.read(8), "big")
                elif sz == 0:
                    sz = tam - pos
                if sz < 8 or pos + sz > tam:
                    return False, "o trecho chegou cortado (o bloco ainda estava sendo gravado)"
                if typ == b"moov":
                    # o `avcC` mora DENTRO do `moov`: e' ele que carrega o SPS/PPS (sem isso o mp4 nao abre)
                    f.seek(pos)
                    bruto = f.read(min(sz, 1_000_000))
                    i = bruto.find(b"avcC")
                    if i >= 4:
                        avcC = int.from_bytes(bruto[i - 4:i], "big")
                pos += sz
        if avcC <= 8:
            return False, "o bloco foi gravado sem SPS/PPS (versao anterior a 0.32.0): o player nao abre"
        return True, ""
    except OSError as e:
        return False, f"nao consegui ler o trecho recebido ({e})"


def guardar_trecho_do_hd(pid: str, caminho: Path, bytes_recebidos: int, motivo: str = "") -> dict:
    """O bordo enviou o trecho: marca o pedido como pronto (o cliente baixa) ou registra o erro."""
    with conexao() as c:
        p = c.execute("SELECT * FROM hd_pedidos WHERE id=?", (pid,)).fetchone()
        if not p:
            return {"erro": "pedido nao encontrado"}
        if motivo:
            c.execute("UPDATE hd_pedidos SET estado='erro', motivo=?, pronto_em=? WHERE id=?",
                      (motivo[:200], em_iso(), pid))
        else:
            c.execute("""UPDATE hd_pedidos SET estado='enviado', trecho=?, bytes=?, motivo='', pronto_em=?
                         WHERE id=?""", (caminho.name, int(bytes_recebidos), em_iso(), pid))
    return {"ok": True, "id": pid, "estado": "enviado" if not motivo else "erro"}


# --------------------------------------------------- O INTERVALO CONTINUO (dono, 30/11/2026)
# "no cliente, gravacoes, nao quero por blocos, preciso que seja continuo". O bordo entrega UM bloco por
# pedido; aqui o terra pede TODOS os blocos do intervalo e os junta em UM arquivo (ffmpeg concat), para o
# cliente baixar o periodo de uma vez, sem vinte cliques. Se algum bloco nao voltar, o intervalo DIZ
# (o que faltou nao vira um arquivo silenciosamente furado).
INTERVALO_MAX_MINUTOS = 120


def _fuso_do_bordo() -> dt.tzinfo:
    """O fuso do BORDO — o nome do bloco e' a hora LOCAL da maquina de captura (dono, 07/12/2026).

    "a hora que ele esta' fornecendo tem um erro de 3h, um deve estar em utc e outro em brt". O bordo
    carimba o fuso no `inicio` (0.59.0); o dado VELHO, sem fuso, e' hora do BORDO — nunca da TERRA.
    Instalacao em outro fuso corrige por `LECSOR_FUSO_BORDO` (formato `-03:00`).
    """
    bruto = (os.environ.get("LECSOR_FUSO_BORDO") or "").strip() or "-03:00"
    m = re.match(r"^([+-])(\d{1,2}):?(\d{2})$", bruto)
    if not m:
        return dt.timezone(dt.timedelta(hours=-3))
    sinal = -1 if m.group(1) == "-" else 1
    return dt.timezone(sinal * dt.timedelta(hours=int(m.group(2)), minutes=int(m.group(3))))


def _hora_do_bloco(v) -> "dt.datetime | None":
    """Le' o `inicio` do bloco (ISO com fuso) sem estourar em dado velho/estranho.

    Com fuso (o bordo passou a carimbar na 0.59.0) vale o fuso do proprio dado. Sem fuso (catalogo
    antigo) vale o fuso do BORDO: era aqui que nascia o erro de 3h — o valor sem fuso era lido com o
    fuso da TERRA (UTC), e o bloco "de agora" caia 3h fora.
    """
    try:
        t = dt.datetime.fromisoformat(str(v or "").replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=_fuso_do_bordo())
    except Exception:  # noqa: BLE001
        return None


def _intervalo_chave(camera_id: str, de: str, minutos: int) -> str:
    return hashlib.sha1(f"{camera_id}|{de}|{int(minutos)}".encode()).hexdigest()[:16]


def _blocos_do_intervalo(camera_id: str, de: str, minutos) -> dict:
    """Os blocos do CATALOGO que caem em [de, de+minutos). Devolve a camera e a lista ordenada."""
    ini = _hora_do_bloco(de)
    if ini is None:
        return {"erro": "intervalo invalido: informe a data/hora de inicio"}
    try:
        minutos = int(minutos)
    except Exception:  # noqa: BLE001
        return {"erro": "intervalo invalido: informe os minutos"}
    if minutos < 1 or minutos > INTERVALO_MAX_MINUTOS:
        return {"erro": f"o intervalo tem de ter de 1 a {INTERVALO_MAX_MINUTOS} minutos"}
    fim = ini + dt.timedelta(minutes=minutos)
    with conexao() as c:
        cam = c.execute("SELECT id, embarcacao_id FROM cameras WHERE id=?", (camera_id,)).fetchone()
        if not cam:
            return {"erro": "camera nao encontrada"}
        row = c.execute("SELECT blocos FROM hd_catalogo WHERE embarcacao_id=? AND camera_id=?",
                        (cam["embarcacao_id"], camera_id)).fetchone()
    try:
        blocos = json.loads((row["blocos"] if row else "") or "[]")
    except Exception:  # noqa: BLE001
        blocos = []
    dentro = []
    for b in blocos:
        if not isinstance(b, dict):
            continue
        t = _hora_do_bloco(b.get("inicio"))
        if t and ini <= t < fim:
            dentro.append({"arquivo": Path(str(b.get("arquivo") or "")).name, "inicio": b.get("inicio")})
    dentro.sort(key=lambda b: str(b["inicio"]))
    return {"cam": cam, "de": ini, "ate": fim, "blocos": dentro}


def _juntar_intervalo(chave: str, trechos: list) -> dict:
    """Junta os trechos do intervalo num MP4 so' (`ffmpeg -f concat -c copy`). Fica em cache por `chave`."""
    pasta = hd_dir() / "intervalos"
    try:
        pasta.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return {"erro": f"nao consegui criar a pasta do intervalo ({e})"}
    destino = pasta / f"{chave}.mp4"
    if destino.exists() and destino.stat().st_size > 0:
        return {"arquivo": destino.name, "bytes": destino.stat().st_size}
    lista = pasta / f"{chave}.txt"
    linhas = []
    for t in trechos:
        p = hd_dir() / t
        linhas.append("file '" + p.as_posix().replace("'", "'\\''") + "'\n")
    try:
        lista.write_text("".join(linhas), encoding="utf-8")
    except OSError as e:
        return {"erro": f"nao consegui escrever a lista do intervalo ({e})"}
    ff = (os.environ.get("LECSOR_FFMPEG") or "ffmpeg").strip()
    cmd = [ff, "-hide_banner", "-nostdin", "-loglevel", "error", "-f", "concat", "-safe", "0",
           "-i", str(lista), "-c", "copy", "-movflags", "+faststart", "-y", str(destino)]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    except Exception as e:  # noqa: BLE001
        return {"erro": f"nao consegui juntar o intervalo ({type(e).__name__}: {e})"}
    if p.returncode != 0 or not destino.exists() or destino.stat().st_size == 0:
        try:
            destino.unlink()
        except OSError:
            pass
        return {"erro": f"o ffmpeg nao juntou o intervalo: {(p.stderr or '').strip()[-200:]}"}
    return {"arquivo": destino.name, "bytes": destino.stat().st_size}


def intervalo_do_hd(usuario, camera_id: str, de: str, minutos) -> dict:
    """Pede os blocos do intervalo e, quando todos chegam, JUNTA num arquivo so' (o cliente baixa).

    Idempotente: repetir a chamada so' reusa os pedidos vivos (`pedir_trecho_do_hd`) e reavalia o que
    ja' chegou — e' assim que a tela do cliente acompanha ("3 de 10 minutos chegaram").
    """
    r = _blocos_do_intervalo(camera_id, de, minutos)
    if "erro" in r:
        return r
    blocos = r["blocos"]
    minutos = int(minutos)
    if not blocos:
        return {"erro": "o HD do barco nao tem bloco neste intervalo (o acervo pode ter comecado depois)"}
    chave = _intervalo_chave(camera_id, de, minutos)
    prontos, faltando, erros = [], [], []
    for b in blocos:
        nome = b["arquivo"]
        rr = pedir_trecho_do_hd(usuario, camera_id, nome)
        pid = str(rr.get("id") or "")
        if not pid:
            erros.append({"arquivo": nome, "motivo": str(rr.get("erro") or "nao consegui pedir")})
            continue
        with conexao() as c:
            p = c.execute("SELECT estado, trecho, motivo FROM hd_pedidos WHERE id=?", (pid,)).fetchone()
        if p and p["estado"] == "enviado" and p["trecho"] and (hd_dir() / p["trecho"]).is_file():
            prontos.append(p["trecho"])
        elif p and p["estado"] == "erro":
            erros.append({"arquivo": nome, "motivo": p["motivo"] or "o bordo nao conseguiu enviar"})
        else:
            faltando.append(nome)
    saida = {"ok": True, "chave": chave, "camera_id": camera_id, "de": blocos[0]["inicio"],
             "minutos": minutos, "total": len(blocos), "prontos": len(prontos),
             "faltando": len(faltando), "erros": erros,
             "pronto": bool(prontos) and not faltando}
    if saida["pronto"]:
        j = _juntar_intervalo(chave, prontos)
        if "erro" in j:
            saida["erro_de_juncao"] = j["erro"]
        else:
            saida["arquivo"] = j["arquivo"]
            saida["bytes"] = j["bytes"]
            saida["url"] = f"/api/hd/intervalo?chave={chave}&camera_id={camera_id}"
    return saida


def ler_desejo_e_estado(embarcacao_id: str) -> list[dict]:
    """Desejo (terra) x estado real (bordo) por camera — e' o que a tela do operador mostra lado a lado."""
    desejos = _desejo_das_cameras(embarcacao_id)
    with conexao() as c:
        reais = {r["camera_id"]: dict(r) for r in c.execute(
            "SELECT * FROM estado_bordo WHERE embarcacao_id=?", (embarcacao_id,)).fetchall()}
    for d in desejos:
        r = reais.get(d["camera_id"]) or {}
        d["estado_real"] = r.get("estado") or "desconhecido"
        d["estado_motivo"] = r.get("motivo") or ""
        d["gravando"] = bool(r.get("gravando"))
        d["estado_em"] = r.get("atualizado_em") or ""
    return desejos


def _fluxo_no_ar_neste_lado(fluxo_id: str):
    """A imagem deste fluxo JA' chega neste lado (064)? TRUE/FALSE/NONE — medido, nunca suposto.

    Os TRES estados (dono, 15/12/2026): `True` = publicacao viva provada; `False` = o mediamtx respondeu
    e o fluxo NAO esta' nele; `None` = nao consegui medir (o timeout NAO vira queda).

    O vigia (`_vigiar_uma_vez`) encerrava a sessao `pedida` como `sem_sinal` quando o bordo nao contava
    `atendida_em` — mas o bordo PODE estar publicando (medido em 14/12/2026: `ordens_do_bordo` com
    `entregue` e `atendida_em` vazio, e a path no ar). Publicado = entregue: nao se encerra a tela de
    quem esta' vendo a imagem.
    """
    ident = str(fluxo_id or "").strip()
    if not ident:
        return None
    try:
        mt = caminhos_do_mediamtx()
    except Exception:  # noqa: BLE001  (nao medir nunca pode derrubar o vigia)
        return None
    if not mt:
        # 064/T007b (dono, 15/12/2026): nenhum mediamtx respondeu = NAO MEDI. "Nao medi" nunca e' "nao
        # esta' no ar" — devolver `False` aqui fazia o timeout virar queda.
        return None
    p = mt.get(ident) or {}
    return bool(p.get("ready")) and bool(p.get("tracks") or p.get("bytesReceived"))


def _vigiar_uma_vez(agora: dt.datetime | None = None) -> dict:
    """Uma passada da regra do tempo e do batimento (quem chama e' `vigiar_transmissoes`)."""
    agora = agora or dt.datetime.now(dt.timezone.utc)
    carimbo = agora.isoformat(timespec="seconds")
    limite_bat = (agora - dt.timedelta(seconds=SEGUNDOS_SEM_BATIMENTO)).isoformat(timespec="seconds")
    limite_resp = (agora - dt.timedelta(seconds=SEGUNDOS_SEM_RESPOSTA)).isoformat(timespec="seconds")
    limite_entrega = (agora - dt.timedelta(seconds=SEGUNDOS_ENTREGA_LENTA)).isoformat(timespec="seconds")
    limite_bordo = (agora - dt.timedelta(seconds=SEGUNDOS_SEM_BORDO)).isoformat(timespec="seconds")
    feitas = {"sem_batimento": [], "por_tempo": [], "sem_resposta": [], "bordo_mudo": [],
              "pedidos_do_hd_sem_resposta": [], "pedidos_do_hd_sem_batimento": []}
    # Os pedidos de TRECHO do HD que o bordo nao respondeu caem por aqui tambem — sem depender de alguem
    # abrir a tela: o "chegando…" travado vira `sem_resposta` dentro do prazo (dono, 26/11/2026).
    try:
        feitas["pedidos_do_hd_sem_resposta"] = [p["id"] for p in fechar_pedidos_do_hd_sem_resposta(agora)]
    except Exception as e:  # noqa: BLE001
        print("[api] aviso: fechar pedidos do HD sem resposta:", type(e).__name__, e, flush=True)
    # O OPOSTO DO DE CIMA (feature 018): aqui NAO e' o bordo que falhou — e' o cliente que parou de
    # acompanhar. O pedido e' cancelado em 60 s e o bordo para de enviar na proxima leitura da flag.
    try:
        feitas["pedidos_do_hd_sem_batimento"] = [p["id"] for p in fechar_pedidos_do_hd_sem_batimento(agora)]
    except Exception as e:  # noqa: BLE001
        print("[api] aviso: fechar pedidos do HD sem batimento:", type(e).__name__, e, flush=True)
    with conexao() as c:
        # D-A (dono, 24/11/2026): a janela de 60 s vale tambem GRAVANDO — ao sair da tela e nao voltar em
        # 60 s a sessao morre (e a gravacao do lado terra encerra junto; o cliente e' avisado a baixar
        # antes). Por isso aqui NAO se filtra `gravando`: e' o contrario da expiracao POR TEMPO, que
        # espera a gravacao acabar (l. abaixo, `gravando=0`).
        sem_bat = [dict(x) for x in c.execute(
            "SELECT * FROM transmissoes WHERE estado IN ('pedida','no_ar') AND batimento_em < ?",
            (limite_bat,)).fetchall()]
        por_tempo = [dict(x) for x in c.execute(
            """SELECT * FROM transmissoes WHERE estado IN ('pedida','no_ar') AND gravando=0
               AND termina_em <> '' AND termina_em <= ?""", (carimbo,)).fetchall()]
        sem_resp = [dict(x) for x in c.execute(
            """SELECT t.* FROM transmissoes t
               JOIN ordens_do_bordo o ON o.transmissao_id = t.id AND o.acao='iniciar'
               WHERE t.estado='pedida'
                 AND ((o.estado='pedido' AND t.criada_em < ?)
                      OR (o.estado='entregue' AND o.entregue_em <> '' AND o.entregue_em < ?))""",
            (limite_resp, limite_entrega)).fetchall()]
        # FASE 6 (P0): de quem e' o ultimo sinal de vida? Vale o mais recente entre a SAUDE que o bordo
        # manda (60 s) e o ESTADO REAL das cameras que ele reporta. Silencio maior que SEGUNDOS_SEM_BORDO
        # em TODOS os sinais = a maquina de captura morreu (desinstalada, desligada, sem rede).
        mudo = []
        for linha in c.execute(
                "SELECT DISTINCT embarcacao_id FROM transmissoes WHERE estado IN ('pedida','no_ar')"
        ).fetchall():
            emb = linha["embarcacao_id"]
            sinais = []
            for sql in ("SELECT MAX(recebido_em) AS t FROM saude_bordo WHERE embarcacao_id=?",
                        "SELECT MAX(atualizado_em) AS t FROM estado_bordo WHERE embarcacao_id=?"):
                row = c.execute(sql, (emb,)).fetchone()
                if row and row["t"]:
                    sinais.append(row["t"])
            ultimo = max(sinais) if sinais else ""
            # sem NENHUM sinal conhecido (bordo novo, instalacao recente) nao e' silencio: nao encerra.
            if not ultimo or ultimo >= limite_bordo:
                continue
            for t in c.execute(
                    "SELECT * FROM transmissoes WHERE embarcacao_id=? AND estado IN ('pedida','no_ar')",
                    (emb,)).fetchall():
                mudo.append((dict(t), ultimo))
    for t, ultimo in mudo:
        # `sem_sinal` e' o estado que ja' existe para "a maquina de captura nao respondeu" (schema).
        if fechar_transmissao(t["id"], "sem_sinal",
                              "o computador de captura a bordo parou de responder (ultimo sinal "
                              + ultimo.replace("T", " ")[:19] + " UTC) — a transmissao foi encerrada"):
            feitas["bordo_mudo"].append(t["id"])
            parar_se_ninguem_vendo(t["embarcacao_id"], t["camera_id"], t["fluxo_id"],
                                   "o computador de captura a bordo ficou mudo")
    for t in sem_bat:
        if fechar_transmissao(t["id"], "encerrada",
                              "voce saiu da tela ao vivo por mais de 60 s (ou a tela foi fechada) — "
                              "a transmissao foi encerrada"):
            feitas["sem_batimento"].append(t["id"])
            parar_se_ninguem_vendo(t["embarcacao_id"], t["camera_id"], t["fluxo_id"],
                                   "nao havia mais ninguem vendo")
    for t in por_tempo:
        if fechar_transmissao(t["id"], "expirada", "o tempo da transmissao acabou — inicie de novo"):
            feitas["por_tempo"].append(t["id"])
            parar_se_ninguem_vendo(t["embarcacao_id"], t["camera_id"], t["fluxo_id"], "o tempo acabou")
    for t in sem_resp:
        # 064 (a queda do ao vivo): se a imagem JA' chega neste lado (o fluxo esta' publicado no
        # mediamtx), a sessao NAO e' encerrada por "sem resposta" — encerrar a tela de quem esta' vendo
        # a imagem por um canal que o bordo nao responde e' exatamente o defeito medido (14/12/2026).
        if _fluxo_no_ar_neste_lado(str(t.get("fluxo_id") or "")) is True and \
                _dentro_da_janela_de_recuperacao(t, agora):
            continue
        if            fechar_transmissao(t["id"], "sem_sinal",
                               "a maquina de captura nao concluiu o pedido (sem resposta)"
                               f" — a janela de recuperacao de {JANELA_RECUPERACAO_S} s acabou"):
            feitas["sem_resposta"].append(t["id"])
    # A RECARGA NAO E' SAIDA: o pedido de saida que a tela mandou no `pagehide` so' vale se a tela NAO
    # voltar dentro da carencia — a pagina RECARREGADA bate ponto e cancela (`cancelar_saida`). Quem nao
    # volta, sai: as sessoes caem e o que ele gravou e' apagado (a regra do dono).
    for item in saidas_vencidas():
        SAIDAS_PENDENTES.pop(item["email"], None)
        try:
            _executar_saida(item)
            feitas.setdefault("saidas_da_tela", []).append(item["email"])
        except Exception as e:
            print("[api] aviso: saida da tela pendente:", type(e).__name__, e, flush=True)
    # gravacao pronta que ninguem baixou (a tela morreu sem avisar): o arquivo sai sozinho no prazo
    try:
        vencidas = apagar_gravacoes_vencidas()
        if vencidas["apagadas"]:
            feitas["gravacoes_vencidas"] = vencidas["apagadas"]
    except Exception as e:
        print("[api] aviso: limpeza das gravacoes vencidas:", type(e).__name__, e, flush=True)
    return feitas


# -------------------------------------- gravacao: avisar para baixar e apagar quando o cliente sai
# Decisao do dono (18/11/2026): a VPS mantem SO' O QUE FOI GRAVADO, e so' ate' o cliente baixar. No
# fim da gravacao o cliente e' AVISADO para baixar; quando ele sai da tela (ou desliga o sistema) o
# ARQUIVO e' apagado. O HISTORICO nao: `gravacoes` e a auditoria contam quem pediu, quem gravou, quem
# baixou e quando o arquivo saiu — sempre se sabe quais acoes foram tomadas e por quem.
MINUTOS_PARA_BAIXAR_PADRAO = 15.0


def minutos_para_baixar() -> float:
    """Quanto tempo o arquivo espera o cliente baixar (env `LECSOR_MINUTOS_PARA_BAIXAR`, padrao 15)."""
    try:
        return max(0.5, float(os.environ.get("LECSOR_MINUTOS_PARA_BAIXAR") or MINUTOS_PARA_BAIXAR_PADRAO))
    except Exception:
        return MINUTOS_PARA_BAIXAR_PADRAO


def _somar_minutos(carimbo, minutos: float) -> str:
    """`carimbo` + minutos, no mesmo formato do banco (ISO). Carimbo torto devolve ''."""
    try:
        return (dt.datetime.fromisoformat(str(carimbo))
                + dt.timedelta(minutes=float(minutos))).isoformat(timespec="seconds")
    except Exception:
        return ""


def registrar_gravacao_comecou(t) -> None:
    """A gravacao comecou: abre a ficha no banco (bytes/segundos entram quando ela fica pronta)."""
    with conexao() as c:
        _bGrComecou = ponte_trilha.antes_de(c, 'gravacoes', 'transmissao_id=?', (t["id"],))
        c.execute("""INSERT INTO gravacoes (transmissao_id,embarcacao_id,usuario_email,camera_id,comecou_em)
                     VALUES (?,?,?,?,?) ON CONFLICT(transmissao_id) DO UPDATE SET
                       usuario_email=excluded.usuario_email, camera_id=excluded.camera_id""",
                  (t["id"], t["embarcacao_id"], t["usuario_email"], t["camera_id"], em_iso()))
        ponte_trilha.depois_de(c, _bGrComecou)


def registrar_gravacao_pronta(tid: str, r: dict) -> None:
    """A gravacao acabou: o arquivo esta' pronto e o cliente TEM de ser avisado."""
    with conexao() as c:
        _bGrPronta = ponte_trilha.antes_de(c, 'gravacoes', 'transmissao_id=?', (tid,))
        c.execute("UPDATE gravacoes SET bytes=?, segundos=?, pronta_em=? WHERE transmissao_id=?",
                  (int(r.get("bytes") or 0), int(r.get("segundos") or 0), em_iso(), tid))
        ponte_trilha.depois_de(c, _bGrPronta)


def gravacoes_prontas_do_cliente(email: str, embarcacao_id: str = "") -> list:
    """As gravacoes prontas e ainda no disco deste cliente — o aviso da tela sai daqui."""
    with conexao() as c:
        if embarcacao_id:
            linhas = [dict(x) for x in c.execute(
                """SELECT * FROM gravacoes WHERE usuario_email=? AND apagada_em='' AND embarcacao_id=?
                   ORDER BY pronta_em DESC LIMIT 20""", (email, embarcacao_id)).fetchall()]
        else:
            linhas = [dict(x) for x in c.execute(
                """SELECT * FROM gravacoes WHERE usuario_email=? AND apagada_em=''
                   ORDER BY pronta_em DESC LIMIT 20""", (email,)).fetchall()]
    saidas = []
    for g in linhas:
        if not g.get("pronta_em"):
            continue                       # ainda gravando: nao ha' o que baixar
        if not (gravacao_modulo.arquivo(g["transmissao_id"]).exists()
                or gravacao_modulo.parcial(g["transmissao_id"]).exists()):
            continue                       # o arquivo ja' nao esta' no disco
        saidas.append({"transmissao_id": g["transmissao_id"], "camera_id": g["camera_id"],
                       "embarcacao_id": g["embarcacao_id"], "bytes": int(g.get("bytes") or 0),
                       "segundos": int(g.get("segundos") or 0), "pronta_em": g.get("pronta_em", ""),
                       "avisada_em": g.get("avisada_em", ""), "baixada_em": g.get("baixada_em", ""),
                       "baixar_em": f"/api/gravacoes/{g['transmissao_id']}",
                       "baixar_ate": _somar_minutos(g.get("pronta_em"), minutos_para_baixar())})
    return saidas


def marcar_gravacoes_avisadas(email: str, ip: str = "") -> int:
    """A primeira vez que o cliente ve o aviso: registra `gravacao_avisada` (uma vez por gravacao)."""
    n = 0
    for g in gravacoes_prontas_do_cliente(email):
        if g.get("avisada_em"):
            continue
        with conexao() as c:
            _bGrAvisada = ponte_trilha.antes_de(c, 'gravacoes', 'transmissao_id=?',
                                                (g["transmissao_id"],))
            c.execute("UPDATE gravacoes SET avisada_em=? WHERE transmissao_id=? AND avisada_em=''",
                      (em_iso(), g["transmissao_id"]))
            ponte_trilha.depois_de(c, _bGrAvisada)
        auditar(None, "gravacao_avisada",
                f"{g['camera_id']} de {email} ({g['bytes']} B) — baixe antes de sair da tela", ip)
        n += 1
    return n


def apagar_gravacoes_do_cliente(u, motivo: str, ip: str = "", embarcacao_id: str = "") -> dict:
    """APAGA os ARQUIVOS das gravacoes prontas deste cliente. Historico e auditoria NAO sao tocados."""
    feito = {"apagadas": [], "adiadas": [], "bytes": 0, "motivo": motivo}
    for g in gravacoes_prontas_do_cliente(u["email"], embarcacao_id):
        r = gravacao_modulo.apagar(g["transmissao_id"])
        if r.get("adiado"):
            feito["adiadas"].append(g["transmissao_id"])      # tem download em andamento: tenta depois
            continue
        with conexao() as c:
            _bGrApag = ponte_trilha.antes_de(c, 'gravacoes', 'transmissao_id=?',
                                             (g["transmissao_id"],))
            c.execute("UPDATE gravacoes SET apagada_em=? WHERE transmissao_id=?",
                      (em_iso(), g["transmissao_id"]))
            ponte_trilha.depois_de(c, _bGrApag)
        feito["bytes"] += int(r.get("bytes") or 0)
        feito["apagadas"].append(g["transmissao_id"])
        auditar(u, "gravacoes_apagadas",
                f"{g['camera_id']} de {u['email']} ({r.get('bytes', 0)} B) — {motivo}", ip)
    return feito


def sair_da_tela(email: str, embarcacao_id: str = "", ip: str = "", id_usuario=None) -> dict:
    """O CLIENTE SAIU DA TELA: as sessoes dele caem e o que ele gravou e' APAGADO. O historico e a
    auditoria ficam — sempre se sabe quais acoes foram tomadas e por quem (o dono, 18/11/2026).

    Dois caminhos chegam aqui: o pedido da PROPRIA tela (na hora) e o fim da carencia do `pagehide`
    (a recarga nao voltou — ver `pendurar_saida`). E' o mesmo trabalho nos dois.
    """
    quem = {"id": id_usuario, "email": email}
    with conexao() as c:
        abertas = [dict(x) for x in c.execute(
            "SELECT * FROM transmissoes WHERE usuario_email=? AND estado IN ('pedida','no_ar')",
            (email,)).fetchall()]
    fechadas = 0
    for t in abertas:
        if t.get("gravando"):
            # gravando, a sessao NAO morre no meio (o dono fixou: gravacao nao e' picada); a tela do
            # cliente esta' saindo, entao a gravacao PARA e o arquivo fica pronto para ser apagado
            # junto (o aviso nao teria onde aparecer: a tela foi embora).
            try:
                r = gravacao_modulo.parar(t["id"])
                registrar_gravacao_pronta(t["id"], r)
                with conexao() as c:
                    c.execute("UPDATE transmissoes SET gravando=0 WHERE id=?", (t["id"],))
                auditar(quem, "gravacao_parada",
                        f"{t['camera_id']} ({r.get('bytes', 0)} B) — o cliente saiu da tela", ip)
            except Exception:
                pass
        if fechar_transmissao(t["id"], "encerrada", "a tela do cliente foi fechada"):
            fechadas += 1
            parar_se_ninguem_vendo(t["embarcacao_id"], t["camera_id"], t["fluxo_id"],
                                   "o cliente saiu da tela")
    feito = apagar_gravacoes_do_cliente(quem, "o cliente saiu da tela", ip, embarcacao_id)
    auditar(quem, "cliente_saiu_da_tela",
            f"{fechadas} sessao(oes) fechada(s), {len(feito['apagadas'])} gravacao(oes) "
            f"apagada(s), {feito['bytes']} B", ip)
    return {"sessoes_fechadas": fechadas, **feito}


def gravacoes_recentes(limite: int = 50) -> list:
    """As gravacoes recentes de TODAS as embarcacoes (a operacao ve a trilha: quem, quanto, quando
    baixou e quando o ARQUIVO foi apagado — nunca o conteudo de outro cliente)."""
    with conexao() as c:
        linhas = [dict(x) for x in c.execute(
            """SELECT * FROM gravacoes ORDER BY comecou_em DESC LIMIT ?""", (int(limite),)).fetchall()]
        nomes_emb = {r["id"]: r["nome"] for r in c.execute("SELECT id,nome FROM embarcacoes")}
    for g in linhas:
        g["embarcacao_nome"] = nomes_emb.get(g["embarcacao_id"], g["embarcacao_id"])
        g["no_disco"] = bool(gravacao_modulo.arquivo(g["transmissao_id"]).exists())
        g["baixar_ate"] = _somar_minutos(g.get("pronta_em"), minutos_para_baixar()) if g.get("pronta_em") else ""
    return linhas


def gravacoes_da_embarcacao(embarcacao_id: str) -> list:
    """O que a OPERACAO ve: as gravacoes da embarcacao e QUANDO cada arquivo foi apagado.

    Nunca o conteudo de outro cliente — so' a trilha: quem pediu, quanto tinha, se baixou e quando o
    arquivo saiu (o dono quer saber sempre quais acoes foram tomadas e por quem).
    """
    with conexao() as c:
        linhas = [dict(x) for x in c.execute(
            """SELECT * FROM gravacoes WHERE embarcacao_id=? ORDER BY comecou_em DESC LIMIT 50""",
            (embarcacao_id,)).fetchall()]
    for g in linhas:
        g["no_disco"] = bool(gravacao_modulo.arquivo(g["transmissao_id"]).exists())
        g["baixar_ate"] = _somar_minutos(g.get("pronta_em"), minutos_para_baixar()) if g.get("pronta_em") else ""
    return linhas


def apagar_gravacoes_vencidas() -> dict:
    """Rede de seguranca: gravacao pronta que ninguem baixou (a tela morreu sem avisar) sai sozinha."""
    limite = (dt.datetime.now(dt.timezone.utc)
              - dt.timedelta(minutes=minutos_para_baixar())).isoformat(timespec="seconds")
    with conexao() as c:
        vencidas = [dict(x) for x in c.execute(
            """SELECT * FROM gravacoes WHERE apagada_em='' AND pronta_em <> '' AND pronta_em < ?""",
            (limite,)).fetchall()]
    feito = {"apagadas": [], "adiadas": []}
    for g in vencidas:
        r = gravacao_modulo.apagar(g["transmissao_id"])
        if r.get("adiado"):
            feito["adiadas"].append(g["transmissao_id"])
            continue
        with conexao() as c:
            _bGrVencida = ponte_trilha.antes_de(c, 'gravacoes', 'transmissao_id=?',
                                                (g["transmissao_id"],))
            c.execute("UPDATE gravacoes SET apagada_em=? WHERE transmissao_id=?",
                      (em_iso(), g["transmissao_id"]))
            ponte_trilha.depois_de(c, _bGrVencida)
        feito["apagadas"].append(g["transmissao_id"])
        auditar(None, "gravacoes_apagadas",
                f"{g['camera_id']} de {g['usuario_email']} ({r.get('bytes', 0)} B) — "
                "o prazo para baixar terminou", "")
    return feito


def vigiar_transmissoes(intervalo: float = 5.0) -> None:
    """Vigia do lado terra: tempo maximo e batimento da tela do cliente."""
    while True:
        try:
            _vigiar_uma_vez()
        except Exception as e:
            print("[api] aviso: vigia das transmissoes:", type(e).__name__, e, flush=True)
        time.sleep(intervalo)


def _gravador_em_loop(intervalo: float = 20.0) -> None:
    """VIGIA DO GRAVADOR DO HD (dono, 27/11/2026): reergue o gravador com o desejo LIGADO.

    Medido no PC real: o laco do gravador morreu calado as 13:20:29 (o `gravador.pid` ficou no disco,
    nenhum ffmpeg de pe') e NADA foi gravado depois — a tela so' dizia "nao esta' de pe'" e ninguem
    reerguia. Aqui, de tempo em tempo, com o desejo ligado e sem laco vivo, o gravador volta. E' o
    irmao do vigia das transmissoes: um cuida do vivo, este cuida do HD do radar.
    """
    g = _modulo_da_gravacao_continua()
    if not g:
        return
    # BANCADA/TESTE (`LECSOR_SEM_AMBIENTE`): nao ha' gravacao de verdade aqui e o desejo da pasta de
    # trabalho nao vale — subir um gravador de teste so' sujaria a maquina. Na maquina de captura de
    # verdade esta variavel NAO existe (o pacote carrega o `ambiente.json`).
    if (os.environ.get("LECSOR_SEM_AMBIENTE") or "").strip() == "1":
        return
    time.sleep(6)
    while True:
        try:
            r = g.garantir()
            if r.get("subido"):
                print(f"[api] gravador do HD reerguido (pid {r['subido']}) — o laco anterior tinha "
                      f"morrido com o desejo ligado", flush=True)
        except Exception as e:
            print(f"[api] aviso: garantir o gravador do HD: {type(e).__name__}: {e}", flush=True)
        time.sleep(intervalo)


# --------------------------------------------------------------------------- banco / inicializacao
def inicializar(semear_demo: bool = False) -> None:
    BANCO.parent.mkdir(parents=True, exist_ok=True)
    # A MIGRACAO DO BANCO NO BOOT (30/11/2026). O defeito de campo do PC de bordo foi exatamente isto:
    # a 0.30.0 passou a ler a coluna `pid_criado_em`, o banco do bordo era de uma versao anterior e a
    # migracao nao rodava no caminho que o bordo usa — o primeiro pedido do cliente morria com
    # "no such column: pid_criado_em" e a API fechava a conexao sem responder. Aqui ela roda uma vez,
    # antes de qualquer rota; e se FALHAR, o boot falha alto (melhor nao subir do que servir schema velho).
    ingestao_modulo.garantir_schema()
    # Tabelas que o codigo criava sob demanda (compressoes, telemetria_minuto, latencia_medicoes):
    # numa instalacao limpa o historico de producao reclamava "no such table: compressoes" a cada
    # minuto e a tela de compressoes vinha vazia. Criar aqui deixa o banco novo igual ao da bancada.
    try:
        etapas_pipeline.garantir_tabela()
        trecho_modulo.garantir_tabela()   # historico dos trechos baixados (prova da compressao)
        producao_pipeline.garantir_tabelas()
    except Exception as e:  # banco ocupado no boot nao pode derrubar a API
        print("[api] aviso: nao criei as tabelas sob demanda:", type(e).__name__, e, flush=True)
    with conexao() as c:
        # schema.sql primeiro; os das fases em seguida. Todos os `db/schema*.sql` entram — instalar
        # num banco vazio tem que dar o MESMO banco que a bancada (faltava o schema-ingestao.sql:
        # em instalacao limpa a tabela `ingestoes` nao existia).
        esquemas = [RAIZ / "db" / "schema.sql"] + sorted(
            p for p in (RAIZ / "db").glob("schema*.sql") if p.name != "schema.sql")
        for esquema in esquemas:
            c.executescript(esquema.read_text(encoding="utf-8"))
        # D12/RN-28: coluna `embarcacoes.uid`, tabela `equipamentos`, apelidos e as colunas por
        # equipamento em `saude_bordo` — idempotente, roda em instalacao limpa e na que ja' existe.
        try:
            _garantir_identidade_estavel(c)
        except Exception as _e:  # noqa: BLE001
            print(f"[api] aviso: identidade estavel nao aplicada ({type(_e).__name__}: {_e})", flush=True)
        # 067: a tabela da TRILHA DE AUDITORIA nasce junto com o resto do esquema. Fica aqui,
        # no mesmo lugar em que o banco e' criado, para o banco de um bordo novo ja' sair com ela.
        try:
            ponte_trilha.instalar(BANCO)
        except Exception as _e:  # noqa: BLE001
            print(f"[api] aviso: nao consegui criar a tabela da trilha de auditoria "
                  f"({type(_e).__name__}: {_e})", flush=True)
        # Instalacao limpa/antiga fica com `cameras` SEM as colunas de endereco (o schema criava so'
        # id/embarcacao/rotulo/fluxo/local/ativo) e o CADASTRO DE CAMERA quebrava com "table cameras
        # has no column named ip" — exatamente na maquina das cameras, que e' onde o operador cadastra.
        # A coluna que faltar e' criada aqui; o endereco continua saindo so' para operacao
        # (`/api/cameras/detalhe`) e nunca para a tela do cliente.
        colunas = {r["name"] for r in c.execute("PRAGMA table_info(cameras)")}
        for nome, tipo in (("ip", "TEXT DEFAULT ''"), ("porta", "TEXT DEFAULT ''"),
                           ("protocolo", "TEXT DEFAULT 'rtsp'"), ("canal", "TEXT DEFAULT ''"),
                           ("alvo", "TEXT DEFAULT ''")):
            if nome not in colunas:
                c.execute(f"ALTER TABLE cameras ADD COLUMN {nome} {tipo}")
        # TIPO da camera (dono, 25/11/2026): "petrobras ou ibama pode acessar todas as embarcacoes de
        # todas as empresas, mas apenas do radar de oleo e camera flir se tiver". O filtro do
        # observador deixa de ser por NOME e passa a ser por TIPO gravado: camera | radar | flir.
        # Instalacao que ATUALIZA ganha a coluna aqui e o backfill pelo nome de hoje (quem diz "radar"
        # vira 'radar'; 'flir' vira 'flir'; o resto fica 'camera'). Sem passo manual no cliente.
        if "tipo" not in colunas:
            c.execute("ALTER TABLE cameras ADD COLUMN tipo TEXT NOT NULL DEFAULT 'camera'")
            nome_cam = ("lower(COALESCE(id,'')||' '||COALESCE(rotulo,'')||' '||COALESCE(fluxo_id,'')"
                        "||' '||COALESCE(local,'')||' '||COALESCE(alvo,''))")
            c.execute(f"UPDATE cameras SET tipo='flir' WHERE {nome_cam} LIKE '%flir%'")
            c.execute(f"UPDATE cameras SET tipo='radar' WHERE tipo='camera' AND {nome_cam} LIKE '%radar%'")
        # TIPO DECIDIDO PELO ADMIN (plano unico, 25/11/2026 — "o bordo propoe, o admin decide"): o
        # anuncio do bordo deduz o tipo pelo NOME e sobrescrevia a escolha do admin no anuncio seguinte.
        # Com esta marca, o anuncio so' escreve o tipo enquanto ninguem decidiu (0); depois disso quem
        # manda e' o admin (`/api/cameras/<id>/editar` com `tipo` grava 1). Instalacao que atualiza ganha
        # a coluna aqui, zerada: nada do que ja' existe muda.
        if "tipo_definido_pelo_admin" not in colunas:
            c.execute("ALTER TABLE cameras ADD COLUMN tipo_definido_pelo_admin INTEGER NOT NULL DEFAULT 0")
        # ATIVO DECIDIDO PELO ADMIN (rodada 046, dono 10/12/2026): "na area do admin eu devo poder marcar
        # a camera se transmite ou nao". Sem esta marca o anuncio do bordo gravava `ativo=excluded.ativo` e
        # a camera que o admin desativou VOLTAVA sozinha em ~3 min (medido na VPS: desativada 12:35:21,
        # reanunciada 12:38:41). Instalacao que atualiza ganha a coluna aqui, zerada.
        if "ativo_definido_pelo_admin" not in colunas:
            c.execute("ALTER TABLE cameras ADD COLUMN ativo_definido_pelo_admin INTEGER NOT NULL DEFAULT 0")
        # RADAR por embarcacao (Fase 6): instalacao que ATUALIZA ganha as colunas aqui, sem passo
        # manual no cliente — a config da embarcacao (fonte, modo, taxa, alvo) mora nestas colunas.
        colunas_emb = {r["name"] for r in c.execute("PRAGMA table_info(embarcacoes)")}
        # O ENDERECO DO TERRA POR EMBARCACAO (rodada 030): o lado terra pode ser a nossa VPS, um
        # servidor ou um NAS do cliente, e e' a CHAVE que leva esse endereco ao bordo (decisao D3).
        for nome, tipo in (("radar_fonte", "TEXT DEFAULT ''"), ("radar_modo", "TEXT DEFAULT 'ppi'"),
                           ("radar_taxa", "TEXT DEFAULT '30fps'"), ("radar_alvo", "TEXT DEFAULT ''"),
                           ("terra_url", "TEXT DEFAULT ''")):
            if nome not in colunas_emb:
                c.execute(f"ALTER TABLE embarcacoes ADD COLUMN {nome} {tipo}")
        # O ENDERECO DO LADO TERRA POR EMPRESA (rodada 045, dono 09/12/2026: "preciso poder definir se
        # o endereco vai ser por embarcacao ou por empresa"). E' o PADRAO da empresa: a embarcacao que
        # tiver o proprio endereco vence, e sem os dois vale o da instalacao — ver `endereco_do_terra`.
        # Instalacao que ATUALIZA ganha a coluna aqui, vazia: nada do que ja' existe muda de endereco.
        colunas_cli = {r["name"] for r in c.execute("PRAGMA table_info(clientes)")}
        if "terra_url" not in colunas_cli:
            c.execute("ALTER TABLE clientes ADD COLUMN terra_url TEXT DEFAULT ''")
        # 070: a LISTA DE TERRAS nasce no boot (entidade + vinculo terra_id em empresa/embarcacao).
        # So' schema aqui; a migracao de dados com relatorio roda logo abaixo (T002).
        terras_modulo.garantir_schema(c)
        # T002/Q3: migra o cadastro atual para a lista (sem endereco -> "VPS principal"
        # explicita), com relatorio guardado para Alexandre conferir. Idempotente.
        terras_modulo.migrar(c, os.environ.get("LECSOR_LADO_TERRA_API", ""), em_iso())
        # A FOTO DA EMBARCACAO E A LOGO DA EMPRESA (rodada 048, dono 10/12/2026: "quero poder inserir a
        # foto da embarcacao" e "quero inserir a logo da empresa no card da empresa"). A imagem fica no
        # BANCO (BLOB): o backup da VPS ja' cobre e nao nasce caminho novo em disco. `*_tipo` guarda o
        # Content-Type medido na ASSINATURA do arquivo (nao o que o navegador disse) e `*_em` a hora da
        # troca. Instalacao que ATUALIZA ganha as colunas aqui, vazias — quem nunca subiu imagem nao muda.
        for nome, tipo in (("foto", "BLOB"), ("foto_tipo", "TEXT DEFAULT ''"),
                           ("foto_em", "TEXT DEFAULT ''")):
            if nome not in colunas_emb:
                c.execute(f"ALTER TABLE embarcacoes ADD COLUMN {nome} {tipo}")
        for nome, tipo in (("logo", "BLOB"), ("logo_tipo", "TEXT DEFAULT ''"),
                           ("logo_em", "TEXT DEFAULT ''")):
            if nome not in colunas_cli:
                c.execute(f"ALTER TABLE clientes ADD COLUMN {nome} {tipo}")
        # FLAG de estado (0.7.0): instalacao que atualiza ganha a coluna `manual` do desejo aqui — o
        # boto do operador (stand-by) precisa vencer o "ninguem esta' assistindo" sem passo manual.
        colunas_desejo = {r["name"] for r in c.execute("PRAGMA table_info(desejo_camera)")}
        if colunas_desejo and "manual" not in colunas_desejo:
            c.execute("ALTER TABLE desejo_camera ADD COLUMN manual TEXT NOT NULL DEFAULT ''")
        # D3 do dono (24/11/2026): o LIGAR manual nao existe mais — quem liga e' o cliente que esta'
        # assistindo. Uma instalacao que ATUALIZA pode ter `manual='ligar'` gravado pela versao antiga (e
        # era isso que mantinha a transmissao no ar sem ninguem vendo): limpa aqui, sozinho, no boot.
        if colunas_desejo:
            c.execute("UPDATE desejo_camera SET manual='' WHERE manual='ligar'")
        # GRAVANDO A BORDO (dono, 26/11/2026): "so' preciso no monitoramento saber se esta' sendo gravado
        # a bordo". A coluna `gravando` ja' existia — falta o par dela: `gravando_medido` diz se o bordo
        # CONTOU a informacao. Sem isso nao da' para distinguir "nao esta' gravando" de "nao foi medido",
        # e a tela mentiria um zero parecido com saude. Instalacao que ATUALIZA ganha a coluna aqui.
        colunas_estado = {r["name"] for r in c.execute("PRAGMA table_info(estado_bordo)")}
        if colunas_estado and "gravando_medido" not in colunas_estado:
            c.execute("ALTER TABLE estado_bordo ADD COLUMN gravando_medido INTEGER NOT NULL DEFAULT 0")
            print("[api] migracao aplicada: gravando_medido em estado_bordo", flush=True)
        # O ACERVO DO HD (dono, 30/11/2026: "onde estao as gravacoes anteriores?"): o bordo passou a
        # publicar o acervo por DIA e o terra guarda essa lista — uma linha por dia, pequena mesmo com
        # meses de gravacao. Instalacao que ATUALIZA ganha a coluna aqui, sem passo manual no cliente.
        colunas_hd = {r["name"] for r in c.execute("PRAGMA table_info(hd_catalogo)")}
        if colunas_hd and "indice" not in colunas_hd:
            c.execute("ALTER TABLE hd_catalogo ADD COLUMN indice TEXT DEFAULT ''")
            print("[api] migracao aplicada: indice em hd_catalogo", flush=True)
        # O "ESTOU AQUI" DO TRECHO DO HD (feature 018, dono, 03/12/2026: "quando estou vendo as gravacoes
        # do HD ... nao esta' seguindo as regras de parar a transmissao quando nao tiver ninguem
        # acompanhando, da mesma forma que as cameras ao vivo"). O pedido do trecho ganha o batimento do
        # CLIENTE — o mesmo do ao vivo. Sem ele, o pedido que o cliente deixou de acompanhar (saiu da
        # tela, fechou o computador, caiu a conexao) seguia sendo enviado pelo bordo ate' o prazo de 10
        # min. Instalacao que ATUALIZA ganha a coluna aqui, sem passo manual no cliente.
        colunas_ped = {r["name"] for r in c.execute("PRAGMA table_info(hd_pedidos)")}
        if colunas_ped and "batimento_em" not in colunas_ped:
            c.execute("ALTER TABLE hd_pedidos ADD COLUMN batimento_em TEXT DEFAULT ''")
            print("[api] migracao aplicada: batimento_em em hd_pedidos", flush=True)
        if "origem" not in colunas_ped:
            # A ORIGEM da linha (D6/069, aprovado 18/12/2026): `pedido` (o cliente pediu), `cache` (o
            # vizinho da tela "Gravado do HD", que sai sozinho) ou `guarda` (o cliente guardou de
            # proposito, 7 dias). Banco antigo fica com `pedido` — nada muda de comportamento.
            c.execute("ALTER TABLE hd_pedidos ADD COLUMN origem TEXT DEFAULT 'pedido'")
            print("[api] migracao aplicada: origem em hd_pedidos", flush=True)
        # A RESPOSTA DO BORDO E POR MAQUINA (dono, 07/12/2026). Duas maquinas na mesma embarcacao (um
        # notebook com app antigo rodando como bordo) faziam a resposta de uma sobrescrever a do PC de
        # captura e o painel do HD mostrava o disco do notebook. SQLite nao altera a PK no lugar: a
        # tabela e' recriada pelo `db/migracao-config-aplicada-maquina.sql`, preservando as linhas.
        colunas_ca = {r["name"] for r in c.execute("PRAGMA table_info(config_aplicada_bordo)")}
        if colunas_ca and "maquina" not in colunas_ca:
            import sqlite3 as _sqlite3
            script = (RAIZ / "db" / "migracao-config-aplicada-maquina.sql").read_text(encoding="utf-8")
            try:
                c.executescript(script)
                print("[api] migracao aplicada: maquina em config_aplicada_bordo", flush=True)
            except _sqlite3.Error as e:
                print("[api] aviso: nao apliquei a migracao da maquina do bordo:", e, flush=True)
        # Papel `tecnico` (bordo) precisa do CHECK novo. SQLite nao altera CHECK no lugar: o
        # `db/migracao-tecnico.sql` recria a tabela preservando as linhas, e roda aqui para a
        # instalacao que ATUALIZA se consertar sozinha (o dono nao faz passo manual no cliente).
        tabela = c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='usuarios'").fetchone()
        if tabela and "tecnico" not in (tabela["sql"] or ""):
            import sqlite3 as _sqlite3
            script = (RAIZ / "db" / "migracao-tecnico.sql").read_text(encoding="utf-8")
            try:
                c.executescript(script)
                print("[api] migracao aplicada: papel tecnico em usuarios", flush=True)
            except _sqlite3.Error as e:
                print("[api] aviso: nao apliquei a migracao do papel tecnico:", e, flush=True)
        # Papel `observador` (tipo 4 do dono, 19/11/2026 — Petrobras ve todas as embarcacoes de todas
        # as empresas, so' leitura): mesmo caminho do tecnico, mesma tabela recriada preservando tudo.
        tabela = c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='usuarios'").fetchone()
        if tabela and PAPEL_OBSERVADOR not in (tabela["sql"] or ""):
            import sqlite3 as _sqlite3
            script = (RAIZ / "db" / "migracao-observador.sql").read_text(encoding="utf-8")
            try:
                c.executescript(script)
                print("[api] migracao aplicada: papel observador em usuarios", flush=True)
            except _sqlite3.Error as e:
                print("[api] aviso: nao apliquei a migracao do papel observador:", e, flush=True)
        for f in json.loads((RAIZ / "db" / "fases-seed.json").read_text(encoding="utf-8")):
            c.execute("""INSERT INTO fases (id,numero,nome,prioridade,status,criterio_aceite,evidencia)
                         VALUES (:id,:numero,:nome,:prioridade,:status,:criterio_aceite,:evidencia)
                         ON CONFLICT(id) DO UPDATE SET numero=:numero,nome=:nome,prioridade=:prioridade,
                           status=:status,criterio_aceite=:criterio_aceite,evidencia=:evidencia""", f)
        csvp = RAIZ / "bench" / "inventario-cameras.csv"
        if csvp.exists():
            import csv as _csv
            with open(csvp, newline="", encoding="utf-8") as fh:
                for linha in _csv.DictReader(fh):
                    if not (linha.get("id") or "").strip():
                        continue
                    colunas = ["id", "fabricante_modelo", "ip", "porta", "protocolo", "canal_gravador",
                               "resolucao", "fps", "codec_nativo", "credencial_ref", "local_instalacao", "restricao_acesso"]
                    c.execute(f"INSERT OR REPLACE INTO inventario_cameras ({','.join(colunas)}) "
                              f"VALUES ({','.join(':' + k for k in colunas)})",
                              {k: (linha.get(k) or "").strip() for k in colunas})
        pasta_saida = RAIZ / "bench" / "saida"
        for jp in sorted(pasta_saida.glob("*.json")) if pasta_saida.exists() else []:
            try:
                d = json.loads(jp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(d, dict) or "hardware" not in d or "versoes" not in d or "medicoes" not in d:
                continue  # nem todo JSON da bancada e resultado de medicao
            hw = f"{d['hardware']['gpu']} | {d['versoes']['ffmpeg'].split(' Copyright')[0]}"
            for m in d.get("medicoes", []):
                if m.get("status") != "ok":
                    continue
                valor = (f"bitrate {m.get('bitrate_cod_mbps')} Mbps; corte {m.get('corte_pct')}%; "
                         f"VMAF {m.get('vmaf')}; {m.get('vezes_tempo_real')}x tempo real")
                comando = m.get("comando", "")
                fonte_rel = str(jp.relative_to(RAIZ).as_posix())
                if not c.execute("SELECT 1 FROM medicoes WHERE valor=? AND fonte=? AND comando=?",
                                 (valor, fonte_rel, comando)).fetchone():
                    c.execute("""INSERT INTO medicoes (valor,fonte,data,hardware_versao,comando,fase_id)
                                 VALUES (?,?,?,?,?,?)""", (valor, fonte_rel, d["gerado_em"], hw, comando, "fase-0a"))
        for f, caminho, desc, data in [
            ("fase-0a", "bench/EVIDENCIA-fase0a.md", "Evidencia da Fase 0-A (medicoes, SRT e teste negativo)", "2026-11-06"),
            ("fase-0a", "bench/saida/resultado-fase0.json", "Registro bruto das medicoes", "2026-11-06"),
            ("fase-0a", "ground/EVIDENCIA-latencia-ponta-a-ponta.md", "Latencia ponta a ponta medida (live 1,568 s; HLS 2,596-3,087 s)", "2026-11-06"),
        ]:
            if not c.execute("SELECT 1 FROM evidencias WHERE caminho=?", (caminho,)).fetchone():
                c.execute("INSERT INTO evidencias (fase_id,caminho,descricao,data) VALUES (?,?,?,?)", (f, caminho, desc, data))
        # clientes / embarcacoes / cameras do produto
        c.execute("INSERT OR IGNORE INTO clientes (id,nome) VALUES ('lecsor','LECSOR (interno)')")
        c.execute("INSERT OR IGNORE INTO clientes (id,nome) VALUES ('armador-demo','Armador Exemplo')")
        c.execute("""INSERT OR IGNORE INTO embarcacoes (id,cliente_id,nome,imo,estado)
                     VALUES ('bancada','lecsor','Bancada de testes (propria)','','em operacao')""")
        # cameras da bancada: so numa instalacao nova. Sem essa trava, toda reinicializacao
        # recriava a camera que o operador excluiu (era por isso que a exclusao "nao pegava").
        cameras_novas = not c.execute("SELECT 1 FROM cameras LIMIT 1").fetchone()
        for cam in json.loads((RAIZ / "ground" / "receivers.json").read_text(encoding="utf-8")):
            if not cameras_novas:
                break
            c.execute("""INSERT OR IGNORE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local)
                         VALUES (?,?,?,?,?)""",
                      (cam["id"], "bancada", cam["rotulo"], cam["id"], "bancada"))
        # embarcacao do cliente demo: mesma bancada, outro dono (prova o isolamento por cliente)
        c.execute("""INSERT OR IGNORE INTO embarcacoes (id,cliente_id,nome,imo,estado)
                     VALUES ('psv-exemplo','armador-demo','PSV Exemplo (demo)','9123456','em operacao')""")
        for cam in json.loads((RAIZ / "ground" / "receivers.json").read_text(encoding="utf-8")):
            if not cameras_novas:
                break
            c.execute("""INSERT OR IGNORE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local)
                         VALUES (?,?,?,?,?)""",
                      (cam["id"] + "-demo", "psv-exemplo", cam["rotulo"].replace("Bancada —", "PSV (demo) —"), cam["id"], "bancada"))
        c.execute("""INSERT OR IGNORE INTO documentos (slug,titulo,caminho,versao,status,atualizado_em) VALUES
            ('pipeline','Plano de P&D — pipeline de video bordo->terra','.hermes/plans/2026-11-06_122553-pipeline-video-bordo-terra-starlink.md','v3','atual','2026-11-06'),
            ('software','Plano de desenvolvimento de software','.hermes/plans/2026-11-06_140030-plano-desenvolvimento-software-pipeline-video.md','v3','atual','2026-11-06'),
            ('ti','Guia tecnico do TI (bancada e testes)','.hermes/plans/2026-11-06_150540-guia-ti-bancada-testes-pipeline-video.md','v1','atual','2026-11-06')""")
    if semear_demo:
        semear_usuarios_demo()


def semear_usuarios_demo() -> None:
    """Cria os usuarios de demonstracao com senha ALEATORIA, impressa uma vez.

    Senha nunca fica no repositorio: so o hash entra no banco.
    """
    demo = [("cliente@armador-demo.test", "Cliente do armador (demo)", "cliente", "armador-demo"),
            ("operacao@lecsor.test", "Operacao LECSOR (demo)", "operador", None),
            ("admin@lecsor.test", "Administrador LECSOR (demo)", "admin", None),
            # a bancada e da LECSOR: este login de teste abre o app do cliente vendo a bancada
            ("cliente@lecsor.test", "Bancada de testes (cliente interno)", "cliente", "lecsor")]
    with conexao() as c:
        for email, nome, papel, cliente_id in demo:
            if c.execute("SELECT 1 FROM usuarios WHERE email=?", (email,)).fetchone():
                continue
            senha = os.environ.get("LECSOR_SENHA_DEMO") or secrets.token_urlsafe(9)
            salt = secrets.token_hex(16)
            c.execute("""INSERT INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt)
                         VALUES (?,?,?,?,?,?,?)""",
                      (email.split("@")[0] + "-" + secrets.token_hex(3), email, nome, papel, cliente_id,
                       hash_senha(senha, salt), salt))
            print(f"[demo] {email}  senha (mostrada uma vez): {senha}", flush=True)


def inserir_medicao(dados: dict) -> tuple[int, dict]:
    faltando = [k for k in CAMPOS_OBRIGATORIOS if not str(dados.get(k, "")).strip()]
    if faltando:
        return 422, {"erro": "medicao rejeitada pelo schema: campo obrigatorio vazio",
                     "campos_faltando": faltando,
                     "regra": "valor + fonte + data + hardware_versao + comando (NOT NULL)"}
    with conexao() as c:
        cur = c.execute("""INSERT INTO medicoes (valor,fonte,data,hardware_versao,comando,fase_id)
                           VALUES (:valor,:fonte,:data,:hardware_versao,:comando,:fase_id)""",
                        {**{k: dados.get(k, "") for k in CAMPOS_OBRIGATORIOS}, "fase_id": dados.get("fase_id")})
        return 201, {"id": cur.lastrowid, "status": "gravada"}


# --------------------------------------------------------------------------- estado do lado terra
_CACHE_HOST = {}          # host -> (quando, resposta, validade): falha fica em cache mais tempo


def mediamtx_json(caminho: str, host: str = "127.0.0.1", timeout: float = 1.0) -> dict:
    """Le a API do mediamtx de um host, com cache curto.

    Sem cache, um mediamtx que NAO esta no ar custa o timeout inteiro a cada requisicao (no Windows
    o connect para porta fechada chega a pendurar ~2 s) e a tela do dono demora para abrir.
    Sucesso fica em cache 2 s; falha, 10 s.
    """
    import time as _t
    agora_m = _t.time()
    guardado = _CACHE_HOST.get(host)
    if guardado and agora_m - guardado[0] < guardado[2]:
        return guardado[1]
    try:
        with urllib.request.urlopen(f"http://{host}:{PORTA_API_MEDIAMTX}{caminho}", timeout=timeout) as r:
            dados = json.loads(r.read().decode())
        _CACHE_HOST[host] = (agora_m, dados, 2.0)
        return dados
    except Exception:
        _CACHE_HOST[host] = (agora_m, {}, 10.0)
        return {}


def hosts_com_fluxo() -> list[str]:
    """Todos os mediamtx que podem ter fluxo: esta maquina + cada host usado pelos envios recentes.

    Sem isso o painel procurava o video so no mediamtx local e dizia 'sem sinal' para um fluxo que
    estava no ar em outro servidor (a webcam desta bancada publica na VPS).
    """
    hosts = ["127.0.0.1"]
    try:
        with conexao() as c:
            for r in c.execute("""SELECT DISTINCT srt_host FROM ingestoes
                                  WHERE srt_host IS NOT NULL AND srt_host <> ''
                                  ORDER BY id DESC LIMIT 10"""):
                h = (r["srt_host"] or "").strip()
                if h and h not in hosts:
                    hosts.append(h)
    except Exception:
        pass
    return hosts


_CACHE_MEDIAMTX = {"em": 0.0, "dados": {}}


def caminhos_do_mediamtx(validade_s: float = 2.0) -> dict:
    """Junta a lista de caminhos de TODOS os mediamtx conhecidos (local + lado terra).

    Fica em cache por 2 s: sem isso cada tela pagava o tempo de sondar o servidor remoto e o
    painel demorava para abrir.
    """
    import time as _t
    agora_m = _t.time()
    if _CACHE_MEDIAMTX["dados"] and (agora_m - _CACHE_MEDIAMTX["em"]) < validade_s:
        return _CACHE_MEDIAMTX["dados"]
    mt = {}
    for h in hosts_com_fluxo():
        for p in mediamtx_json("/v3/paths/list", h).get("items", []):
            mt[p["name"]] = p          # o local tem prioridade; o remoto completa o resto
    if mt:
        _CACHE_MEDIAMTX["em"], _CACHE_MEDIAMTX["dados"] = agora_m, mt
    return mt


def fluxos() -> dict:
    mt = caminhos_do_mediamtx()
    itens = []
    with conexao() as c:
        for cam in c.execute("SELECT * FROM cameras WHERE ativo=1 ORDER BY id").fetchall():
            p = mt.get(cam["fluxo_id"], {})
            itens.append({"id": cam["id"], "fluxo_id": cam["fluxo_id"], "rotulo": cam["rotulo"],
                          # o alvo vai aqui porque /api/fluxos e' a tela do PC DE CAPTURA (o dono escolhe
                          # a qualidade olhando a propria imagem); nao e' rota do app do cliente
                          "alvo": cam["alvo"] or "",
                          "embarcacao_id": cam["embarcacao_id"], "no_ar": bool(p.get("ready")),
                          "tracks": p.get("tracks", []), "leitores": len(p.get("readers", []))})
    return {"fluxos": itens, "atualizado_em": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "mediamtx": {"ativo": bool(mt)}}


def perfil_encoder(camera_id: str) -> dict:
    """Dados reais do encode da bancada (perfil do agente), para a tela nao inventar numero."""
    for jp in sorted((RAIZ / "board" / "perfis").glob("*.json")) if (RAIZ / "board" / "perfis").exists() else []:
        try:
            for item in json.loads(jp.read_text(encoding="utf-8")):
                if item.get("id") == camera_id:
                    fonte = item.get("fonte", "")
                    import re as _re
                    m = _re.search(r"size=(\d+x\d+):rate=(\d+)", fonte)
                    return {"codec": item.get("codec", ""), "bitrate": item.get("bitrate", ""),
                            "resolucao": m.group(1) if m else "", "fps": int(m.group(2)) if m else None}
        except Exception:
            continue
    return {}


def ler_tudo() -> dict:
    with conexao() as c:
        q = lambda sql, *a: [dict(r) for r in c.execute(sql, a).fetchall()]
        return {"fases": q("SELECT * FROM fases ORDER BY numero, id"),
                "medicoes": q("SELECT * FROM medicoes ORDER BY id DESC"),
                "inventario": q("SELECT * FROM inventario_cameras ORDER BY id"),
                "evidencias": q("SELECT * FROM evidencias ORDER BY fase_id, id"),
                "documentos": q("SELECT * FROM documentos ORDER BY slug"),
                "decisoes": q("SELECT * FROM decisoes ORDER BY id DESC"),
                "auditoria": q("SELECT auditoria_acesso.*, u.nome AS usuario_nome FROM auditoria_acesso "
                               "LEFT JOIN usuarios u ON u.id = auditoria_acesso.usuario_id ORDER BY auditoria_acesso.id DESC LIMIT 200"),
                "eventos": q("SELECT * FROM analytics_eventos ORDER BY id DESC LIMIT 200"),
                "contagens": q("SELECT * FROM analytics_contagens ORDER BY id DESC LIMIT 200"),
                "agentes": q("SELECT * FROM analytics_agentes ORDER BY camera_id"),
                "gerado_em": dt.datetime.now().astimezone().isoformat(timespec="seconds")}


# --------------------------------------------------------------------------- Fase 5: analises
def analises() -> dict:
    """O que a tela precisa saber das analises: estado do agente, ultimas caixas, contagens e eventos."""
    with conexao() as c:
        q = lambda sql, *a: [dict(r) for r in c.execute(sql, a).fetchall()]
        agentes = q("SELECT * FROM analytics_agentes ORDER BY camera_id")
        for ag in agentes:
            for campo in ("caixas", "linhas", "zonas"):
                try:
                    ag[campo] = json.loads(ag[campo] or "[]")
                except json.JSONDecodeError:
                    ag[campo] = []
        return {"agentes": agentes,
                "contagens": q("SELECT * FROM analytics_contagens ORDER BY id DESC LIMIT 60"),
                "eventos": q("SELECT * FROM analytics_eventos ORDER BY id DESC LIMIT 60"),
                "gerado_em": dt.datetime.now().astimezone().isoformat(timespec="seconds")}


def ler_marcas(camera_id: str = "") -> dict:
    """Marcas desenhadas pelo operador (linha e zonas), em fracao do quadro."""
    with conexao() as c:
        if camera_id:
            r = c.execute("SELECT * FROM analytics_marcas WHERE camera_id=?", (camera_id,)).fetchone()
            if not r:
                return {"camera_id": camera_id, "linha": None, "zonas": []}
            return {"camera_id": r["camera_id"], "linha": json.loads(r["linha"]) if r["linha"] else None,
                    "zonas": json.loads(r["zonas"] or "[]"), "atualizado_em": r["atualizado_em"],
                    "atualizado_por": r["atualizado_por"]}
        return {"marcas": [dict(x) for x in c.execute("SELECT * FROM analytics_marcas ORDER BY camera_id").fetchall()]}


def gravar_marcas(usuario, camera_id: str, linha, zonas: list) -> dict:
    """Grava a linha e as zonas da camera. Tudo em fracao do quadro (0..1), validado na borda."""
    def ponto(p, nome):
        x, y = float(p[0]), float(p[1])
        if not (0 <= x <= 1 and 0 <= y <= 1):
            raise ValueError(f"{nome}: coordenada fora do quadro ({x}, {y})")
        return [round(x, 4), round(y, 4)]

    if linha is not None:
        linha = {"a": ponto(linha["a"], "linha.a"), "b": ponto(linha["b"], "linha.b")}
    limpas = []
    for z in zonas or []:
        x, y, l, a2 = (float(z.get(k, 0)) for k in ("x", "y", "l", "a"))
        if not (0 <= x <= 1 and 0 <= y <= 1 and 0 < l <= 1 and 0 < a2 <= 1):
            raise ValueError(f"zona {z.get('nome', '')}: retangulo fora do quadro")
        limpas.append({"nome": str(z.get("nome") or "zona"), "x": round(x, 4), "y": round(y, 4),
                       "l": round(l, 4), "a": round(a2, 4), "segundos": float(z.get("segundos") or 2.0)})
    agora = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    with conexao() as c:
        if not c.execute("SELECT 1 FROM cameras WHERE id=?", (camera_id,)).fetchone():
            raise LookupError(f"camera {camera_id!r} nao cadastrada")
        c.execute("""INSERT INTO analytics_marcas (camera_id,linha,zonas,atualizado_em,atualizado_por)
                     VALUES (:camera_id,:linha,:zonas,:atualizado_em,:atualizado_por)
                     ON CONFLICT(camera_id) DO UPDATE SET linha=:linha, zonas=:zonas,
                       atualizado_em=:atualizado_em, atualizado_por=:atualizado_por""",
                  {"camera_id": camera_id, "linha": json.dumps(linha or "", ensure_ascii=False),
                   "zonas": json.dumps(limpas, ensure_ascii=False), "atualizado_em": agora,
                   "atualizado_por": (usuario["email"] if usuario else "agente")})
    auditar(usuario, "marcas_gravadas", camera_id)
    return ler_marcas(camera_id)


def registrar_eventos(camera_id: str, eventos: list) -> int:
    """Grava eventos de analise da camera. O video NAO sobe: so o evento e a contagem."""
    agora = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    with conexao() as c:
        if not c.execute("SELECT 1 FROM cameras WHERE id=?", (camera_id,)).fetchone():
            raise LookupError(f"camera {camera_id!r} nao cadastrada")
        for ev in eventos[:500]:
            inicio = str(ev.get("em") or agora)
            c.execute("""INSERT INTO analytics_eventos (camera_id,tipo,inicio,fim,confianca,clipe,metadados,criado_em)
                         VALUES (?,?,?,?,?,?,?,?)""",
                      (camera_id, str(ev.get("tipo") or "contagem"), inicio, ev.get("fim"),
                       float(ev.get("confianca") or 0.0), str(ev.get("clipe") or ""),
                       json.dumps(ev.get("metadados") or {}, ensure_ascii=False), agora))
    return len(eventos[:500])


def registrar_contagem(camera_id: str, d: dict) -> int:
    """Grava a contagem da janela e atualiza o estado do agente (inclusive as ultimas caixas)."""
    agora = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    inicio = str(d.get("janela_inicio") or agora)
    fim = str(d.get("janela_fim") or agora)
    with conexao() as c:
        if not c.execute("SELECT 1 FROM cameras WHERE id=?", (camera_id,)).fetchone():
            raise LookupError(f"camera {camera_id!r} nao cadastrada")
        cur = c.execute("""INSERT INTO analytics_contagens (camera_id,janela_inicio,janela_fim,entrou,saiu,pico,fonte,criado_em)
                           VALUES (?,?,?,?,?,?,?,?)""",
                        (camera_id, inicio, fim, int(d.get("entrou") or 0), int(d.get("saiu") or 0),
                         int(d.get("pico") or 0), str(d.get("fonte") or ""), agora))
        ident = cur.lastrowid
        estado = str(d.get("estado") or "no ar")
        c.execute("""INSERT INTO analytics_agentes (camera_id,nome,modelo,fonte,fps,quadros,estado,caixas,caixas_idade,linhas,zonas,erros,ultimo_visto)
                     VALUES (:camera_id,:nome,:modelo,:fonte,:fps,:quadros,:estado,:caixas,:caixas_idade,:linhas,:zonas,:erros,:ultimo_visto)
                     ON CONFLICT(camera_id) DO UPDATE SET nome=:nome, modelo=:modelo, fonte=:fonte, fps=:fps,
                       quadros=:quadros, estado=:estado, caixas=:caixas, caixas_idade=:caixas_idade, linhas=:linhas, zonas=:zonas, erros=:erros,
                       ultimo_visto=:ultimo_visto""",
                  {"camera_id": camera_id, "nome": str(d.get("agente") or "agente-bordo"),
                   "modelo": str(d.get("modelo") or ""), "fonte": str(d.get("fonte") or ""),
                   "fps": float(d.get("fps") or 0.0), "quadros": int(d.get("quadros") or 0),
                   "estado": estado, "caixas": json.dumps(d.get("caixas") or [], ensure_ascii=False),
                   "linhas": json.dumps(d.get("linhas") or [], ensure_ascii=False),
                   "caixas_idade": float(d.get("caixas_idade") or 0.0),
                   "zonas": json.dumps(d.get("zonas") or [], ensure_ascii=False),
                   "erros": int(d.get("erros") or 0), "ultimo_visto": agora})
    return ident


# --------------------------------------------------------------------------- servidor
class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(RAIZ / "portal"), **kw)

    def log_message(self, *a):
        pass

    def _erro_interno(self, e: Exception) -> None:
        """Responde 500 com o motivo — e nunca tenta responder duas vezes no mesmo pedido."""
        self.close_connection = True
        if getattr(self, "_resposta_escrita", False):
            return
        try:
            self._json(500, {"erro": f"{type(e).__name__}: {e}"})
        except Exception:  # noqa: BLE001 — soquete ja' fechado: nao ha' para quem responder
            pass

    # ---- utilidades
    def _corpo(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except json.JSONDecodeError:
            return {}

    def _corpo_bruto(self, destino, limite: int = 2_000_000_000) -> int:
        """Grava o corpo cru da requisicao em disco (envio de arquivo de video, sem multipart)."""
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0:
            raise ValueError("corpo vazio")
        if n > limite:
            raise ValueError(f"arquivo grande demais ({n} bytes); limite {limite}")
        destino.parent.mkdir(parents=True, exist_ok=True)
        restante = n
        with open(destino, "wb") as f:
            while restante > 0:
                bloco = self.rfile.read(min(1 << 20, restante))
                if not bloco:
                    break
                f.write(bloco); restante -= len(bloco)
        return n - restante

    def _corpo_bytes(self, limite: int) -> bytes:
        """Le o corpo cru da requisicao EM MEMORIA, com teto conferido ANTES de ler (rodada 048).

        Mesmo desenho do `_corpo_bruto`, mas sem tocar no disco: a imagem da embarcacao/empresa fica no
        BANCO. O teto e' conferido pelo `Content-Length` antes de ler — nao se le 2 GB para recusar.
        """
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0:
            raise ValueError("corpo vazio")
        if n > limite:
            raise ValueError(f"imagem grande demais ({n} bytes); o limite e' {limite} bytes")
        dados = b""
        while len(dados) < n:
            bloco = self.rfile.read(min(1 << 20, n - len(dados)))
            if not bloco:
                break
            dados += bloco
        return dados

    def _bytes(self, codigo: int, dados: bytes, tipo: str, cabecalhos: dict | None = None) -> None:
        """Resposta BINARIA (a imagem da rodada 048) — o `_json` so' serve para JSON."""
        self._resposta_escrita = True
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        juntos = self._cors(urlparse(self.path).path)
        juntos.update(cabecalhos or {})
        for k, v in juntos.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(dados)

    def _pode_operar(self, u) -> bool:
        return bool(u) and u["papel"] in ("admin", "operador")

    # Niveis que a tela pode escolher POR CAMERA (pedido do dono, 16/11/2026): lista FECHADA. Qualquer
    # outro numero e' recusado com a lista na mensagem — alvo voltou a ser escolha, nao texto livre.
    ALVOS_DE_QUALIDADE = ("3000k", "2500k", "2000k", "1500k", "1200k", "1000k", "800k", "500k", "300k")

    # RADAR por embarcacao (Fase 6, 17/11/2026): cada embarcacao pode ter o SEU radar — fonte, modo de
    # imagem e taxa ficam gravados nela, como o alvo por camera da 0.4.0. Listas FECHADAS, pelo mesmo
    # motivo: a tela escolhe entre opcoes medidas, nao digita numero.
    MODOS_DE_RADAR = ("ppi", "cru")
    TAXAS_DE_RADAR = ("30fps", "volta")

    def _radar_da_embarcacao(self, embarcacao_id: str) -> dict:
        """Config de radar gravada na embarcacao (vazia se nada gravado). Nunca devolve segredo."""
        vazio = {"embarcacao_id": embarcacao_id, "fonte": "", "modo": "", "taxa": "", "alvo": ""}
        if not embarcacao_id:
            return vazio
        try:
            with conexao() as c:
                r = c.execute("SELECT radar_fonte, radar_modo, radar_taxa, radar_alvo FROM embarcacoes"
                              " WHERE id=?", (embarcacao_id,)).fetchone()
        except Exception:
            return vazio
        if not r:
            return vazio
        return {"embarcacao_id": embarcacao_id, "fonte": r["radar_fonte"] or "",
                "modo": r["radar_modo"] or "", "taxa": r["radar_taxa"] or "", "alvo": r["radar_alvo"] or ""}

    def _validar_radar(self, d: dict) -> tuple:
        """Valida o pedido de radar por embarcacao. Devolve (erro, valores)."""
        embarcacao_id = str(d.get("embarcacao_id") or "").strip()
        fonte = str(d.get("fonte") or "").strip()
        modo = str(d.get("modo") or "").strip()
        taxa = str(d.get("taxa") or "").strip()
        alvo = str(d.get("alvo") or "").strip()
        if not embarcacao_id:
            return "informe a embarcacao (e' por embarcacao que a configuracao e' gravada)", None
        if not fonte:
            return "informe a fonte do radar: um arquivo de sinal (.drq) ou tcp://host:porta", None
        if fonte.lower().startswith("tcp://"):
            import radar_drq as _rd
            try:
                _rd.partir_fonte_tcp(fonte)
            except ValueError as e:
                return f"fonte de radar invalida: {e}", None
        elif not fonte.lower().endswith(".drq"):
            return "a fonte do radar por arquivo tem de ser um .drq (ou tcp://host:porta)", None
        if modo not in self.MODOS_DE_RADAR:
            return f"modo de imagem invalido: use {' ou '.join(self.MODOS_DE_RADAR)}", None
        if taxa not in self.TAXAS_DE_RADAR:
            return f"taxa invalida: use {' ou '.join(self.TAXAS_DE_RADAR)}", None
        if alvo and alvo not in self.ALVOS_DE_QUALIDADE:
            return "alvo fora da lista: " + ", ".join(self.ALVOS_DE_QUALIDADE), None
        return None, {"embarcacao_id": embarcacao_id, "fonte": fonte, "modo": modo, "taxa": taxa, "alvo": alvo}

    def _reabrir_para_aplicar(self, cam) -> dict:
        """Reabre o envio DAQUELA camera para o ajuste novo valer NO AR (nao so' na lista).

        Gravar o alvo nao mudava o video que estava no ar (o ffmpeg ja' tinha subido com o alvo antigo):
        a tela parecia que mudou, o kbps continuava o mesmo. Aqui a camera e' desligada e religada com o
        ajuste novo — so' ela, por ~2 s. Camera por endereco (RTSP) nao pode ser reaberta daqui (precisa
        da credencial pelo "Enviar video"): nesse caso dizemos em voz alta que vale no proximo envio.
        """
        if str(cam["ip"] or "").strip():
            return {"aplicado": False,
                    "motivo": "camera por endereco (RTSP): o alvo vale quando o Enviar video subir de novo"}
        if not ing_maquina_de_captura():
            return {"aplicado": False, "motivo": "esta maquina nao e' a de captura: o alvo vale no PC de bordo"}
        try:
            with conexao() as c:
                viva = c.execute("""SELECT id FROM ingestoes WHERE fluxo_id=? AND
                                    estado IN ('no_ar','no ar','iniciando') ORDER BY id DESC LIMIT 1""",
                                 (cam["fluxo_id"],)).fetchone()
        except Exception as e:
            return {"aplicado": False, "motivo": f"nao consegui ler o estado do envio ({type(e).__name__})"}
        if not viva:
            return {"aplicado": False, "motivo": "a camera nao estava no ar: o alvo vale quando ela subir"}
        try:
            ing_desligar_camera(cam["id"])
            r = ing_ligar_camera(cam["id"])
        except Exception as e:
            return {"aplicado": False, "motivo": f"{type(e).__name__}: {e}"}
        if isinstance(r, dict) and r.get("erro"):
            return {"aplicado": False, "motivo": str(r["erro"])}
        return {"aplicado": True, "envio": (r or {}).get("id"), "fluxo_id": cam["fluxo_id"]}

    def _enviar_arquivo(self, caminho: Path, baixar: bool = True) -> None:
        if not caminho.exists() or not caminho.is_file():
            return self._json(404, {"erro": "arquivo nao encontrado"})
        b = caminho.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Content-Length", str(len(b)))
        if baixar:
            self.send_header("Content-Disposition", f'attachment; filename="{caminho.name}"')
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def _enviar_video_parcial(self, caminho: Path) -> None:
        """Serve um mp4 que pode estar AINDA CHEGANDO do bordo — com Range simples.

        O tamanho é lido AGORA (o arquivo cresce enquanto o PC de captura envia) e o `Content-Length` é o
        que existe neste instante — nunca um número prometido. Como o gravador grava mp4 FRAGMENTADO, o
        prefixo já é decodificável: o player toca o que chegou e a tela pede o resto (dono, D4).
        """
        try:
            total = caminho.stat().st_size
        except OSError:
            return self._json(404, {"erro": "trecho nao encontrado"})
        inicio, fim, codigo = 0, max(0, total - 1), 200
        faixa = (self.headers.get("Range") or "").strip()
        if faixa.startswith("bytes="):
            try:
                bruto = faixa[6:].split(",")[0].strip()
                a, _, b = bruto.partition("-")
                if a:
                    inicio = max(0, int(a))
                    if b:
                        fim = min(int(b), max(0, total - 1))
                elif b:
                    inicio = max(0, total - int(b))
                codigo = 206
            except ValueError:
                inicio, fim, codigo = 0, max(0, total - 1), 200
        if total <= 0 or inicio >= total:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{total}")
            self.end_headers()
            return
        n = fim - inicio + 1
        self.send_response(codigo)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        if codigo == 206:
            self.send_header("Content-Range", f"bytes {inicio}-{fim}/{total}")
        self.send_header("Content-Length", str(n))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            with open(caminho, "rb") as f:
                f.seek(inicio)
                restante = n
                while restante > 0:
                    pedaco = f.read(min(1 << 20, restante))
                    if not pedaco:
                        break
                    self.wfile.write(pedaco)
                    restante -= len(pedaco)
        except (BrokenPipeError, ConnectionResetError):
            return      # o cliente fechou o player: nada a consertar aqui

    def _json(self, codigo: int, corpo, cabecalhos: dict | None = None) -> None:
        self._resposta_escrita = True      # `_erro_interno` nao responde duas vezes no mesmo pedido
        b = json.dumps(corpo, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        # rotas de captura: a origem do lado terra do cliente (declarada) tambem le e age aqui
        juntos = self._cors(urlparse(self.path).path)
        juntos.update(cabecalhos or {})
        for k, v in juntos.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def _usuario_da_prova_local(self):
        """O pedido veio pela PONTE da propria maquina do terra? (073 D5, RN-11 — dono, 22/12/2026)

        O servidor LOCAL do terra encaminha ao lado terra com a CHAVE da licenca desta instalacao
        (`X-LECSOR-Terra-Local`). A chave E' a prova daquela maquina (a mesma que ativou — 073 Bloco B): se ela
        for uma licenca ATIVA, a sessao local e' dispensada e o painel/dashboard/area do cliente abrem sem
        e-mail nem senha. Sem a prova (ou com chave invalida) vale a regra de sempre: sessao de usuario — e' o
        que mantem o acesso REMOTO pedindo login.
        """
        prova = (self.headers.get("X-LECSOR-Terra-Local") or "").strip()
        if not prova:
            return None
        if not sou_o_lado_terra():
            # 073 D6 (dono, 22/12/2026): a PROVA chegou, mas este lado nao se declara terra — falta
            # `LECSOR_PAPEL=terra` no ambiente do servico (o unit do lado terra). Antes isto era um 401
            # MUDO, sem linha na auditoria, e foi assim que o defeito sobreviveu ao D5: em campo a prova
            # chegava, era descartada aqui e a tela pedia sessao de novo. Agora deixa rastro.
            auditar(None, "prova_local_ignorada",
                    "prova de terra local chegou mas LECSOR_PAPEL!=terra", self.client_address[0])
            return None
        try:
            chave = licenca_modulo.normalizar(prova)
            if not chave:
                return None
            with conexao() as c:
                linha = c.execute("SELECT id FROM licencas WHERE chave_hash=? AND status='ativa'",
                                  (hashlib.sha256(chave.encode()).hexdigest(),)).fetchone()
            if not linha:
                auditar(None, "sessao_local_recusada", "prova de terra local invalida", self.client_address[0])
                return None
            u = usuario_local_do_terra()
            if u is not None:
                auditar(None, "sessao_local_do_terra", f"{EMAIL_LOCAL_DO_TERRA} (pela ponte local)",
                        self.client_address[0])
            return u
        except Exception:  # noqa: BLE001
            return None

    def _sessao(self):
        token = None
        if "Cookie" in self.headers:
            ck = SimpleCookie(self.headers["Cookie"])
            token = ck["sessao"].value if "sessao" in ck else None
        u = usuario_da_sessao(token)
        if u is None:
            u = self._usuario_da_prova_local()
        if u is None and self._local() and sou_o_lado_terra():
            # 073 Bloco B (RN-07 — dono, 22/12/2026: "/admin na propria maquina com sessao local
            # dispensada, nao /app. Login de acesso remoto inalterado"): o painel do TERRA abre nesta
            # maquina sem pedir credencial para ativar. Vale SO' para o pedido de LOOPBACK desta
            # instalacao; pedido de outra maquina continua exigindo login.
            u = usuario_local_do_terra()
        return u

    def _cors(self, rota: str) -> dict:
        """Cabecalhos de CORS SO' nas rotas de captura e SO' para as origens declaradas.

        E' o que deixa o Admin (pagina servida pelo lado terra) falar com o servidor LOCAL desta
        maquina para listar as cameras plugadas e repassar o fluxo — sem abrir a captura para
        qualquer origem: origem nao declarada fica sem cabecalho e o proprio navegador bloqueia.
        """
        if not eh_rota_de_captura_cors(rota):
            return {}
        origem = self.headers.get("Origin")
        if not origem or origem not in origens_captura():
            return {}
        return {"Access-Control-Allow-Origin": origem, "Vary": "Origin",
                "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type",
                "Access-Control-Allow-Credentials": "true"}

    def _local(self) -> bool:
        return self.client_address[0] in ("127.0.0.1", "::1")

    def _maquina_de_captura(self) -> bool:
        """A MAQUINA DE CAPTURA falando consigo mesma? (loopback + licenca/embarcacao desta maquina)

        A maquina de captura e' autonoma desde 23/11/2026 (dono: "no pc de captura ninguém precisa abrir
        nada ... o app de captura deve ser autônomo"): nao ha login nela, entao ela mesma pede a varredura
        (e so' a varredura) por loopback, sem sessao. O app DECLARA essa maquina (`LECSOR_CAPTURA_LOCAL=1`,
        ver `amb()` em `desktop/servidor.js`) E a licenca diz de que barco ela e' — sem as duas coisas,
        vale a regra de sempre (sessao de usuario do PC de captura). Fora do loopback nada muda: quem nao
        tem sessao continua de fora. Ver o uso em `POST /api/varredura`.
        """
        declarada = (os.environ.get("LECSOR_CAPTURA_LOCAL") or "").strip() == "1"
        return self._local() and declarada and bool(licenca_modulo.embarcacao())

    def _token_do_vinculo(self) -> bool:
        """O token do VINCULO (T012): o terra do cliente publica com ele; nao ha sessao de usuario.

        Do NOSSO lado sem `LECSOR_VINCULO_TOKEN` a rota fica FECHADA: um terra qualquer nao publica em
        qualquer um. Comparacao em tempo constante — nao vaza o token por tempo de resposta.
        """
        esperado = (os.environ.get("LECSOR_VINCULO_TOKEN") or "").strip()
        if not esperado:
            return False
        cabecalho = (self.headers.get("Authorization") or "").strip()
        veio = cabecalho[7:].strip() if cabecalho.lower().startswith("bearer ") else cabecalho
        return bool(veio) and hmac.compare_digest(veio, esperado)

    def _receber_vinculo(self) -> None:
        """(T013) Guarda o retrato que o terra do cliente publicou — estado DELE e do bordo."""
        if not self._token_do_vinculo():
            return self._json(403, {"erro": "token do vinculo ausente ou invalido"})
        try:
            dados = self._corpo()
        except Exception as e:  # noqa: BLE001
            return self._json(400, {"erro": f"corpo invalido ({type(e).__name__}: {e})"})
        r = vinculo_modulo.registrar(dados)
        if not r.get("ok"):
            return self._json(422, r)
        # T014: a publicacao pode trazer a DECISAO do app do cliente sobre um pedido de atualizacao.
        aviso = dados.get("atualizacao") if isinstance(dados.get("atualizacao"), dict) else None
        if aviso and aviso.get("pedido_id"):
            at = atualizacao_modulo.decidir(aviso.get("pedido_id"), str(aviso.get("estado") or ""),
                                            str(aviso.get("quem") or ""), str(aviso.get("detalhe") or ""))
            if not at.get("ok"):
                return self._json(422, at)
            r["decisao"] = at
        # ... e a RESPOSTA leva o proximo pedido pendente (o terra nunca abre porta: ele descobre aqui).
        r["atualizacao"] = atualizacao_modulo.pendente(str(dados.get("terra_url") or ""),
                                                       str(dados.get("embarcacao") or ""))
        return self._json(200, {"ok": True, **r})

    # ---- transmissao a pedido do cliente (17/11/2026)
    def _papel_cliente(self, u) -> bool:
        """Quem INICIA transmissao e' o cliente (dono, 17/11/2026: "apenas o cliente")."""
        return bool(u) and u["papel"] == "cliente"

    def _embarcacao_do_cliente(self, u, embarcacao_id: str) -> bool:
        """A embarcacao tem de ser VISIVEL para este usuario — mesma regra de `pode_ver_camera`.

        Uma regra so' (19/11/2026): quem tem vinculo em `usuario_embarcacoes` so' alcanca as
        concedidas; quem nao tem vinculo alcanca as da propria empresa.
        """
        return pode_ver_embarcacao(u, embarcacao_id)

    def _token_do_bordo(self) -> bool:
        """Autoriza o BORDO (agente de ordens): token de ingestao, nunca sessao de navegador."""
        esperado = (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip()
        # D15/RN-40 (dono, 29/12/2026 — *"incluir rotação do token da bancada"*): quando ESTA maquina tem o
        # REGISTRO do token para a embarcacao da licenca (ela E' o diretorio — o caso do Servidor 2), o
        # REGISTRO e' a fonte: a rotacao passa a valer JA' NA PROXIMA ENTREGA (o token antigo que viajou no
        # instalador leva 401 e a outra ponta retoma pela chave, D15/RN-34). Sem registro, nada muda.
        do_registro = token_do_registro_local()
        # F14/RN-63 (dono, 30/12/2026 — *"por que o agente de ordens esta' sem sinal nesta maquina e
        # nenhuma entrega foi medida"*): a regra do DESCARTE (D15/RN-33) vale a CADA entrega, nao so' no
        # boot. Medido no Servidor 2 depois da troca de chave: o processo em execucao (de pe' desde antes
        # da troca) guardava o token da embarcacao ANTIGA (`bancada`) e o `esperado` virava ELE — assim o
        # token CORRETO do bordo (o da embarcacao da licenca, `Bancada testes 2`) era recusado para sempre:
        # o bordo levava 401, retomava pela chave, recebia o MESMO token certo e levava 401 de novo —
        # "nenhuma entrega medida". Token que nao e' da embarcacao da licenca NUNCA e' o esperado daqui.
        _vale, motivo_do_token = False, ""
        try:
            import ferramentas as _ferramentas
            _vale, motivo_do_token = _ferramentas.token_pode_valer_aqui(
                os.environ.get("LECSOR_EMBARCACAO", ""))
        except Exception as _e:  # noqa: BLE001
            _vale, motivo_do_token = True, f"{type(_e).__name__}: {_e}"
        if do_registro:
            esperado = do_registro
        elif (not _vale) or (os.environ.get("LECSOR_TOKEN_ORIGEM") or "").strip().lower() == "pacote":
            # F15/RN-64: o token do PACOTE nunca e' o esperado — nem quando a embarcacao dele coincide com a
            # da licenca (foi o instalador que o distribuiu). Vale so' o do REGISTRO ou o RETOMADO pela chave.
            esperado = ""
            if (os.environ.get("LECSOR_TOKEN_ORIGEM") or "").strip().lower() == "pacote" and not motivo_do_token:
                # F15/RN-66: a recusa NOMEIA a causa (o dono: *"descasa, com causa e caminho de cura na
                # tela"*) — antes o motivo ficava vazio e a tela dizia so' "token presente".
                motivo_do_token = ("o token desta instalação veio dentro do pacote/instalador e não nasceu "
                                   "da chave aqui")
        if not esperado:
            # Nao ha' token DESTA embarcacao (nem registro, nem ambiente valido): retoma pela CHAVE
            # (D15/RN-34) e deixa o motivo NOMEADO para a recusa (D15/RN-39: a tela nomeia o descasamento).
            # O motivo do DESCASAMENTO (token de outra embarcacao) vale mais que o da retomada: e' ele que
            # explica a recusa de quem apresentou o token errado.
            self._motivo_do_token = motivo_do_token or ""
            try:
                _r = retomar_token_da_licenca(licenca_modulo.ler() or {})
                esperado = str(_r.get("token") or "").strip()
                if not esperado and not self._motivo_do_token:
                    self._motivo_do_token = str(_r.get("motivo") or "")
            except Exception as _e:  # noqa: BLE001
                if not self._motivo_do_token:
                    self._motivo_do_token = f"{type(_e).__name__}: {_e}"
        else:
            self._motivo_do_token = motivo_do_token
        recebido = (self.headers.get("Authorization") or "").strip()
        if recebido.lower().startswith("bearer "):
            recebido = recebido[7:].strip()
        if bool(esperado) and hmac.compare_digest(recebido, esperado):
            return True
        # F15/RN-65 (dono, 30/12/2026 11:43 — *"token recusado é descartado na hora, retomado pela chave no
        # diretório e a mesma entrega é repetida com o token novo. Cache velho nunca veta nem atrasa a
        # entrega"*): o apresentado nao bate com o cache DESTA maquina. Antes de recusar, o cache e'
        # DESCARTADO e o token e' RETOMADO pela chave (o diretorio e' quem sabe): se o apresentado for o
        # VIGENTE (rotacao feita no diretorio), a entrega passa NA MESMA rodada — o cache velho do terra nao
        # veta mais a entrega de quem ja' tem o token certo. Uma sonda por minuto, no maximo.
        global _ULTIMA_RETOMADA_POR_RECUSA
        agora = time.time()
        if recebido and esperado and not do_registro and (agora - _ULTIMA_RETOMADA_POR_RECUSA) > 60.0:
            _ULTIMA_RETOMADA_POR_RECUSA = agora
            try:
                _r2 = retomar_token_da_licenca(licenca_modulo.ler() or {})
                _novo = str(_r2.get("token") or "").strip()
                if _novo:
                    esperado = _novo
            except Exception as _e:  # noqa: BLE001
                if not self._motivo_do_token:
                    self._motivo_do_token = f"{type(_e).__name__}: {_e}"
            if hmac.compare_digest(recebido, esperado):
                return True
        if not self._motivo_do_token:
            self._motivo_do_token = ("o token apresentado não é o vigente desta embarcação: o bordo tem de "
                                     "descartar o token recusado, retomar pela chave e repetir a mesma "
                                     "entrega")
        return False

    def _tempo_do_cliente(self, usuario_id: str) -> int:
        """Tempo maximo que ESTE cliente configurou na tela de configuracao (ver `tempo_do_cliente`)."""
        return tempo_do_cliente(usuario_id)

    def _transmissao_aberta(self, usuario_email: str, camera_id: str):
        with conexao() as c:
            return c.execute("""SELECT * FROM transmissoes WHERE usuario_email=? AND camera_id=?
                                AND estado IN ('pedida','no_ar') ORDER BY criada_em DESC LIMIT 1""",
                             (usuario_email, camera_id)).fetchone()

    def _transmissao_da_tela(self, tid: str, u):
        """A sessao que a tela pode mexer: a propria, ou de qualquer um se for operacao/admin.

        Devolve `(linha, erro, codigo)`. `codigo` ZERO quer dizer liberado: quem chama TEM de
        interromper quando vem codigo — `_json` nao retorna nada, e o `if erro:` antigo seguia
        atendendo depois de responder 403 (um cliente encerrava a sessao de outro).
        """
        with conexao() as c:
            t = c.execute("SELECT * FROM transmissoes WHERE id=?", (tid,)).fetchone()
        if not t:
            return None, "transmissao nao encontrada", 404
        if u and (u["papel"] in PAPEL_ADMIN or u["email"] == t["usuario_email"]):
            return t, "", 0
        return None, "esta transmissao nao e' sua", 403

    def _json_transmissao(self, t) -> dict:
        """A linha da sessao como a tela ve: sem endereco de camera, sem credencial, sem porta."""
        d = dict(t)
        d["gravando"] = bool(d.get("gravando"))
        # a GRAVACAO mora no lado terra: o historico diz se existe arquivo e quanto ele tem
        try:
            g = gravacao_modulo.estado(d["id"])
            d["gravacao"] = {"tem": bool(g["arquivo"]), "bytes": g["bytes"], "segundos": g["segundos"],
                             "gravando": bool(g["gravando"])}
        except Exception:
            d["gravacao"] = {"tem": False, "bytes": 0, "segundos": 0, "gravando": False}
        d["segundos_restantes"] = 0
        if d.get("termina_em"):
            try:
                resta = (dt.datetime.fromisoformat(d["termina_em"])
                         - dt.datetime.now(dt.timezone.utc)).total_seconds()
                d["segundos_restantes"] = max(0, int(resta))
            except Exception:
                d["segundos_restantes"] = 0
        # a tela do cliente pergunta "quer continuar conectado?" quando faltam AVISO_SEGUNDOS
        d["aviso_segundos"] = AVISO_SEGUNDOS
        # quanto tempo fora da tela ao vivo ainda mantem a sessao de pe (a tela mostra "voce tem 60 s")
        d["janela_sem_tela"] = SEGUNDOS_SEM_BATIMENTO
        return d

    # ---- trecho de 1 minuto (prova da compressao)
    def _autoriza_fluxo(self, u, fluxo: str) -> tuple[bool, str]:
        """Quem pode baixar trecho DESTE fluxo: operacao/admin, o cliente dono da camera, ou a bancada.

        Mesma regra da lista de cameras: cliente so' alcanca camera da propria empresa. Aqui so' se
        decide sim/nao — nenhum endereco de camera, porta ou credencial entra na resposta.
        """
        if self._local():
            return True, ""
        if not u:
            return False, "entre no sistema"
        if u["papel"] in PAPEL_ADMIN:
            return True, ""
        with conexao() as c:
            cam = c.execute("SELECT * FROM cameras WHERE fluxo_id=? ORDER BY id LIMIT 1", (fluxo,)).fetchone()
        if cam and pode_ver_camera(u, cam):
            return True, ""
        return False, "esta camera nao e' do seu cliente"

    def _trecho_por_camera(self, cam_id: str, u, somente_estado: bool = False) -> None:
        """Mesma coisa, mas o app do cliente pede pela CAMERA (`/api/cameras/<id>/trecho`).

        O cliente nunca recebe o id do fluxo (`vivo-cam-01`): ele fala pela camera que ele ja' ve, e
        quem resolve camera -> fluxo e' o servidor. Assim o payload do cliente segue sem nome interno.
        """
        with conexao() as c:
            cam = c.execute("SELECT * FROM cameras WHERE id=? OR fluxo_id=? ORDER BY id LIMIT 1",
                            (cam_id, cam_id)).fetchone()
        if not cam:
            return self._json(404, {"erro": f"camera {cam_id} nao existe neste lado"})
        if not self._local():
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            if u["papel"] not in PAPEL_ADMIN and not pode_ver_camera(u, cam):
                return self._json(403, {"erro": "esta camera nao e' do seu cliente"})
        if somente_estado:
            return self._json(200, trecho_modulo.estado(cam["fluxo_id"]), {"Cache-Control": "no-store"})
        return self._trecho(cam["fluxo_id"], u)

    def _trecho(self, fluxo: str, u) -> None:
        """Grava N segundos do fluxo COMO CHEGOU e entrega o ARQUIVO — sem comparativo nenhum.

        Pedido do dono (16/11/2026): "nao vamos mais fazer o comparativo mbps quando baixar os videos
        de teste, vamos fazer um teste cego" — o download entrega o video e quem confere olha o
        TAMANHO do arquivo e compara a mao com o Mbps exibido no admin/captura. Por isso NAO vao no
        cabecalho kbps medido/declarado, compressao nem veredito `bate`: os `X-Lecsor-*` que ficam sao
        so' fatos do proprio arquivo (id, bytes, duracao, sha256), para o curl provar o tamanho antes
        de baixar o corpo.
        """
        ok, motivo = self._autoriza_fluxo(u, fluxo)
        if not ok:
            return self._json(401 if not u else 403, {"erro": motivo, "fluxo_id": fluxo})
        pedido = (parse_qs(urlparse(self.path).query).get("segundos") or [None])[0]
        # fora de 10..60 e' recusado em voz alta: pedir 1 hora e receber 60 s calado seria mentir
        if pedido not in (None, ""):
            try:
                n = int(float(pedido))
            except (TypeError, ValueError):
                return self._json(422, {"erro": f"segundos invalido ({pedido!r}): use "
                                               f"{trecho_modulo.SEGUNDOS_MIN} a {trecho_modulo.SEGUNDOS_MAX}"})
            if not (trecho_modulo.SEGUNDOS_MIN <= n <= trecho_modulo.SEGUNDOS_MAX):
                return self._json(422, {"erro": f"segundos fora do permitido ({n}): use "
                                               f"{trecho_modulo.SEGUNDOS_MIN} a {trecho_modulo.SEGUNDOS_MAX}"})
        segundos = trecho_modulo.limitar_segundos(pedido)
        r = trecho_modulo.gravar(fluxo, segundos=segundos, quem=(u["email"] if u else "bancada"))
        if r.get("erro"):
            return self._json(int(r.get("codigo") or 500), {"erro": r["erro"], "fluxo_id": fluxo},
                              {"Cache-Control": "no-store"})
        caminho = Path(r["arquivo"])
        if not caminho.exists():
            return self._json(500, {"erro": "o trecho foi gravado mas o arquivo sumiu (TTL ou limpeza)"})
        auditar(u, "baixar_trecho",
                f"{r['fluxo_id']} {r['segundos_pedidos']}s {r['mb']}MB {r['kbps_medidos']}kbps id={r['id']}",
                self.client_address[0])
        self.send_response(200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Content-Length", str(r["bytes"]))
        self.send_header("Content-Disposition", f'attachment; filename="{r["nome"]}"')
        self.send_header("X-Lecsor-Trecho-Id", str(r["id"]))
        self.send_header("X-Lecsor-Bytes", str(r["bytes"]))
        self.send_header("X-Lecsor-Duracao-S", str(r["duracao_s"]))
        self.send_header("X-Lecsor-Sha256", r["sha256"])
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        with caminho.open("rb") as fh:
            for bloco in iter(lambda: fh.read(1 << 20), b""):
                self.wfile.write(bloco)

    def _trechos(self, rota: str, u) -> None:
        """`/api/trechos` (lista do que ja' foi gravado) e `/api/trechos/<id>/atestado` (a prova)."""
        if rota.endswith("/atestado"):
            alvo = rota[len("/api/trechos/"):-len("/atestado")].strip("/")
            if not alvo.isdigit():
                return self._json(422, {"erro": "id do trecho invalido (use o numero)"})
            with conexao() as c:
                t = c.execute("SELECT fluxo_id FROM trechos WHERE id=?", (int(alvo),)).fetchone()
            if not t:
                return self._json(404, {"erro": f"trecho {alvo} nao existe"})
            # O ATESTADO E' o comparativo (medido no arquivo x declarado, compressao recalculada): nao
            # vai para o navegador do cliente — o dono pediu teste cego do Mbps no download. So
            # operacao/admin, SEM excecao de "chamada local": o app do cliente pode estar na MESMA
            # maquina do lado terra, e o comparativo nao e' dele (mesma regra do /api/declarado).
            if not self._pode_operar(u):
                return self._json(403, {"erro": "o comparativo do trecho e' da operacao — "
                                               "confira o tamanho do arquivo baixado"})
            return self._json(200, trecho_modulo.atestado(int(alvo)), {"Cache-Control": "no-store"})
        if not (self._pode_operar(u) or self._local()):
            return self._json(403, {"erro": "so operacao e administrador listam os trechos gravados"})
        fluxo = (parse_qs(urlparse(self.path).query).get("fluxo") or [None])[0]
        return self._json(200, {"trechos": trecho_modulo.listar(fluxo), "ttl_s": trecho_modulo.TTL_S,
                                "teto_por_janela": trecho_modulo.TETO_POR_JANELA,
                                "janela_s": trecho_modulo.JANELA_S},
                          {"Cache-Control": "no-store"})

    def _chave_analytics(self) -> bool:
        """A ingestao de analise exige a chave do agente (variavel de ambiente no servidor).
        Sem chave configurada, a porta fica fechada — nao existe caminho sem credencial."""
        esperada = os.environ.get("LECSOR_CHAVE_ANALYTICS", "")
        recebida = self.headers.get("X-Chave-Analytics", "")
        return bool(esperada) and secrets.compare_digest(esperada, recebida)

    def end_headers(self) -> None:
        if self.path.endswith((".html", ".css", ".js")) or urlparse(self.path).path in ("/", "/app", "/admin", "/entrada"):
            self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def translate_path(self, path: str) -> str:
        rota = urlparse(path).path
        if rota in ("/entrada", "/entrada/"):
            return str(RAIZ / "entrada" / "index.html")
        if rota.startswith("/entrada/"):
            return str(RAIZ / "entrada" / rota[len("/entrada/"):])
        if rota in ("/app", "/app/"):
            return str(RAIZ / "app" / "index.html")
        if rota.startswith("/app/"):
            return str(RAIZ / "app" / rota[len("/app/"):])
        if rota in ("/admin", "/admin/"):
            return str(RAIZ / "admin" / "index.html")
        if rota.startswith("/admin/"):
            return str(RAIZ / "admin" / rota[len("/admin/"):])
        if rota.startswith("/fronts/"):
            return str(RAIZ / "fronts" / rota[len("/fronts/"):])
        return super().translate_path(path)

    # ---- GET
    def handle_one_request(self) -> None:
        """Ultima linha de defesa: NENHUM pedido pode terminar sem resposta (medido no PC de bordo).

        * navegador fechando a aba no meio de um HLS/WHEP aborta a conexao: nao e' erro do servidor;
        * qualquer OUTRA excecao de rota subia e o servidor fechava a conexao SEM responder — era o que
          o agente do bordo via: `RemoteDisconnected: Remote end closed connection without response`
          (30/11/2026; o traceback do banco encheu 42.958 linhas do `api-erro.log` do PC real). Agora
          vira um 500 com o motivo escrito no corpo e no log.
        """
        try:
            return super().handle_one_request()
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            self.close_connection = True
        except Exception as e:  # noqa: BLE001 — nenhuma rota pode deixar o chamador sem resposta
            print(f"[api] erro no pedido {getattr(self, 'command', '?')} {getattr(self, 'path', '?')}: "
                  f"{type(e).__name__}: {e}", flush=True)
            self._erro_interno(e)

    # ---- encaminhador para o lado terra (dono, 18/11/2026 — opcao A)
    # A tela do app passa a ser servida por ESTA maquina: mesma origem das rotas de captura, porque o
    # navegador nao deixa uma pagina vinda do lado terra (IP publico) falar com 127.0.0.1 (medido:
    # "Failed to fetch" no Chromium do app, com o servidor local respondendo 200 no curl). Tudo o que
    # NAO e' rota de captura (e nem a saude local) segue para o lado terra e volta como veio.
    def _base_do_lado_terra(self) -> str:
        """Endereco do lado terra: o app passa `LECSOR_LADO_TERRA_API` ao subir o servidor local.

        Se o endereco for DESTA maquina (o `ambiente.json` do pacote aponta para o proprio lado terra
        quando o papel e' lado terra), vale vazio: sem isso o servidor encaminhava as proprias telas
        para si mesmo e o `/admin/` respondia 502 (medido 18/11/2026). O `/api/saude` e o `/admin/`
        saem deste mesmo servidor em qualquer caso.

        D8 (23/12/2026): a regra passou a viver em `base_do_lado_terra()` (modulo) porque o boot — fora
        do Handler — precisa da MESMA resposta em `retomar_o_terra_no_boot()`.
        """
        return base_do_lado_terra()

    def _encaminhar(self, metodo: str) -> None:
        import http.client
        base = self._base_do_lado_terra()
        alvo = urlparse(base)
        if not alvo.hostname:
            return self._json(502, {"erro": "esta instalacao nao tem lado terra configurado"})
        corpo = None
        if metodo in ("POST", "PUT", "PATCH"):
            n = int(self.headers.get("Content-Length") or 0)
            corpo = self.rfile.read(n) if n else None
        # `X-LECSOR-Ponte` diz ao lado terra que quem fala e' o servidor local DESTA maquina de captura.
        # Sem compressao no pedido: o corpo da resposta e' repassado byte a byte.
        cab = {"Host": alvo.netloc, "X-LECSOR-Ponte": socket.gethostname(), "Accept-Encoding": "identity"}
        # 073 D5/RN-11 (dono, 22/12/2026): o pedido que NASCEU nesta maquina (loopback) leva a PROVA de que
        # quem fala e' o terra DESTA instalacao — a chave da licenca. O lado terra so' dispensa a sessao com
        # essa prova (`_usuario_da_prova_local`); pedido de outra maquina continua exigindo login.
        if self._local():
            try:
                chave_desta = str((licenca_modulo.ler() or {}).get("chave") or "").strip()
                if chave_desta:
                    cab["X-LECSOR-Terra-Local"] = chave_desta
            except Exception:  # noqa: BLE001
                pass
        for k in ("Cookie", "Authorization", "Content-Type", "Accept", "Range", "User-Agent",
                  "If-None-Match", "If-Modified-Since"):
            v = self.headers.get(k)
            if v:
                cab[k] = v
        if corpo is not None:
            cab["Content-Length"] = str(len(corpo))
        cn = None
        try:
            cn = http.client.HTTPConnection(alvo.hostname, alvo.port or 80, timeout=120)
            cn.request(metodo, self.path, body=corpo, headers=cab)
            r = cn.getresponse()
            devolver = [(k, v) for k, v in r.getheaders()
                        if k.lower() not in ("transfer-encoding", "connection", "keep-alive")]
            juntos, corpo_json = None, b""
            if urlparse(self.path).path == "/api/eu" and r.status == 200:
                # `/api/eu` diz quem sou eu e se a captura e' DESTA maquina: o lado terra ve o IP do
                # PC de captura, nao o loopback — e e' isso que libera os botoes de camera. Aqui o
                # pedido veio pela ponte local, entao a captura e' daqui, por definicao.
                juntos = json.loads(r.read() or b"{}")
                juntos["local"] = True
                corpo_json = json.dumps(juntos, ensure_ascii=False).encode()
                devolver = [(k, v) for k, v in devolver if k.lower() != "content-length"]
                devolver.append(("Content-Length", str(len(corpo_json))))
            self.send_response_only(r.status)
            for k, v in devolver:
                self.send_header(k, v)
            self.end_headers()
            if juntos is not None:
                self.wfile.write(corpo_json)
            else:
                while True:                      # download de video/relatorio nao passa pela memoria
                    pedaco = r.read(65536)
                    if not pedaco:
                        break
                    self.wfile.write(pedaco)
        except Exception as e:
            try:
                self._json(502, {"erro": f"o lado terra nao respondeu ({type(e).__name__}: {e})"})
            except Exception:
                pass
        finally:
            if cn is not None:
                try:
                    cn.close()
                except Exception:
                    pass

    def do_OPTIONS(self) -> None:  # noqa: N802
        """Pre-voo do navegador nas rotas de CAPTURA (e' assim que o Admin fala com esta maquina).

        Entrada/cadastro/licenca NAO entram aqui: sao da MESMA origem que as usa, entao pre-voo nelas
        e' 405 (nao existe origem de fora a autorizar). Ver `eh_rota_de_captura_cors`.
        """
        rota = urlparse(self.path).path
        if not eh_rota_de_captura_cors(rota):
            return self._json(405, {"erro": "metodo nao permitido"})
        cab = self._cors(rota)
        self.send_response(204)
        for k, v in cab.items():
            self.send_header(k, v)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        rota = urlparse(self.path).path
        # A tela do app e' servida AQUI (mesma origem da captura). O que nao e' rota de captura nem a
        # saude local vai para o lado terra — inclusive as paginas, o css e as rotas de cadastro.
        if self._base_do_lado_terra() and rota != "/api/saude" and not eh_rota_de_captura(rota) \
                and not eh_entrega_do_bordo(rota, "GET"):
            return self._encaminhar("GET")
        u = self._sessao()
        if rota == "/favicon.ico":
            return self._json(204, {}, {"Cache-Control": "max-age=86400"})
        if rota == "/api/saude":
            # `anuncio` mostra, sem segredo, se o cadastro desta maquina consegue sair para o lado
            # terra (endereco + token + embarcacao) e o resultado da ultima tentativa por fluxo.
            try:
                import repasse as repasse_modulo
                anuncio = repasse_modulo.estado_do_anuncio()
            except Exception as e:  # noqa: BLE001
                anuncio = {"de_pe": False, "faltando": [f"modulo de repasse indisponivel ({type(e).__name__})"],
                           "tentativas": {}}
            # `supabase` diz, sem segredo, se esta instalacao consegue gravar o cadastro no banco
            # (o dono via a tabela `cameras` da nuvem parada e nada na tela explicava por que).
            try:
                import supabase_escrita
                banco_nuvem = supabase_escrita.diagnostico()
            except Exception as e:  # noqa: BLE001
                banco_nuvem = {"configurado": False, "motivo": f"{type(e).__name__}: {e}"}
            # `versao` (073 D4, dono, 22/12/2026: "nos apps precisa ser identificado sempre qual a versao
            # do app") — a tela do app le daqui e, sem numero, escreve "versao nao informada" (nunca chuta).
            return self._json(200, {"ok": True, "banco": str(BANCO), "python": sys.version.split()[0],
                                    "versao": versao_do_app(),
                                    "anuncio": anuncio, "supabase": banco_nuvem},
                              {"Cache-Control": "no-store"})
        if rota == "/api/publicacao":
            # "por que minha camera nao apareceu no lado terra?": estado do anuncio + o resultado por
            # camera desta maquina, e o botao da tela republica tudo com esta rota (POST).
            import repasse as repasse_modulo
            with conexao() as c:
                cams = [dict(x) for x in c.execute("SELECT * FROM cameras ORDER BY id")]
            estado = repasse_modulo.estado_do_anuncio()
            tentativas = estado.get("tentativas") or {}
            itens = []
            for cam in cams:
                t = tentativas.get(cam["fluxo_id"]) or {}
                itens.append({"id": cam["id"], "fluxo_id": cam["fluxo_id"], "rotulo": cam["rotulo"],
                              "ativo": cam["ativo"], "publicado": bool(t.get("ok")),
                              "motivo": t.get("motivo") or "", "em": t.get("em") or ""})
            if self.command == "POST":
                return self._json(405, {"erro": "use POST em /api/publicacao para republicar"})
            return self._json(200, {"anuncio": estado, "cameras": itens}, {"Cache-Control": "no-store"})
        if rota == "/api/primeiro-acesso":
            # Instalacao nova nasce SEM nenhum usuario: sem esta rota ninguem consegue entrar no PC
            # de captura (foi o "abriu direto, sem login e senha" do cliente).
            with conexao() as c:
                quantos = c.execute("SELECT count(*) FROM usuarios WHERE ativo=1").fetchone()[0]
            try:
                import supabase_auth
                tem_supabase = supabase_auth.configurado()
            except Exception:
                tem_supabase = False
            return self._json(200, {"precisa": quantos == 0, "local": self._local(),
                                    "supabase": tem_supabase, "usuarios": quantos,
                                    "maquina": socket.gethostname()}, {"Cache-Control": "no-store"})
        if rota == "/api/eu":
            if not u:
                return self._json(200, {"autenticado": False, "local": self._local()})
            # "local" diz se quem fala com a API e' da propria maquina de captura: e' isso que
            # libera os botoes de ligar/desligar a CAMERA na tela (a captura so existe onde a
            # camera esta plugada). Cliente remoto nunca recebe esses botoes.
            return self._json(200, {"autenticado": True, "email": u["email"], "nome": u["nome"],
                                    "papel": u["papel"], "local": self._local(),
                                    # O TIPO do cliente na tela (dono, 25/11/2026): a tela do cliente
                                    # mostra "1 embarcacao" / "algumas" / "todas da empresa" / "todas
                                    # as empresas (observador)" em vez de deixar o escopo no escuro.
                                    "escopo": escopo_do_cliente(u),
                                    "cliente_id": u["cliente_id"]})
        if rota == "/api/fluxos":
            return self._json(200, fluxos())
        if rota == "/api/embarcacoes/radar":
            # RADAR por embarcacao (Fase 6): a tela de captura LE o que ficou gravado nesta embarcacao
            # (fonte, modo de imagem, taxa, alvo) e o que pode escolher. Quem captura precisa ler;
            # gravar e' da operacao/administrador.
            if not (self._pode_operar(u) or self._local()
                    or (u and u["papel"] == "tecnico")):
                return self._json(403, {"erro": "so a operacao, o administrador e o tecnico do bordo veem o radar"})
            q = parse_qs(urlparse(self.path).query)
            embarcacao_id = (q.get("embarcacao_id") or [""])[0].strip()
            embarcacoes = []
            try:
                with conexao() as c:
                    embarcacoes = [{"id": r["id"], "nome": r["nome"]} for r in
                                   c.execute("SELECT id, nome FROM embarcacoes ORDER BY nome")]
            except Exception:
                pass
            if not embarcacao_id:
                # 075 F8/RN-41 (dono, 29/12/2026 — "um segundo Radar genérico"): sem o parâmetro, o escopo é
                # o DESTA licença. A "primeira da tabela" (ORDER BY nome) só fica quando não há licença que
                # diga a embarcação — foi ela que desenhou o radar de OUTRA embarcação no aceite da 0.97.0.
                embarcacao_id = _emb_da_licenca_agora()
            if not embarcacao_id and embarcacoes:
                embarcacao_id = embarcacoes[0]["id"]
            return self._json(200, {"radar": self._radar_da_embarcacao(embarcacao_id),
                                    "embarcacoes": embarcacoes,
                                    "modos": list(self.MODOS_DE_RADAR), "taxas": list(self.TAXAS_DE_RADAR),
                                    "alvos": list(self.ALVOS_DE_QUALIDADE)},
                              {"Cache-Control": "no-store"})
        # ---- trecho de 1 minuto: a prova de que a compressao informada e' real (dono, 15/11/2026)
        # O cliente baixa 60 s do video COMO ELE CHEGA aqui (`-c copy`, sem reencodar) e o atestado
        # poe o medido ao lado do declarado pelo PC de captura. Nada de endereco de camera no corpo.
        if rota.startswith("/api/fluxos/") and rota.endswith("/trecho/estado"):
            fluxo = unquote(rota[len("/api/fluxos/"):-len("/trecho/estado")]).strip("/")
            ok, motivo = self._autoriza_fluxo(u, fluxo)
            if not ok:
                return self._json(401 if not u else 403, {"erro": motivo, "fluxo_id": fluxo})
            return self._json(200, trecho_modulo.estado(fluxo), {"Cache-Control": "no-store"})
        if rota.startswith("/api/fluxos/") and rota.endswith("/trecho"):
            fluxo = unquote(rota[len("/api/fluxos/"):-len("/trecho")]).strip("/")
            return self._trecho(fluxo, u)
        if rota.startswith("/api/cameras/") and rota.endswith("/trecho/estado"):
            cam = unquote(rota[len("/api/cameras/"):-len("/trecho/estado")]).strip("/")
            return self._trecho_por_camera(cam, u, somente_estado=True)
        if rota.startswith("/api/cameras/") and rota.endswith("/trecho"):
            cam = unquote(rota[len("/api/cameras/"):-len("/trecho")]).strip("/")
            return self._trecho_por_camera(cam, u)
        if rota.startswith("/api/trechos"):
            return self._trechos(rota, u)
        if rota in ("/api/envio/destino", "/api/envios/destino"):
            # Para onde vao os fluxos DESTA maquina (PC de captura -> lado terra). So operacao ve:
            # e' endereco de servico interno e o navegador do cliente nunca recebe esse dado.
            # sem a excecao de "chamada local": um CLIENTE logado nesta mesma maquina tambem nao
            # pode receber endereco de servico interno (regra fixada pelo dono)
            if not self._pode_operar(u):
                return self._json(403, {"erro": "so operacao e administrador veem o destino do repasse"})
            destino = (os.environ.get("LECSOR_DESTINO_SRT") or "").strip()
            return self._json(200, {"destino": destino, "repassa": bool(destino)},
                              {"Cache-Control": "no-store"})
        if rota in ("/api/ingestoes", "/api/envios"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador enviam video de teste"})
            return self._json(200, {"ingestoes": ing_listar(), "atualizado_em": dt.datetime.now().astimezone().isoformat(timespec="seconds")},
                              {"Cache-Control": "no-store"})
        if rota in ("/api/declarado", "/api/envios/declarado"):
            # O QUADRO do que o PC de captura declara: ultima declaracao de cada fluxo (com hora e
            # idade), ultima medicao de qualidade e a ULTIMA TENTATIVA de anuncio — aceita ou recusada.
            # E' o que responde "o barco esta' falando com terra?" sem precisar de ssh na maquina.
            # SO' operacao/admin, sem a excecao de "chamada local": o corpo traz o IP de quem
            # declarou, e um CLIENTE logado nesta mesma maquina nao pode receber endereco interno
            # (regra fixada pelo dono). O cliente ve o comparativo no comprovante do trecho.
            if not self._pode_operar(u):
                return self._json(403, {"erro": "so operacao e administrador veem o que o bordo declarou"})
            agora_dt = dt.datetime.now().astimezone()

            def _idade_de(quando):
                try:
                    return round((agora_dt - dt.datetime.fromisoformat(str(quando))).total_seconds(), 1)
                except Exception:
                    return None

            def ultima_tentativa(c, fluxo):
                try:
                    r = c.execute("""SELECT em, rota, aceito, motivo, ip FROM anuncios_recebidos
                                     WHERE fluxo_id=? ORDER BY id DESC LIMIT 1""", (fluxo,)).fetchone()
                except sqlite3.Error:
                    return None
                return dict(r) if r else None

            def qual(c, fluxo):
                try:
                    r = c.execute("""SELECT ssim, ajuste, medido_em, compressao_pct, mb_alvo, mb_original
                                     FROM medicoes_qualidade WHERE fluxo_id=? ORDER BY id DESC LIMIT 1""",
                                  (fluxo,)).fetchone()
                except sqlite3.Error:
                    return None
                return dict(r) if r else None

            declarado, sem_declaracao = [], []
            with conexao() as c:
                try:
                    linhas = [dict(r) for r in c.execute("""SELECT fluxo_id, rotulo, estado, tipo, codec,
                                resolucao, fps, bitrate_alvo, bitrate_entrada_kbps, bitrate_saida_kbps,
                                corte_pct, duracao_s, declarado_em, recebido_em, declarado_por
                            FROM ingestoes WHERE declarado_em IS NOT NULL
                            ORDER BY declarado_em DESC LIMIT 50""")]
                except sqlite3.Error:
                    linhas = []
                for l in linhas:
                    q = qual(c, l["fluxo_id"]) or {}
                    l["idade_s"] = _idade_de(l.get("declarado_em"))
                    l["recebido_ha_s"] = _idade_de(l.get("recebido_em"))
                    l["qualidade"] = ({**q, "idade_s": _idade_de(q.get("medido_em"))} if q else None)
                    l["ultima_tentativa"] = ultima_tentativa(c, l["fluxo_id"])
                    declarado.append(l)
                vistos = {l["fluxo_id"] for l in declarado}
                try:
                    fluxos_tentados = [dict(r) for r in c.execute("""SELECT DISTINCT fluxo_id
                                            FROM anuncios_recebidos WHERE fluxo_id IS NOT NULL AND fluxo_id<>''
                                            ORDER BY id DESC LIMIT 50""")]
                except sqlite3.Error:
                    fluxos_tentados = []
                for f in fluxos_tentados:
                    if f["fluxo_id"] in vistos:
                        continue
                    t = ultima_tentativa(c, f["fluxo_id"])
                    sem_declaracao.append({"fluxo_id": f["fluxo_id"], "ultima_tentativa": t,
                                           "qualidade": (qual(c, f["fluxo_id"]) or None)})
            return self._json(200, {"declarado": declarado, "sem_declaracao": sem_declaracao,
                                    "agora": agora_dt.isoformat(timespec="seconds"),
                                    "explica": ("'declarado' e' o que o PC de captura informou do envio; "
                                                "'sem_declaracao' lista quem tentou anunciar e nao tem "
                                                "declaracao gravada (com o motivo da recusa, quando houve)")},
                              {"Cache-Control": "no-store"})
        if rota in ("/api/compressoes", "/api/compressoes/lista"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador veem as compressoes"})
            return self._json(200, {"compressoes": etapas_pipeline.listar_compressoes()},
                              {"Cache-Control": "no-store"})
        if rota in ("/api/comprimidos", "/api/envios/comprimidos"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador veem os arquivos"})
            COMPRIMIDOS.mkdir(parents=True, exist_ok=True)
            itens = []
            for f in sorted(COMPRIMIDOS.glob("*.mp4"), key=lambda x: -x.stat().st_mtime)[:60]:
                itens.append({"nome": f.name, "bytes": f.stat().st_size, "mb": round(f.stat().st_size / 1e6, 2),
                              "modificado": dt.datetime.fromtimestamp(f.stat().st_mtime).astimezone().isoformat(timespec="seconds"),
                              "baixar": f"/api/comprimido/{f.name}"})
            return self._json(200, {"comprimidos": itens}, {"Cache-Control": "no-store"})
        if rota.startswith("/api/comprimido/"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador baixam o arquivo"})
            nome = Path(unquote(rota.split("/api/comprimido/", 1)[1])).name
            return self._enviar_arquivo(COMPRIMIDOS / nome)
        if rota.startswith("/api/etapas/"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador medem as etapas"})
            fluxo = Path(unquote(rota.split("/api/etapas/", 1)[1])).name
            import urllib.parse as _up
            q = parse_qs(urlparse(self.path).query)
            rel = {"envio": etapas_pipeline.envio(fluxo)}
            if (q.get("descompressao") or ["0"])[0] in ("1", "sim", "true"):
                rel["descompressao"] = etapas_pipeline.descompressao(fluxo)
            return self._json(200, rel, {"Cache-Control": "no-store"})
        if rota in ("/api/trilha", "/api/trilha/alertas", "/api/trilha/integridade"):
            # TRILHA DE AUDITORIA (feature 067, Fase 9): a visao e os alertas que o /admin mostra.
            # Leitura para quem entrou (ou para a propria maquina); a "Cache-Control: no-store" e'
            # de proposito — o painel de alertas nao pode servir numero velho.
            if not (u or self._local()):
                return self._json(401, {"erro": "entre no sistema"})
            if not trilha_disponivel():
                return self._json(503, {"erro": "trilha de auditoria indisponivel nesta instalacao"})
            q = parse_qs(urlparse(self.path).query)
            if rota == "/api/trilha/alertas":
                try:
                    segundos = int((q.get("lacuna_segundos") or [str(trilha_modulo.LACUNA_PADRAO_SEGUNDOS)])[0])
                except ValueError:
                    segundos = trilha_modulo.LACUNA_PADRAO_SEGUNDOS
                return self._json(200, trilha_alertas(segundos), {"Cache-Control": "no-store"})
            if rota == "/api/trilha/integridade":
                return self._json(200, trilha_integridade(), {"Cache-Control": "no-store"})
            try:
                limite = int((q.get("limite") or ["300"])[0])
            except ValueError:
                limite = 300
            return self._json(200, trilha_eventos(
                embarcacao=(q.get("embarcacao") or [""])[0], empresa=(q.get("empresa") or [""])[0],
                camera=(q.get("camera") or [""])[0], tipo=(q.get("tipo") or [""])[0],
                limite=limite), {"Cache-Control": "no-store"})
        if rota == "/api/resumo":
            if not (u or self._local()):
                return self._json(401, {"erro": "entre no sistema"})
            return self._json(200, ler_tudo())
        if rota in ("/api/fases", "/api/medicoes", "/api/inventario", "/api/evidencias", "/api/documentos",
                    "/api/decisoes", "/api/auditoria"):
            if not (u or self._local()):
                return self._json(401, {"erro": "entre no sistema"})
            return self._json(200, {rota.split("/")[-1]: ler_tudo()[rota.split("/")[-1]]})
        if rota == "/api/embarcacoes":
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            with conexao() as c:
                if u["papel"] in PAPEIS_VE_TUDO:
                    linhas = c.execute("SELECT * FROM embarcacoes ORDER BY nome").fetchall()
                else:
                    # escopo do cliente (19/11/2026): vinculo explicito = so' as concedidas; sem
                    # vinculo = todas as da propria empresa (o que ja' existia).
                    concedidas = [r["embarcacao_id"] for r in c.execute(
                        "SELECT embarcacao_id FROM usuario_embarcacoes WHERE usuario_id=?", (u["id"],)).fetchall()]
                    if concedidas:
                        marcas = ",".join("?" * len(concedidas))
                        linhas = c.execute(f"SELECT * FROM embarcacoes WHERE id IN ({marcas}) ORDER BY nome",
                                           concedidas).fetchall()
                    else:
                        linhas = c.execute("SELECT * FROM embarcacoes WHERE cliente_id=? ORDER BY nome",
                                           (u["cliente_id"],)).fetchall()
            return self._json(200, {"embarcacoes": [sem_blob(x) for x in linhas]})
        if rota == "/licenca":
            return self._pagina_da_licenca()
        if rota == "/api/licenca":
            return self._estado_da_licenca()
        if rota == "/bordo":
            return self._pagina_do_bordo()
        if rota == "/terra":
            # O FRONT PROPRIO DO TERRA (073 D7, dono, 22/12/2026): a tela inicial do papel terra,
            # servida por ESTE servidor na propria maquina. Nao e' o /admin: o /admin continua sendo
            # o painel de operacao (quem ve' a frota inteira), e esta tela prova UMA coisa — que este
            # terra e' o terra daquela embarcacao e que ele esta' falando com o bordo dela.
            return self._pagina_do_terra()
        if rota == "/terra/dados":
            return self._dados_do_terra()
        if rota == "/api/bordo/serie":
            # A SERIE da saude — o que o dashboard de verdade desenha (dono, 24/11/2026: "preciso de um
            # dashboard real no pc de captura ... so' tem um monte de cards"). Duas origens, na ordem:
            #  1) o ANEL LOCAL desta maquina (`saude/historico-da-saude.jsonl`), que e' o do proprio PC
            #     de captura — quem mede e' ele;
            #  2) `?embarcacao=<id>`: a serie que o lado terra guardou (para o `/bordo` aberto NO TERRA),
            #     lida do banco. Sem nenhuma das duas, devolve `pontos: []` — a tela diz "sem serie",
            #     nunca inventa curva.
            q = parse_qs(urlparse(self.path).query)
            try:
                limite = max(2, min(2880, int((q.get("pontos", ["720"])[0] or "720"))))
            except Exception:  # noqa: BLE001
                limite = 720
            pontos, origem = [], ""
            try:
                import saude_do_bordo
                pontos = saude_do_bordo.historico(limite)
                origem = "anel local" if pontos else ""
            except Exception as e:  # noqa: BLE001
                pontos, origem = [], f"anel local indisponivel ({type(e).__name__})"
            emb = (q.get("embarcacao", [""])[0] or "").strip()
            if not pontos and emb:
                try:
                    with conexao() as c:
                        linhas = c.execute(
                            """SELECT recebido_em,retrato FROM saude_bordo WHERE embarcacao_id=?
                               ORDER BY recebido_em DESC LIMIT ?""", (emb, limite)).fetchall()
                    import saude_do_bordo
                    for linha in reversed(linhas):
                        try:
                            r = json.loads(linha["retrato"] or "{}")
                        except Exception:  # noqa: BLE001
                            continue
                        p = saude_do_bordo.ponto_do_retrato(r)
                        p["t"] = p.get("t") or linha["recebido_em"]
                        pontos.append(p)
                    if pontos:
                        origem = "serie do lado terra"
                except Exception as e:  # noqa: BLE001
                    origem = f"serie do lado terra indisponivel ({type(e).__name__})"
            # POR QUE NAO HA SERIE (dono, 26/11/2026): "não está exibindo as informações de cpu, memória e
            # rede" — a maquina estava sem medicao e a tela abria em "—", sem dizer o motivo. Agora a rota
            # conta o motivo MEDIDO e a tela escreve ele (a tela continua sem inventar curva).
            motivo = ""
            if not pontos:
                if origem and "indisponivel" in origem:
                    motivo = origem
                else:
                    try:
                        import saude_do_bordo
                        nao = dict((saude_do_bordo.retrato() or {}).get("nao_medido") or {})
                    except Exception as e:  # noqa: BLE001
                        nao = {"leitura": f"{type(e).__name__}: {e}"}
                    if nao:
                        motivo = ("esta maquina nao conseguiu medir: "
                                  + "; ".join(f"{k}: {v}" for k, v in sorted(nao.items())))
                    else:
                        motivo = ("o anel local desta maquina ainda nao tem ponto nenhum de saude — um "
                                  "ponto a cada 60 s (a primeira curva aparece na primeira hora)")
            return self._json(200, {"ok": True, "pontos": pontos, "limite": limite, "motivo": motivo,
                                    "origem": origem, "embarcacao_id": emb},
                              {"Cache-Control": "no-store"})
        if rota == "/api/bordo":
            return self._estado_do_bordo()
        if rota == "/api/licencas":
            # PAINEL DO ADMIN (dono, 19/11/2026): gerar, ver/copiar a chave inteira, ver o uso e
            # revogar. Cliente e observador nao entram aqui.
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(403, {"erro": "esta lista e' do admin"})
            return self._json(200, {"licencas": self._licencas_do_painel()},
                              {"Cache-Control": "no-store"})
        if rota == "/api/transmissao/pedidos":
            # A OPERACAO ve os pedidos ABERTOS de todas as embarcacoes e cancela o que quiser (plano,
            # Fase 2 P1: "a operacao ve e pode cancelar o pedido"). O cliente nunca ve esta lista.
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            if u["papel"] not in PAPEL_ADMIN:
                return self._json(403, {"erro": "esta lista e' da operacao"})
            with conexao() as c:
                abertas = [self._json_transmissao(dict(x)) for x in c.execute(
                    """SELECT * FROM transmissoes WHERE estado IN ('pedida','no_ar')
                       ORDER BY criada_em""").fetchall()]
                nomes_emb = {r["id"]: r["nome"] for r in c.execute("SELECT id,nome FROM embarcacoes")}
                nomes_cam = {r["id"]: r["rotulo"] for r in c.execute("SELECT id,rotulo FROM cameras")}
            for a in abertas:
                a["embarcacao_nome"] = nomes_emb.get(a["embarcacao_id"], a["embarcacao_id"])
                a["camera_rotulo"] = nomes_cam.get(a["camera_id"], a["camera_id"])
            return self._json(200, {"agora": em_iso(), "tempos": list(TEMPOS_DE_TRANSMISSAO),
                                    "teto_do_produto_s": tempo_maximo_do_produto(),
                                    "prazo_para_baixar_min": int(minutos_para_baixar()),
                                    "pedidos": abertas,
                                    "gravacoes": gravacoes_recentes()}, {"Cache-Control": "no-store"})
        if rota == "/api/transmissao/minhas":
            # AS MINHAS SESSOES EM TODO O ESCOPO (rodada 043, dono 09/12/2026: "preciso de um botao no app
            # do cliente 'Transmissoes ao vivo' para ligar todas as camaras de uma vez, para nao precisar
            # ligar cada uma individualmente").
            #
            # O botao abre a CARTEIRA INTEIRA do cliente — o de uma embarcacao, o de varias, o de todas as
            # de uma empresa (os tipos de `escopo_do_cliente`). Sessao viva = batimento de 60 s; e o
            # batimento da tela so' cobria a embarcacao do SELETOR, entao as sessoes abertas nas OUTRAS
            # embarcacoes morriam sozinhas. Aqui o servidor devolve TUDO que ainda e' meu e continua
            # visivel (a MESMA peneira de `pode_ver_camera` da grade): a tela bate ponto em todas e o
            # "Desligar todas" sabe exatamente o que encerrar. Nada de IP, senha ou camera de outra empresa.
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            with conexao() as c:
                linhas = c.execute(
                    "SELECT id, camera_id, embarcacao_id, estado FROM transmissoes "
                    "WHERE usuario_email=? AND estado IN ('pedida','no_ar') ORDER BY criada_em",
                    (u["email"],)).fetchall()
                minhas = []
                for t in linhas:
                    cam = c.execute("SELECT * FROM cameras WHERE id=?", (t["camera_id"],)).fetchone()
                    if cam is not None and pode_ver_camera(u, cam):
                        minhas.append({"id": t["id"], "camera_id": t["camera_id"],
                                       "embarcacao_id": t["embarcacao_id"], "estado": t["estado"]})
            return self._json(200, {"minhas": minhas}, {"Cache-Control": "no-store"})
        if rota == "/api/transmissao":
            # A TELA DO CLIENTE: o que esta' no ar, o historico e o tempo configurado. O cliente so'
            # alcanca embarcacao da propria empresa; operacao/admin acompanham qualquer uma.
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            # O SELETOR DE EMBARCACOES (rodada 045): `embarcacao=a,b,c` devolve a UNIAO das sessoes das
            # embarcacoes MARCADAS (o cliente que ve varias: "selecionar uma, mais de uma ou todas");
            # `*` = todas as que este usuario pode ver. Sem o parametro segue a regra de sempre (422).
            bruto = (parse_qs(urlparse(self.path).query).get("embarcacao", [""])[0] or "").strip()
            if not bruto:
                return self._json(422, {"erro": "informe a embarcacao"})
            ids = embarcacoes_do_parametro(parse_qs(urlparse(self.path).query))
            if ids is None:
                with conexao() as c:
                    todos = [r["id"] for r in c.execute("SELECT id FROM embarcacoes").fetchall()]
                ids = [e for e in todos if pode_ver_embarcacao(u, e)]
                if not ids:
                    return self._json(422, {"erro": "sem embarcacao visivel"})
            for e in ids:
                if u["papel"] not in PAPEL_ADMIN and not self._embarcacao_do_cliente(u, e):
                    return self._json(403, {"erro": "esta embarcacao nao e' da sua empresa"})
            marcas = ",".join("?" * len(ids))
            # avisou o cliente? registra UMA vez por gravacao (gravacao_avisada na auditoria)
            if u["papel"] == "cliente":
                try:
                    marcar_gravacoes_avisadas(u["email"], self.client_address[0])
                except Exception:
                    pass
            with conexao() as c:
                # as abertas passam pelo mesmo enfeite do historico: a tela precisa do estado da
                # gravacao (e do tempo restante) tambem nas transmissoes que estao' no ar
                abertas = [self._json_transmissao(dict(x)) for x in c.execute(
                    f"""SELECT * FROM transmissoes WHERE embarcacao_id IN ({marcas})
                       AND estado IN ('pedida','no_ar') ORDER BY criada_em""", ids).fetchall()]
                hist = [dict(x) for x in c.execute(
                    f"""SELECT * FROM transmissoes WHERE embarcacao_id IN ({marcas})
                       ORDER BY criada_em DESC LIMIT 100""", ids).fetchall()]
            teto = tempo_maximo_do_produto()
            oferecidos = [t for t in TEMPOS_DE_TRANSMISSAO if not teto or t <= teto] or [TEMPO_MAXIMO_PADRAO]
            # O tempo NAO e' mais da embarcacao: e' por CAMERA (dono, 09/12/2026 — "isso precisa ser
            # definido por camera, nao por embarcacao e nem por empresa"). O numero que sobra aqui (a
            # embarcacao inteira nao tem um so') e' o teto do PRODUTO — 0 = sem limite. A tela le o
            # tempo de cada sessao pelo `termina_em` dela. Ver `duracao_da_transmissao`.
            meu_tempo, _ = duracao_da_transmissao(ids[0], "", u["id"], None)
            return self._json(200, {"agora": em_iso(), "embarcacao_id": ids[0], "embarcacoes": ids,
                                    "tempos": oferecidos,
                                    "tempo_maximo_s": meu_tempo,
                                    "teto_do_produto_s": teto,
                                    "aviso_segundos": AVISO_SEGUNDOS,
                                    "janela_sem_tela": SEGUNDOS_SEM_BATIMENTO,
                                    "papel": u["papel"],
                                    # o CLIENTE recebe o AVISO (o que ele pode baixar, so' o dele); a
                                    # operacao recebe a TRILHA (o que foi gravado na embarcacao, com o
                                    # tamanho e quando cada arquivo saiu) — nunca o arquivo alheio.
                                    ("gravacoes_prontas" if u["papel"] == "cliente" else "gravacoes"):
                                        (gravacoes_prontas_do_cliente(
                                            u["email"], ids[0] if len(ids) == 1 else "")
                                         if u["papel"] == "cliente"
                                         else [g for e in ids for g in gravacoes_da_embarcacao(e)]),
                                    "abertas": abertas,
                                    "historico": [self._json_transmissao(t) for t in hist]},
                              {"Cache-Control": "no-store"})
        if rota.startswith("/api/gravacoes/"):
            # Baixar a gravacao (GET — fica no do_GET): so' quem ve a sessao (o dono dela ou a operacao).
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            tid = rota[len("/api/gravacoes/"):].strip("/")
            t, erro, codigo = self._transmissao_da_tela(tid, u)
            if codigo:
                return self._json(codigo, {"erro": erro})
            caminho = gravacao_modulo.arquivo(tid)
            if not caminho.exists():
                return self._json(404, {"erro": "esta transmissao nao tem gravacao"})
            auditar(u, "gravacao_baixada", f"{t['camera_id']}", self.client_address[0])
            # o arquivo NAO pode ser apagado no meio do download (o cliente pode sair da tela no meio
            # dele): fica marcado enquanto o download rola, e o apagamento espera terminar.
            gravacao_modulo.abrir_para_baixar(tid)
            try:
                with conexao() as c:
                    _bGrBaixada = ponte_trilha.antes_de(c, 'gravacoes', 'transmissao_id=?', (tid,))
                    c.execute("""UPDATE gravacoes SET baixada_em=? WHERE transmissao_id=?
                                 AND baixada_em=''""", (em_iso(), tid))
                    ponte_trilha.depois_de(c, _bGrBaixada)
                return self._enviar_arquivo(caminho, baixar=True)
            finally:
                gravacao_modulo.fechar_para_baixar(tid)
        if rota == "/api/ordens":
            # O AGENTE DO BORDO pergunta o que fazer e obedece direto (nao ha tecnico confirmando).
            # Autorizado pelo token de ingestao. Segura a resposta ate' `espera` segundos quando nao
            # ha' nada — e' assim que a ordem do cliente chega ao bordo sem o bordo abrir porta.
            if not self._token_do_bordo():
                return self._json(401, {"erro": "token de ingestao invalido"})
            q = parse_qs(urlparse(self.path).query)
            emb = (q.get("embarcacao_id", [""])[0] or os.environ.get("LECSOR_EMBARCACAO_BORDO") or "").strip()
            if not emb:
                return self._json(422, {"erro": "informe a embarcacao"})
            try:
                espera = float(q.get("espera", ["20"])[0] or 20)
            except Exception:
                espera = 20.0
            fim = time.time() + min(30.0, max(0.0, espera))
            linhas = []
            while True:
                with conexao() as c:
                    linhas = [dict(x) for x in c.execute(
                        """SELECT * FROM ordens_do_bordo WHERE embarcacao_id=? AND estado='pedido'
                           ORDER BY seq""", (emb,)).fetchall()]
                    if linhas:
                        _bOrAgente = ponte_trilha.linhas(
                            c, 'ordens_do_bordo',
                            "embarcacao_id=? AND estado='pedido'", (emb,))
                        c.executemany("UPDATE ordens_do_bordo SET estado='entregue', entregue_em=? WHERE id=?",
                                      [(em_iso(), l["id"]) for l in linhas])
                        ponte_trilha.depois_de_todas(c, _bOrAgente)
                if linhas or time.time() >= fim:
                    break
                time.sleep(0.4)
            return self._json(200, {"embarcacao_id": emb, "recebidas": len(linhas),
                                    "seq": max([l["seq"] for l in linhas], default=0),
                                    "ordens": [{"id": l["id"], "seq": l["seq"], "camera_id": l["camera_id"],
                                                "fluxo_id": l["fluxo_id"], "acao": l["acao"],
                                                "transmissao_id": l["transmissao_id"],
                                                "motivo": l["motivo"]} for l in linhas]},
                              {"Cache-Control": "no-store"})
        if rota == "/api/estado-desejado":
            if os.environ.get("LECSOR_SEM_FLAG") == "1":
                # lado terra ANTIGO: nao existe a flag (o agente do bordo cai na fila de ordens)
                return self._json(404, {"erro": "esta versao do lado terra nao tem a flag de estado"})
            # A FLAG (dono, 19/11/2026): o bordo NAO recebe conexao nenhuma — ele OLHA para terra e,
            # quando a flag muda, inicia ou para a transmissao. Responde na hora (o bordo compara com o
            # que ele tem no ar e so' age na diferenca); quem sustenta o "ligar" e' a sessao do cliente.
            if not self._token_do_bordo():
                return self._json(401, {"erro": "token de ingestao invalido"})
            q = parse_qs(urlparse(self.path).query)
            emb = (q.get("embarcacao_id", [""])[0] or os.environ.get("LECSOR_EMBARCACAO_BORDO") or "").strip()
            if not emb:
                return self._json(422, {"erro": "informe a embarcacao"})
            try:
                cams = _desejo_das_cameras(emb)
                pedidos = pedidos_de_hd(emb)
            except Exception as e:  # noqa: BLE001
                return self._json(500, {"erro": f"nao consegui calcular o desejo ({type(e).__name__}: {e})"})
            # A LEITURA DA FLAG E' A ENTREGA (dono, 30/11/2026): a fila de ordens nao pode ficar orfa so'
            # porque o bordo usa o canal novo — e o vigia do "sem resposta" nao pode julgar por uma ordem
            # que o bordo nunca foi perguntar. Ver `marcar_ordens_entregues_pela_flag`.
            try:
                entregues = marcar_ordens_entregues_pela_flag(emb)
            except Exception as e:  # noqa: BLE001 — a flag nao pode parar por causa da fila
                entregues = 0
                print(f"[api] aviso: nao marquei as ordens entregues pela flag ({type(e).__name__}: {e})",
                      flush=True)
            return self._json(200, {"embarcacao_id": emb, "agora": em_iso(), "cameras": cams,
                                    "pedidos": pedidos, "ordens_entregues": entregues},
                              {"Cache-Control": "no-store"})
        if rota == "/api/config-desejada":
            # A CONFIGURACAO que terra publicou (0.8.0): o bordo olha aqui, aplica SO' a diferenca e
            # confirma em /api/config-aplicada. Mesmo desenho da flag — o bordo nao recebe conexao.
            if os.environ.get("LECSOR_SEM_CONFIG") == "1":
                return self._json(404, {"erro": "esta versao do lado terra nao publica configuracao"})
            if not self._token_do_bordo():
                return self._json(401, {"erro": "token de ingestao invalido"})
            q = parse_qs(urlparse(self.path).query)
            emb = (q.get("embarcacao_id", [""])[0] or os.environ.get("LECSOR_EMBARCACAO_BORDO") or "").strip()
            if not emb:
                return self._json(422, {"erro": "informe a embarcacao"})
            try:
                return self._json(200, dict(config_publicada(emb), agora=em_iso()),
                                  {"Cache-Control": "no-store"})
            except Exception as e:  # noqa: BLE001
                return self._json(500, {"erro": f"nao consegui ler a configuracao ({type(e).__name__}: {e})"})
        if rota == "/api/saude-do-bordo":
            # A LEITURA da saude do bordo (o bordo so' ESCREVE, no ramo de escrita). Quem ve' e' a operacao;
            # `_local()` NAO entra: aqui nao ha' bordo pedindo, e' dado de operacao.
            # Duas portas, de proposito: a operacao (admin) ve' pelo painel; e o PROPRIO computador de
            # captura le' a sua saude pela rota local (o app a bordo se mostra). Cliente nao entra por
            # nenhuma delas.
            if u is None and not self._local():
                return self._json(401, {"erro": "entre para ver a saude do bordo"})
            if u is not None and not self._pode_operar(u):
                return self._json(403, {"erro": "so a operacao e o administrador veem a saude do bordo"})
            q = parse_qs(urlparse(self.path).query)
            emb = (q.get("embarcacao_id", [""])[0] or "").strip()
            if emb:
                # D12/RN-28: junto com o retrato da embarcacao vao os EQUIPAMENTOS (cada um com estado,
                # ultimo sinal e versao) e o RESUMO — e' o que a tela do terra mostra.
                corpo = saude_de(emb)
                eqs = equipamentos_da_embarcacao(emb)
                corpo["embarcacao_uid"] = eqs.get("uid") or ""
                corpo["equipamentos"] = eqs.get("equipamentos") or []
                corpo["resumo"] = eqs.get("resumo") or {}
                # D15/RN-39: a tela do terra nomeia a entrega que CHEGOU e foi recusada (embarcação
                # apresentada x a da licença) em vez de só dizer "nenhuma entrega chegou".
                corpo["recusas"] = ultima_recusa_de_entrega()
                corpo["embarcacao_da_licenca"] = _emb_da_licenca_agora()
                return self._json(200, corpo, {"Cache-Control": "no-store"})
            # D10/RN-26 (dono, 23/12/2026): a FONTE do sinal e' a ENTREGA. A lista sai da tabela
            # `embarcacoes` MAIS as embarcacoes que ENTREGARAM (`saude_bordo`). Medido no Servidor 2: a
            # instalacao do terra nao carrega o `embarcacao_id` na licenca, a arvore do painel desta
            # maquina sai vazia — e o front (`/terra/dados`) ficava em "nunca_visto"/"sem_sinal" com o
            # bordo ENTREGANDO (200, linha em `saude_bordo`). O `atual` do topo e' o retrato mais recente
            # que CHEGOU nesta instalacao e `embarcacao_id` diz de quem ele e': e' isto que o front le'.
            with conexao() as c:
                embs = [dict(x) for x in c.execute("SELECT id,nome FROM embarcacoes ORDER BY nome").fetchall()]
                entregaram = [dict(x) for x in c.execute(
                    "SELECT embarcacao_id AS id, MAX(recebido_em) AS em FROM saude_bordo"
                    " WHERE embarcacao_id<>'' GROUP BY embarcacao_id ORDER BY em DESC").fetchall()]
            vistos = {e["id"] for e in embs}
            for t in entregaram:
                if t["id"] not in vistos:
                    embs.append({"id": t["id"], "nome": ""})
                    vistos.add(t["id"])
            corpo = {"embarcacoes": [dict(saude_de(e["id"], pontos=1), nome=e["nome"]) for e in embs]}
            if entregaram:
                recente = entregaram[0]["id"]              # ordenado por `recebido_em` DESC
                corpo["embarcacao_id"] = recente           # quem entregou por ultimo nesta instalacao
                _melhor = ""
                for _t in entregaram:                      # o ULTIMO sinal entre TODOS os equipamentos
                    if _t["em"] and _t["em"] > _melhor:
                        _melhor, corpo["embarcacao_uid"] = _t["em"], (uid_da_embarcacao(_t["id"]) or "")
                _eqs = equipamentos_da_embarcacao(recente)
                corpo["equipamentos"] = _eqs.get("equipamentos") or []
                corpo["resumo"] = _eqs.get("resumo") or {}
                _todos = []
                for _t in entregaram:
                    _todos += (equipamentos_da_embarcacao(_t["id"]).get("equipamentos") or [])
                if len({x.get("uid") for x in _todos}) > 1:
                    # mais de um equipamento entregando aqui: a lista de equipamentos e' a de TODOS
                    corpo["equipamentos"] = sorted(_todos, key=lambda x: str(x.get("ultimo_sinal") or ""),
                                                   reverse=True)
                    corpo["resumo"] = {"equipamentos": len(corpo["equipamentos"]),
                                       "conectados": sum(1 for x in _todos if x.get("estado") == "conectado"),
                                       "mudos": sum(1 for x in _todos if x.get("estado") == "sem_sinal"),
                                       "nunca_vistos": sum(1 for x in _todos if x.get("estado") == "nunca_visto"),
                                       "pior": (_eqs.get("resumo") or {}).get("pior", "ok"),
                                       "ultimo_sinal": _melhor}
                corpo["atual"] = saude_de(recente, pontos=1).get("atual") or {}
            # D15/RN-39: a entrega recusada (401) é NOMEADA na tela — "a entrega chegou e foi recusada",
            # não "nenhuma entrega chegou".
            corpo["recusas"] = ultima_recusa_de_entrega()
            corpo["embarcacao_da_licenca"] = _emb_da_licenca_agora()
            return self._json(200, corpo, {"Cache-Control": "no-store"})
        if rota == "/api/config":
            # A tela do admin publica e ve a configuracao (desejada x aplicada) por embarcacao.
            q = parse_qs(urlparse(self.path).query)
            emb = (q.get("embarcacao_id", [""])[0] or "").strip()
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador veem a configuracao"})
            if not emb:
                return self._json(422, {"erro": "informe a embarcacao"})
            return self._json(200, config_publicada(emb), {"Cache-Control": "no-store"})
        if rota == "/api/hd/catalogo":
            # O catalogo do HD do radar: o bordo publica o que existe; a tela pesquisa por data e hora.
            cam_id = (parse_qs(urlparse(self.path).query).get("camera_id", [""])[0] or "").strip()
            if cam_id:
                with conexao() as c:
                    cam = c.execute("SELECT * FROM cameras WHERE id=?", (cam_id,)).fetchone()
                if not pode_ver_camera(u, cam):
                    return self._json(403, {"erro": "esta camera nao e' da sua empresa"})
                if not u and not self._local():
                    return self._json(401, {"erro": "entre no sistema"})
                return self._json(200, catalogo_do_hd(cam["embarcacao_id"], cam_id, usuario=u),
                                  {"Cache-Control": "no-store"})
            if u and u["papel"] == PAPEL_OBSERVADOR:
                # Tipo 4 (Petrobras — plano de 19/11/2026, Fase 4): o HD do radar de TODAS as
                # embarcacoes de TODAS as empresas, com o nome de cada uma (a tela lista embarcacao a
                # embarcacao). E' o unico conteudo que este papel enxerga.
                #
                # RODADA 054 (dono, 10/12/2026: "a tela de gravacoes do observador esta igual ao do
                # cliente normal, como o observador vai selecionar qual dos radares de qual embarcacao
                # ele quer visualizar/gravar a linha do tempo?"). A tela dele ganhou a ARVORE no menu
                # (empresa > embarcacao, ideia do proprio dono) e esta rota passa a:
                #   (a) dizer a EMPRESA de cada embarcacao — a arvore e' por empresa, e o dado nao
                #       existia nesta resposta (so' id e nome);
                #   (b) dizer o que cada embarcacao TEM publicado (`catalogos`/`tipos`) — a arvore
                #       marca a embarcacao sem HD em vez de levar o observador a uma tela em branco;
                #   (c) honrar `embarcacao=`, a MESMA regra de escopo do Radar ao vivo
                #       (`embarcacoes_do_parametro`): escolhida a embarcacao, a linha do tempo passa a
                #       ser SO' a dela. Antes os radares de barcos DIFERENTES eram costurados numa
                #       faixa so' e a tela ainda dizia "costurados sem emenda" — medido na sonda
                #       `scratch/mede-053b-gravacoes.py` (9 blocos de 3 embarcacoes numa faixa unica).
                pedido_emb = (parse_qs(urlparse(self.path).query).get("embarcacao", [""])[0] or "").strip()
                quer = [x.strip() for x in pedido_emb.split(",") if x.strip()] if pedido_emb else []
                with conexao() as c:
                    embs = [dict(x) for x in c.execute(
                        "SELECT e.id, e.nome, COALESCE(e.cliente_id,'') AS cliente_id, "
                        "COALESCE(cl.nome,'') AS empresa_nome "
                        "FROM embarcacoes e LEFT JOIN clientes cl ON cl.id = e.cliente_id "
                        "ORDER BY cl.nome, e.nome").fetchall()]
                # O CATALOGO DO OBSERVADOR PASSA PELO TIPO DA CAMERA (dono, 10/12/2026): a camera comum
                # (a "cam1" que o cliente tambem grava) NAO entra — nem na contagem da arvore, nem na
                # faixa, nem no seletor de camera. Ele ve' o radar de oleo e a FLIR, e nada mais.
                por_embarcacao = {e["id"]: catalogo_do_observador(e["id"], usuario=u) for e in embs}
                for e in embs:
                    r = por_embarcacao[e["id"]]
                    e["catalogos"] = len(r["catalogos"])
                    e["tipos"] = sorted({str((cat.get("resumo") or {}).get("camera") or "")
                                         for cat in r["catalogos"]} - {""})
                escolhidas = [e for e in embs if not quer or e["id"] in quer]
                junto = {"embarcacao_id": pedido_emb if len(quer) == 1 else "",
                         "embarcacao_pedida": pedido_emb, "embarcacoes": embs,
                         "catalogos": [], "pedidos": []}
                for e in escolhidas:
                    r = por_embarcacao[e["id"]]
                    for cat in r["catalogos"]:
                        cat["embarcacao_nome"] = e["nome"]
                        cat["empresa_nome"] = e["empresa_nome"]
                    junto["catalogos"] += r["catalogos"]
                    junto["pedidos"] += r["pedidos"]
                return self._json(200, junto, {"Cache-Control": "no-store"})
            if u and u["papel"] == "cliente":
                # O CLIENTE acessa as imagens da embarcacao dele (dono, 19/11/2026) — pela REGRA UNICA
                # de `pode_ver_embarcacao`: com vinculo, exatamente as concedidas (tipos 1 e 2); sem
                # vinculo nenhum, todas as da propria empresa (tipo 3). Antes esta rota filtrava so'
                # pelo `cliente_id`: um usuario de UMA embarcacao via o HD das outras da mesma empresa
                # (achado da prova dos 4 tipos de cliente, 0.24.0).
                # RODADA 054: o cliente com MAIS DE UMA embarcacao tinha o MESMO defeito do observador
                # (a linha do tempo juntava os barcos numa faixa so'). A tela dele manda o que esta'
                # marcado no seletor do cabecalho (`embarcacao=a,b`); sem o parametro, o escopo inteiro,
                # como sempre. E' a mesma regra do Radar ao vivo — uma fonte so' de escopo.
                pedido_emb = (parse_qs(urlparse(self.path).query).get("embarcacao", [""])[0] or "").strip()
                quer = [x.strip() for x in pedido_emb.split(",") if x.strip()] if pedido_emb else []
                with conexao() as c:
                    embs = [dict(x) for x in c.execute(
                        "SELECT e.id, e.nome, COALESCE(cl.nome,'') AS empresa_nome "
                        "FROM embarcacoes e LEFT JOIN clientes cl ON cl.id = e.cliente_id "
                        "ORDER BY cl.nome, e.nome").fetchall()]
                embs = [e for e in embs if pode_ver_embarcacao(u, e["id"]) and (not quer or e["id"] in quer)]
                junto = {"embarcacao_id": u["cliente_id"], "embarcacao_pedida": pedido_emb,
                         "embarcacoes": embs, "catalogos": [], "pedidos": []}
                for e in embs:
                    r = catalogo_do_hd(e["id"], usuario=u)
                    for cat in r["catalogos"]:
                        cat["embarcacao_nome"] = e["nome"]
                        cat["empresa_nome"] = e["empresa_nome"]
                    junto["catalogos"] += r["catalogos"]
                    junto["pedidos"] += r["pedidos"]
                return self._json(200, junto, {"Cache-Control": "no-store"})
            if not (self._pode_operar(u) or self._local()):
                return self._json(401, {"erro": "entre no sistema"})
            emb2 = (parse_qs(urlparse(self.path).query).get("embarcacao_id", [""])[0] or "").strip()
            if not emb2:
                return self._json(422, {"erro": "informe a camera ou a embarcacao"})
            return self._json(200, catalogo_do_hd(emb2, usuario=u), {"Cache-Control": "no-store"})
        if rota == "/api/hd/baixar":
            # O cliente baixa o trecho que ELE pediu (ou a operacao/admin). O arquivo veio do bordo.
            qq = parse_qs(urlparse(self.path).query)
            pid = (qq.get("id", [""])[0] or "").strip()
            if not u or not pid:
                return self._json(401, {"erro": "entre no sistema e informe o trecho"})
            with conexao() as c:
                p = c.execute("SELECT * FROM hd_pedidos WHERE id=?", (pid,)).fetchone()
            if not p or p["estado"] != "enviado" or not p["trecho"]:
                return self._json(404, {"erro": "trecho nao esta' pronto em terra"})
            if not pode_ver_trecho(u, p):
                return self._json(403, {"erro": "este trecho nao e' seu"})
            # QUEM BAIXOU (Q2 da 069, dono, 18/12/2026: "baixar puxa se faltar e REGISTRA quem baixou").
            # Baixar NAO apaga nem encurta a guarda (Q3): quem guarda o fato e' a auditoria.
            auditar(u, "trecho_do_hd_baixado", f"{p['id']} {p['trecho']} ({p['camera_id']})",
                    getattr(self, "client_address", ("",))[0])
            return self._enviar_arquivo(hd_dir() / p["trecho"], baixar=True)
        if rota == "/api/hd/intervalo":
            # O INTERVALO CONTINUO (dono, 30/11/2026: "nao quero por blocos, preciso que seja continuo").
            # O GET ENTREGA O ARQUIVO JUNTADO (feature 024, 04/12/2026). Este ramo vivia DENTRO do `do_POST`
            # (o `if self.command == "GET"` de la' era codigo MORTO — `do_POST` nunca ve GET), entao todo GET
            # caia no servidor de arquivos estaticos e devolvia a pagina crua "404 File not found" (defeito
            # medido e reproduzido pelo dono, 04/12/2026: "quando clico em baixar o arquivo, abre uma pagina
            # de erro"). A rota do GET mora aqui, com a MESMA checagem de login e de permissao da camera.
            qq = parse_qs(urlparse(self.path).query)
            chave = (qq.get("chave", [""])[0] or "").strip()
            cam_id = (qq.get("camera_id", [""])[0] or "").strip()
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            with conexao() as c:
                cam = c.execute("SELECT * FROM cameras WHERE id=?", (cam_id,)).fetchone()
            if not pode_ver_camera(u, cam):
                return self._json(403, {"erro": "esta camera nao e' da sua empresa"})
            if not re.match(r"^[0-9a-f]{16}$", chave):
                return self._json(422, {"erro": "intervalo invalido"})
            # A CHAVE NAO DIZ DE QUEM E' O INTERVALO (069, medido no T004 de 18/12/2026): com o
            # `camera_id` de OUTRA empresa o arquivo da alfa saiu — o `camera_id` da URL nao era
            # comparado com nada e a `chave` sozinha identificava o arquivo. Quem diz de quem e' sao os
            # PEDIDOS cujos trechos formam o intervalo (`<chave>.txt`, a lista do ffmpeg): o arquivo so'
            # sai para quem tem direito sobre TODOS eles (`pode_ver_trecho`) e para a camera DELES.
            pedidos = _pedidos_do_intervalo(chave)
            if pedidos:
                pode = all(pode_ver_trecho(u, p) and (p["camera_id"] or "") == cam_id for p in pedidos)
            else:
                pode = u["papel"] in PAPEL_ADMIN   # sem como atribuir: so' a operacao
            if not pode:
                return self._json(403, {"erro": "este trecho nao e' seu"})
            alvo = hd_dir() / "intervalos" / f"{chave}.mp4"
            if not alvo.is_file():
                return self._json(409, {"erro": "o intervalo ainda nao esta' pronto em terra"})
            return self._enviar_arquivo(alvo, baixar=True)
        if rota == "/api/hd/tocar":
            # DAR PLAY NO TRECHO (dono, 27/11/2026: "não aparece nada para dar play na gravação, eu deveria
            # poder dar play e ver em tempo real com barra de linha do tempo" · D4 = "do bordo em tempo
            # real"). Serve o arquivo que esta' em terra — INCLUSIVE o que AINDA ESTA' CHEGANDO do bordo: a
            # rota do trecho grava o corpo em blocos de 1 MB, entao o arquivo existe e CRESCE enquanto o PC
            # de captura envia. O gravador grava mp4 FRAGMENTADO, entao o navegador toca o que ja' chegou e
            # a tela busca o resto. Range suportado: a barra de linha do tempo pode avancar.
            qq = parse_qs(urlparse(self.path).query)
            pid = (qq.get("id", [""])[0] or "").strip()
            if not u or not pid:
                return self._json(401, {"erro": "entre no sistema e informe o trecho"})
            with conexao() as c:
                p = c.execute("SELECT * FROM hd_pedidos WHERE id=?", (pid,)).fetchone()
            if not p:
                return self._json(404, {"erro": "pedido nao encontrado"})
            if not pode_ver_trecho(u, p):
                return self._json(403, {"erro": "este trecho nao e' seu"})
            if p["estado"] == "erro":
                return self._json(409, {"erro": p["motivo"] or "o bordo nao conseguiu enviar este trecho"})
            nome = p["trecho"] or f"{pid}-{Path(p['arquivo'] or 'trecho.mp4').name}"
            alvo = hd_dir() / nome
            try:
                _n = alvo.stat().st_size
            except OSError:
                _n = 0
            # ARQUIVO DE 0 BYTE (007): nao serve 416/206 vazio — o `<video>` do cliente recebe um corpo
            # invalido e o erro de midia fica PEGAJOSO (0:00 para sempre). Devolve 409 "ainda chegando".
            if not alvo.is_file() or _n <= 0:
                return self._json(409, {"erro": "o trecho ainda nao comecou a chegar do bordo",
                                        "estado": "pedindo"})
            return self._enviar_video_parcial(alvo)
        if rota in ("/api/metricas", "/api/tempo-real", "/api/metricas/tempo-real"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador veem as metricas"})
            # 2 s de cache: metricas + link + ping somam segundos e a tela se atualiza a cada 2 s
            import time as _t
            g = _CACHE_METRICAS.get("d")
            if g and _t.time() - g[0] < 2.0:
                return self._json(200, g[1], {"Cache-Control": "no-store"})
            corpo = etapas_pipeline.metricas_ao_vivo()
            corpo["link"] = producao_pipeline.link_srt()
            corpo["latencia_internet"] = producao_pipeline.latencia_internet()
            _CACHE_METRICAS["d"] = (_t.time(), corpo)
            return self._json(200, corpo, {"Cache-Control": "no-store"})
        if rota in ("/api/tempo-real-completo", "/api/link"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador veem o link"})
            return self._json(200, {"link": producao_pipeline.link_srt(),
                                    "latencia_internet": producao_pipeline.latencia_internet(),
                                    "em": producao_pipeline.agora()}, {"Cache-Control": "no-store"})
        if rota.startswith("/api/qualidade"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador veem a qualidade"})
            q = parse_qs(urlparse(self.path).query)
            fluxo = (q.get("fluxo") or [""])[0].strip()
            import qualidade as _qualidade
            if fluxo:
                return self._json(200, {"qualidade": _qualidade.ultima(fluxo), "fluxo": fluxo},
                                  {"Cache-Control": "no-store"})
            # A MEDICAO de qualidade por camera. O numero e' medido no PC de captura (unica maquina
            # que tem a fonte crua para comparar) e chega aqui pelo anuncio autenticado: aqui vai o
            # ULTIMO SSIM de cada fluxo com a IDADE (qualidade sem "medida quando" nao vale) e o
            # proximo alvo a tentar quando o numero fica abaixo do piso.
            with conexao() as c:
                c.execute("""CREATE TABLE IF NOT EXISTS medicoes_qualidade (
                                id INTEGER PRIMARY KEY AUTOINCREMENT,
                                fluxo_id TEXT NOT NULL, ssim REAL, ajuste TEXT, res_coluna TEXT,
                                resolucao TEXT, fps REAL, segundos REAL, mb_alvo REAL, mb_original REAL,
                                compressao_pct REAL, fonte TEXT, medido_em TEXT NOT NULL)""")
                linhas = [dict(x) for x in c.execute(
                    """SELECT m.* FROM medicoes_qualidade m
                       JOIN (SELECT fluxo_id, MAX(id) AS ultimo FROM medicoes_qualidade GROUP BY fluxo_id) u
                         ON u.ultimo = m.id ORDER BY m.fluxo_id""")]
                alvos = {x["fluxo_id"]: x["alvo"] for x in c.execute("SELECT fluxo_id, alvo FROM cameras")}
                envios = {x["fluxo_id"]: x["bitrate_alvo"] for x in
                          c.execute("""SELECT fluxo_id, bitrate_alvo FROM ingestoes i
                                       WHERE id = (SELECT MAX(id) FROM ingestoes WHERE fluxo_id=i.fluxo_id)""")}
            agora_iso = dt.datetime.now().astimezone()
            itens = []
            for l in linhas:
                try:
                    idade = int((agora_iso - dt.datetime.fromisoformat(str(l["medido_em"]))).total_seconds())
                except Exception:
                    idade = None
                passa = l["ssim"] is not None and float(l["ssim"]) >= etapas_pipeline.PISO_QUALIDADE_ACEITO
                atual = str(alvos.get(l["fluxo_id"]) or envios.get(l["fluxo_id"]) or "")
                sugerido = ""
                if not passa and atual:
                    # A sugestao tem de ser um degrau da lista FECHADA de qualidade (senao a tela sugere
                    # um numero que o servidor recusa). E' sempre o degrau SEGUINTE, e a escada vem da
                    # PROPRIA lista do produto (`VALORES_DE_ALVO`, 26/11/2026) — antes era uma copia a
                    # mao e ia parar em 1500k mesmo depois de a lista ganhar 2/2,5/3 Mbps.
                    try:
                        kbps = int(re.sub(r"[^0-9]", "", atual) or 0)
                    except ValueError:
                        kbps = 0
                    acima = [n + "k" for n in VALORES_DE_ALVO if int(n) > kbps]
                    if acima:
                        sugerido = min(acima, key=lambda n: int(n[:-1]))
                    # no teto da lista nao ha' degrau acima: nao se sugere nada — o caminho ali e' a fonte
                itens.append({"fluxo_id": l["fluxo_id"], "ssim": l["ssim"], "ajuste": l["ajuste"],
                              "resolucao": l["resolucao"], "fps": l["fps"], "medido_em": l["medido_em"],
                              "idade_s": idade, "passa": bool(passa), "alvo_atual": atual,
                              "alvo_sugerido": sugerido,
                              "explica": ("medido na maquina de captura (a que tem a fonte crua) e "
                                          "publicado aqui pelo anuncio autenticado do bordo")})
            return self._json(200, {"qualidade": producao_pipeline._qualidade_por_fluxo(), "fluxos": itens,
                                    "piso_qualidade": etapas_pipeline.PISO_QUALIDADE_SSIM,
                                    "piso_aceito": etapas_pipeline.PISO_QUALIDADE_ACEITO,
                                    "atualizado_em": agora_iso.isoformat(timespec="seconds")},
                              {"Cache-Control": "no-store"})
        if rota == "/api/producao":
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador veem a producao"})
            q = parse_qs(urlparse(self.path).query)
            try:
                dias = max(1, min(365, int((q.get("dias") or ["30"])[0])))
            except ValueError:
                dias = 30
            dados = producao_pipeline.resumo_producao(
                dias=dias,
                embarcacao_id=(q.get("embarcacao") or [None])[0],
                camera_id=(q.get("camera") or [None])[0],
                so_enviando=(q.get("so_enviando") or ["0"])[0] in ("1", "sim", "true"))
            dados["tempo_real"] = producao_pipeline.tempo_real()
            return self._json(200, dados, {"Cache-Control": "no-store"})
        if rota in ("/api/supabase", "/api/supabase/resumo"):
            # Producao e disponibilidade lidas do Supabase pelo servidor. A chave de servico vive no
            # ambiente do servidor; o navegador nunca fala com o Supabase.
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador veem os dados do Supabase"})
            import supabase_leitura
            return self._json(200, supabase_leitura.resumo(), {"Cache-Control": "no-store"})
        if rota in ("/api/dispositivos", "/api/envios/dispositivos"):
            # webcam do proprio notebook: fonte de teste, sem camera de embarcacao e sem credencial
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador veem os dispositivos de captura"})
            d = ing_dispositivos()
            # de onde veio o pedido: com a lista vazia, a tela precisa saber se esta' falando com o
            # lado terra (outra maquina) ou com a propria maquina, onde as cameras estao ligadas
            d["pedido_de"] = "esta_maquina" if self._local() else "outra_maquina"
            # de onde vem o ffmpeg (embutido no app / PATH / nenhum): e' o que explica lista vazia
            d["ffmpeg"] = resumo_ferramentas()
            d["sintetica"] = {"tipo": "sintetica", "descricao": "teste sintetico (testsrc2), sem camera",
                              "resolucoes": ["1920x1080", "1280x720"]}
            return self._json(200, d, {"Cache-Control": "no-store"})
        if rota in ("/api/cameras/detalhe", "/api/cameras/interno"):
            # endereco da camera so para a operacao: o app do cliente nunca recebe isso
            if not (u and u["papel"] in PAPEL_ADMIN) and not self._local():
                return self._json(403, {"erro": "so a operacao ve o endereco da camera"})
            with conexao() as c:
                linhas = [dict(x) for x in c.execute(
                    "SELECT id,rotulo,fluxo_id,embarcacao_id,local,ativo,ip,porta,protocolo,canal,alvo "
                    "FROM cameras ORDER BY id")]
            for l in linhas:
                # ENTRADA e APONTAMENTO (dono, 25/11/2026): a tela precisa dizer para ONDE a captura
                # aponta (dshow da maquina ou o IP do cadastro local) — sem credencial nenhuma aqui.
                l["entrada"] = "rede" if str(l.get("ip") or "").strip() else "usb"
                l["aponta_para"] = ingestao_modulo.endereco_da_camera(l)
                if l.get("ip"):
                    canal = str(l.get("canal") or "")
                    l["captura"] = ("rtsp://$USUARIO:$SENHA@" + l["ip"] + ":" + str(l.get("porta") or 554)
                                    + ("/Streaming/Channels/" + canal if canal else ""))
                    # o estado do segredo (nunca o valor): quem opera sabe se falta por a senha no bordo
                    l["segredo_configurado"] = segredo_camera.configurado(str(l["id"]))
                else:
                    l["captura"] = ""
            return self._json(200, {"cameras": linhas}, {"Cache-Control": "no-store"})
        if rota.startswith("/api/cameras/") and rota.endswith("/segredo"):
            # ESTADO DO SEGREDO da camera de rede: NUNCA o valor (dono, 25/11/2026: "senha nao pode
            # vazar, tem que tudo ficar no bordo"). GET porque a tela do bordo so' LE o estado. So' a
            # PROPRIA maquina de captura (o arquivo mora nela) ou o admin veem o caminho.
            if not (pode_configurar(u) or self._local()):
                return self._json(403, {"erro": "so' a maquina de captura ou o admin veem o estado do segredo"})
            cid = unquote(rota[len("/api/cameras/"):-len("/segredo")]).strip("/")
            return self._json(200, estado_do_segredo(cid), {"Cache-Control": "no-store"})
        if rota == "/api/cameras/prontidao":
            # Estado de STAND-BY por camera NESTA maquina (pronta / no ar / ausente / em uso). Nao abre
            # camera nenhuma: le' a lista de dispositivos que o ffmpeg ja' entrega. E' o que a tela mostra
            # ANTES de o cliente ativar (o sinal chega pelo split o tempo todo; transmitimos sob ordem).
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador veem a prontidao das cameras"})
            try:
                d = ing_prontidao()
            except Exception as e:  # noqa: BLE001
                return self._json(500, {"erro": f"nao consegui medir a prontidao ({type(e).__name__}: {e})"})
            return self._json(200, d, {"Cache-Control": "no-store"})
        if rota == "/api/varredura":
            # O que a VARREDURA DO BORDO achou nesta maquina (Fase 2, 19/11/2026) e de quanto em quanto
            # tempo ela repete. Le' o ultimo resultado: nao dispara varredura nova so' porque a tela abriu.
            if not (u or self._local()):
                return self._json(401, {"erro": "entre no sistema"})
            import varredura_do_bordo
            return self._json(200, {"varredura": varredura_do_bordo.ultima(),
                                    "intervalo_s": varredura_do_bordo.intervalo()},
                              {"Cache-Control": "no-store"})
        if rota == "/api/empresas":
            # A AREA UNICA (0.12.0): empresa -> embarcacoes -> cameras numa leitura so. E' o que
            # substitui as 8 paginas soltas — e responde de uma vez o que a tela precisa desenhar.
            if not (u and (u["papel"] in PAPEL_ADMIN or u["papel"] == PAPEL_OBSERVADOR)):
                return self._json(401, {"erro": "entre no sistema"})
            try:
                return self._json(200, arvore_do_painel(u), {"Cache-Control": "no-store"})
            except Exception as e:  # noqa: BLE001
                return self._json(500, {"erro": f"nao consegui montar a area do cliente "
                                                f"({type(e).__name__}: {e})"})
        m_img = re.match(r"^/api/(embarcacoes|clientes)/([^/]+)/(foto|logo)$", rota)
        if m_img:
            # A IMAGEM DO PRODUTO (rodada 048, dono 10/12/2026: "quero poder inserir a foto da
            # embarcacao" e "quero inserir a logo da empresa no card da empresa"). Os BYTES saem por
            # aqui — o BLOB nunca viaja no JSON. Quem enxerga a embarcacao/empresa enxerga a imagem: a
            # sessao do CLIENTE so' alcanca a propria empresa (o vinculo e' conferido na hora).
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            familia, alvo_id, coluna = m_img.group(1), unquote(m_img.group(2)), m_img.group(3)
            tabela = "embarcacoes" if familia == "embarcacoes" else "clientes"
            with conexao() as c:
                linha = c.execute(f"SELECT {coluna}, {coluna}_tipo FROM {tabela} WHERE id=?",
                                  (alvo_id,)).fetchone()
                if linha and familia == "embarcacoes" and u["papel"] not in PAPEL_ADMIN \
                        and u["papel"] != PAPEL_OBSERVADOR:
                    dono = c.execute("SELECT cliente_id FROM embarcacoes WHERE id=?",
                                     (alvo_id,)).fetchone()
                    if not dono or dono["cliente_id"] != u["cliente_id"]:
                        linha = None
            if not linha or not linha[coluna]:
                return self._json(404, {"erro": "sem imagem"})
            return self._bytes(200, bytes(linha[coluna]), linha[coluna + "_tipo"] or "image/jpeg",
                               {"Cache-Control": "private, max-age=60"})
        if rota == "/api/atualizacoes":
            # T015: a trilha imutavel (quem pediu, a versao, a autorizacao) + a conferencia da corrente.
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(401, {"erro": "entre no sistema"})
            return self._json(200, {"trilha": atualizacao_modulo.trilha(),
                                    "corrente": atualizacao_modulo.verificar()},
                              {"Cache-Control": "no-store"})
        if rota == "/api/vinculos":
            # T013: a nossa operacao enxerga o vinculo publicado por cada terra do cliente (o estado do
            # terra e o ULTIMO SINAL CONHECIDO do bordo). So' a operacao ve' — o cliente nao tem a rota.
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(401, {"erro": "entre no sistema"})
            emb = parse_qs(urlparse(self.path).query).get("embarcacao", [None])[0]
            return self._json(200, {"vinculos": vinculo_modulo.listar(emb or "")},
                              {"Cache-Control": "no-store"})
        if rota == "/api/frota-resumo":
            # O DASHBOARD DO ADMIN (plano único 0.20.0, 25/11/2026 — a linguagem do Dock Check): uma
            # leitura só com KPI, lista por embarcação, diagnóstico de conexões, disponibilidade MEDIDA
            # de 7 dias e alertas. Só a operação vê — é painel de administração.
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(401, {"erro": "entre no sistema"})
            try:
                # O RECORTE POR NÍVEL (dono, 11/12/2026: "o dashboard geral e um para cada empresa e
                # para cada embarcação"): a MESMA leitura responde aos 3 níveis — sem recorte (frota),
                # `?empresa=<id>` (empresa) ou `?embarcacao=<id>` (embarcação). O servidor recorta de
                # verdade (não é a tela escondendo linhas): os KPIs, os alertas e as auto-correções
                # saem restritos ao escopo pedido.
                q = parse_qs(urlparse(self.path).query)
                emp = (q.get("empresa", [""])[0] or "").strip()
                emb = (q.get("embarcacao", [""])[0] or "").strip()
                return self._json(200, resumo_da_frota(u, empresa=emp, embarcacao=emb),
                                  {"Cache-Control": "no-store"})
            except Exception as e:  # noqa: BLE001
                return self._json(500, {"erro": f"nao consegui montar o dashboard "
                                                f"({type(e).__name__}: {e})"})
        if rota == "/api/cameras":
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            # O SELETOR DE EMBARCACOES (rodada 045): `embarcacao=a,b,c` devolve a UNIAO das cameras
            # marcadas; sem o parametro (ou `*`), todas as que o usuario pode ver — o de sempre.
            emb = embarcacoes_do_parametro(parse_qs(urlparse(self.path).query))
            mt = caminhos_do_mediamtx()      # local + lado terra
            saida = []
            with conexao() as c:
                if emb is None:
                    sql, par = "SELECT * FROM cameras WHERE ativo=1", ()
                else:
                    sql = ("SELECT * FROM cameras WHERE ativo=1 AND embarcacao_id IN ("
                           + ",".join("?" * len(emb)) + ")")
                    par = tuple(emb)
                for cam in c.execute(sql, par).fetchall():
                    if not pode_ver_camera(u, cam):
                        continue
                    if u["papel"] == PAPEL_OBSERVADOR and not pode_o_observador_ver(cam):
                        continue  # tipo 4: radar de oleo e FLIR de todas as empresas, e so' eles
                    p = mt.get(cam["fluxo_id"], {})
                    no_ar = bool(p.get("ready")) and bool(p.get("tracks"))
                    # POR QUE NAO ESTA NO AR — O BORDO E' A FONTE (11/12/2026; licao da 057): quem sabe
                    # se a camera esta' no ar e por que nao esta' e' o PC de captura (`estado_bordo`).
                    # A tabela `ingestoes` DESTE lado tem so' os testes locais do terra — e um deles
                    # ("esta maquina nao e' a de captura") ia para a tela do CLIENTE como se fosse
                    # defeito do bordo (medido 11/12/2026: `ingestoes` 207, atualizado 10:54).
                    # 075 F8/RN-41 (dono, 29/12/2026 — "Cam1 sem gravação com o bordo gravando"): a
                    # declaração desenhada tem de ser a DA EMBARCAÇÃO DESTA CÂMERA. `estado_bordo.camera_id`
                    # é ÚNICO (uma linha por fluxo_id) e a entrega sobrescrevia a linha INTEIRA — inclusive
                    # a embarcação (`api.py:1889-1898`): a declaração de OUTRA instalação para o mesmo
                    # fluxo_id virava o estado desta câmera. Medido no aceite da 0.97.0.
                    eb = c.execute("""SELECT estado, motivo, gravando, gravando_medido, atualizado_em
                                       FROM estado_bordo
                                       WHERE camera_id=? AND (embarcacao_id=? OR embarcacao_id='')
                                       ORDER BY atualizado_em DESC LIMIT 1""",
                                    (cam["fluxo_id"], cam["embarcacao_id"] or "")).fetchone()
                    ult = c.execute("""SELECT estado, erro, atualizado_em FROM ingestoes
                                       WHERE fluxo_id=? ORDER BY id DESC LIMIT 1""", (cam["fluxo_id"],)).fetchone()
                    motivo = ""
                    if not no_ar:
                        if eb and (eb["motivo"] or eb["estado"]):
                            if eb["estado"] == "no_ar":
                                # o bordo DIZ que esta' no ar, mas o fluxo nao chegou ao mediamtx:
                                # o que vale e' a MEDIDA — nunca dizer "no ar" com a tela preta.
                                motivo = "o bordo diz que a câmera está no ar, mas o fluxo não chegou ao terra"
                            else:
                                motivo = eb["motivo"] or _NOME_DO_ESTADO_DO_BORDO.get(eb["estado"], "")
                        elif not ult:
                            motivo = "nenhum envio registrado para esta câmera"
                        elif ult["erro"] and "de captura" not in ult["erro"]:
                            # o recado de "esta maquina nao e' a de captura" fala DESTE lado, nao da
                            # camera: mostra-lo ao cliente era dizer que o defeito era do bordo.
                            motivo = ult["erro"]
                        elif ult["estado"] in ("parado", "fim"):
                            motivo = "envio parado"
                        elif ult["estado"] == "iniciando":
                            motivo = "iniciando o envio…"
                        else:
                            motivo = "sem sinal"
                    saida.append({"id": cam["id"], "rotulo": cam["rotulo"], "embarcacao_id": cam["embarcacao_id"],
                                  "tipo": tipo_da_camera(cam),
                                  "local": cam["local"], "no_ar": no_ar, "motivo": motivo, "tracks": p.get("tracks", []),
                                  "leitores": len(p.get("readers", [])), "encoder": perfil_encoder(cam["fluxo_id"]),
                                  # 073 D7/T060 (dono, 22/12/2026): o front do terra precisa separar o que
                                  # e' do BORDO do que o terra MEDE. `gravando`/`gravando_medido` sao a
                                  # ULTIMA DECLARACAO do bordo e `declarado_em` e' QUANDO ela foi feita:
                                  # sem o bordo, a tela diz "ultimo retrato <hora>", nunca "gravando agora".
                                  "gravando": (None if eb is None else bool(eb["gravando"])),
                                  "gravando_medido": (None if eb is None else bool(eb["gravando_medido"])),
                                  "declarado_em": (eb["atualizado_em"] if eb is not None else "")})
                # O fluxo que CHEGA no lado terra nao tinha como aparecer: so' linha cadastrada era
                # listada, e o bordo nao escreve no banco daqui. Para operador/admin, mostra tambem
                # o caminho VIVO do mediamtx sem cadastro — e' o caso do PC de captura que subiu e
                # ainda nao foi cadastrado. Cliente NAO ve isto (nao ha contrato a verificar).
                if u["papel"] in PAPEL_ADMIN and emb is None:
                    conhecidos = {x[0] for x in c.execute("SELECT fluxo_id FROM cameras").fetchall()}
                    for nome, p in mt.items():
                        if nome in conhecidos or not (p.get("ready") and p.get("tracks")):
                            continue
                        saida.append({"id": "fluxo:" + nome, "rotulo": nome + " (no ar, sem cadastro)",
                                      "embarcacao_id": None, "local": "bordo", "no_ar": True, "motivo": "",
                                      "tracks": p.get("tracks", []), "leitores": len(p.get("readers", [])),
                                      "encoder": {}, "sem_cadastro": True,
                                      "aviso": "fluxo recebido do bordo sem câmera cadastrada: cadastre no PC de captura"})
            return self._json(200, {"cameras": saida})
        if rota == "/api/decisoes":
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            return self._json(200, {"decisoes": ler_tudo()["decisoes"]})
        if rota == "/api/usuarios":
            if not (u and u["papel"] == "admin"):
                return self._json(401, {"erro": "so o administrador do sistema"})
            with conexao() as c:
                linhas = c.execute("""SELECT u.id,u.email,u.nome,u.papel,u.cliente_id,u.ativo,u.criado_em,
                                      cl.nome AS empresa_nome,
                                      (SELECT count(*) FROM sessoes s WHERE s.usuario_id=u.id) AS sessoes,
                                      (SELECT count(*) FROM usuario_embarcacoes ue WHERE ue.usuario_id=u.id)
                                        AS concedidas,
                                      (SELECT count(*) FROM embarcacoes e WHERE e.cliente_id=u.cliente_id)
                                        AS total_da_empresa
                                      FROM usuarios u LEFT JOIN clientes cl ON cl.id = u.cliente_id
                                      ORDER BY u.papel, u.email""").fetchall()
            usuarios = [dict(x) for x in linhas]
            # O ESCOPO de cada usuario em UMA palavra (rodada 051, dono 10/12/2026: "nao consigo diferenciar por
            # empresa, embarcacao ou total"). A tela precisa dizer de quem ele enxerga — e a fonte e' a MESMA
            # regra da `pode_ver_embarcacao`, nao uma segunda opiniao:
            #   operador/admin/observador -> todas as empresas (PAPEIS_VE_TUDO)
            #   tecnico                  -> a conta do PC de captura (bordo)
            #   cliente sem vinculo      -> todas as embarcacoes da propria empresa
            #   cliente com vinculo      -> uma/algumas embarcacoes da propria empresa
            for linha in usuarios:
                papel = str(linha["papel"])
                if papel in PAPEIS_VE_TUDO:
                    linha["escopo"] = "todas_as_empresas"
                elif papel == "tecnico":
                    linha["escopo"] = "bordo"
                elif papel == "cliente":
                    n = int(linha["concedidas"] or 0)
                    linha["escopo"] = ("todas_as_embarcacoes_da_empresa" if n == 0
                                       else ("uma_embarcacao_da_empresa" if n == 1
                                             else "algumas_embarcacoes_da_empresa"))
                else:
                    linha["escopo"] = ""
            # `?credencial=1` pergunta ao Supabase quais e-mails existem la (UMA listagem, nao uma
            # por linha). Sem o parametro a resposta sai na hora e a coluna vem "não verificado" —
            # a tela do admin nao pode depender de rede para desenhar.
            consulta = parse_qs(urlparse(self.path).query)
            conhecidos = None
            if (consulta.get("credencial") or ["0"])[0] == "1":
                try:
                    import supabase_auth
                    conhecidos = supabase_auth.emails()
                except Exception:
                    conhecidos = None
            for linha in usuarios:
                linha["supabase"] = (None if conhecidos is None
                                     else (str(linha["email"]).lower() in conhecidos))
            return self._json(200, {"usuarios": usuarios, "verificado": conhecidos is not None})
        if rota.startswith("/api/usuarios/") and rota.endswith("/embarcacoes"):
            # ESCOPO do cliente (dono, 19/11/2026): quais embarcacoes este usuario pode ver. Quem
            # concede e' o admin; a tela mostra o vinculo explicito e o que vem herdado do cliente_id.
            uid = rota[len("/api/usuarios/"):-len("/embarcacoes")].strip("/")
            if not (u and u["papel"] == "admin"):
                return self._json(401, {"erro": "so o administrador do sistema"})
            with conexao() as c:
                alvo = c.execute("SELECT id,email,nome,papel,cliente_id,ativo FROM usuarios WHERE id=?",
                                 (uid,)).fetchone()
                if not alvo:
                    return self._json(404, {"erro": "usuario nao encontrado"})
                if alvo["papel"] == PAPEL_OBSERVADOR:
                    return self._json(200, {"usuario": dict(alvo), "embarcacoes": [], "vinculos": 0,
                                            "escopo": "todas_as_empresas",
                                            "nota": "o observador (tipo 4) ve todas as embarcacoes de "
                                                    "todas as empresas e nao recebe vinculo"})
                if alvo["papel"] != "cliente":
                    return self._json(422, {"erro": "vinculo por embarcacao e' so' do papel cliente",
                                            "papel": alvo["papel"]})
                concedidas = {r["embarcacao_id"] for r in c.execute(
                    "SELECT embarcacao_id FROM usuario_embarcacoes WHERE usuario_id=?", (uid,)).fetchall()}
                linhas = c.execute("SELECT id,nome,cliente_id FROM embarcacoes WHERE cliente_id=? ORDER BY nome",
                                   (alvo["cliente_id"],)).fetchall()
            lista = [dict(x) for x in linhas]
            for x in lista:
                x["concedida"] = x["id"] in concedidas
            if not concedidas:
                escopo = "todas_as_embarcacoes_da_empresa"
            elif len(concedidas) == 1:
                escopo = "uma_embarcacao_da_empresa"
            else:
                escopo = "algumas_embarcacoes_da_empresa"
            return self._json(200, {"usuario": dict(alvo), "embarcacoes": lista, "vinculos": len(concedidas),
                                    "escopo": escopo,
                                    "nota": "sem nenhum vinculo o cliente ve todas as embarcacoes da "
                                            "propria empresa"})
        if rota == "/api/clientes":
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(401, {"erro": "entre no sistema"})
            with conexao() as c:
                linhas = c.execute("""SELECT cl.*, (SELECT count(*) FROM embarcacoes e WHERE e.cliente_id=cl.id) AS embarcacoes,
                                      (SELECT count(*) FROM usuarios us WHERE us.cliente_id=cl.id) AS usuarios
                                      FROM clientes cl ORDER BY cl.nome""").fetchall()
            return self._json(200, {"clientes": [sem_blob(x) for x in linhas]})
        if rota == "/api/terras":
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(401, {"erro": "so operador/admin"})
            with conexao() as c:
                return self._json(200, {"terras": terras_modulo.listar(c),
                                        "migracao": terras_modulo.ultimo_relatorio_migracao(c)})
        if rota == "/api/sistema":
            if not (u and u["papel"] == "admin"):
                return self._json(401, {"erro": "so o administrador do sistema"})
            with conexao() as c:
                contagens = {t_: c.execute(f"SELECT count(*) FROM {t_}").fetchone()[0] for t_ in
                             ("usuarios", "clientes", "embarcacoes", "cameras", "sessoes", "medicoes", "decisoes",
                              "evidencias", "documentos", "analytics_eventos", "analytics_contagens", "auditoria_acesso")}
            return self._json(200, {"sistema": {
                "api": "Fase 4", "banco": str(BANCO), "python": sys.version.split()[0],
                "iniciado_em": INICIADO_EM,
                "uptime_s": int((dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(INICIADO_EM)).total_seconds()),
                "mediamtx": bool(mediamtx_json("/v3/paths/list").get("items") is not None),
                "chave_analytics_configurada": bool(os.environ.get("LECSOR_CHAVE_ANALYTICS")),
                "retencao_dias": os.environ.get("LECSOR_RETENCAO_DIAS", "nao definida"),
                "contagens": contagens}})
        if rota == "/api/auditoria":
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(401, {"erro": "so operador/admin"})
            return self._json(200, {"auditoria": ler_tudo()["auditoria"]})
        if rota == "/api/eventos":
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            return self._json(200, {"eventos": ler_tudo()["eventos"]})
        if rota == "/api/analytics/marcas":
            consulta = parse_qs(urlparse(self.path).query)
            alvo = (consulta.get("camera_id") or [""])[0]
            if not (u or self._chave_analytics()):
                return self._json(401, {"erro": "entre no sistema"})
            if alvo and u and not self._chave_analytics():
                with conexao() as c:
                    cam = c.execute("SELECT * FROM cameras WHERE id=?", (alvo,)).fetchone()
                if not pode_ver_camera(u, cam):
                    return self._json(403, {"erro": "camera fora do seu contrato"})
            return self._json(200, ler_marcas(alvo) if alvo else ler_marcas())
        if rota == "/api/analises":
            if not (u or self._local()):
                return self._json(401, {"erro": "entre no sistema"})
            if u and u["papel"] == PAPEL_OBSERVADOR:
                # Tipo 4 (Petrobras): o radar de oleo, e nada de analytics/agentes (plano, Fase 4).
                return self._json(200, {"agentes": [], "contagens": [], "eventos": []})
            return self._json(200, analises())
        if rota.startswith("/hls/"):
            return self._hls(rota[len("/hls/"):], u)
        if rota.startswith("/api/relatorios/") and rota.endswith(".pdf"):
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(401, {"erro": "so operador/admin exporta documento"})
            return self._pdf(rota)
        return super().do_GET()

    # ---- POST
    def do_POST(self) -> None:  # noqa: N802
        rota = urlparse(self.path).path
        # POST de captura (ingestao, compressao, medicao, trecho) e' desta maquina; o resto
        # (entrar, cadastro, usuarios, gravacoes, transmissao pedida) e' do lado terra.
        #
        # ACHADO (19/11/2026, medido em bancada com duas APIs): o cadastro feito pelo usuario de captura
        # (`POST /api/cameras`) e' ENCAMINHADO para terra, e o bordo fica SEM a camera que ele acabou de
        # cadastrar. Ligar isto como rota local NAO resolve sozinho: `/api/entrar` tambem vai para terra,
        # entao a sessao do usuario de captura nao existe no banco do bordo e a rota local responde 401.
        # O conserto e' de desenho (autenticacao/sessao local no bordo + espelho dos usuarios que podem
        # capturar) e esta' registrado no plano da 0.8.0 como pendencia para aprovacao do dono.
        if self._base_do_lado_terra() and not eh_rota_de_captura(rota) \
                and not eh_entrega_do_bordo(rota, "POST"):
            return self._encaminhar("POST")
        u = self._sessao()
        if rota == "/api/trilha/reparar":
            # T026/T029 (feature 067): o auto-reparo da cadeia. So' operacao/admin, e o reparo NAO e'
            # silencioso: recalcula os elos e registra um evento 'trilha.reparada' na propria trilha.
            # A maquina local (bancada / o proprio PC de captura) tambem repara: e' a mesma regra
            # das outras rotas de operacao do arquivo — `self._local()` e' o loopback, nunca a rede.
            if not ((u and (u["papel"] in PAPEL_ADMIN or self._pode_operar(u))) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador reparam a trilha"})
            if not trilha_disponivel():
                return self._json(503, {"erro": "trilha de auditoria indisponivel nesta instalacao"})
            try:
                corpo = self._corpo() or {}
            except Exception:  # noqa: BLE001
                corpo = {}
            try:
                resultado = trilha_reparar(corpo.get("ate_hash") if isinstance(corpo, dict) else None)
            except ValueError as e:
                return self._json(400, {"erro": str(e)})
            except Exception as e:  # noqa: BLE001
                return self._json(500, {"erro": f"{type(e).__name__}: {e}"})
            # 200 quando reparou; 409 quando nao havia o que reparar (a cadeia ja' estava integra).
            return self._json(200 if resultado.get("reparado") else 409, resultado)
        if rota == "/api/vinculo/terra":
            # T012/T013 (rodada 030): o TERRA DO CLIENTE publica aqui o vinculo dele. Sem sessao de
            # proposito — a credencial e' o TOKEN do vinculo. O cliente NUNCA abre porta: so' empurra.
            return self._receber_vinculo()
        if rota == "/api/atualizacao/terra":
            # T014 (rodada 030): NOS registramos o PEDIDO de atualizacao para o terra de um cliente. Nao
            # enviamos nada: o terra o recebe na resposta da proxima publicacao do vinculo e o app do
            # cliente AUTORIZA. So' a operacao pede.
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(403, {"erro": "so' a operacao pede atualizacao"})
            d = self._corpo()
            r = atualizacao_modulo.pedir(d.get("terra_url"), d.get("embarcacao"),
                                         d.get("versao_alvo"), d.get("pacote_url"),
                                         pedido_por=(u["email"] or u["nome"] or "operacao"))
            if not r.get("ok"):
                return self._json(422, r)
            return self._json(200, r)
        if rota == "/api/terras":
            # 070 T003: cadastrar terra na lista (endereco pode nascer pendente).
            if not pode_configurar(u):
                return self._json(403, {"erro": "so' o admin cadastra terra"})
            d = self._corpo()
            with conexao() as c:
                r = terras_modulo.criar(c, d.get("nome", ""), d.get("tipo", "fisico"),
                                        d.get("endereco", ""), bool(d.get("porta_liberada")),
                                        d.get("id", ""), em_iso())
            if not r.get("ok"):
                return self._json(422, r)
            auditar(u, "criar_terra", r["terra"]["id"], self.client_address[0])
            return self._json(201, r)
        if rota.startswith("/api/terras/") and rota.endswith("/editar"):
            if not pode_configurar(u):
                return self._json(403, {"erro": "so' o admin edita terra"})
            tid = rota[len("/api/terras/"):-len("/editar")]
            d = self._corpo()
            with conexao() as c:
                r = terras_modulo.editar(c, tid, d)
            if not r.get("ok"):
                return self._json(422, r)
            auditar(u, "editar_terra", tid, self.client_address[0])
            return self._json(200, r)
        if rota == "/api/licencas":
            # GERAR licenca: so' o admin (dono, 19/11/2026: quem cadastra e configura e' o admin).
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(403, {"erro": "so' o admin gera licenca"})
            return self._criar_licenca(u)
        if rota.startswith("/api/licencas/"):
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(403, {"erro": "so' o admin mexe em licenca"})
            return self._licenca_acao(u)
        if rota == "/api/diretorio/identidades":
            # D15/F12-b (RN-58, dono 30/12/2026): *"a conferência valida a chave no central e reativa esta
            # máquina física na nova embarcação"*. Quem pede a troca pergunta AQUI quais terras o DIRETÓRIO
            # conhece como sendo a máquina dele (pelo endereço que ela mede e/ou pela pegada, RN-45). É a
            # referência da conferência — nunca a identidade herdada da chave antiga. Só leitura: mesma
            # credencial do anúncio (credencial do terra ou a chave da licença); nada de segredo na resposta.
            d = self._corpo()
            endereco = str(d.get("endereco") or "").strip().rstrip("/")
            maquina = str(d.get("maquina") or "").strip()
            with conexao() as c:
                # sem credencial (do terra ou a chave da licença) não se pergunta nada: a rota nomeia
                # terras, e nome não é dado de graça (o terra sempre tem uma das duas).
                if not terras_modulo.autoriza(c, d.get("terra_id", ""), d.get("credencial", ""),
                                              d.get("chave", "")):
                    return self._json(403, {"ok": False, "erro": "credencial do terra inválida"})
                linhas = terras_modulo.identidades_da_maquina(c, endereco, maquina)
            return self._json(200, {"ok": True, "identidades": [
                {"id": r["id"], "nome": r["nome"], "endereco": r["endereco"], "maquina": r.get("maquina", "")}
                for r in linhas]})
        if rota in ("/api/diretorio/anunciar", "/api/diretorio/resolver"):
            # 070 T010/T011: diretorio na VPS atual. Sem sessao de proposito: quem autentica e'
            # a credencial do terra (anuncio) ou a chave do bordo (resolucao).
            d = self._corpo()
            with conexao() as c:
                if rota.endswith("/anunciar"):
                    r = terras_modulo.anunciar(c, d.get("terra_id", ""), d.get("credencial", ""),
                                               d.get("endereco", ""), bool(d.get("porta_liberada")),
                                               em_iso(), d.get("chave", ""), d.get("maquina", ""))
                else:
                    chave = licenca_modulo.normalizar(d.get("chave", "")) or str(d.get("chave") or "")
                    r = terras_modulo.resolver(c, chave, em_iso())
            return self._json(200 if r.get("ok") else 403, r)
        if rota == "/api/diretorio/token":
            # 073 D8/RN-21: o token de ingestao e' DA EMBARCACAO e vem na ATIVACAO (nao ha' passo manual
            # escondido). Sem sessao de proposito: a CHAVE e' a credencial — quem ativa com a chave da
            # embarcacao recebe o mesmo token que o bordo usa para entregar.
            d = self._corpo()
            r = token_de_ingestao_da_chave(d.get("chave", ""), d.get("embarcacao_id", ""))
            if r.get("ok"):
                auditar(None, "token_de_ingestao_entregue",
                        f"{r.get('embarcacao_id','')} {'novo' if r.get('novo') else 'reaproveitado'}",
                        self.client_address[0])
            return self._json(200 if r.get("ok") else 403, r)
        if rota == "/api/licenca/ativar":
            # sem sessao de proposito: o PC de captura recem-instalado ainda nao tem usuario; a CHAVE
            # e' a credencial dele.
            return self._licenca_atender(contar=True)
        if rota == "/api/licenca/validar":
            return self._licenca_atender(contar=False)
        if rota == "/api/licenca/esquecer":
            return self._esquecer_licenca(u)
        if rota == "/api/licenca/trocar":
            return self._trocar_licenca(u)
        if rota == "/api/publicacao":
            # "publicar agora": manda o cadastro de TODAS as cameras desta maquina ao lado terra e
            # devolve o resultado por camera. E' o botao que faltava quando o anuncio falhava em
            # silencio (a tela so' podia dizer "nao apareceu").
            if not (u and u["papel"] in PAPEL_ADMIN) and not self._local():
                return self._json(401, {"erro": "entre no sistema"})
            import repasse as repasse_modulo
            with conexao() as c:
                cams = [dict(x) for x in c.execute("SELECT * FROM cameras ORDER BY id")]
            enviadas = sum(1 for cam in cams if repasse_modulo.publicar_cadastro(cam).get("ok"))
            estado = repasse_modulo.estado_do_anuncio()
            tentativas = estado.get("tentativas") or {}
            itens = [{"id": cam["id"], "fluxo_id": cam["fluxo_id"], "rotulo": cam["rotulo"],
                      "ativo": cam["ativo"],
                      "publicado": bool((tentativas.get(cam["fluxo_id"]) or {}).get("ok")),
                      "motivo": (tentativas.get(cam["fluxo_id"]) or {}).get("motivo") or "",
                      "em": (tentativas.get(cam["fluxo_id"]) or {}).get("em") or ""} for cam in cams]
            return self._json(200, {"ok": enviadas == len(cams), "publicadas": enviadas,
                                    "total": len(cams), "anuncio": estado, "cameras": itens},
                              {"Cache-Control": "no-store"})
        if rota == "/api/entrar":
            d = self._corpo()
            email = str(d.get("email", "")).strip().lower()
            senha = str(d.get("senha", ""))
            with conexao() as c:
                alvo = c.execute("SELECT * FROM usuarios WHERE email=? AND ativo=1", (email,)).fetchone()
            # O login e do Supabase Auth (os MESMOS usuarios e senha que o app ja usa).
            # O hash local e a rede de protecao: bancada sem Supabase/rede fora continua entrando,
            # mas senha trocada no Supabase vale aqui — recusa de la nao cai para o local.
            import supabase_auth
            veredito = supabase_auth.entrar(email, senha)
            # Quem autoriza a entrar e' o CADASTRO DESTA INSTALACAO (dono, 17/11/2026: "um usuario
            # nao pode se cadastrar, quem cadastra os usuarios e' o admin"). O Supabase confere a
            # SENHA; se ele reconhecer alguem que nao esta cadastrado aqui (conta criada por fora),
            # a resposta e' 403 e NENHUMA linha nasce neste banco. Antes disso a identidade era
            # adotada no ato do login, o que fazia qualquer cadastro de fora entrar como cliente.
            if veredito is not None and veredito.get("ok") and not alvo:
                auditar(None, "adocao_recusada", email[:80], self.client_address[0])
                return self._json(403, {"erro": "esta conta nao esta cadastrada nesta instalacao: "
                                               "quem cadastra usuarios e' o administrador"})
            if veredito is None:
                entrou = bool(alvo) and conferir_senha(alvo, senha)
            else:
                entrou = bool(veredito.get("ok")) and bool(alvo)
            if not entrou:
                auditar(None, "entrada_falha", email[:80], self.client_address[0])
                # Instalacao SEM usuario nenhum e chamada de dentro da propria maquina: o defeito nao e'
                # a senha, e' a instalacao (dono, 18/11/2026: "já deve ter por padrão todas as
                # autorizações" — a tela ficava repetindo "e-mail ou senha invalidos" quando o que
                # faltava era justamente o primeiro administrador). Dizer o que falta, em vez de
                # acusar a senha do usuario.
                local_vazio = False
                if self._local():
                    with conexao() as c:
                        local_vazio = not c.execute("SELECT 1 FROM usuarios LIMIT 1").fetchone()
                if local_vazio:
                    return self._json(401, {"erro": "esta instalacao ainda nao tem usuario nenhum: "
                                                   "crie o primeiro administrador desta maquina (formulario "
                                                   "abaixo) ou entre no lado terra",
                                            "base_local": True, "primeiro_acesso": True})
                return self._json(401, {"erro": "e-mail ou senha invalidos"})
            token = criar_sessao(alvo["id"], self.headers.get("User-Agent", ""))
            auditar(alvo, "entrada", alvo["email"], self.client_address[0])
            return self._json(200, {"ok": True, "nome": alvo["nome"], "papel": alvo["papel"]},
                              {"Set-Cookie": f"sessao={token}; HttpOnly; SameSite=Lax; Path=/",
                               "Cache-Control": "no-store"})
        if rota == "/api/primeiro-acesso":
            # Cria o PRIMEIRO administrador desta instalacao. Só vale enquanto nao existe usuario
            # nenhum (depois disso a porta fecha: 403) e só na propria maquina do servidor (quem
            # abre o aplicativo nela) — ninguem de fora pode reivindicar a instalacao.
            if not self._local():
                return self._json(403, {"erro": "o primeiro acesso e criado na propria maquina do servidor: abra o aplicativo nela"})
            with conexao() as c:
                if c.execute("SELECT count(*) FROM usuarios").fetchone()[0]:
                    return self._json(403, {"erro": "esta instalacao ja tem usuario: entre com a conta que ja existe"})
            d = self._corpo()
            nome = str(d.get("nome") or "").strip()
            email = str(d.get("email") or "").strip().lower()
            senha = str(d.get("senha") or "")
            if len(nome) < 3:
                return self._json(400, {"erro": "informe o nome de quem vai operar esta maquina"})
            if "@" not in email or "." not in email.split("@")[-1]:
                return self._json(400, {"erro": "informe um e-mail valido"})
            if len(senha) < 8:
                return self._json(400, {"erro": "a senha precisa de 8 caracteres ou mais"})
            # Se a credencial JA' existe no Supabase (o cliente que ja' usa o app), adota essa
            # identidade em vez de criar mais um administrador solto na maquina — era isso que
            # deixava o login novo "sem vinculo com o cliente que ja' estava sendo testado".
            import supabase_auth
            try:
                _cfg = supabase_auth.configurado()
            except Exception:
                _cfg = False
            if _cfg:
                v = supabase_auth.entrar(email, senha)
                if v and v.get("ok"):
                    # Primeiro acesso desta maquina e' o ADMINISTRADOR dela: adotar a identidade do
                    # Supabase aqui nao pode nascer como "cliente" (o papel vem do token, que nao
                    # guarda papel) — senao a instalacao nova nascia sem administrador.
                    alvo = self._adotar_do_supabase(email, v, senha, "admin")
                    self._provisionar_no_supabase(email, senha, nome)
                    token = criar_sessao(alvo["id"], self.headers.get("User-Agent", ""))
                    auditar(alvo, "primeiro_acesso_supabase", email, self.client_address[0])
                    return self._json(200, {"ok": True, "nome": alvo["nome"], "papel": alvo["papel"],
                                            "origem": "supabase"},
                                      {"Set-Cookie": f"sessao={token}; HttpOnly; SameSite=Lax; Path=/",
                                       "Cache-Control": "no-store"})
            salt = secrets.token_hex(8)
            uid = "admin-" + secrets.token_hex(3)
            with conexao() as c:
                c.execute("""INSERT INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt)
                             VALUES (?,?,?,?,?,?,?)""",
                          (uid, email, nome, "admin", None, hash_senha(senha, salt), salt))
                alvo = c.execute("SELECT * FROM usuarios WHERE id=?", (uid,)).fetchone()
            # A senha digitada vale tambem no Supabase Auth: sem isso o login seguinte (que e' do
            # Supabase) recusava o administrador que esta tela acabou de criar.
            supabase = self._provisionar_no_supabase(email, senha, nome)
            token = criar_sessao(alvo["id"], self.headers.get("User-Agent", ""))
            auditar(alvo, "primeiro_acesso", email, self.client_address[0])
            return self._json(200, {"ok": True, "nome": alvo["nome"], "papel": alvo["papel"],
                                    "supabase": supabase},
                              {"Set-Cookie": f"sessao={token}; HttpOnly; SameSite=Lax; Path=/",
                               "Cache-Control": "no-store"})
        if rota == "/api/sair":
            # SAIR DO SISTEMA: as sessoes do cliente caem e o que foi gravado para ele e' APAGADO
            # (dono, 18/11/2026: o arquivo sai quando ele sair da tela ou desligar o sistema). O
            # historico e a auditoria ficam: sempre se sabe quais acoes foram tomadas e por quem.
            if u:
                try:
                    with conexao() as c:
                        abertas = [dict(x) for x in c.execute(
                            """SELECT * FROM transmissoes WHERE usuario_email=?
                               AND estado IN ('pedida','no_ar')""", (u["email"],)).fetchall()]
                    for t in abertas:
                        if fechar_transmissao(t["id"], "encerrada", "o cliente saiu do sistema"):
                            parar_se_ninguem_vendo(t["embarcacao_id"], t["camera_id"], t["fluxo_id"],
                                                   "o cliente saiu do sistema")
                    apagar_gravacoes_do_cliente(u, "o cliente saiu do sistema", self.client_address[0])
                    auditar(u, "cliente_saiu_do_sistema", f"{len(abertas)} sessao(oes) fechada(s)",
                            self.client_address[0])
                except Exception as e:
                    print("[api] aviso: limpeza ao sair:", type(e).__name__, e, flush=True)
            if "Cookie" in self.headers:
                ck = SimpleCookie(self.headers["Cookie"])
                if "sessao" in ck:
                    with conexao() as c:
                        c.execute("DELETE FROM sessoes WHERE token=?", (ck["sessao"].value,))
            return self._json(200, {"ok": True}, {"Set-Cookie": "sessao=; Max-Age=0; Path=/"})
        if rota.startswith("/api/qualidade/medir"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador medem a qualidade"})
            d = self._corpo()
            fluxo = str(d.get("fluxo") or d.get("fluxo_id") or "").strip()
            if not fluxo:
                return self._json(400, {"erro": "informe o fluxo (fluxo)"})
            import qualidade as _qualidade
            try:
                segundos = float(d.get("segundos") or 8)
            except Exception:
                segundos = 8.0
            r = _qualidade.medir(fluxo, segundos=segundos,
                                 bitrate=(str(d.get("bitrate")).strip() if d.get("bitrate") else None))
            return self._json(200 if r.get("ok") else 422, r, {"Cache-Control": "no-store"})
        if rota == "/api/qualidade/comparar":
            # A mesma cena em varios alvos, com SSIM e nitidez de cada um: e' o numero que responde
            # "esta perdendo qualidade?". Exige a fonte LIVRE (a medicao precisa dela), por isso
            # recusa com recado claro enquanto o envio estiver no ar.
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador comparam a qualidade"})
            d = self._corpo()
            fluxo = str(d.get("fluxo") or d.get("fluxo_id") or "").strip()
            if not fluxo:
                return self._json(422, {"erro": "informe o fluxo (fluxo)"})
            alvos = d.get("alvos") or ["1500k", "2500k", "4000k"]
            if isinstance(alvos, str):
                alvos = [x.strip() for x in alvos.split(",") if x.strip()]
            alvos = [str(x) for x in alvos if re.match(r"^\s*[0-9]{2,6}k?\s*$", str(x))]
            if not alvos:
                return self._json(422, {"erro": "informe os alvos (ex.: 1500k,2500k,4000k)"})
            try:
                segundos = float(d.get("segundos") or 6)
            except Exception:
                segundos = 6.0
            import qualidade as _qualidade
            r = _qualidade.comparar_alvos(fluxo, alvos=alvos, segundos=segundos)
            auditar(u, "comparar_alvos", f"{fluxo} {alvos}", self.client_address[0])
            return self._json(200 if r.get("ok") else 422, r, {"Cache-Control": "no-store"})
        if rota in ("/api/compressao/publicar", "/api/compressoes/publicar"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador publicam"})
            d = self._corpo()
            r = etapas_pipeline.publicar_compressao(int(d.get("id") or 0),
                                                    rotulo=d.get("rotulo") or None)
            if "erro" in r:
                return self._json(422, r)
            auditar(u, "publicar_compressao", f"id {d.get('id')} -> {r['fluxo_id']}", self.client_address[0])
            return self._json(201, r, {"Cache-Control": "no-store"})
        if rota in ("/api/compressao/remover", "/api/compressoes/remover"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador removem"})
            d = self._corpo()
            return self._json(200, etapas_pipeline.remover_compressao(int(d.get("id") or 0)))
        if rota in ("/api/ingestao/arquivo", "/api/envios/arquivo"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador enviam video de teste"})
            q = parse_qs(urlparse(self.path).query)
            def _q(k, p="") :
                return (q.get(k) or [p])[0]
            nome = re.sub(r"[^A-Za-z0-9 ._\-]", "_", Path(_q("nome", "video-enviado.mp4")).name)[:80] or "video-enviado.mp4"
            if Path(nome).suffix.lower() not in (".mp4", ".mkv", ".mov", ".m4v", ".webm", ".ts", ".avi", ".mpg", ".mpeg", ".flv"):
                nome += ".mp4"
            destino = RAIZ / "ground" / "envios" / nome
            try:
                gravados = self._corpo_bruto(destino)
            except ValueError as e:
                return self._json(422, {"erro": str(e)})
            r = ing_iniciar(str(destino), rotulo=_q("rotulo", Path(nome).stem), fluxo_id=_q("fluxo_id") or None,
                            bitrate=_q("bitrate", "auto"), codec=_q("codec", "libx264"),
                            repetir=_q("repetir", "1") not in ("0", "false", "nao"), tipo="arquivo",
                            audio=_q("audio", "0") in ("1", "sim", "true"),
                            fps=int(_q("fps", "30") or 30), guardar_arquivo=_q("guardar", "0") in ("1", "sim", "true"),
                            embarcacao_id=_q("embarcacao", "psv-exemplo"))
            if "erro" in r:
                return self._json(422, r)
            auditar(u, "envio_video", f"arquivo {nome} ({gravados} bytes) -> {r['fluxo_id']}", self.client_address[0])
            return self._json(201, {"ok": True, "bytes": gravados, **r}, {"Cache-Control": "no-store"})
        if rota == "/api/embarcacoes/radar":
            # GRAVA a config de radar daquela embarcacao (como o alvo por camera da 0.4.0). Fica no
            # banco do PC de captura e passa a ser o PADRAO dos proximos envios daquela embarcacao.
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so a operacao e o administrador gravam a config do radar"})
            d = self._corpo()
            erro, valores = self._validar_radar(d)
            if erro:
                return self._json(422, {"erro": erro, "modos": list(self.MODOS_DE_RADAR),
                                        "taxas": list(self.TAXAS_DE_RADAR),
                                        "alvos": list(self.ALVOS_DE_QUALIDADE)})
            with conexao() as c:
                existe = c.execute("SELECT id FROM embarcacoes WHERE id=?", (valores["embarcacao_id"],)).fetchone()
                if not existe:
                    return self._json(404, {"erro": f"embarcacao {valores['embarcacao_id']} nao existe"})
                c.execute("UPDATE embarcacoes SET radar_fonte=?, radar_modo=?, radar_taxa=?, radar_alvo=?"
                          " WHERE id=?", (valores["fonte"], valores["modo"], valores["taxa"],
                                          valores["alvo"], valores["embarcacao_id"]))
            auditar(u, "config_radar", f"{valores['embarcacao_id']} ({valores['modo']}/{valores['taxa']})",
                    self.client_address[0])
            return self._json(200, {"ok": True, "radar": self._radar_da_embarcacao(valores["embarcacao_id"])},
                              {"Cache-Control": "no-store"})
        if rota in ("/api/ingestao/ao-vivo", "/api/envios/ao-vivo"):
            # STREAMING CONTINUO de uma fonte viva (webcam do notebook / fonte sintetica):
            # sem duracao determinada, igual a operacao — so para quando mandarem parar.
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador transmitem ao vivo"})
            d = self._corpo()
            tipo = str(d.get("tipo") or "camera")
            embarcacao_id = str(d.get("embarcacao_id") or "").strip() or "bancada"
            radar = {"fonte": str(d.get("fonte") or "").strip(), "modo": str(d.get("modo") or "").strip(),
                     "taxa": str(d.get("taxa") or "").strip(), "alvo": str(d.get("bitrate") or "").strip()}
            if tipo == "radar":
                # Fase 6: o que ficou GRAVADO naquela embarcacao e' o padrao — a tela so' precisa
                # mandar o que o operador mudou agora.
                cfg = self._radar_da_embarcacao(embarcacao_id)
                for chave in ("fonte", "modo", "taxa", "alvo"):
                    if not radar[chave] and cfg.get(chave):
                        radar[chave] = cfg[chave]
                if not radar["fonte"]:
                    return self._json(422, {"erro": "escolha a fonte do radar (arquivo .drq ou "
                                                   "tcp://host:porta) ou grave a config da embarcacao",
                                            "radar": cfg})
                # nome legivel quando a tela nao manda um: quem opera ve "Radar de <embarcacao>" na
                # lista de envios, nao um fluxo sem nome.
                if not str(d.get("rotulo") or "").strip():
                    d["rotulo"] = f"Radar de {embarcacao_id}"
            r = ing_ao_vivo(tipo=tipo,
                            dispositivo=(str(d.get("dispositivo") or "").strip() or None),
                            resolucao=str(d.get("resolucao") or "1920x1080"), fps=int(d.get("fps") or 30),
                            rotulo=str(d.get("rotulo") or ""), fluxo_id=(str(d.get("fluxo_id") or "").strip() or None),
                            bitrate=(radar["alvo"] or str(d.get("bitrate") or "auto")),
                            embarcacao_id=embarcacao_id,
                            # RADAR (Fase 3/5): o sinal de radar entra na cadeia como uma camera — a fonte
                            # e' o arquivo .drq ou o radar pela rede, e o desenho (PPI/cru, 1 imagem por
                            # volta ou 30 fps) roda no servidor, que empurra os quadros crus no ffmpeg.
                            radar_fonte=(radar["fonte"] or None),
                            radar_modo=(radar["modo"] or "ppi"), radar_taxa=(radar["taxa"] or "30fps"))
            if "erro" in r:
                return self._json(422, r)
            # a resposta leva o nome do envio: a tela avisa "NO AR: <nome>" sem ter de adivinhar.
            if tipo == "radar":
                r.setdefault("rotulo", str(d.get("rotulo") or ""))
                r.setdefault("modo", radar["modo"] or "ppi")
                r.setdefault("taxa", radar["taxa"] or "30fps")
            auditar(u, "transmitir_ao_vivo", f"{r['fluxo_id']} ({r['alvo']})", self.client_address[0])
            return self._json(201, r, {"Cache-Control": "no-store"})
        if rota in ("/api/ingestao/capturar", "/api/envios/capturar"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador capturam video de teste"})
            d = self._corpo()
            tipo = str(d.get("tipo") or "camera")
            r = ing_capturar(tipo=tipo, dispositivo=(str(d.get("dispositivo") or "").strip() or None),
                             resolucao=str(d.get("resolucao") or "1920x1080"), fps=int(d.get("fps") or 30),
                             segundos=int(d.get("segundos") or 10), rotulo=str(d.get("rotulo") or ""))
            if "erro" in r:
                return self._json(422, r)
            auditar(u, "capturar_video",
                    f"{r['tipo']} {r['dispositivo']} -> {r['nome']} ({r['segundos']}s, {r['bitrate_kbps']} kbps)",
                    self.client_address[0])
            return self._json(201, r, {"Cache-Control": "no-store"})
        if rota in ("/api/ingestao/comprimir", "/api/envios/comprimir"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador comprimem video"})
            q = parse_qs(urlparse(self.path).query)
            def _qc(k, p=""):
                return (q.get(k) or [p])[0]
            qualidade = _qc("qualidade", "auto")
            fps = int(_qc("fps", "30") or 30)
            tipo_json = "application/json" in (self.headers.get("Content-Type") or "")
            if tipo_json:
                d = self._corpo()
                # fonte do JSON pode ser um LINK ou um clipe JA CAPTURADO da webcam/fonte sintetica
                arquivo_json = str(d.get("arquivo") or "").strip()
                endereco = str(d.get("url") or "").strip()
                comum = dict(qualidade=str(d.get("qualidade") or qualidade), fps=int(d.get("fps") or fps),
                             audio=bool(d.get("audio", False)), nome=str(d.get("rotulo") or "") or None)
                if arquivo_json:
                    nome_seguro = Path(arquivo_json).name
                    caminho = RAIZ / "ground" / "envios" / "originais" / nome_seguro
                    if not caminho.exists():
                        return self._json(404, {"erro": f"clipe capturado nao encontrado: {nome_seguro}"})
                    r = etapas_pipeline.comprimir(str(caminho), **comum)
                elif re.match(r"^https?://", endereco):
                    r = etapas_pipeline.comprimir(endereco, **comum)
                else:
                    return self._json(422, {"erro": "informe um link http(s) valido ou capture um clipe da webcam"})
            else:
                nome = re.sub(r"[^A-Za-z0-9 ._\-]", "_", Path(_qc("nome", "video.mp4")).name)[:80] or "video.mp4"
                origem_dir = RAIZ / "ground" / "envios" / "originais"
                origem_dir.mkdir(parents=True, exist_ok=True)
                destino = origem_dir / nome
                try:
                    self._corpo_bruto(destino)
                except ValueError as e:
                    return self._json(422, {"erro": str(e)})
                r = etapas_pipeline.comprimir(str(destino), qualidade=qualidade, fps=fps,
                                              nome=Path(nome).stem,
                                              audio=_qc("audio", "0") in ("1", "sim", "true"))
            if not r.get("ok"):
                return self._json(422, r)
            r["baixar"] = "/api/comprimido/" + r["nome_arquivo"]
            auditar(u, "comprimir_video",
                    f"{r['nome_arquivo']}: {r['entrada']['mb']} MB -> {r['comprimido']['mb']} MB ({r['corte_pct']}%)",
                    self.client_address[0])
            return self._json(201, r, {"Cache-Control": "no-store"})
        if rota in ("/api/ingestao/url", "/api/envios/url"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador enviam video de teste"})
            d = self._corpo()
            endereco = str(d.get("url") or "").strip()
            if not re.match(r"^https?://", endereco):
                return self._json(422, {"erro": "informe um link http(s) valido"})
            r = ing_iniciar(endereco, rotulo=str(d.get("rotulo") or "video por link"), fluxo_id=d.get("fluxo_id") or None,
                            bitrate=str(d.get("bitrate") or "auto"), codec=str(d.get("codec") or "libx264"),
                            repetir=bool(d.get("repetir", True)), tipo="url", audio=bool(d.get("audio", False)),
                                    fps=int(d.get("fps") or 30), guardar_arquivo=bool(d.get("guardar", False)),
                            embarcacao_id=str(d.get("embarcacao") or "psv-exemplo"))
            if "erro" in r:
                return self._json(422, r)
            auditar(u, "envio_video", f"link {endereco[:120]} -> {r['fluxo_id']}", self.client_address[0])
            return self._json(201, {"ok": True, **r}, {"Cache-Control": "no-store"})
        if rota == "/api/cameras/prontidao":
            # Estado de STAND-BY por camera NESTA maquina (pronta / no ar / ausente / em uso). Nao abre
            # camera nenhuma: le' a lista de dispositivos que o ffmpeg ja' entrega. E' o que a tela mostra
            # ANTES de o cliente ativar (regra do split: o sinal chega o tempo todo, nos transmitimos sob ordem).
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador veem a prontidao das cameras"})
            try:
                d = ing_prontidao()
            except Exception as e:  # noqa: BLE001
                return self._json(500, {"erro": f"nao consegui medir a prontidao ({type(e).__name__}: {e})"})
            return self._json(200, d, {"Cache-Control": "no-store"})
        if rota in ("/api/cameras/desligar", "/api/cameras/ligar"):
            # ligar/desligar a camera pela tela: quem manda e' a operacao (o cliente so olha).
            # desligar = para o envio e SOLTA o dispositivo; ligar = reabre com o ultimo ajuste.
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador ligam e desligam a camera"})
            d = self._corpo()
            cam_id = str(d.get("camera_id") or d.get("id") or "").strip()
            if not cam_id:
                return self._json(422, {"erro": "informe a camera"})
            desligar = rota.endswith("desligar")
            # QUEM CAPTURA E' A MAQUINA DE CAPTURA (dono, 19/11/2026): o sinal chega pelo split direto no
            # nosso dispositivo, entao aqui no LADO TERRA o clique NAO abre camera — vira ORDEM para o bordo.
            # Medido em 19/11/2026: sem isso o lado terra tentava `-f dshow` no Linux e a tela respondia
            # "Unknown input format: 'dshow'" / codigo 234, sem ninguem entender de onde vinha.
            if not ing_maquina_de_captura():
                if self._local():
                    # o pedido nasceu NESTA maquina: nao ha' para onde mandar ordem (criar ordem aqui
                    # seria um pedido que ninguem escuta) — e a captura NAO acontece aqui. Diga a verdade.
                    return self._json(422, {
                        "erro": ("esta maquina nao e' a de captura: nao ha' entrada de video aqui — "
                                 "a camera liga no PC de bordo (confira o cabo/USB do split)"),
                        "maquina_de_captura": False}, {"Cache-Control": "no-store"})
                try:
                    with conexao() as c:
                        cam = c.execute("SELECT id, embarcacao_id, fluxo_id, rotulo FROM cameras WHERE id=?",
                                        (cam_id,)).fetchone()
                except Exception as e:  # noqa: BLE001
                    return self._json(500, {"erro": f"nao consegui ler a camera ({type(e).__name__})"})
                if not cam:
                    return self._json(422, {"erro": "camera nao encontrada"})
                if not str(cam["embarcacao_id"] or "").strip():
                    return self._json(422, {"erro": "a camera ainda nao pertence a uma embarcacao: cadastre antes"})
                quem = f"{u['papel']}:{u['email']}" if u else "tela local"
                o = enfileirar_ordem(cam["embarcacao_id"], cam_id, cam["fluxo_id"],
                                     "parar" if desligar else "iniciar", motivo=f"pedido de {quem}")
                # alem da ordem (compatibilidade), grava a INTENCAO na flag: o bordo olha o desejo e age
                # na diferenca — e' assim que o botao do operador chega ao PC de captura sem porta aberta.
                # D3 do dono (24/11/2026): so' o DESLIGAR tem override manual. O LIGAR **limpa** o manual —
                # quem sustenta o "ligar" e' a sessao de quem assiste (`_desejo_das_cameras`), nunca o admin.
                with conexao() as c:
                    c.execute("""INSERT INTO desejo_camera
                                   (camera_id,embarcacao_id,desejo,versao,motivo,transmissao_id,manual,atualizado_em)
                                 VALUES (?,?,?,0,'','',?,?)
                                 ON CONFLICT(camera_id) DO UPDATE SET manual=excluded.manual""",
                              (cam_id, cam["embarcacao_id"], "parar" if desligar else "ligar",
                               "parar" if desligar else "", em_iso()))
                auditar(u, "ordem_camera_desligada" if desligar else "ordem_camera_ligada",
                        f"{cam_id} ({cam['embarcacao_id']}) ordem #{o['seq']}", self.client_address[0])
                return self._json(200, {"ok": True, "ordem": o["seq"], "enviado_ao_bordo": True,
                                        "recado": ("esta maquina nao e' a de captura: a ordem foi enviada ao "
                                                   "bordo e o PC de captura liga a camera")},
                                  {"Cache-Control": "no-store"})
            r = ing_desligar_camera(cam_id) if desligar else ing_ligar_camera(cam_id)
            if "erro" in r:
                return self._json(422, r)
            auditar(u, "camera_desligada" if desligar else "camera_ligada", cam_id, self.client_address[0])
            return self._json(200, r, {"Cache-Control": "no-store"})
        if rota in ("/api/ingestao/parar", "/api/envios/parar"):
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador enviam video de teste"})
            d = self._corpo()
            try:
                ident = int(d.get("id"))
            except (TypeError, ValueError):
                return self._json(422, {"erro": "informe o id do envio"})
            r = ing_parar(ident, remover_camera=bool(d.get("remover")))
            if "erro" in r:
                return self._json(404, r)
            auditar(u, "envio_video_parado", f"envio {ident} ({r.get('fluxo_id')})", self.client_address[0])
            return self._json(200, r, {"Cache-Control": "no-store"})
        if rota == "/api/analytics/marcas":
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(403, {"erro": "so operacao e administrador desenham as marcas"})
            d = self._corpo()
            try:
                marcas = gravar_marcas(u, str(d.get("camera_id") or ""), d.get("linha"), list(d.get("zonas") or []))
            except LookupError as e:
                return self._json(422, {"erro": str(e)})
            except (ValueError, TypeError, KeyError) as e:
                return self._json(422, {"erro": f"marca invalida: {e}"})
            return self._json(201, {"ok": True, "marcas": marcas})
        if rota == "/api/analytics/eventos":
            if not self._chave_analytics():
                return self._json(401, {"erro": "chave do agente de analise ausente ou invalida"})
            d = self._corpo()
            try:
                n = registrar_eventos(str(d.get("camera_id") or ""), list(d.get("eventos") or []))
            except LookupError as e:
                return self._json(422, {"erro": str(e)})
            except Exception as e:  # banco recusou: responde explicando, nunca fecha a conexao
                return self._json(400, {"erro": f"evento recusado: {e}"})
            return self._json(201, {"ok": True, "gravados": n})
        if rota == "/api/analytics/contagens":
            if not self._chave_analytics():
                return self._json(401, {"erro": "chave do agente de analise ausente ou invalida"})
            d = self._corpo()
            try:
                ident = registrar_contagem(str(d.get("camera_id") or ""), d)
            except LookupError as e:
                return self._json(422, {"erro": str(e)})
            except Exception as e:  # banco recusou: responde explicando, nunca fecha a conexao
                return self._json(400, {"erro": f"contagem recusada: {e}"})
            return self._json(201, {"ok": True, "id": ident})
        if rota.startswith("/whep/"):
            return self._whep(rota[len("/whep/"):], u)
        if rota == "/api/medicoes":
            # sessao de cliente NAO grava medicao: a bancada (loopback, sem sessao de usuario) grava;
            # operador/admin autenticado grava.
            if u and u["papel"] not in PAPEL_ADMIN:
                auditar(u, "escrita_negada", "medicoes", self.client_address[0])
                return self._json(403, {"erro": "so operador/admin grava medicao"})
            if not (u or self._local()):
                return self._json(401, {"erro": "entre no sistema"})
            codigo, corpo = inserir_medicao(self._corpo())
            if codigo == 201 and u:
                auditar(u, "gravar_medicao", str(corpo.get("id")), self.client_address[0])
            return self._json(codigo, corpo)
        if rota == "/api/usuarios":
            if not (u and u["papel"] == "admin"):
                return self._json(401, {"erro": "so o administrador do sistema"})
            d = self._corpo()
            faltando = [k for k in ("email", "nome", "papel") if not str(d.get(k, "")).strip()]
            if faltando:
                return self._json(422, {"erro": "usuario incompleto", "campos_faltando": faltando})
            if d["papel"] not in PAPEIS_DE_USUARIO:
                return self._json(422, {"erro": "papel invalido", "aceitos": list(PAPEIS_DE_USUARIO)})
            if d["papel"] == "cliente" and not d.get("cliente_id"):
                return self._json(422, {"erro": "usuario de cliente precisa de cliente_id"})
            if d["papel"] != "cliente":
                d["cliente_id"] = None
            email = str(d["email"]).strip().lower()
            with conexao() as c:
                if c.execute("SELECT 1 FROM usuarios WHERE email=?", (email,)).fetchone():
                    return self._json(409, {"erro": "e-mail ja cadastrado"})
                if d.get("cliente_id") and not c.execute("SELECT 1 FROM clientes WHERE id=?", (d["cliente_id"],)).fetchone():
                    return self._json(422, {"erro": "cliente_id inexistente"})
                senha = secrets.token_urlsafe(9)
                salt = secrets.token_hex(16)
                uid = email.split("@")[0][:24] + "-" + secrets.token_hex(3)
                c.execute("""INSERT INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt)
                             VALUES (?,?,?,?,?,?,?)""",
                          (uid, email, d["nome"], d["papel"], d.get("cliente_id"), hash_senha(senha, salt), salt))
            # A senha vale dos DOIS lados: no banco local (rede de protecao sem rede) e no Supabase
            # Auth, que e' quem confere no login. Sem isto o usuario criado pelo administrador tomava
            # 401 ao entrar — era o "usuario nao consegue entrar" (dono, 17/11/2026). Falha de rede
            # nao esconde o usuario: a linha local ja' existe e a resposta diz o que faltou.
            supabase = self._provisionar_no_supabase(email, senha, str(d["nome"]))
            auditar(u, "criar_usuario", email, self.client_address[0])
            # a senha inicial aparece UMA vez, para quem criou entregar; o banco guarda so o hash
            return self._json(201, {"id": uid, "email": email, "papel": d["papel"],
                                    "senha_inicial": senha, "supabase": supabase})
        if rota.startswith("/api/usuarios/") and rota.endswith("/embarcacoes"):
            # CONCEDER/REVOGAR embarcacao para um cliente (admin). Grava o conjunto INTEIRO: o corpo
            # manda a lista final; lista vazia volta o usuario ao padrao (todas as da propria empresa).
            # Embarcacao de OUTRA empresa e' recusada — vinculo nao amplia empresa.
            uid = rota[len("/api/usuarios/"):-len("/embarcacoes")].strip("/")
            if not (u and u["papel"] == "admin"):
                return self._json(401, {"erro": "so o administrador do sistema"})
            d = self._corpo()
            ids = d.get("embarcacao_ids")
            if not isinstance(ids, list):
                return self._json(422, {"erro": "mande `embarcacao_ids` (lista; vazia = todas da empresa)"})
            ids = sorted({str(i).strip() for i in ids if str(i).strip()})
            with conexao() as c:
                alvo = c.execute("SELECT id,email,nome,papel,cliente_id FROM usuarios WHERE id=?",
                                 (uid,)).fetchone()
                if not alvo:
                    return self._json(404, {"erro": "usuario nao encontrado"})
                if alvo["papel"] != "cliente":
                    return self._json(422, {"erro": "vinculo por embarcacao e' so' do papel cliente",
                                            "papel": alvo["papel"]})
                antes = {r["embarcacao_id"] for r in c.execute(
                    "SELECT embarcacao_id FROM usuario_embarcacoes WHERE usuario_id=?", (uid,)).fetchall()}
                if ids:
                    marcas = ",".join("?" * len(ids))
                    validas = {r["id"] for r in c.execute(
                        f"SELECT id FROM embarcacoes WHERE id IN ({marcas}) AND cliente_id=?",
                        (*ids, alvo["cliente_id"])).fetchall()}
                    fora = [i for i in ids if i not in validas]
                    if fora:
                        return self._json(422, {"erro": "embarcacao nao e' da empresa deste cliente",
                                                "fora": fora})
                c.execute("DELETE FROM usuario_embarcacoes WHERE usuario_id=?", (uid,))
                for i in ids:
                    c.execute("""INSERT OR IGNORE INTO usuario_embarcacoes
                                 (usuario_id,embarcacao_id,concedido_por) VALUES (?,?,?)""",
                              (uid, i, u["email"]))
            depois = set(ids)
            ganhos, perdidos = sorted(depois - antes), sorted(antes - depois)
            if ganhos:
                auditar(u, "escopo_concedido", f"{alvo['email']}:{','.join(ganhos)}", self.client_address[0])
            if perdidos:
                auditar(u, "escopo_revogado", f"{alvo['email']}:{','.join(perdidos)}", self.client_address[0])
            return self._json(200, {"ok": True, "vinculos": len(depois), "concedidas": sorted(depois),
                                    "ganhos": ganhos, "perdidos": perdidos})
        if rota.startswith("/api/usuarios/") and rota.endswith("/senha"):
            # Redefinir senha pelo administrador: a senha nova vale no banco local E no Supabase.
            # E' o conserto de quem foi criado antes desta correcao (senha so' local -> 401 no login).
            if not (u and u["papel"] == "admin"):
                return self._json(401, {"erro": "so o administrador do sistema"})
            uid = rota[len("/api/usuarios/"):-len("/senha")]
            with conexao() as c:
                alvo = c.execute("SELECT * FROM usuarios WHERE id=?", (uid,)).fetchone()
            if not alvo:
                return self._json(404, {"erro": "usuario inexistente"})
            senha = secrets.token_urlsafe(9)
            salt = secrets.token_hex(16)
            with conexao() as c:
                c.execute("UPDATE usuarios SET senha_hash=?, salt=?, interacoes=200000 WHERE id=?",
                          (hash_senha(senha, salt), salt, uid))
            supabase = self._provisionar_no_supabase(alvo["email"], senha, alvo["nome"])
            auditar(u, "redefinir_senha", alvo["email"], self.client_address[0])
            return self._json(200, {"id": uid, "email": alvo["email"], "senha_nova": senha,
                                    "supabase": supabase})
        if rota.startswith("/api/usuarios/") and rota.endswith("/ativo"):
            if not (u and u["papel"] == "admin"):
                return self._json(401, {"erro": "so o administrador do sistema"})
            uid = rota[len("/api/usuarios/"):-len("/ativo")]
            novo = 1 if self._corpo().get("ativo", True) else 0
            with conexao() as c:
                if not c.execute("SELECT 1 FROM usuarios WHERE id=?", (uid,)).fetchone():
                    return self._json(404, {"erro": "usuario inexistente"})
                c.execute("UPDATE usuarios SET ativo=? WHERE id=?", (novo, uid))
                if not novo:
                    c.execute("DELETE FROM sessoes WHERE usuario_id=?", (uid,))
            auditar(u, "ativar_usuario" if novo else "desativar_usuario", uid, self.client_address[0])
            return self._json(200, {"id": uid, "ativo": bool(novo)})
        m_img = re.match(r"^/api/(embarcacoes|clientes)/([^/]+)/(foto|logo)$", rota)
        if m_img:
            # TROCAR/TIRAR A IMAGEM (rodada 048, dono 10/12/2026). So' o ADMIN troca. O CORPO CRU sao os
            # BYTES (o navegador manda o arquivo direto, sem multipart — mesmo caminho do video em
            # `_corpo_bruto`). Corpo VAZIO = tira a imagem (o botao "tirar a foto/logo").
            if not pode_configurar(u):
                return self._json(403, {"erro": "so' o admin troca a imagem"})
            familia, alvo_id, coluna = m_img.group(1), unquote(m_img.group(2)), m_img.group(3)
            tabela = "embarcacoes" if familia == "embarcacoes" else "clientes"
            with conexao() as c:
                if not c.execute(f"SELECT 1 FROM {tabela} WHERE id=?", (alvo_id,)).fetchone():
                    return self._json(404, {"erro": "nao existe"})
            n = int(self.headers.get("Content-Length") or 0)
            if n > IMG_TETO:
                return self._json(413, {"erro": f"imagem grande demais ({n} bytes); o limite e' "
                                                f"{IMG_TETO} bytes (4 MB)"})
            if n <= 0:
                with conexao() as c:
                    c.execute(f"UPDATE {tabela} SET {coluna}=NULL, {coluna}_tipo='', {coluna}_em='' "
                              f"WHERE id=?", (alvo_id,))
                auditar(u, f"tirar_{coluna}", alvo_id, self.client_address[0])
                return self._json(200, {"ok": True, "alvo": alvo_id, "tem": False})
            dados = self._corpo_bytes(IMG_TETO)
            tipo = tipo_da_imagem(dados)
            if not tipo:
                return self._json(422, {"erro": "imagem nao aceita: use JPEG, PNG ou WebP (ate 4 MB)"})
            agora = em_iso()
            with conexao() as c:
                c.execute(f"UPDATE {tabela} SET {coluna}=?, {coluna}_tipo=?, {coluna}_em=? WHERE id=?",
                          (sqlite3.Binary(dados), tipo, agora, alvo_id))
            auditar(u, f"trocar_{coluna}", alvo_id, self.client_address[0])
            return self._json(200, {"ok": True, "alvo": alvo_id, "tipo": tipo, "bytes": len(dados),
                                    "em": agora, "tem": True})
        if rota == "/api/clientes":
            # D4 (dono, 25/11/2026): cadastrar/editar empresa e' do ADMIN.
            if not pode_configurar(u):
                return self._json(401, {"erro": "so' o admin cadastra empresa"})
            d = self._corpo()
            faltando = [k for k in ("id", "nome") if not str(d.get(k, "")).strip()]
            if faltando:
                return self._json(422, {"erro": "cliente incompleto", "campos_faltando": faltando})
            with conexao() as c:
                ja = c.execute("SELECT nome FROM clientes WHERE id=?", (d["id"],)).fetchone()
                if ja:
                    # recadastrar o mesmo cliente com o mesmo nome nao e erro (a tela pode reenviar);
                    # trocar o nome de um identificador ja usado e que e conflito
                    if str(ja["nome"]).strip() == str(d["nome"]).strip():
                        return self._json(200, {"id": d["id"], "nome": d["nome"], "ja_existia": True})
                    return self._json(409, {"erro": "cliente ja existe com outro nome"})
                # O ENDERECO DO LADO TERRA DA EMPRESA (rodada 045): o PADRAO das embarcacoes dela —
                # a que tiver o proprio endereco vence (`endereco_do_terra`). Vazio = o da instalacao.
                terra_url = str(d.get("terra_url") or "").strip().rstrip("/")
                if terra_url and not terra_url.startswith(("http://", "https://")):
                    return self._json(422, {"erro": "terra_url tem que começar com http:// ou https://"})
                terra_id = str(d.get("terra_id") or "").strip()
                if terra_id and not terras_modulo.obter(c, terra_id):
                    return self._json(422, {"erro": "terra_id inexistente na lista de terras"})
                if not terra_id and terra_url:
                    terra_id = terras_modulo.terra_para_url_legada(c, terra_url, f"Terra de {d['id']}", em_iso())
                c.execute("INSERT INTO clientes (id,nome,terra_url,terra_id) VALUES (?,?,?,?)",
                          (d["id"], d["nome"], terra_url, terra_id))
            auditar(u, "criar_cliente", d["id"], self.client_address[0])
            return self._json(201, {"id": d["id"], "nome": d["nome"], "terra_url": terra_url})
        if rota == "/api/embarcacoes":
            # D4 (dono, 25/11/2026): cadastrar embarcacao e' do ADMIN.
            if not pode_configurar(u):
                return self._json(401, {"erro": "so' o admin cadastra embarcacao"})
            d = self._corpo()
            faltando = [k for k in ("id", "cliente_id", "nome") if not str(d.get(k, "")).strip()]
            if faltando:
                return self._json(422, {"erro": "embarcacao incompleta", "campos_faltando": faltando})
            with conexao() as c:
                if not c.execute("SELECT 1 FROM clientes WHERE id=?", (d["cliente_id"],)).fetchone():
                    return self._json(422, {"erro": "cliente_id inexistente"})
                if c.execute("SELECT 1 FROM embarcacoes WHERE id=?", (d["id"],)).fetchone():
                    return self._json(409, {"erro": "embarcacao ja existe"})
                terra_url = str(d.get("terra_url") or "").strip().rstrip("/")
                if terra_url and not terra_url.startswith(("http://", "https://")):
                    return self._json(422, {"erro": "terra_url tem que começar com http:// ou https://"})
                terra_id = str(d.get("terra_id") or "").strip()
                if terra_id and not terras_modulo.obter(c, terra_id):
                    return self._json(422, {"erro": "terra_id inexistente na lista de terras"})
                if not terra_id and terra_url:
                    terra_id = terras_modulo.terra_para_url_legada(c, terra_url, f"Terra de {d['id']}", em_iso())
                # D12/RN-28: a identidade NASCE aqui (uid = identificador da criacao) e NUNCA muda —
                # renomear o identificador depois so' muda o que a tela mostra.
                _garantir_identidade_estavel(c)
                c.execute("INSERT INTO embarcacoes (id,cliente_id,nome,imo,estado,terra_url,terra_id,uid)"
                          " VALUES (?,?,?,?,?,?,?,?)",
                          (d["id"], d["cliente_id"], d["nome"], d.get("imo", ""), d.get("estado", "em operacao"),
                           terra_url, terra_id, d["id"]))
            auditar(u, "criar_embarcacao", d["id"], self.client_address[0])
            return self._json(201, {"id": d["id"]})
        if rota.startswith("/api/clientes/") and rota.endswith("/editar"):
            # EDITAR EMPRESA (dono, 25/11/2026, verbatim: "nao vejo onde editar as cameras,
            # embarcacoes e clientes"). Nome e IDENTIFICADOR — D3 = "renomeavel", com a transacao nos
            # filhos (`renomear_identificador`). A trilha de auditoria guarda de -> para.
            # Rodada 045: entra tambem o ENDERECO DO LADO TERRA da empresa (o padrao das embarcacoes).
            if not pode_configurar(u):
                return self._json(403, {"erro": "so' o admin edita empresa"})
            cid = rota[len("/api/clientes/"):-len("/editar")]
            d = self._corpo()
            with conexao() as c:
                linha = c.execute("SELECT * FROM clientes WHERE id=?", (cid,)).fetchone()
            if not linha:
                return self._json(404, {"erro": "empresa inexistente"})
            mudou, id_original = [], cid
            nome = str(d.get("nome") or "").strip()
            if nome and nome != str(linha["nome"] or "").strip():
                with conexao() as c:
                    c.execute("UPDATE clientes SET nome=? WHERE id=?", (nome, cid))
                mudou.append("nome")
            # O ENDERECO DO LADO TERRA DA EMPRESA (rodada 045). Vazio ZERA o da empresa (as
            # embarcacoes dela voltam a cair no da instalacao) — e' o jeito de desfazer.
            if "terra_url" in d:
                terra = str(d.get("terra_url") or "").strip().rstrip("/")
                if terra and not terra.startswith(("http://", "https://")):
                    return self._json(422, {"erro": "terra_url tem que começar com http:// ou https://"})
                if terra != str(linha["terra_url"] or "").strip().rstrip("/"):
                    with conexao() as c:
                        tid = terras_modulo.terra_para_url_legada(c, terra, f"Terra de {cid}", em_iso())
                        c.execute("UPDATE clientes SET terra_url=?, terra_id=? WHERE id=?",
                                  (terra, tid, cid))
                    mudou.append("terra_url")
            if "terra_id" in d:
                terra_id = str(d.get("terra_id") or "").strip()
                with conexao() as c:
                    if terra_id and not terras_modulo.obter(c, terra_id):
                        return self._json(422, {"erro": "terra_id inexistente na lista de terras"})
                    c.execute("UPDATE clientes SET terra_id=? WHERE id=?", (terra_id, cid))
                mudou.append("terra_id")
            id_novo = str(d.get("id_novo") or d.get("novo_id") or "").strip()
            if id_novo and id_novo != cid:
                r = renomear_identificador("clientes", cid, id_novo)
                if not r.get("ok"):
                    return self._json(404 if r.get("nao_encontrado") else 422, r)
                cid = str(r["id"])
                mudou.append("id")
            if not mudou:
                return self._json(200, {"ok": True, "id": cid, "mudou": [],
                                        "observacao": "nada a mudar (nome igual e identificador igual)"})
            auditar(u, "editar_cliente", f"{id_original} -> {cid} [{','.join(mudou)}]",
                    self.client_address[0])
            return self._json(200, {"ok": True, "id": cid, "de": id_original, "mudou": mudou})
        if rota.startswith("/api/embarcacoes/") and rota.endswith("/editar"):
            # EDITAR EMBARCACAO: nome, IMO, vinculo com a empresa e o proprio identificador (D3).
            if not pode_configurar(u):
                return self._json(403, {"erro": "so' o admin edita embarcacao"})
            eid = rota[len("/api/embarcacoes/"):-len("/editar")]
            d = self._corpo()
            with conexao() as c:
                linha = c.execute("SELECT * FROM embarcacoes WHERE id=?", (eid,)).fetchone()
            if not linha:
                return self._json(404, {"erro": "embarcacao inexistente"})
            mudou, id_original = [], eid
            campos = {}
            for chave in ("nome", "imo", "estado"):
                if chave in d:
                    campos[chave] = str(d.get(chave) or "").strip()
            if "terra_url" in d:
                campos["terra_url"] = str(d.get("terra_url") or "").strip().rstrip("/")
                if campos["terra_url"] and not campos["terra_url"].startswith(("http://", "https://")):
                    return self._json(422, {"erro": "terra_url tem que começar com http:// ou https://"})
            if "terra_id" in d:
                terra_id = str(d.get("terra_id") or "").strip()
                with conexao() as c:
                    if terra_id and not terras_modulo.obter(c, terra_id):
                        return self._json(422, {"erro": "terra_id inexistente na lista de terras"})
                campos["terra_id"] = terra_id
            elif "terra_url" in campos:
                # esvaziar o endereco legado = voltar a herdar da empresa (sem terra proprio)
                with conexao() as c:
                    campos["terra_id"] = terras_modulo.terra_para_url_legada(
                        c, campos["terra_url"], f"Terra de {eid}", em_iso())
            if "nome" in campos and not campos["nome"]:
                return self._json(422, {"erro": "nome da embarcacao nao pode ficar vazio"})
            cliente_novo = str(d.get("cliente_id") or "").strip()
            if cliente_novo:
                with conexao() as c:
                    if not c.execute("SELECT 1 FROM clientes WHERE id=?", (cliente_novo,)).fetchone():
                        return self._json(422, {"erro": "cliente_id inexistente"})
                campos["cliente_id"] = cliente_novo
            if campos:
                sets = ", ".join(f"{k}=?" for k in campos)
                with conexao() as c:
                    c.execute(f"UPDATE embarcacoes SET {sets} WHERE id=?", (*campos.values(), eid))
                mudou.extend(sorted(campos))
            id_novo = str(d.get("id_novo") or d.get("novo_id") or "").strip()
            if id_novo and id_novo != eid:
                r = renomear_identificador("embarcacoes", eid, id_novo)
                if not r.get("ok"):
                    return self._json(404 if r.get("nao_encontrado") else 422, r)
                eid = str(r["id"])
                mudou.append("id")
            if not mudou:
                return self._json(200, {"ok": True, "id": eid, "mudou": [], "observacao": "nada a mudar"})
            auditar(u, "editar_embarcacao", f"{id_original} -> {eid} [{','.join(mudou)}]",
                    self.client_address[0])
            return self._json(200, {"ok": True, "id": eid, "de": id_original, "mudou": mudou})
        if rota == "/api/varredura":
            # VARRER AGORA (botao da tela do bordo). Mesma regra do cadastro de camera: operacao/admin,
            # ou o usuario do PC de captura NA PROPRIA maquina (a varredura so' faz sentido onde a camera
            # esta' plugada). Cliente nao varre. A varredura nao mexe na configuracao do admin.
            #
            # 23/11/2026: a maquina de captura passou a ser AUTONOMA (nao ha login nela — "no pc de
            # captura ninguém precisa abrir nada"), entao a PROPRIA maquina de captura pede a varredura
            # por loopback, sem sessao: e' a mesma maquina que varre, nunca uma maquina de fora.
            if not ((u and u["papel"] in PAPEL_ADMIN)
                    or (u and u["papel"] in ("tecnico", "captura") and self._local())
                    or self._maquina_de_captura()):
                return self._json(401, {"erro": "entre no sistema"})
            import varredura_do_bordo
            r = varredura_do_bordo.varrer()
            return self._json(200 if r.get("ok") else 422, r)
        if rota == "/api/cameras/anuncio":
            return self._anuncio_bordo()
        if rota == "/api/qualidade/anuncio":
            return self._anuncio_qualidade()
        if rota == "/api/envios/anuncio":
            # o bordo DECLARA os numeros do envio que esta' no ar (lado "declarado" do atestado)
            return self._anuncio_envio()
        if rota == "/api/cameras":
            # Quem cadastra: (a) o ADMIN em terra (`pode_configurar` — D4 do dono, 25/11/2026: "so'
            # admin"); (b) a PROPRIA maquina de captura DECLARADA e ativada (`_maquina_de_captura` — o
            # painel do bordo e' servido pelo bordo, SEM login: dono 23/11/2026 "no pc de captura ninguem
            # precisa abrir nada" e 25/11/2026 "o cadastro das cameras ip terao que ser no app de
            # captura"); (c) o usuario de CAPTURA na PROPRIA maquina (papel + loopback). Loopback SEM
            # declaracao (o servidor de terra rodando na mesma maquina) NAO basta: um observador remoto
            # continua recusado, mesmo que fale por 127.0.0.1.
            if not (pode_configurar(u) or self._maquina_de_captura()
                    or (u and u["papel"] in ("tecnico", "captura") and self._local())):
                return self._json(401, {"erro": "entre no sistema"})
            d = self._corpo()
            # CREDENCIAL DE CAMERA NUNCA ENTRA NO CADASTRO. Dono (25/11/2026): "senha nao pode vazar,
            # entao tem que tudo ficar no bordo". Recusar aqui e' o que garante que a senha nao tem
            # como ser gravada no banco nem publicada no lado terra, mesmo por engano de quem chama.
            for proibido in ("senha", "password", "passwd", "pwd", "segredo", "credencial"):
                if proibido in d:
                    return self._json(422, {
                        "erro": ("a SENHA da camera nao entra no cadastro: o segredo fica no arquivo "
                                 "local do PC de captura (segredo_camera), nunca no banco nem no lado terra"),
                        "onde_por_o_segredo": str(segredo_camera.caminho(str(d.get("id") or "cam"))),
                        "formato": "uma linha `usuario:senha` no arquivo acima, no PC de captura"})
            # identificador derivado do fluxo: menos campo para o dono preencher
            if not str(d.get("id", "")).strip():
                d["id"] = re.sub(r"[^a-zA-Z0-9_\\-]", "-", str(d.get("fluxo_id", "")).strip())
            d["rotulo"] = str(d.get("rotulo") or d.get("fluxo_id", "")).strip()
            ip = str(d.get("ip") or "").strip()
            porta = str(d.get("porta") or "").strip()
            entrada = str(d.get("entrada") or ("rede" if ip else "usb")).strip().lower()
            if entrada not in ("usb", "rede"):
                return self._json(422, {"erro": "entrada invalida: use 'usb' (dshow/HDMI) ou 'rede' (IP)"})
            # TIPO da camera (dono, 25/11/2026): 'camera' | 'radar' | 'flir'. E' o que decide o que o
            # observador (Petrobras/IBAMA) ve. Sem informar, o nome decide — o mesmo criterio de antes,
            # para o cadastro que ja' existe continuar funcionando.
            tipo = str(d.get("tipo") or "").strip().lower()
            if tipo not in ("", "camera", "radar", "flir"):
                return self._json(422, {"erro": "tipo invalido: use 'camera', 'radar' ou 'flir'"})
            if not tipo:
                nome_cam = " ".join(str(x or "") for x in (
                    d.get("id"), d.get("rotulo"), d.get("fluxo_id"),
                    d.get("local"), d.get("alvo"))).lower()
                tipo = "flir" if "flir" in nome_cam else ("radar" if "radar" in nome_cam else "camera")
            if ip and not self._local():
                # D1 do dono (25/11/2026): "nao vamos poder inserir nem o ip no admin, o cadastro das
                # cameras ip terao que ser no app de captura". O endereco so' entra por aqui a partir
                # da PROPRIA maquina de captura (loopback) — nunca pelo navegador do admin.
                return self._json(422, {"erro": ("o endereco da camera (IP) e' cadastrado NO PC DE CAPTURA, "
                                                 "nao no admin: quem aponta para o IP e' o app de captura")})
            if entrada == "rede" and not ip:
                return self._json(422, {"erro": "camera de rede sem IP: informe o endereco no PC de captura"})
            if ip and not re.match(r"^[0-9a-zA-Z.:\-]{3,64}$", ip):
                return self._json(422, {"erro": "ip invalido"})
            if porta and not (porta.isdigit() and 1 <= int(porta) <= 65535):
                return self._json(422, {"erro": "porta invalida"})
            faltando = [k for k in ("id", "rotulo", "fluxo_id") if not str(d.get(k, "")).strip()]
            if faltando:
                return self._json(422, {"erro": "camera incompleta", "campos_faltando": faltando})
            with conexao() as c:
                if not str(d.get("embarcacao_id", "")).strip():
                    linha = c.execute("SELECT id FROM embarcacoes ORDER BY id LIMIT 1").fetchone()
                    if not linha:
                        return self._json(422, {"erro": "cadastre uma embarcacao primeiro"})
                    d["embarcacao_id"] = linha["id"]
                elif not c.execute("SELECT 1 FROM embarcacoes WHERE id=?", (d["embarcacao_id"],)).fetchone():
                    return self._json(422, {"erro": "embarcacao_id inexistente"})
                dispositivo = str(d.get("dispositivo") or "").strip()
                if dispositivo:
                    # dispositivo local desta maquina: e' o que permite LIGAR a camera sem envio de teste
                    c.execute("""INSERT INTO config_local (camera_id,chave,valor,versao,atualizado_em)
                                 VALUES (?,?,?,0,?)
                                 ON CONFLICT(camera_id,chave) DO UPDATE SET valor=excluded.valor,
                                   atualizado_em=excluded.atualizado_em""",
                              (d["id"], "dispositivo", dispositivo, em_iso()))
                # ENTRADA da camera (usb|rede) FICA NESTA MAQUINA: e' o que a tela do bordo e o agente
                # leem para saber se abrem o dshow ou apontam para o RTSP do cadastro local.
                c.execute("""INSERT INTO config_local (camera_id,chave,valor,versao,atualizado_em)
                             VALUES (?,?,?,0,?)
                             ON CONFLICT(camera_id,chave) DO UPDATE SET valor=excluded.valor,
                               atualizado_em=excluded.atualizado_em""",
                          (d["id"], "entrada", entrada, em_iso()))
                c.execute("""INSERT OR REPLACE INTO cameras
                             (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo,tipo)
                             VALUES (?,?,?,?,?,1,?,?,?,?,?,?)""",
                          (d["id"], d["embarcacao_id"], d["rotulo"], d["fluxo_id"], d.get("local", ""),
                           ip, porta, str(d.get("protocolo") or "rtsp"), str(d.get("canal") or ""),
                           str(d.get("alvo") or ""), tipo))
            # ESPELHO NO BANCO (Fase 1, 0.8.0): o cadastro TAMBEM vai para o Supabase, que e' a base de
            # verdade do dono. So' o lado terra tem a chave de servico; falha aqui NAO impede cadastrar
            # nesta maquina (o SQLite e' o banco de operacao), mas aparece na resposta e em /api/saude.
            try:
                import supabase_escrita
                with conexao() as c:
                    nome_emb = c.execute("SELECT nome FROM embarcacoes WHERE id=?",
                                         (d["embarcacao_id"],)).fetchone()
                espelho = supabase_escrita.espelhar(dict(d, ativo=1,
                                                         embarcacao_nome=(nome_emb["nome"] if nome_emb else "")))
            except Exception as e:  # noqa: BLE001
                espelho = {"ok": False, "motivo": f"{type(e).__name__}: {e}"}
            auditar(u, "criar_camera", (d["id"] + " " + ip + ":" + porta).strip(": ")
                    + ("" if espelho.get("ok") else " [banco: NAO]"), self.client_address[0])
            # Publica o CADASTRO no lado terra na hora: a tela do cliente vive no lado terra, e ate'
            # aqui a camera so' chegava la' quando o fluxo subia ("cadastrei cam-01 aqui e o cliente
            # nao mostra nada"). Vai so' id/rotulo/fluxo/ativo — sem endereco nem credencial.
            lado = {"ok": False, "motivo": "nao tentei"}
            try:
                import repasse
                lado = repasse.publicar_cadastro({"id": d["id"], "fluxo_id": d["fluxo_id"],
                                                  "rotulo": d["rotulo"], "embarcacao_id": d["embarcacao_id"],
                                                  "ativo": 1})
            except Exception as e:
                lado = {"ok": False, "motivo": f"{type(e).__name__}: {e}"}
            resposta = {"id": d["id"], "ip": ip, "porta": porta, "entrada": entrada,
                        "lado_terra": lado, "supabase": espelho}
            if entrada == "rede":
                # a tela do bordo precisa saber se JA' tem segredo configurado (nunca o valor)
                resposta["segredo"] = estado_do_segredo(str(d["id"]))
            return self._json(201, resposta)
        if rota.startswith("/api/cameras/") and rota.endswith("/segredo"):
            # ESTADO DO SEGREDO da camera de rede (nunca o valor). So' a PROPRIA maquina de captura
            # (loopback) ou admin: o caminho do arquivo e' informacao de operacao do bordo.
            if not (self._local() or pode_configurar(u)):
                return self._json(403, {"erro": "so' a maquina de captura ve o estado do segredo"})
            cid = rota[len("/api/cameras/"):-len("/segredo")]
            with conexao() as c:
                cam = c.execute("SELECT * FROM cameras WHERE id=?", (cid,)).fetchone()
            if not cam:
                return self._json(404, {"erro": "camera inexistente"})
            e = estado_do_segredo(cid)
            e.update({"id": cid, "entrada": ("rede" if str(cam["ip"] or "").strip() else "usb"),
                      "aponta_para": ingestao_modulo.endereco_da_camera(cam)})
            return self._json(200, e, {"Cache-Control": "no-store"})
        if rota == "/api/cameras/publicar":
            # Forca a publicacao do cadastro das cameras DESTA maquina no lado terra. E' o que a tela
            # usa quando a camera ja' existia aqui antes (registrada quando a publicacao automatica
            # ainda nao existia) e o cliente nao mostra nada.
            if not (u and u["papel"] in PAPEL_ADMIN) and not self._local():
                return self._json(401, {"erro": "entre no sistema"})
            import repasse
            with conexao() as c:
                cams = [dict(x) for x in c.execute("SELECT * FROM cameras ORDER BY id")]
            enviadas, falhas = [], []
            for cam in cams:
                r = repasse.publicar_cadastro(cam)
                (enviadas if r.get("ok") else falhas).append(cam["id"])
            # E o mesmo botao tambem POE O CADASTRO NO BANCO (Supabase) — e' o que faz a tabela do
            # dono sair de 1 linha para o cadastro real, sem ele rodar script nenhum.
            no_banco, sem_banco = [], []
            try:
                import supabase_escrita
                for cam in cams:
                    r = supabase_escrita.espelhar(cam)
                    (no_banco if r.get("ok") else sem_banco).append(cam["id"])
            except Exception as e:  # noqa: BLE001
                sem_banco = [f"modulo indisponivel ({type(e).__name__}: {e})"]
            auditar(u, "publicar_cadastro_cameras", f"{len(enviadas)} ok / {len(falhas)} falha",
                    self.client_address[0])
            return self._json(200, {"ok": not falhas, "publicadas": enviadas, "falharam": falhas,
                                    "no_banco": no_banco, "fora_do_banco": sem_banco})
        if rota.startswith("/api/cameras/") and rota.endswith("/remover"):
            # Tirar da operacao a camera que nao e' mais usada: para o envio dela, apaga o cadastro
            # AQUI e publica a remocao no lado terra — senao a camera fica para sempre no app do
            # cliente (desativar escondia, mas o cadastro continuava). Trechos e auditoria ficam.
            # D4 (dono, 25/11/2026): remover cadastro de camera e' do ADMIN — ou da PROPRIA maquina de
            # captura DECLARADA e ativada (o painel do bordo remove o cadastro que ele mesmo criou).
            if not (pode_configurar(u) or self._maquina_de_captura()):
                return self._json(403, {"erro": "so' o admin remove camera (D4 de 25/11/2026)"})
            cid = rota[len("/api/cameras/"):-len("/remover")]
            with conexao() as c:
                cam = c.execute("SELECT * FROM cameras WHERE id=?", (cid,)).fetchone()
            if not cam:
                return self._json(404, {"erro": "camera inexistente"})
            parado = ing_desligar_camera(cid)
            with conexao() as c:
                c.execute("DELETE FROM cameras WHERE id=?", (cid,))
            # o cadastro sai do Supabase junto (senao a camera fica no banco depois de sumir da tela)
            try:
                import supabase_escrita
                banco = supabase_escrita.espelhar({"id": cid}, remover=True)
            except Exception as e:  # noqa: BLE001
                banco = {"ok": False, "motivo": f"{type(e).__name__}: {e}"}
            lado = {"ok": False, "motivo": "nao tentei"}
            try:
                import repasse
                lado = repasse.publicar_cadastro({"id": cam["id"], "fluxo_id": cam["fluxo_id"],
                                                  "rotulo": cam["rotulo"], "ativo": 0,
                                                  "embarcacao_id": cam["embarcacao_id"]}, remover=True)
            except Exception as e:
                lado = {"ok": False, "motivo": f"{type(e).__name__}: {e}"}
            auditar(u, "remover_camera", f"{cid} ({cam['fluxo_id']})", self.client_address[0])
            return self._json(200, {"ok": True, "id": cid, "fluxo_id": cam["fluxo_id"],
                                    "envio_parado": bool((parado or {}).get("ok")),
                                    "lado_terra": lado, "supabase": banco, "trechos_preservados": True})
        if rota.startswith("/api/cameras/") and rota.endswith("/nome"):
            # O NOME da camera (0.12.0, dono 23/11/2026): "a captura pega as informações e replica no
            # app de captura, inclusive os nomes das câmeras". Aqui o nome muda no cadastro do lado
            # terra E desce como a chave `rotulo` da config — o PC de captura aplica e confirma. Sem
            # isto o nome vivia so' aqui: o bordo continuava com o nome do dispositivo e a varredura
            # seguinte reescrevia o rotulo por cima.
            # D4 (dono, 25/11/2026): dar nome ao cadastro da camera e' do ADMIN.
            if not pode_configurar(u):
                return self._json(403, {"erro": "so' o admin da' nome a camera (D4 de 25/11/2026)"})
            cid = rota[len("/api/cameras/"):-len("/nome")]
            d = self._corpo()
            nome = str(d.get("rotulo") or "").strip()
            with conexao() as c:
                cam = c.execute("SELECT * FROM cameras WHERE id=?", (cid,)).fetchone()
            if not cam:
                return self._json(404, {"erro": "camera inexistente"})
            publicado = publicar_config(cam["embarcacao_id"], cid, CHAVE_NOME_CAMERA, nome,
                                        origem=(u["email"] if u else ""))
            if publicado.get("erro"):
                return self._json(422, publicado)
            with conexao() as c:
                c.execute("UPDATE cameras SET rotulo=? WHERE id=?", (nome, cid))
            auditar(u, "nome_da_camera", f"{cid} -> {nome!r} (v{publicado.get('versao')})",
                    self.client_address[0])
            return self._json(200, {"ok": True, "id": cid, "rotulo": nome, "bordo": publicado,
                                    "recado": "nome publicado para o PC de captura: ele aplica e "
                                              "confirma na proxima leitura"})
        if rota.startswith("/api/cameras/") and rota.endswith("/editar"):
            # Editar a camera EM OPERACAO, campo a campo. `POST /api/cameras` e' INSERT OR REPLACE
            # (recria a linha e zera `ativo`): serve para criar, nao para editar. Aqui muda SO' o que
            # veio no corpo, sem resetar `ativo`, `alvo` nem o que o cliente ja' ve.
            # D4 (dono, 25/11/2026): editar o CADASTRO da camera e' do ADMIN. Excecoes mantidas: a
            # PROPRIA maquina de captura DECLARADA e ativada (`_maquina_de_captura` — o painel do bordo,
            # servido pelo bordo, SEM login) e o usuario de CAPTURA no loopback — porque e' la' que o
            # endereco da camera de rede e' cadastrado (dono: "o cadastro das cameras ip terao que ser no
            # app de captura").
            if not (pode_configurar(u) or self._maquina_de_captura()
                    or (u and u["papel"] in ("tecnico", "captura") and self._local())):
                return self._json(403, {"erro": "so' o admin edita camera (ou a propria maquina de captura)"})
            cid = rota[len("/api/cameras/"):-len("/editar")]
            d = self._corpo()
            campos, mudados = {}, []
            with conexao() as c:
                cam = c.execute("SELECT * FROM cameras WHERE id=?", (cid,)).fetchone()
                if not cam:
                    return self._json(404, {"erro": "camera inexistente"})
                for chave in ("rotulo", "embarcacao_id", "ip", "porta", "protocolo", "canal", "fluxo_id",
                              "tipo"):
                    if chave not in d:
                        continue
                    if chave in ("ip", "porta", "protocolo", "canal") and not self._local():
                        # D1 do dono (25/11/2026): "nao vamos poder inserir nem o ip no admin".
                        return self._json(422, {"erro": ("o endereco da camera (ip/porta/canal) e' cadastrado "
                                                         "NO PC DE CAPTURA: o admin nao poe endereco de camera")})
                    valor = str(d.get(chave) or "").strip()
                    if chave == "rotulo" and not valor:
                        return self._json(422, {"erro": "rotulo nao pode ficar vazio"})
                    if chave == "tipo" and valor not in ("camera", "radar", "flir"):
                        return self._json(422, {"erro": "tipo invalido: use camera, radar ou flir"})
                    if chave == "ip" and valor and not re.match(r"^[0-9a-zA-Z.:\-]{3,64}$", valor):
                        return self._json(422, {"erro": "ip invalido"})
                    if chave == "porta" and valor and not (valor.isdigit() and 1 <= int(valor) <= 65535):
                        return self._json(422, {"erro": "porta invalida"})
                    if chave == "fluxo_id":
                        valor = re.sub(r"[^a-zA-Z0-9_\-]", "-", valor)
                    if valor != str(cam[chave] or ""):
                        campos[chave] = valor
                        mudados.append(chave)
                if not mudados:
                    return self._json(200, {"ok": True, "id": cid, "mudou": [],
                                            "observacao": "nada a mudar"})
                if "tipo" in campos:
                    # O ADMIN DECIDIU O TIPO (plano unico, 25/11/2026 — "o bordo propoe, o admin
                    # decide"): marca a decisao; a partir daqui o anuncio do bordo nao sobrescreve mais
                    # (o radar de oleo / a FLIR que o observador ve' passam a ser o que o admin disse).
                    campos["tipo_definido_pelo_admin"] = 1
                if campos.get("embarcacao_id") and not c.execute(
                        "SELECT 1 FROM embarcacoes WHERE id=?", (campos["embarcacao_id"],)).fetchone():
                    return self._json(422, {"erro": "embarcacao_id inexistente"})
                c.execute("UPDATE cameras SET " + ", ".join(f"{k}=?" for k in campos) + " WHERE id=?",
                          (*campos.values(), cid))
                cam = c.execute("SELECT * FROM cameras WHERE id=?", (cid,)).fetchone()
            # mexer na FONTE (endereco/porta/canal/fluxo) so' vale no ar se reabrir; rotulo nao mexe no video
            fonte_mudou = any(k in mudados for k in ("ip", "porta", "protocolo", "canal", "fluxo_id"))
            aplicado = (self._reabrir_para_aplicar(cam) if fonte_mudou
                        else {"aplicado": False, "motivo": "nao mexe na fonte: o video em curso segue"})
            auditar(u, "editar_camera", f"{cid} " + ",".join(mudados), self.client_address[0])
            try:
                import repasse
                repasse.publicar_cadastro({"id": cam["id"], "fluxo_id": cam["fluxo_id"],
                                           "rotulo": cam["rotulo"], "ativo": cam["ativo"],
                                           "embarcacao_id": cam["embarcacao_id"]})
            except Exception:
                pass
            return self._json(200, {"ok": True, "id": cid, "mudou": mudados, **aplicado})
        if rota.startswith("/api/cameras/") and rota.endswith("/alvo"):
            # Alvo de bitrate POR CAMERA: e' o ajuste que o dono escolhe olhando a imagem (ou o que a
            # sugestao da tela propõe quando o SSIM fica abaixo do piso). A lista e' FECHADA
            # (`ALVOS_DE_QUALIDADE`): 1500k/1200k/1000k/800k/500k/300k, e a escolha vale NO AR (a
            # camera e' reaberta com o alvo novo). Abaixo do piso o sistema so' avisa, nao recusa.
            # sem excecao de "chamada local": o app do CLIENTE pode estar na mesma maquina do lado
            # terra (correcao do dono: "operacao e admin sao iguais") e nao pode escolher qualidade
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(403, {"erro": "so a operacao define o alvo da camera"})
            cid = rota[len("/api/cameras/"):-len("/alvo")]
            alvo = str(self._corpo().get("alvo") or "").strip()
            if alvo and alvo not in self.ALVOS_DE_QUALIDADE:
                return self._json(422, {"erro": "alvo fora da lista de qualidade (so avisa, nao recusa: "
                                               "abaixo do piso o sistema mede e avisa)",
                                        "alvos": list(self.ALVOS_DE_QUALIDADE)})
            with conexao() as c:
                cam = c.execute("SELECT * FROM cameras WHERE id=?", (cid,)).fetchone()
                if not cam:
                    return self._json(404, {"erro": "camera inexistente"})
                c.execute("UPDATE cameras SET alvo=? WHERE id=?", (alvo, cid))
            aplicado = (self._reabrir_para_aplicar(cam) if alvo
                        else {"aplicado": False, "motivo": "sem alvo: a camera volta ao padrao da tela"})
            auditar(u, "definir_alvo_camera", f"{cid} alvo={alvo or 'padrao'} ({aplicado.get('motivo', '')})",
                    self.client_address[0])
            return self._json(200, {"id": cid, "alvo": alvo, "alvos": list(self.ALVOS_DE_QUALIDADE),
                                    **aplicado})
        if rota.startswith("/api/cameras/") and rota.endswith("/ativo"):
            # D4 (dono, 25/11/2026): o ATIVO da camera e' cadastro — quem mexe e' o ADMIN.
            if not pode_configurar(u):
                return self._json(401, {"erro": "so' o admin ativa/desativa camera (D4 de 25/11/2026)"})
            cid = rota[len("/api/cameras/"):-len("/ativo")]
            novo = 1 if self._corpo().get("ativo", True) else 0
            with conexao() as c:
                cam = c.execute("SELECT * FROM cameras WHERE id=?", (cid,)).fetchone()
                if not cam:
                    return self._json(404, {"erro": "camera inexistente"})
                # A DECISAO DO ADMIN VENCE O ANUNCIO (rodada 046): a marca vai junto com o `ativo`, senao o
                # `_anuncio_bordo` reescrevia `ativo` no proximo ciclo e a camera VOLTAVA para a tela (medido
                # na VPS: desativada 12:35:21, reanunciada 12:38:41). Mesmo padrao do `tipo_definido_pelo_admin`.
                c.execute("UPDATE cameras SET ativo=?, ativo_definido_pelo_admin=1 WHERE id=?", (novo, cid))
            auditar(u, "ativar_camera" if novo else "desativar_camera", cid, self.client_address[0])
            # Desativar/reativar aqui tambem vale no lado terra: senao o cliente continua vendo a
            # camera que o operador acabou de desligar nesta maquina.
            lado = {"ok": False, "motivo": "nao tentei"}
            try:
                import repasse
                lado = repasse.publicar_cadastro({"id": cam["id"], "fluxo_id": cam["fluxo_id"],
                                                  "rotulo": cam["rotulo"],
                                                  "embarcacao_id": cam["embarcacao_id"], "ativo": novo})
            except Exception as e:
                lado = {"ok": False, "motivo": f"{type(e).__name__}: {e}"}
            return self._json(200, {"id": cid, "ativo": bool(novo), "lado_terra": lado})
        if rota == "/api/transmissao/iniciar":
            # O CLIENTE abre a transmissao pela web. A ordem nasce AQUI e vai ao bordo.
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            # 2.A (dono, 26/11/2026): "eu devo poder ligar e parar a camera tambem". O ADMIN/OPERACAO passa
            # a abrir a MESMA sessao que o cliente abre — ele e' a plateia: enquanto a janela do ao vivo
            # estiver aberta a sessao vive (`batimento`), e fechando a janela a camera PARA (a regra de ouro
            # continua: sem plateia o bordo nao transmite). Nada de "ligar" que fica no ar sem ninguem.
            eh_operacao = bool(u) and u["papel"] in ("admin", "operador", "tecnico")
            # O OBSERVADOR TAMBEM PEDE (rodada 053, dono 10/12/2026: "na area do observador e' onde e' mais
            # importante poder ligar todas as transmissoes ao mesmo tempo"). Ele continua vendo SO' o radar de
            # oleo e a camera FLIR: o limite dele e' de TIPO, e quem garante isso e' a checagem de
            # `pode_o_observador_ver` mais abaixo — `pode_ver_camera` so' diz "a embarcacao e' visivel", e para
            # o observador isso vale para TODAS as empresas (a visao dele e' `todas_as_empresas`).
            eh_observador = bool(u) and u["papel"] == PAPEL_OBSERVADOR
            if not (self._papel_cliente(u) or eh_operacao or eh_observador):
                return self._json(403, {"erro": "quem inicia a transmissao e' o cliente, o observador "
                                                "(radar de oleo e FLIR) ou a operacao "
                                                "(admin/operador/tecnico) acompanhando"})
            quem = "operacao" if eh_operacao else ("observador" if eh_observador else "cliente")
            d = self._corpo()
            cam_id = str(d.get("camera_id") or "").strip()
            if not cam_id:
                return self._json(422, {"erro": "escolha a camera"})
            with conexao() as c:
                cam = c.execute("SELECT * FROM cameras WHERE id=?", (cam_id,)).fetchone()
            if not cam:
                return self._json(404, {"erro": "camera nao encontrada"})
            if not cam["ativo"]:
                return self._json(422, {"erro": "esta camera esta desativada"})
            if not pode_ver_camera(u, cam):
                return self._json(403, {"erro": "esta camera nao e' da sua empresa"})
            # 074/F5 (dono, 28/12/2026): a grade so' PEDE camera que existe e esta' publicada no bordo.
            # A recusa e' NOMEADA (o que o bordo publica vai junto) e nada sai para o bordo.
            _div = _divergencia_de_id_do_bordo(cam["embarcacao_id"], cam_id)
            if _div:
                return self._json(409, {"erro": _div, "divergencia_de_id": True, "camera_id": cam_id})
            # O LIMITE DO OBSERVADOR E' DE TIPO, NAO DE PAPEL (rodada 053): ele pede o radar de oleo e a
            # camera FLIR de qualquer embarcacao de qualquer empresa — e NENHUMA outra camera. Sem esta
            # checagem o `pode_ver_camera` (que para ele e' "tudo") deixaria o observador abrir uma camera
            # comum pelo id, furando a regra da 0.19.0 (dono, 25/11/2026: "petrobras ou ibama pode acessar
            # todas as embarcacoes de todas as empresas, mas apenas do radar de oleo e camera flir se tiver").
            if u["papel"] == PAPEL_OBSERVADOR and not pode_o_observador_ver(cam):
                return self._json(403, {"erro": "o observador (Petrobras/IBAMA) pede apenas o radar de oleo e a "
                                                "camera FLIR — esta camera nao e' dele"})
            # O TEMPO E' DO ADMIN E E' POR CAMERA (dono, 09/12/2026: "nao tem tempo do proprio cliente,
            # quem define o tempo e' o admin" e "isso precisa ser definido por camera"). O `teto_s`
            # publicado para ESTA camera manda; vazio = SEM LIMITE (a sessao vive enquanto a tela
            # estiver aberta). Ver `duracao_da_transmissao`.
            seg, cortado_pelo_teto = duracao_da_transmissao(cam["embarcacao_id"], cam_id, u["id"],
                                                            d.get("segundos_max"))
            if seg is None:
                return self._json(422, {"erro": f"tempo invalido; escolha um de {list(TEMPOS_DE_TRANSMISSAO)}"})
            with conexao() as c:
                _man = c.execute("SELECT manual FROM desejo_camera WHERE camera_id=?",
                                 (cam_id,)).fetchone()
            if _man and (_man["manual"] or "") == "parar" and not (u["papel"] == "admin"):
                # A OPERACAO desligou esta camera na mao (stand-by): a sessao do cliente NAO fura isso
                # (dono, 24/11/2026). Antes o `/iniciar` apagava o override e a transmissao subia por
                # cima da decisao do operador — agora o desligar manual vale.
                # O ADMIN (dono da instalacao) passa por cima: ele e' quem desfaz o stand-by na tela.
                return self._json(409, {"erro": "a operacao desligou esta camera na mao — fale com a "
                                                "operacao LECSOR para liberar (o admin libera na tela)"})
            aberta = self._transmissao_aberta(u["email"], cam_id)
            if aberta:
                # pedir de novo o que ja' esta' aberto nao abre uma segunda sessao (a tela pode
                # reenviar o clique sem medo)
                return self._json(200, {"ok": True, "ja_aberta": True,
                                        "transmissao": self._json_transmissao(aberta)},
                                  {"Cache-Control": "no-store"})
            agora = dt.datetime.now(dt.timezone.utc)
            tid = secrets.token_hex(8)
            # seg == 0 = SEM LIMITE (o teto desta camera esta vazio): a sessao NAO ganha prazo — ela
            # vive enquanto a tela do cliente estiver aberta, e quem a encerra e' o batimento de 60 s
            # (o vigia JA' ignora `termina_em = ''` na regra "por tempo"). Ver `duracao_da_transmissao`.
            termina = ((agora + dt.timedelta(seconds=seg)).isoformat(timespec="seconds")
                       if seg else "")
            carimbo = em_iso(agora)
            with conexao() as c:
                seq = c.execute("SELECT COALESCE(MAX(seq),0)+1 AS s FROM transmissoes").fetchone()["s"]
                c.execute("""INSERT INTO transmissoes
                             (id,seq,embarcacao_id,camera_id,fluxo_id,usuario_email,segundos_max,
                              criada_em,batimento_em,termina_em,estado,motivo)
                             VALUES (?,?,?,?,?,?,?,?,?,?,'pedida','')""",
                          (tid, seq, cam["embarcacao_id"], cam_id, cam["fluxo_id"], u["email"],
                           seg, carimbo, carimbo, termina))
                ponte_trilha.depois_de(c, ponte_trilha.inserido(c, 'transmissoes', 'id=?', (tid,)))
                linha = c.execute("SELECT * FROM transmissoes WHERE id=?", (tid,)).fetchone()
                # D3 (dono, 24/11/2026): o override manual de LIGAR deixou de existir; se sobrou um
                # 'ligar' de versao antiga, ele sai de cena (a sessao passa a sustentar o "ligar"). O
                # 'parar' da operacao NAO se apaga aqui (o cliente nem chega: o 409 acima barra antes).
                # O ADMIN desfaz o stand-by da operacao ao ligar por aqui (dono, 26/11/2026: "eu devo poder
                # ligar e parar a camera tambem"): sem isso o `manual='parar'` deixado antes manteria a
                # camera parada mesmo com a sessao dele aberta. Para os outros, so' o 'ligar' velho sai.
                _bDesManual = ponte_trilha.antes_de(c, 'desejo_camera', 'camera_id=?', (cam_id,))
                if u["papel"] == "admin":
                    c.execute("UPDATE desejo_camera SET manual='' WHERE camera_id=?", (cam_id,))
                else:
                    c.execute("UPDATE desejo_camera SET manual='' WHERE camera_id=? AND manual='ligar'", (cam_id,))
                ponte_trilha.depois_de(c, _bDesManual)
            ordem = enfileirar_ordem(cam["embarcacao_id"], cam_id, cam["fluxo_id"], "iniciar",
                                     f"pedido da {quem} {u['email']}", tid)
            auditar(u, "transmissao_pedida", f"{cam_id} ({texto_do_tempo(seg)}) — {quem}",
                    self.client_address[0])
            return self._json(201, {"ok": True, "transmissao": self._json_transmissao(linha),
                                    # `cortado_pelo_teto` = o tempo saiu menor do que o pedido (pelo teto
                                    # do ADMIN ou pelo do produto). A chave antiga fica so' para o teto
                                    # do produto (nada le, mas nao mente).
                                    "cortado_pelo_teto": bool(cortado_pelo_teto),
                                    "cortado_pelo_teto_do_produto": bool(cortado_pelo_teto and tempo_maximo_do_produto()),
                                    "ordem": ordem}, {"Cache-Control": "no-store"})
        if rota.startswith("/api/transmissao/") and rota.endswith("/batimento"):
            # "estou aqui": enquanto a tela bate, a sessao vive. Sem batimento por
            # SEGUNDOS_SEM_BATIMENTO o lado terra fecha a sessao e manda o bordo parar.
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            tid = rota[len("/api/transmissao/"):-len("/batimento")]
            t, erro, codigo = self._transmissao_da_tela(tid, u)
            if codigo:
                return self._json(codigo, {"erro": erro})
            # a tela ESTA' VIVA: se havia um pedido de saida pendente (a pagina recarregou), cai.
            cancelar_saida(u["email"])
            with conexao() as c:
                c.execute("UPDATE transmissoes SET batimento_em=? WHERE id=?", (em_iso(), tid))
            return self._json(200, {"ok": True, "estado": t["estado"], "agora": em_iso()},
                              {"Cache-Control": "no-store"})
        if rota.startswith("/api/transmissao/") and rota.endswith("/continuar"):
            # "Continuar conectado" (dono, 24/11/2026, D1/D2): o cliente viu o aviso do ultimo minuto
            # e quer seguir. Renova a MESMA janela configurada (a lista fechada vale: continuar e' uma
            # nova janela do mesmo tempo, nunca tempo infinito) e zera o relogio do batimento.
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            tid = rota[len("/api/transmissao/"):-len("/continuar")]
            t, erro, codigo = self._transmissao_da_tela(tid, u)
            if codigo:
                return self._json(codigo, {"erro": erro})
            if t["estado"] not in ("pedida", "no_ar"):
                return self._json(409, {"erro": "esta transmissao ja' terminou — use Reconectar"})
            cancelar_saida(u["email"])   # o cliente esta' na tela e quer seguir: pedido pendente cai
            # `segundos_max` 0 = a sessao nasceu SEM LIMITE (o teto daquela camera esta vazio):
            # continuar NAO inventa prazo — a janela segue sendo a tela aberta (ver `/iniciar`).
            seg = int(t["segundos_max"] or 0)
            agora = dt.datetime.now(dt.timezone.utc)
            termina = ((agora + dt.timedelta(seconds=seg)).isoformat(timespec="seconds")
                       if seg else "")
            with conexao() as c:
                c.execute("UPDATE transmissoes SET termina_em=?, batimento_em=? WHERE id=?",
                          (termina, em_iso(agora), tid))
                linha = c.execute("SELECT * FROM transmissoes WHERE id=?", (tid,)).fetchone()
            auditar(u, "transmissao_continuada", f"{t['camera_id']} ({texto_do_tempo(seg)})",
                    self.client_address[0])
            return self._json(200, {"ok": True, "transmissao": self._json_transmissao(linha)},
                              {"Cache-Control": "no-store"})
        if rota.startswith("/api/transmissao/") and rota.endswith("/encerrar"):
            # Fechou a tela/navegador ou clicou em parar. Aceita corpo vazio (o aviso do
            # `sendBeacon` ao fechar a pagina nao e' JSON).
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            tid = rota[len("/api/transmissao/"):-len("/encerrar")]
            t, erro, codigo = self._transmissao_da_tela(tid, u)
            if codigo:
                return self._json(codigo, {"erro": erro})
            if self._corpo().get("pendente"):
                # veio do `pagehide` (pode ser RECARGA): fica pendente pela carencia e a pagina
                # recarregada cancela no primeiro batimento (`cancelar_saida`).
                emb = t["embarcacao_id"] if t else ""
                pendurar_saida(u["email"], "encerrar", [tid], emb, self.client_address[0])
                return self._json(200, {"ok": True, "pendente": True, "carencia_s": SEGUNDOS_DE_CARENCIA},
                                  {"Cache-Control": "no-store"})
            fechada = fechar_transmissao(tid, "encerrada",
                                        "a transmissao foi encerrada na tela do cliente" if u["papel"] == "cliente"
                                        else f"a transmissao foi encerrada pela operacao ({u['papel']})")
            if fechada:
                parar_se_ninguem_vendo(t["embarcacao_id"], t["camera_id"], t["fluxo_id"],
                                       "nao havia mais ninguem vendo")
                auditar(u, "transmissao_encerrada", f"{t['camera_id']}", self.client_address[0])
            return self._json(200, {"ok": True, "encerrada": bool(fechada)}, {"Cache-Control": "no-store"})
        if rota.startswith("/api/transmissao/") and rota.endswith("/cancelar"):
            # A OPERACAO cancela o pedido do cliente (plano, Fase 2 P1). Quem PEDE e' o cliente; quem
            # cancela por cima e' a operacao/admin — e o HISTORICO guarda quem cancelou.
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            if u["papel"] not in PAPEL_ADMIN:
                return self._json(403, {"erro": "quem cancela o pedido e' a operacao"})
            tid = rota[len("/api/transmissao/"):-len("/cancelar")]
            with conexao() as c:
                t = c.execute("SELECT * FROM transmissoes WHERE id=?", (tid,)).fetchone()
            if not t:
                return self._json(404, {"erro": "transmissao nao encontrada"})
            fechada = fechar_transmissao(tid, "cancelada", f"cancelada pela operacao ({u['email']})")
            if not fechada:
                return self._json(200, {"ok": True, "cancelada": False,
                                        "motivo": f"esta transmissao ja' estava {t['estado']}"},
                                  {"Cache-Control": "no-store"})
            parou = parar_se_ninguem_vendo(t["embarcacao_id"], t["camera_id"], t["fluxo_id"],
                                           f"pedido cancelado pela operacao ({u['email']})")
            auditar(u, "transmissao_cancelada", f"{t['camera_id']} de {t['usuario_email']}",
                    self.client_address[0])
            return self._json(200, {"ok": True, "cancelada": True,
                                    "camera_mandada_parar": bool(parou)},
                              {"Cache-Control": "no-store"})
        if rota.startswith("/api/transmissao/") and rota.endswith("/gravando"):
            # GRAVACAO NO LADO TERRA (decisao do dono, 17/11/2026): grava o video que JA' CHEGOU pela
            # rede, aqui na VPS — nao gasta banda do link da embarcacao. Enquanto grava, o corte por
            # TEMPO NAO acontece (a gravacao nao pode ser picada no meio).
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            tid = rota[len("/api/transmissao/"):-len("/gravando")]
            t, erro, codigo = self._transmissao_da_tela(tid, u)
            if codigo:
                return self._json(codigo, {"erro": erro})
            d = self._corpo()
            ligado = str(d.get("gravando", 1)).strip().lower() not in ("0", "false", "nao", "não")
            if ligado:
                r = gravacao_modulo.iniciar(tid, t["fluxo_id"] or t["camera_id"])
                if "erro" in r:
                    # a tela NAO pode dizer "gravando" quando o ffmpeg nao subiu
                    with conexao() as c:
                        c.execute("UPDATE transmissoes SET gravando=0 WHERE id=?", (tid,))
                    return self._json(422, {"erro": r["erro"], "gravando": False})
                with conexao() as c:
                    c.execute("UPDATE transmissoes SET gravando=1 WHERE id=?", (tid,))
                auditar(u, "gravacao_iniciada", f"{t['camera_id']}", self.client_address[0])
                registrar_gravacao_comecou(t)
                return self._json(200, {"ok": True, "gravando": True, "gravacao": r},
                                  {"Cache-Control": "no-store"})
            r = gravacao_modulo.parar(tid)
            with conexao() as c:
                c.execute("UPDATE transmissoes SET gravando=0 WHERE id=?", (tid,))
            auditar(u, "gravacao_parada", f"{t['camera_id']} ({r.get('bytes', 0)} B)",
                    self.client_address[0])
            # a gravacao ACABOU: o arquivo esta' pronto e o cliente passa a ser avisado na tela
            registrar_gravacao_pronta(tid, r)
            return self._json(200, {"ok": True, "gravando": False, "gravacao": r},
                              {"Cache-Control": "no-store"})
        if rota.startswith("/api/gravacoes/") and rota.endswith("/pronto"):
            # "JA' BAIXEI" (dono, 18/11/2026): o cliente confirma o download e o ARQUIVO sai agora — a
            # linha de `gravacoes` e a auditoria ficam (nunca se perde o que foi feito e por quem).
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            tid = rota[len("/api/gravacoes/"):-len("/pronto")].strip("/")
            t, erro, codigo = self._transmissao_da_tela(tid, u)
            if codigo:
                return self._json(codigo, {"erro": erro})
            if u["papel"] == "cliente" and t["usuario_email"] != u["email"]:
                return self._json(403, {"erro": "esta gravacao nao e' sua"})
            r = gravacao_modulo.apagar(tid)
            if r.get("adiado"):
                return self._json(409, {"erro": "tem um download desta gravacao em andamento; "
                                                "tente de novo em instantes", "adiado": True},
                                  {"Cache-Control": "no-store"})
            with conexao() as c:
                _bGrApagCli = ponte_trilha.antes_de(c, 'gravacoes', 'transmissao_id=?', (tid,))
                c.execute("""UPDATE gravacoes SET apagada_em=? WHERE transmissao_id=?""",
                          (em_iso(), tid))
                ponte_trilha.depois_de(c, _bGrApagCli)
            auditar(u, "gravacoes_apagadas", f"{t['camera_id']} ({r.get('bytes', 0)} B) "
                                             "— o cliente confirmou o download", self.client_address[0])
            return self._json(200, {"ok": True, "apagada": True, "bytes": r.get("bytes", 0)},
                              {"Cache-Control": "no-store"})
        if rota == "/api/transmissao/sair":
            # O CLIENTE SAIU DA TELA (ou desligou o computador), decisao do dono (18/11/2026): as sessoes
            # dele caem e o que foi gravado para ele e' APAGADO agora. O historico e a auditoria ficam:
            # sempre se sabe quais acoes foram tomadas e por quem (o "nada e' apagado" e' a trilha).
            # A tela chama isto no `pagehide` (sendBeacon) e no botao Sair.
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            d = self._corpo()
            emb = str(d.get("embarcacao_id") or "").strip()
            if d.get("pendente"):
                # veio do `pagehide`: pode ser RECARGA — fica pendente e a pagina que voltar cancela.
                pendurar_saida(u["email"], "sair", [], emb, self.client_address[0])
                return self._json(200, {"ok": True, "pendente": True, "carencia_s": SEGUNDOS_DE_CARENCIA},
                                  {"Cache-Control": "no-store"})
            return self._json(200, {"ok": True, **sair_da_tela(u["email"], emb, self.client_address[0],
                                                              u["id"])},
                              {"Cache-Control": "no-store"})
        if rota == "/api/transmissao/teto":
            # TETO DO PRODUTO (plano, Fase 3 P2): so' o ADMINISTRADOR define o maximo que qualquer
            # cliente pode escolher. Zero quer dizer sem teto.
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            if u["papel"] != "admin":
                return self._json(403, {"erro": "o teto do produto e' do administrador"})
            d = self._corpo()
            bruto = str(d.get("tempo_maximo_s", "")).strip().lower()
            if bruto in ("0", "", "sem teto", "nenhum", "none"):
                valor = 0
            else:
                try:
                    valor = int(bruto)
                except Exception:
                    return self._json(422, {"erro": f"informe um de {list(TEMPOS_DE_TRANSMISSAO)} "
                                                    f"(segundos) ou 0 para sem teto"})
                if valor not in TEMPOS_DE_TRANSMISSAO:
                    return self._json(422, {"erro": f"teto fora da lista; escolha um de "
                                                    f"{list(TEMPOS_DE_TRANSMISSAO)} ou 0"})
            with conexao() as c:
                c.execute("""INSERT INTO configs_do_produto (chave,valor,atualizado_em)
                             VALUES ('tempo_maximo_do_produto',?,?) ON CONFLICT(chave)
                             DO UPDATE SET valor=excluded.valor, atualizado_em=excluded.atualizado_em""",
                          (str(valor), em_iso()))
            auditar(u, "teto_do_produto_definido", (texto_do_tempo(valor) if valor else "sem teto"),
                    self.client_address[0])
            return self._json(200, {"ok": True, "teto_do_produto_s": valor}, {"Cache-Control": "no-store"})
        if rota == "/api/transmissao/config":
            # Tela de configuracao do cliente: o tempo maximo de cada transmissao.
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            # O TEMPO E' DO ADMIN (dono, 25/11/2026: "quem define o tempo maximo e' o admin, nao o
            # cliente"). A tela saiu do menu do cliente; a recusa fica no SERVIDOR, nao so' no front —
            # valendo mesmo quando o admin ainda nao fixou o teto (que era o caso do print do dono).
            if u["papel"] == "cliente":
                fixado_cli = tempo_maximo_do_produto()
                return self._json(403, {
                    "erro": "o tempo de transmissao e' definido pelo administrador"
                            + (f" ({texto_do_tempo(fixado_cli)})" if fixado_cli else ""),
                    "teto_do_produto_s": fixado_cli, "configuravel": False},
                    {"Cache-Control": "no-store"})
            # Com o tempo FIXADO pelo administrador (dono, 19/11/2026), o cliente nao configura nada:
            # o que ele escolher na tela nao vale — entao nao aceitamos a mudanca nem por API.
            fixado = tempo_maximo_do_produto()
            if fixado:
                return self._json(403, {
                    "erro": f"o tempo de transmissao e' definido pelo administrador ({texto_do_tempo(fixado)})",
                    "teto_do_produto_s": fixado, "configuravel": False}, {"Cache-Control": "no-store"})
            d = self._corpo()
            try:
                seg = int(d.get("tempo_maximo_s"))
            except Exception:
                return self._json(422, {"erro": f"informe o tempo em segundos; escolha um de {list(TEMPOS_DE_TRANSMISSAO)}"})
            if seg not in TEMPOS_DE_TRANSMISSAO:
                return self._json(422, {"erro": f"tempo fora da lista; escolha um de {list(TEMPOS_DE_TRANSMISSAO)}"})
            teto = tempo_maximo_do_produto()
            if teto and seg > teto:
                return self._json(422, {"erro": f"o maximo liberado para a sua empresa e' {texto_do_tempo(teto)}",
                                        "teto_do_produto_s": teto})
            with conexao() as c:
                c.execute("""INSERT INTO configs_do_cliente (usuario_id,tempo_maximo_s,atualizado_em)
                             VALUES (?,?,?) ON CONFLICT(usuario_id)
                             DO UPDATE SET tempo_maximo_s=excluded.tempo_maximo_s,
                                           atualizado_em=excluded.atualizado_em""",
                          (u["id"], seg, em_iso()))
            auditar(u, "tempo_de_transmissao_configurado", texto_do_tempo(seg), self.client_address[0])
            return self._json(200, {"ok": True, "tempo_maximo_s": seg}, {"Cache-Control": "no-store"})
        if rota.startswith("/api/ordens/") and rota.endswith("/resultado"):
            # O BORDO conta o que aconteceu com a ordem (abriu? falhou? por que?).
            if not self._token_do_bordo():
                return self._json(401, {"erro": "token de ingestao invalido"})
            oid = rota[len("/api/ordens/"):-len("/resultado")]
            d = self._corpo()
            bruto = str(d.get("estado") or "").strip().lower()
            estado = "atendida" if bruto in ("atendida", "ok", "1", "true", "sim") else "erro"
            resultado = str(d.get("resultado") or d.get("motivo") or "").strip()[:300]
            with conexao() as c:
                o = c.execute("SELECT * FROM ordens_do_bordo WHERE id=?", (oid,)).fetchone()
                if not o:
                    return self._json(404, {"erro": "ordem nao encontrada"})
                _bOrResult = ponte_trilha.antes_de(c, 'ordens_do_bordo', 'id=?', (oid,))
                c.execute("""UPDATE ordens_do_bordo SET estado=?, atendida_em=?, resultado=?
                             WHERE id=?""", (estado, em_iso(), resultado, oid))
                ponte_trilha.depois_de(c, _bOrResult)
            # a sessao do cliente acompanha: no ar quando abriu, erro quando nao deu.
            if o["transmissao_id"]:
                if estado == "atendida" and o["acao"] == "iniciar":
                    with conexao() as c:
                        _bTrOrdem = ponte_trilha.antes_de(c, 'transmissoes', 'id=?',
                                                          (o["transmissao_id"],))
                        c.execute("""UPDATE transmissoes SET estado='no_ar',
                                     fluxo_id=CASE WHEN ?<>'' THEN ? ELSE fluxo_id END
                                     WHERE id=? AND estado IN ('pedida','no_ar')""",
                                  (str(d.get("fluxo_id") or ""), str(d.get("fluxo_id") or ""),
                                   o["transmissao_id"]))
                        ponte_trilha.depois_de(c, _bTrOrdem)
                elif estado == "erro" and o["acao"] == "iniciar":
                    fechar_transmissao(o["transmissao_id"], "erro",
                                       resultado or "a maquina de captura nao conseguiu abrir a camera")
            auditar(None, f"ordem_{estado}", f"{o['camera_id']} ({resultado})", self.client_address[0])
            return self._json(200, {"ok": True, "ordem": oid, "estado": estado, "resultado": resultado},
                              {"Cache-Control": "no-store"})
        if rota == "/api/config-aplicada":
            # O BORDO conta o que aplicou (e o que recusou, com motivo): e' o que a tela do admin mostra
            # como "desejada x aplicada". Autorizacao pela saida do bordo (token de ingestao).
            if not self._token_do_bordo():
                return self._json(401, {"erro": "token de ingestao invalido"})
            d = self._corpo()
            r = guardar_config_aplicada(str(d.get("embarcacao_id") or "").strip(), d.get("versao"),
                                        d.get("aplicadas") or [], d.get("recusadas") or [],
                                        str(d.get("maquina") or ""))
            if r.get("erro"):
                return self._json(422, r)
            auditar(None, "config_aplicada_pelo_bordo",
                    f"{d.get('embarcacao_id')} v{d.get('versao')} "
                    f"({len(d.get('aplicadas') or [])} ok / {len(d.get('recusadas') or [])} recusada)",
                    self.client_address[0])
            return self._json(200, r)
        if rota == "/api/limpeza-de-teste":
            # 075 F9/RN-48 (dono, 29/12/2026): o cadastro de teste tem CAMINHO NOMEADO, com backup consistente
            # antes e linha na auditoria — e o botao fica no admin ("botao no admin com backup e auditoria").
            # Nasce em SECO: o corpo manda `confirmar: true` para apagar de verdade.
            if not (self._pode_operar(u) or self._local()):
                return self._json(403, {"erro": "so operacao e administrador limpam o cadastro de teste"})
            d = self._corpo()
            r = limpeza_de_teste(str(d.get("embarcacao_id") or "").strip(),
                                 confirmar=bool(d.get("confirmar")), usuario=u,
                                 ip=self.client_address[0])
            if r.get("erro"):
                return self._json(422, r)
            return self._json(200, r)
        if rota == "/api/config":
            # Publicar (o admin configura tudo de terra). Nasce aqui, nao no bordo.
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(403, {"erro": "so o administrador publica configuracao"})
            d = self._corpo()
            r = publicar_config(str(d.get("embarcacao_id") or "").strip(),
                                str(d.get("camera_id") or "").strip(),
                                str(d.get("chave") or "").strip(), d.get("valor"),
                                origem=(u["email"] if u else ""))
            if r.get("erro"):
                return self._json(422, r)
            auditar(u, "config_publicada", f"{r['embarcacao_id']} {r['camera_id'] or '-'} "
                                          f"{r['chave']}={r['valor']} (v{r['versao']})",
                    self.client_address[0])
            return self._json(201, r)
        if rota == "/api/hd/escolher":
            # QUAL DISCO E QUANTO DELE (dono, 27/11/2026): UMA escolha so' — o disco e a cota viajam JUNTOS,
            # para o bordo nao ficar num meio-termo (disco novo com a cota antiga, por exemplo). So' o admin
            # publica; o bordo OLHA a config publicada e aplica na maquina dele (que e' quem tem os discos).
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(403, {"erro": "so o administrador escolhe o disco da gravacao"})
            d = self._corpo()
            emb = str(d.get("embarcacao_id") or "").strip()
            disco = str(d.get("disco") if d.get("disco") is not None else "").strip()
            cota = str(d.get("cota_gb") if d.get("cota_gb") is not None else "").strip()
            if disco in ("aplicativo", "padrao"):
                disco = ""
            r1 = publicar_config(emb, "", "hd_disco", disco, origem=(u["email"] if u else ""))
            if r1.get("erro"):
                return self._json(422, r1)
            r2 = publicar_config(emb, "", "hd_cota_gb", cota, origem=(u["email"] if u else ""))
            if r2.get("erro"):
                return self._json(422, r2)
            # AS CAMERAS QUE GRAVAM (dono, 07/12/2026): "o admin pode selecionar as câmeras que serão
            # gravadas além do radar de óleo". Viajam na MESMA escolha (o admin ve' as tres coisas juntas)
            # — so' entram quando o corpo as manda, para nao apagar em cliente antigo.
            cams = d.get("cameras")
            r3 = None
            if cams is not None:
                if not isinstance(cams, (list, tuple)):
                    cams = [cams]
                lista = ",".join(str(x).strip() for x in cams if str(x).strip())
                r3 = publicar_config(emb, "", "hd_cameras", lista, origem=(u["email"] if u else ""))
                if r3.get("erro"):
                    return self._json(422, r3)
            auditar(u, "hd_escolhido",
                    f"{emb} disco={disco or 'padrao'} cota={cota or 'sem cota'} "
                    f"cameras={r3['valor'] if r3 else '-'} (v{r2['versao']})",
                    self.client_address[0])
            saida = {"ok": True, "embarcacao_id": emb, "disco": r1["valor"],
                     "cota_gb": r2["valor"], "versao": r2["versao"],
                     "chaves": [{"chave": "hd_disco", "versao": r1["versao"]},
                                {"chave": "hd_cota_gb", "versao": r2["versao"]}]}
            if r3:
                saida["hd_cameras"] = r3["valor"]
                saida["versao"] = max(int(r2["versao"]), int(r3["versao"]))
                saida["chaves"].append({"chave": "hd_cameras", "versao": r3["versao"]})
            return self._json(201, saida)
        if rota == "/api/config/aplicar":
            # ROTA LOCAL: quem chama e' o agente do bordo, nesta maquina. Aplica UMA chave aqui e diz
            # na cara quando nao aplica (nada de "achei que apliquei").
            if not (self._local() or self._token_do_bordo()):
                return self._json(401, {"erro": "rota local do computador de captura"})
            d = self._corpo()
            r = aplicar_config_local(str(d.get("camera_id") or ""), str(d.get("chave") or ""),
                                     d.get("valor"))
            if not r.get("ok"):
                return self._json(422, r)
            return self._json(200, r)
        if rota == "/api/saude-do-bordo":
            # O BORDO ENVIA a propria saude (mesmo caminho de saida de sempre — nada de porta aberta no
            # bordo). Quem LE e' a operacao: e' o painel "como esta' o computador de captura".
            # (so' POST chega aqui: e' o bordo entregando o retrato)
            d = self._corpo()
            emb_apresentada = str(d.get("embarcacao_id")
                                  or os.environ.get("LECSOR_EMBARCACAO_BORDO") or "").strip()
            if not self._token_do_bordo():
                # D15/RN-39 (dono, 29/12/2026 — *"as telas nomeiam o descasamento"*): a entrega CHEGOU e
                # foi RECUSADA — o painel nomeia quem apresentou o token e qual e' a embarcacao da licenca,
                # em vez de dizer "nenhuma entrega chegou". Nunca o valor do token.
                # F14/RN-62 (dono, 30/12/2026): quando NAO HA' token desta embarcacao (o processo guardava
                # o da embarcacao antiga), a causa e' NOMEADA — "token de ingestão inválido" era mentira: nao
                # havia token nenhum; e' o caso medido no Servidor 2 depois da troca de chave.
                _causa = (getattr(self, "_motivo_do_token", "") or "").strip() or \
                         "token de ingestão inválido nesta instalação"
                rec = registrar_recusa_de_entrega(emb_apresentada, _causa)
                return self._json(401, {"erro": "token de ingestao invalido",
                                        "causa": _causa,
                                        "embarcacao_apresentada": emb_apresentada,
                                        "embarcacao_da_licenca": _emb_da_licenca_agora(),
                                        "recusa": rec})
            emb = emb_apresentada
            retrato = d.get("retrato") if isinstance(d.get("retrato"), dict) else {
                k: v for k, v in d.items() if k not in ("embarcacao_id", "retrato")}
            r = receber_saude_do_bordo(emb, retrato, str(d.get("equipamento_uid") or ""),
                                       str(d.get("equipamento") or ""), str(d.get("app") or ""))
            if r.get("erro"):
                return self._json(422, r)
            maq = str(retrato.get("maquina") or "")
            ver = str(retrato.get("versao_app") or "")
            auditar(None, "saude_do_bordo_recebida", f"{emb} {maq} v{ver}", self.client_address[0])
            return self._json(200, r, {"Cache-Control": "no-store"})
        if rota == "/api/estado-real":
            if not self._token_do_bordo():
                return self._json(401, {"erro": "token de ingestao invalido"})
            d = self._corpo()
            emb = str(d.get("embarcacao_id") or os.environ.get("LECSOR_EMBARCACAO_BORDO") or "").strip()
            if not emb:
                return self._json(422, {"erro": "informe a embarcacao"})
            cams = d.get("cameras")
            if not isinstance(cams, list):
                return self._json(422, {"erro": "informe a lista de cameras com o estado real"})
            r = guardar_estado_real(emb, cams, de=None)
            return self._json(200, r, {"Cache-Control": "no-store"})
        if rota == "/api/hd/catalogo":
            # O BORDO publica o catalogo do HD do radar (o que existe, por horario). So' o catalogo:
            # video sobe apenas quando o cliente pede um trecho.
            if not self._token_do_bordo():
                return self._json(401, {"erro": "token de ingestao invalido"})
            d = self._corpo()
            emb = str(d.get("embarcacao_id") or "").strip()
            cam_id = str(d.get("camera_id") or "").strip()
            if not emb or not cam_id:
                return self._json(422, {"erro": "informe a embarcacao e a camera"})
            blocos = d.get("blocos") if isinstance(d.get("blocos"), list) else []
            indice = d.get("indice") if isinstance(d.get("indice"), list) else []
            r = guardar_catalogo_do_hd(emb, cam_id, d.get("resumo") or {}, blocos, indice)
            return self._json(200, r, {"Cache-Control": "no-store"})
        if rota == "/api/hd/trecho":
            # O BORDO envia o bloco que o cliente pediu (corpo cru = o proprio mp4). Quem envia e' o
            # bordo; terra nunca alcanca o PC de captura.
            if not self._token_do_bordo():
                return self._json(401, {"erro": "token de ingestao invalido"})
            qq = parse_qs(urlparse(self.path).query)
            pid = (qq.get("id", [""])[0] or "").strip()
            motivo = (qq.get("motivo", [""])[0] or "").strip()
            if not pid:
                return self._json(422, {"erro": "informe o pedido (id)"})
            if motivo:
                r = guardar_trecho_do_hd(pid, Path(""), 0, motivo=motivo)
                auditar(None, "trecho_do_hd_erro", f"{pid}: {motivo}"[:200], self.client_address[0])
                return self._json(200, r, {"Cache-Control": "no-store"})
            nome = (qq.get("arquivo", [""])[0] or "trecho.mp4")
            destino = hd_dir() / f"{pid}-{Path(nome).name}"
            try:
                destino.parent.mkdir(parents=True, exist_ok=True)
                n = self._corpo_bruto(destino, limite=200_000_000)
            except ValueError as e:
                return self._json(422, {"erro": str(e)})
            inteiro, motivo_trecho = _trecho_inteiro(destino)
            if not inteiro:
                # Trecho cortado NAO vira historico: o pedido fica em erro (com o motivo na tela) e o
                # arquivo ruim nao fica no disco mentindo que e' um trecho pronto (medido 30/11/2026).
                try:
                    destino.unlink()
                except OSError:
                    pass
                r = guardar_trecho_do_hd(pid, Path(""), n, motivo=motivo_trecho)
                auditar(None, "trecho_do_hd_recusado", f"{pid}: {motivo_trecho}"[:200],
                        self.client_address[0])
                return self._json(200, {**r, "bytes": n, "motivo": motivo_trecho},
                                  {"Cache-Control": "no-store"})
            r = guardar_trecho_do_hd(pid, destino, n)
            auditar(None, "trecho_do_hd_recebido", f"{pid} {destino.name} ({n} B)", self.client_address[0])
            return self._json(200, {**r, "bytes": n}, {"Cache-Control": "no-store"})
        if rota == "/api/hd/pedir":
            # O cliente pede um trecho do HD do radar (por data/hora ele escolhe o bloco na tela).
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            d = self._corpo()
            cam_id = str(d.get("camera_id") or "").strip()
            with conexao() as c:
                cam = c.execute("SELECT * FROM cameras WHERE id=?", (cam_id,)).fetchone()
            if not pode_ver_camera(u, cam):
                return self._json(403, {"erro": "esta camera nao e' da sua empresa"})
            # O CACHE DO VIZINHO (D6/069, aprovado 18/12/2026): a tela "Gravado do HD" pede o vizinho com
            # `origem='cache'`. E' SO' dessa tela — a transmissao ao vivo nao tem vizinho nem cache.
            origem = "cache" if str(d.get("origem") or "").strip() == "cache" else "pedido"
            r = pedir_trecho_do_hd(u, cam_id, str(d.get("arquivo") or ""), origem=origem)
            if "erro" in r:
                return self._json(422, r)
            return self._json(201, r, {"Cache-Control": "no-store"})
        if rota == "/api/hd/guardar":
            # GUARDAR E' A ACAO DELIBERADA (D6/069, aprovado 18/12/2026): e' o UNICO caminho que promove um
            # trecho para a guarda de 7 dias — tira a linha do cache, poe `origem='guarda'` e registra QUEM
            # promoveu. Sem isto, cache nao vira guarda por acidente.
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            d = self._corpo()
            pid = str(d.get("id") or "").strip()
            with conexao() as c:
                p = c.execute("SELECT * FROM hd_pedidos WHERE id=?", (pid,)).fetchone()
            if not p:
                return self._json(404, {"erro": "trecho nao encontrado"})
            if not pode_ver_trecho(u, p):
                return self._json(403, {"erro": "este trecho nao e' seu"})
            antes = _origem_do_pedido(p)
            with conexao() as c:
                c.execute("UPDATE hd_pedidos SET origem='guarda' WHERE id=?", (pid,))
            auditar(u, "trecho_do_hd_guardado",
                    f"{pid} {p['camera_id']} {p['arquivo']} ({antes} -> guarda de "
                    f"{DIAS_DE_GUARDA_DO_TRECHO} dias)", "")
            return self._json(200, {"ok": True, "id": pid, "origem": "guarda",
                                    "guarda_dias": DIAS_DE_GUARDA_DO_TRECHO},
                              {"Cache-Control": "no-store"})
        if rota == "/api/hd/cancelar":
            # Feature 012, item 6 (dono, 02/12/2026): ao sair da tela, cancela os pedidos EM VOO (pedido/pedindo)
            # do cliente — é a mesma regra de parar transmissão do ao vivo. O trecho já recebido NÃO é apagado.
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            cancelados = []
            with conexao() as c:
                # Busca os pedidos EM VOO deste usuário (que ainda não foram enviados).
                vivos = c.execute("""SELECT id,arquivo FROM hd_pedidos WHERE usuario_email=?
                                     AND estado IN ('pedido','pedindo')""", (u["email"],)).fetchall()
                for p in vivos:
                    c.execute("UPDATE hd_pedidos SET estado='cancelado', motivo='cliente saiu da tela' WHERE id=?",
                              (p["id"],))
                    cancelados.append(p["id"])
            auditar(u, "pedidos_hd_cancelados", f"{len(cancelados)} pedido(s) cancelado(s): sair da tela", "")
            return self._json(200, {"ok": True, "cancelados": cancelados}, {"Cache-Control": "no-store"})
        if rota.startswith("/api/hd/pedido/") and rota.endswith("/batimento"):
            # O "ESTOU AQUI" DO TRECHO DO HD (feature 018, dono, 03/12/2026: "quando estou vendo as
            # gravacoes do HD ... nao esta' seguindo as regras de parar a transmissao quando nao tiver
            # ninguem acompanhando, da mesma forma que as cameras ao vivo"). A tela de Gravacoes bate
            # ponto enquanto o pedido esta' em voo; sem batimento por SEGUNDOS_SEM_BATIMENTO (60 s) o
            # lado terra CANCELA o pedido — e o bordo para de enviar sozinho, porque a flag so' oferece o
            # que esta' em `estado='pedido'`. E' o caminho que faltava: sair da tela sem fechar a aba,
            # fechar o computador e cair a conexao (o `pagehide` so' cobre o fechamento da pagina).
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            pid = rota[len("/api/hd/pedido/"):-len("/batimento")]
            with conexao() as c:
                p = c.execute("SELECT * FROM hd_pedidos WHERE id=?", (pid,)).fetchone()
            if not p:
                return self._json(404, {"erro": "pedido nao encontrado"})
            if not pode_ver_trecho(u, p):
                return self._json(403, {"erro": "este trecho nao e' seu"})
            # a tela ESTA' VIVA: um pedido de saida pendente (a pagina recarregou) cai, como no ao vivo.
            cancelar_saida(u["email"])
            with conexao() as c:
                c.execute("UPDATE hd_pedidos SET batimento_em=? WHERE id=?", (em_iso(), pid))
            return self._json(200, {"ok": True, "id": pid, "estado": p["estado"]},
                              {"Cache-Control": "no-store"})
        if rota == "/api/hd/intervalo":
            # O INTERVALO CONTINUO (dono, 30/11/2026: "nao quero por blocos, preciso que seja continuo").
            # POST: pede/acompanha o periodo (devolve "3 de 10 minutos chegaram"). O GET que entrega o arquivo
            # juntado mora no `do_GET` (feature 024, 04/12/2026) — aqui o `self.command` e' SEMPRE POST.
            if not u:
                return self._json(401, {"erro": "entre no sistema"})
            d = self._corpo()
            cam_id = str(d.get("camera_id") or "").strip()
            with conexao() as c:
                cam = c.execute("SELECT * FROM cameras WHERE id=?", (cam_id,)).fetchone()
            if not pode_ver_camera(u, cam):
                return self._json(403, {"erro": "esta camera nao e' da sua empresa"})
            r = intervalo_do_hd(u, cam_id, str(d.get("de") or ""), d.get("minutos") or 10)
            if "erro" in r:
                return self._json(422, r)
            return self._json(200, r, {"Cache-Control": "no-store"})
        if rota == "/api/decisoes":
            if not (u and u["papel"] in PAPEL_ADMIN):
                return self._json(401, {"erro": "so operador/admin registra decisao"})
            d = self._corpo()
            faltando = [k for k in ("data", "titulo", "texto") if not str(d.get(k, "")).strip()]
            if faltando:
                return self._json(422, {"erro": "decisao incompleta", "campos_faltando": faltando})
            with conexao() as c:
                cur = c.execute("INSERT INTO decisoes (data,titulo,texto,autor,fase_id) VALUES (?,?,?,?,?)",
                                (d["data"], d["titulo"], d["texto"], u["nome"], d.get("fase_id")))
            auditar(u, "gravar_decisao", str(cur.lastrowid), self.client_address[0])
            return self._json(201, {"id": cur.lastrowid, "status": "decisao registrada"})
        if rota == "/api/eventos":  # o agente de analise de bordo usa chave de servico, nao sessao de usuario
            chave = os.environ.get("LECSOR_CHAVE_ANALYTICS", "")
            if chave and not secrets.compare_digest(self.headers.get("X-Chave-Analytics", ""), chave):
                return self._json(401, {"erro": "chave de analise invalida"})
            d = self._corpo()
            if not (d.get("camera_id") and d.get("tipo") and d.get("inicio")):
                return self._json(422, {"erro": "camera_id, tipo e inicio sao obrigatorios"})
            with conexao() as c:
                cur = c.execute("""INSERT INTO analytics_eventos (camera_id,tipo,inicio,fim,confianca,clipe,metadados,criado_em)
                                   VALUES (?,?,?,?,?,?,?,?)""",
                                (d["camera_id"], d["tipo"], d["inicio"], d.get("fim"), d.get("confianca"),
                                 d.get("clipe", ""), json.dumps(d.get("metadados", {}), ensure_ascii=False),
                                 dt.datetime.now().astimezone().isoformat(timespec="seconds")))
            return self._json(201, {"id": cur.lastrowid, "status": "evento gravado"})
        if rota == "/api/contagens":
            chave = os.environ.get("LECSOR_CHAVE_ANALYTICS", "")
            if chave and not secrets.compare_digest(self.headers.get("X-Chave-Analytics", ""), chave):
                return self._json(401, {"erro": "chave de analise invalida"})
            d = self._corpo()
            faltando = [k for k in ("camera_id", "janela_inicio", "janela_fim", "fonte") if not str(d.get(k, "")).strip()]
            if faltando:
                return self._json(422, {"erro": "contagem sem evidencia nao entra", "campos_faltando": faltando})
            with conexao() as c:
                cur = c.execute("""INSERT INTO analytics_contagens (camera_id,janela_inicio,janela_fim,entrou,saiu,pico,fonte)
                                   VALUES (?,?,?,?,?,?,?)""",
                                (d["camera_id"], d["janela_inicio"], d["janela_fim"],
                                 int(d.get("entrou", 0)), int(d.get("saiu", 0)), int(d.get("pico", 0)), d["fonte"]))
            return self._json(201, {"id": cur.lastrowid, "status": "contagem gravada"})
        return self._json(404, {"erro": "rota inexistente"})

    # ---- porta unica do video
    def _host_do_fluxo(self, fluxo: str) -> str:
        """Onde o fluxo foi PUBLICADO (quem tem o video para servir ao player).

        127.0.0.1 = esta maquina; um IP = o lado terra (ex.: a VPS). Sem isso o painel do cliente
        procurava o video so no mediamtx local e mostrava 'sem sinal' mesmo com o fluxo no ar em outro
        servidor — foi o caso da webcam desta bancada, publicada na VPS.
        """
        try:
            with conexao() as c:
                r = c.execute("""SELECT srt_host FROM ingestoes WHERE fluxo_id=?
                                 ORDER BY (estado IN ('no_ar','no ar')) DESC, id DESC LIMIT 1""",
                              (fluxo,)).fetchone()
            host = (r["srt_host"] if r else None) or ""
        except Exception:
            host = ""
        return host.strip() or "127.0.0.1"

    def _provisionar_no_supabase(self, email: str, senha: str, nome: str = "") -> str:
        """Garante a credencial no Supabase Auth e devolve o estado em uma palavra, para a tela.

        "ok" | "atualizado" | "sem_chave_servico" | "falhou: <Tipo>". Nunca levanta: o usuario ja'
        esta' gravado no banco local e a resposta precisa dizer a verdade em vez de estourar 500.
        """
        try:
            import supabase_auth
            if not supabase_auth.pode_administrar():
                return "sem_chave_servico"
            r = supabase_auth.definir_senha(email, senha, nome)
            return "atualizado" if r.get("atualizado") else "ok"
        except Exception as e:
            return "falhou: " + type(e).__name__

    def _adotar_do_supabase(self, email: str, veredito: dict, senha: str, papel_forcado: str = ""):
        """Cria a linha local para o usuario que o Supabase Auth reconheceu.

        Sem isto uma instalacao nova (banco local vazio) recusava o usuario que ja' existe no
        Supabase — era preciso criar "mais um login" em cada maquina. O papel NUNCA vem do token:
        nasce como `cliente` (menor privilegio) ate o administrador ajustar, porque o Supabase nao
        guarda papel nem cliente. O hash local guarda a MESMA senha informada, para o login
        continuar funcionando na bancada sem rede.
        """
        papel = str(papel_forcado or veredito.get("papel") or "").strip().lower()
        if papel not in ("cliente", "operador", "admin", "tecnico"):
            papel = "cliente"
        nome = str(veredito.get("nome") or "").strip() or email.split("@")[0]
        salt = secrets.token_hex(8)
        uid = "sb-" + secrets.token_hex(6)
        with conexao() as c:
            c.execute("""INSERT INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,ativo)
                         VALUES (?,?,?,?,NULL,?,?,1)""",
                      (uid, email, nome, papel, hash_senha(senha, salt), salt))
            linha = c.execute("SELECT * FROM usuarios WHERE email=? AND ativo=1", (email,)).fetchone()
        auditar(linha, "adocao_supabase", f"{email} ({papel})", self.client_address[0])
        return linha

    def _anuncio_bordo(self) -> None:
        """O PC de captura avisa o lado terra que um fluxo entrou no ar.

        Sem isto o fluxo chega no mediamtx do lado terra e nao aparece para ninguem: `GET /api/cameras`
        so' listava linhas da tabela `cameras`, e o bordo nao tem como escrever no banco daqui.
        Autorizacao pelo token de ingestao (nunca por sessao de navegador): quem anuncia e' o bordo.
        """
        esperado = (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip()
        recebido = (self.headers.get("Authorization") or "").strip()
        if recebido.lower().startswith("bearer "):
            recebido = recebido[7:].strip()
        if not esperado or not hmac.compare_digest(recebido, esperado):
            return self._json(401, {"erro": "token de ingestao invalido"})
        d = self._corpo()
        fluxo = re.sub(r"[^a-zA-Z0-9_\-]", "-", str(d.get("fluxo_id") or "").strip())
        if not fluxo:
            return self._json(422, {"erro": "informe o fluxo_id"})
        # `id` proprio da camera no bordo: o lado terra passa a ter a MESMA linha que a maquina das
        # cameras (era o "cadastrei cam-01 e cam-02 aqui e o cliente nao ve nada"). Sem id, o fluxo
        # e' o id.
        cid = re.sub(r"[^a-zA-Z0-9_\-]", "-", str(d.get("id") or "").strip()) or fluxo
        rotulo = (str(d.get("rotulo") or fluxo).strip() or fluxo)[:120]
        # TIPO (dono, 25/11/2026): o bordo declara o tipo e ele viaja junto com o cadastro — e' o que faz
        # o observador (Petrobras/IBAMA) ver radar/FLIR e o menu "Radar de oleo (HD)" aparecer. Sem tipo
        # no aviso, o nome decide (o cadastro antigo continua funcionando).
        tipo = str(d.get("tipo") or "").strip().lower()
        if tipo not in ("camera", "radar", "flir"):
            _nome = f"{cid} {rotulo} {fluxo}".lower()
            tipo = "flir" if "flir" in _nome else ("radar" if "radar" in _nome else "camera")
        ativo = 0 if str(d.get("ativo", 1)).strip().lower() in ("0", "false", "nao", "não") else 1
        # REMOCAO: o bordo avisa que a camera saiu de operacao (o dono removeu na tela) e o lado terra
        # apaga o cadastro — desativar escondia, mas a camera continuava para sempre na lista do cliente.
        if str(d.get("remover", "")).strip().lower() in ("1", "true", "sim", "s"):
            with conexao() as c:
                c.execute("DELETE FROM cameras WHERE id=? OR fluxo_id=?", (cid, fluxo))
            try:
                import supabase_escrita
                banco = supabase_escrita.espelhar({"id": cid}, remover=True)
            except Exception as e:  # noqa: BLE001
                banco = {"ok": False, "motivo": f"{type(e).__name__}: {e}"}
            auditar(None, "camera_removida_pelo_bordo", f"{cid} ({fluxo})", self.client_address[0])
            return self._json(200, {"ok": True, "id": cid, "fluxo_id": fluxo, "removido": True,
                                    "supabase": banco})
        emb = str(d.get("embarcacao_id") or os.environ.get("LECSOR_EMBARCACAO_BORDO") or "").strip()
        with conexao() as c:
            if not emb:
                # sem embarcacao informada: a bancada propria e' o caso padrao do primeiro bordo
                linha = (c.execute("SELECT id FROM embarcacoes WHERE id='bancada'").fetchone()
                         or c.execute("SELECT id FROM embarcacoes ORDER BY id LIMIT 1").fetchone())
                if not linha:
                    return self._json(422, {"erro": "cadastre uma embarcacao no lado terra primeiro"})
                emb = linha["id"]
            elif not c.execute("SELECT 1 FROM embarcacoes WHERE id=?", (emb,)).fetchone():
                return self._json(422, {"erro": "embarcacao_id inexistente"})
            # LICENCA (dono, 19/11/2026): o lado terra e' a AUTORIDADE. Licenca REVOGADA ou VENCIDA
            # corta a captura deste barco AQUI, antes de qualquer cadastro — e o bordo recebe o motivo
            # na resposta (a tela mostra, em vez de ficar muda). Embarcacao SEM licenca nenhuma
            # (instalacao antiga) segue liberada: a licenca e' ADICIONAL, nada e' apagado.
            _bloqueio = licenca_bloqueio(emb)
            if _bloqueio:
                auditar(None, "captura_recusada_por_licenca",
                        f"{cid} ({fluxo}) -> {emb}: {_bloqueio}", self.client_address[0])
                return self._json(403, {"erro": "licenca desta embarcacao nao libera a captura",
                                        "licenca": _bloqueio, "embarcacao_id": emb,
                                        "dica": "fale com o admin: a licenca pode ser reemitida ou prorrogada"})
            # O BORDO PROPOE, O ADMIN DECIDE (plano único, 25/11/2026). O anúncio do bordo trazia o NOME do
            # dispositivo e o tipo deduzido, e sobrescrevia o que o admin tinha declarado a cada anúncio:
            # o radar renomeado no admin voltava a ser "câmera comum" e o nome do admin se perdia. Agora,
            # DEPOIS de o admin editar a câmera (`tipo_definido_pelo_admin=1`), o anúncio não sobrescreve
            # mais NEM o tipo NEM o rótulo; antes disso o bordo continua sendo quem propõe (renomear o
            # dispositivo no PC de captura tem de aparecer em terra — o admin ainda não decidiu nada).
            c.execute("""INSERT INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo,tipo)
                         VALUES (?,?,?,?,?,?,?)
                         ON CONFLICT(id) DO UPDATE SET
                             rotulo=CASE WHEN COALESCE(cameras.rotulo,'')=''
                                              OR cameras.tipo_definido_pelo_admin=0
                                         THEN excluded.rotulo ELSE cameras.rotulo END,
                             embarcacao_id=excluded.embarcacao_id, fluxo_id=excluded.fluxo_id,
                             -- ATIVO: o admin decide e o anuncio NAO sobrescreve (rodada 046) — so' quando
                             -- ninguem decidiu (ativo_definido_pelo_admin=0) o bordo ainda propoe o `ativo`.
                             ativo=CASE WHEN cameras.ativo_definido_pelo_admin=1
                                        THEN cameras.ativo ELSE excluded.ativo END,
                             local='bordo',
                             tipo=CASE WHEN cameras.tipo_definido_pelo_admin=1
                                       THEN cameras.tipo ELSE excluded.tipo END""",
                      (cid, emb, rotulo, fluxo, "bordo", ativo, tipo))
        # ESPELHO: o lado terra e' quem tem a chave de servico — e' aqui que o cadastro do bordo
        # tambem entra no Supabase (o anexo do dono: a tabela `cameras` da nuvem parada em 1 linha).
        ativo_efetivo = ativo
        try:
            import supabase_escrita
            with conexao() as c:
                nome_emb = c.execute("SELECT nome FROM embarcacoes WHERE id=?", (emb,)).fetchone()
                # o `ativo` EFETIVO (o admin pode ter vencido o anuncio): o espelho reflete o banco, nao o aviso.
                _ef = c.execute("SELECT ativo FROM cameras WHERE id=?", (cid,)).fetchone()
            ativo_efetivo = (_ef["ativo"] if _ef else ativo)
            banco = supabase_escrita.espelhar({"id": cid, "fluxo_id": fluxo, "rotulo": rotulo,
                                               "embarcacao_id": emb, "ativo": ativo_efetivo,
                                               "embarcacao_nome": (nome_emb["nome"] if nome_emb else "")})
        except Exception as e:  # noqa: BLE001
            banco = {"ok": False, "motivo": f"{type(e).__name__}: {e}"}
        auditar(None, "anuncio_bordo", f"{cid} ({fluxo}) -> {emb}"
                + ("" if banco.get("ok") else " [banco: NAO]"), self.client_address[0])
        return self._json(201, {"ok": True, "id": cid, "fluxo_id": fluxo,
                                "embarcacao_id": emb, "rotulo": rotulo, "ativo": bool(ativo_efetivo),
                                "supabase": banco})

    def _anuncio_qualidade(self) -> None:
        """O PC de captura manda o SSIM que ele mediu na fonte (o lado terra nao consegue medir).

        O SSIM precisa do original e do comprimido lado a lado; o original so' existe na maquina que
        tem a camera. Era o "nao tenho medicao de SSIM": o numero era medido no bordo e nunca saia de
        la'. Aqui ele entra em `medicoes_qualidade` do lado terra. Autorizacao pelo token de ingestao.
        """
        esperado = (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip()
        recebido = (self.headers.get("Authorization") or "").strip()
        if recebido.lower().startswith("bearer "):
            recebido = recebido[7:].strip()
        if not esperado or not hmac.compare_digest(recebido, esperado):
            return self._json(401, {"erro": "token de ingestao invalido"})
        d = self._corpo()
        fluxo = re.sub(r"[^a-zA-Z0-9_\-]", "-", str(d.get("fluxo_id") or "").strip())
        if not fluxo:
            return self._json(422, {"erro": "informe o fluxo_id"})
        try:
            ssim = float(d.get("ssim"))
        except (TypeError, ValueError):
            return self._json(422, {"erro": "informe o ssim medido (numero entre 0 e 1)"})
        if not 0.0 < ssim <= 1.0:
            return self._json(422, {"erro": "ssim fora da faixa (0 a 1)"})

        def num(chave):
            try:
                bruto = d.get(chave)
                return float(bruto) if bruto not in (None, "") else None
            except (TypeError, ValueError):
                return None

        # tabela da qualidade: existe no bordo e no lado terra; se o lado terra estiver numa base nova,
        # e' criada aqui (mesmas colunas que `ground/qualidade.py`).
        with conexao() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS medicoes_qualidade (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            fluxo_id TEXT NOT NULL, ssim REAL, ajuste TEXT, res_coluna TEXT,
                            resolucao TEXT, fps REAL, segundos REAL, mb_alvo REAL, mb_original REAL,
                            compressao_pct REAL, fonte TEXT, medido_em TEXT NOT NULL)""")
            c.execute("CREATE INDEX IF NOT EXISTS ix_qualidade_fluxo ON medicoes_qualidade (fluxo_id, id)")
            c.execute("""INSERT INTO medicoes_qualidade (fluxo_id, ssim, ajuste, res_coluna, resolucao,
                         fps, segundos, mb_alvo, mb_original, compressao_pct, fonte, medido_em)
                         VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (fluxo, ssim, str(d.get("ajuste") or ""), str(d.get("res_coluna") or ""),
                       str(d.get("resolucao") or ""), num("fps"), num("segundos"), num("mb_alvo"),
                       num("mb_original"), num("compressao_pct"), str(d.get("fonte") or ""),
                       str(d.get("medido_em") or dt.datetime.now().astimezone().isoformat(timespec="seconds"))))
        auditar(None, "anuncio_qualidade", f"{fluxo} ssim={round(ssim, 4)}", self.client_address[0])
        return self._json(201, {"ok": True, "fluxo_id": fluxo, "ssim": ssim})

    def _autoriza_ingestao(self) -> bool:
        """Token de ingestao: quem anuncia e' o BORDO (PC de captura), nunca um navegador."""
        esperado = (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip()
        recebido = (self.headers.get("Authorization") or "").strip()
        if recebido.lower().startswith("bearer "):
            recebido = recebido[7:].strip()
        return bool(esperado) and hmac.compare_digest(recebido, esperado)

    def _registrar_anuncio(self, rota: str, fluxo: str, aceito: bool, motivo: str = "") -> None:
        """Guarda TODA tentativa de anuncio (aceita ou recusada): e' isto que torna a falha visivel.

        Sem esta tabela, "nada chegou" nao tinha como ser distinguido de "o bordo nunca falou", de
        "falou errado" ou de "foi recusado" — e era exatamente o caso do dono em 15/11/2026 (0 linhas
        no lado terra e nenhuma pista). O IP fica aqui porque esta rota e' de operacao, nunca do cliente.
        """
        try:
            with conexao() as c:
                c.execute("""CREATE TABLE IF NOT EXISTS anuncios_recebidos (
                                id INTEGER PRIMARY KEY AUTOINCREMENT, em TEXT NOT NULL,
                                rota TEXT NOT NULL, fluxo_id TEXT, aceito INTEGER NOT NULL,
                                motivo TEXT, ip TEXT)""")
                c.execute("""INSERT INTO anuncios_recebidos (em, rota, fluxo_id, aceito, motivo, ip)
                             VALUES (?,?,?,?,?,?)""",
                          (dt.datetime.now().astimezone().isoformat(timespec="seconds"), rota, fluxo,
                           1 if aceito else 0, (motivo or "")[:200], self.client_address[0]))
        except Exception:
            pass

    def _anuncio_envio(self) -> None:
        """O PC de captura DECLARA os numeros do envio que esta' no ar (entrada, saida, corte, alvo...).

        E' o lado "declarado" do atestado do trecho de 1 minuto: o lado terra mede o arquivo que baixa,
        mas nao tem como saber o que a maquina de captura declara — os numeros nasciam na tabela
        `ingestoes` DO BORDO e nunca saiam de la'. Aqui eles entram em `ingestoes` daqui, que e' de
        onde o atestado ja' le'. Autorizacao pelo token de ingestao. Nunca recebe nem guarda endereco,
        porta, protocolo ou credencial de camera — so' o que o bordo declara do proprio envio.
        """
        d = self._corpo()
        fluxo = re.sub(r"[^a-zA-Z0-9_\-]", "-", str(d.get("fluxo_id") or "").strip())
        if not self._autoriza_ingestao():
            self._registrar_anuncio("envios", fluxo, False, "token de ingestao invalido")
            return self._json(401, {"erro": "token de ingestao invalido"})
        if not fluxo:
            self._registrar_anuncio("envios", "", False, "sem fluxo_id")
            return self._json(422, {"erro": "informe o fluxo_id"})

        def num(chave):
            bruto = d.get(chave)
            try:
                return float(bruto) if bruto not in (None, "") else None
            except (TypeError, ValueError):
                return None

        def texto(chave, limite: int = 120):
            return str(d.get(chave) or "").strip()[:limite]

        carimbo = str(d.get("carimbo") or "").strip() or dt.datetime.now().astimezone().isoformat(timespec="seconds")
        recebido = dt.datetime.now().astimezone().isoformat(timespec="seconds")
        declarado_por = f"{self.client_address[0]} ({texto('motivo', 60)})" if texto("motivo") else self.client_address[0]
        valores = {"camera_id": texto("camera_id"), "rotulo": texto("rotulo") or fluxo,
                   "tipo": texto("tipo", 40), "codec": texto("codec", 40),
                   "bitrate_alvo": texto("bitrate_alvo", 20), "resolucao": texto("resolucao", 40),
                   "fps": num("fps"), "bitrate_entrada_kbps": num("bitrate_entrada_kbps"),
                   "bitrate_saida_kbps": num("bitrate_saida_kbps"), "corte_pct": num("corte_pct"),
                   "velocidade": num("velocidade"), "tamanho_mb": num("tamanho_mb"),
                   "duracao_s": num("duracao_s"), "estado": texto("estado", 20) or "no_ar",
                   "fonte": texto("fonte", 200), "declarado_em": carimbo, "declarado_por": declarado_por,
                   "recebido_em": recebido, "atualizado_em": carimbo}
        try:
            import ingestao as _ingestao
            _ingestao.garantir_schema()   # tabela `ingestoes` com as colunas da declaracao (idempotente)
        except Exception:
            pass
        with conexao() as c:
            linha = c.execute("SELECT id FROM ingestoes WHERE fluxo_id=? ORDER BY id DESC LIMIT 1",
                              (fluxo,)).fetchone()
            if linha:
                sets = ", ".join(f"{k}=?" for k in valores)
                c.execute(f"UPDATE ingestoes SET {sets} WHERE id=?", (*valores.values(), linha["id"]))
                ident = linha["id"]
            else:
                chaves = ["fluxo_id", *valores.keys()]
                marcas = ", ".join("?" * len(chaves))
                cur = c.execute(f"""INSERT INTO ingestoes ({", ".join(chaves)}) VALUES ({marcas})""",
                                (fluxo, *valores.values()))
                ident = cur.lastrowid
        self._registrar_anuncio("envios", fluxo, True, texto("motivo", 60))
        auditar(None, "anuncio_envio", f"{fluxo} id={ident}", self.client_address[0])
        return self._json(201, {"ok": True, "fluxo_id": fluxo, "id": ident,
                                "declarado_em": carimbo, "recebido_em": recebido,
                                "bitrate_entrada_kbps": valores["bitrate_entrada_kbps"],
                                "bitrate_saida_kbps": valores["bitrate_saida_kbps"],
                                "corte_pct": valores["corte_pct"]})

    def _whep(self, camera_id: str, usuario) -> None:
        # Sem sessao so a propria maquina do servidor ve o fluxo (painel de bancada); de fora, 401.
        if not usuario and not self._local():
            return self._json(401, {"erro": "entre no sistema"})
        with conexao() as c:
            cam = c.execute("SELECT * FROM cameras WHERE id=? AND ativo=1", (camera_id,)).fetchone()
        if not cam:
            return self._json(404, {"erro": "camera nao encontrada"})
        if usuario and not pode_ver_camera(usuario, cam):
            auditar(usuario, "acesso_negado", camera_id, self.client_address[0])
            return self._json(403, {"erro": "voce nao tem acesso a esta camera"})
        fluxo = cam["fluxo_id"]
        corpo = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        servidor = self._host_do_fluxo(fluxo)      # o mediamtx que TEM o fluxo (local ou lado terra)
        req = urllib.request.Request(f"http://{servidor}:{PORTA_WEBRTC}/{fluxo}/whep", data=corpo,
                                     headers={"Content-Type": self.headers.get("Content-Type", "application/sdp")},
                                     method="POST")
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                sdp, codigo = r.read(), r.status
        except urllib.error.HTTPError as e:
            return self._json(502, {"erro": f"lado terra recusou a sessao ({e.code})"})
        except Exception:
            return self._json(502, {"erro": "lado terra fora do ar"})
        auditar(usuario, "ver_camera", cam["id"], self.client_address[0])
        self.send_response(codigo)
        self.send_header("Content-Type", "application/sdp")
        self.send_header("Content-Length", str(len(sdp)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(sdp)

    def _hls(self, resto: str, usuario) -> None:
        """HLS de reserva servido pela API: o navegador nunca fala com o mediamtx."""
        if not usuario and not self._local():
            return self._json(401, {"erro": "entre no sistema"})
        partes = resto.split("/", 1)
        camera_id, resto_fluxo = partes[0], ("/" + partes[1]) if len(partes) > 1 else "/index.m3u8"
        with conexao() as c:
            cam = c.execute("SELECT * FROM cameras WHERE id=? AND ativo=1", (camera_id,)).fetchone()
        if not cam:
            return self._json(404, {"erro": "camera nao encontrada"})
        if usuario and not pode_ver_camera(usuario, cam):
            return self._json(403, {"erro": "voce nao tem acesso a esta camera"})
        try:
            servidor = self._host_do_fluxo(cam["fluxo_id"])
            with urllib.request.urlopen(f"http://{servidor}:{PORTA_HLS}/{cam['fluxo_id']}{resto_fluxo}", timeout=10) as r:
                dados, tipo = r.read(), r.headers.get("Content-Type", "application/octet-stream")
        except Exception:
            return self._json(502, {"erro": "HLS indisponivel"})
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(dados)

    def _pdf(self, rota: str) -> None:
        slug = rota[len("/api/relatorios/"):-len(".pdf")]
        with conexao() as c:
            doc = c.execute("SELECT * FROM documentos WHERE slug=?", (slug,)).fetchone()
        if not doc:
            return self._json(404, {"erro": "documento inexistente"})
        md = Path.home() / doc["caminho"]
        if not md.exists():
            return self._json(404, {"erro": "arquivo do documento nao encontrado"})
        saida = RAIZ / "bench" / "saida" / f"doc-{slug}.pdf"
        r = subprocess.run([sys.executable, str(RAIZ / "tools" / "gerar-pdf-plano.py"), str(md), doc["titulo"],
                            "P&amp;D &middot; documento do sistema", f"gerado pelo sistema em "
                            + dt.datetime.now().astimezone().strftime("%d/%m/%Y %H:%M"), "Documento do projeto", str(saida)],
                           capture_output=True, text=True)
        if not saida.exists():
            return self._json(500, {"erro": "falha ao gerar o PDF", "detalhe": (r.stderr or r.stdout)[-300:]})
        b = saida.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Content-Disposition", f'inline; filename="{slug}.pdf"')
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)


    # ---- CHAVE DE LICENCA do PC de captura (dono, 19/11/2026) ------------------------------------
    #
    # "quero apenas instalar o app no computador de captura, inserir a chave da licenca e assim fazer
    # a conexao com a empresa e embarcacao cadastradas, e a licenca pode ser configuravel por tempo ou
    # indeterminado". O LADO TERRA e' a autoridade (gera, valida, revoga); o BORDO guarda o vinculo em
    # `<dados>/licenca.json` e revalida de tempos em tempos, sempre por pedido de SAIDA.
    #
    # Decisoes do dono que estao nestes metodos:
    #   * quantos PCs por licenca -> `maquinas_max` ajustavel (`licencas`/`licenca_usos`);
    #   * sem internet por dias   -> NADA para: nao existe corte por falta de rede, so' por
    #     vencimento/revogacao, e so' quando a maquina consegue falar com o lado terra;
    #   * o admin ve e copia a CHAVE INTEIRA no painel (`_licencas_do_painel`);
    #   * a chave nunca entra em log nem na auditoria — a auditoria guarda a PEGADA (`licenca_modulo`).

    def _pagina_da_licenca(self) -> None:
        """A tela da chave, servida PELO PROPRIO BORDO.

        Nao vem do lado terra de proposito: assim ela abre (e diz a verdade) mesmo sem internet —
        "nao consegui falar com o lado terra agora", em vez de tela em branco.
        """
        pagina = RAIZ / "licenca" / "index.html"
        try:
            corpo = pagina.read_bytes()
        except Exception:  # noqa: BLE001
            corpo = ("<!doctype html><meta charset=\"utf-8\"><title>Chave de licença</title>"
                     "<h1>Chave de licença</h1><p>A tela da licença não veio neste pacote.</p>"
                     ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _estado_da_licenca(self) -> None:
        """O que ESTA maquina tem guardado (a rota local `/api/licenca`).

        073 Bloco B: leva tambem `painel` — a tela da chave, depois de ativada, manda o tecnico para o
        painel DESTE papel (073 D7, dono, 22/12/2026: o papel TERRA vai para o FRONT PROPRIO do terra —
        `/terra` — e nao mais para o `/admin`, que segue sendo o painel de operacao; o PC de captura vai
        para `/bordo`). O endereco sai daqui, do servidor, para a tela nao ter de adivinhar quem ela e'.
        """
        corpo = conferir_licenca_do_terra(self.client_address[0])
        if isinstance(corpo, dict):
            corpo["painel"] = "/terra" if sou_o_lado_terra() else "/bordo"
        return self._json(200, corpo, {"Cache-Control": "no-store"})

    # ---- PAINEL DO BORDO (dono, 23/11/2026) ------------------------------------------------------
    #
    # "no pc de captura ninguém precisa abrir nada, tudo deve ser feito no admin e cliente, o app de
    # captura deve ser autônomo, faz as varreduras locais e fica verificando as flags de terra e enviando
    # as respostas e fazendo as atuações". Por isso a tela de entrada do PC de captura é ESTE painel —
    # servido pelo próprio bordo, SEM LOGIN — e ele só INFORMA: licença, token do pacote, lado terra,
    # agente de ordens, varredura/publicação e saúde. Quem configura é o admin, do lado terra.
    #
    # Nada de segredo aqui: a chave da licença aparece só nos últimos 4 dígitos e o token de ingestão
    # aparece como PRESENTE/AUSENTE — nunca com valor.

    def _pagina_do_bordo(self) -> None:
        """A tela do BORDO, servida pelo próprio bordo (mesmo desenho da tela da chave)."""
        pagina = RAIZ / "bordo" / "index.html"
        try:
            corpo = pagina.read_bytes()
        except Exception:  # noqa: BLE001
            corpo = ("<!doctype html><meta charset=\"utf-8\"><title>Bordo</title>"
                     "<h1>Bordo</h1><p>O painel do bordo não veio neste pacote.</p>").encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _estado_do_bordo(self) -> None:
        return self._json(200, self._resumo_do_bordo(), {"Cache-Control": "no-store"})

    # ---------------------------------------------------------------------------------------------
    # O FRONT PROPRIO DO TERRA (073 D7)
    # ---------------------------------------------------------------------------------------------
    def _pagina_do_terra(self) -> None:
        """A tela inicial do papel TERRA, servida por esta maquina (mesmo desenho da tela da chave).

        O HTML vem de `ground/front_do_terra.py`, junto com o contrato dos seis blocos — a tela nao tem
        numero nenhum escrito nela: ela busca `/terra/dados` e desenha o que o servidor mediu.
        """
        try:
            import front_do_terra
            corpo = front_do_terra.PAGINA.encode("utf-8")
        except Exception as e:  # noqa: BLE001
            corpo = ("<!doctype html><meta charset=\"utf-8\"><title>Terra</title>"
                     "<h1>Terra</h1><p>O front do terra nao veio neste pacote "
                     f"({type(e).__name__}).</p>").encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _dados_do_terra(self) -> None:
        """Os SEIS blocos do front, montados do que o servidor MEDE (nenhum campo inventado, RN-14)."""
        try:
            import front_do_terra
            corpo = front_do_terra.montar_dados(self._buscar_do_lado_terra)
        except Exception as e:  # noqa: BLE001
            return self._json(500, {"erro": f"nao consegui montar o estado do terra "
                                            f"({type(e).__name__}: {e})"})
        return self._json(200, corpo, {"Cache-Control": "no-store"})

    def _buscar_do_lado_terra(self, rota: str):
        """Le' UMA rota para o front do terra. DUAS origens, de proposito:

          * as rotas que descrevem ESTA maquina (`/api/licenca`, `/api/saude`, `/api/sistema`,
            `/api/bordo/serie` — identidade, versao, saude, anel local) sao lidas AQUI, do proprio
            servidor: sao o que ESTE terra mede de si mesmo. Buscar isto no lado terra daria a identidade
            do lado terra, nao a desta instalacao (medido na bancada em 22/12/2026: sem esta separacao a
            tela dizia "sem licenca" numa instalacao ativada);
          * o resto (frota, bordo, cameras, radar, terras, vinculos, auditoria, atualizacoes) vem do LADO
            TERRA configurado — ou, quando nao ha' um, desta propria instalacao.

        Sempre por HTTP com a PROVA local (D5), para o lado terra dispensar a sessao de quem esta' sentado
        nesta maquina. Devolve `{}` quando a rota nao responde: a tela escreve "nao medido", nunca inventa.
        """
        import http.client
        daqui = f"http://127.0.0.1:{self.server.server_port}"
        # D13/RN-29(b) (dono, 23/12/2026 — "Empresa não medida" na tela do Servidor 2): o ESCOPO desta
        # instalação (a empresa) era lido SÓ no lado terra e a prova local (`X-LECSOR-Terra-Local`) só
        # ia quando quem pedia era loopback — o navegador do dono bate no IP da máquina, o diretório
        # responde 401 e a empresa ficava vazia enquanto o nome da embarcação (que tem fallback local)
        # aparecia. Agora o escopo é lido ONDE O DADO EXISTE: nesta instalação primeiro, no lado terra
        # depois — e a prova vai sempre (é a licença desta máquina, lida no servidor, para a tela dela).
        propria = any(rota == r or rota.startswith(r + "?") or rota.startswith(r + "/")
                      for r in ("/api/licenca", "/api/saude", "/api/sistema", "/api/bordo/serie",
                                # 075 F8/RN-41 (dono, 29/12/2026 — "a tela mostra um bordo só, o da chave"):
                                # a AUDITORIA desta tela é a DESTA instalação. Lida no lado terra ela trazia
                                # as recusas de outra instalação ("2 recusa(s) registrada(s) na auditoria",
                                # sem dizer de quem nem quando — medido no aceite da 0.97.0).
                                "/api/auditoria",
                                # O RETRATO DO BORDO e' medido AQUI: quem RECEBE a entrega do bordo e'
                                # esta instalacao (o bordo entrega no endereco anunciado por ela). Ler
                                # isto no lado terra daria o bordo de OUTRA instalacao — e, quando o lado
                                # terra e' so' o diretorio (a VPS), daria nada: a tela ficava em "BORDO
                                # NUNCA VISTO" com o bordo entregando (073 D8, medido em 22/12/2026).
                                "/api/saude-do-bordo"))
        eh_escopo = rota.startswith("/api/frota-resumo")
        base = daqui if (propria or eh_escopo) else (self._base_do_lado_terra() or daqui)
        # 075 F8/RN-41 (dono, 29/12/2026): as leituras de CADASTRO desta tela (câmeras e radar) são SEMPRE
        # escopadas à embarcação DESTA licença. Sem o parâmetro a rota cai em "todas as embarcações"
        # (`/api/cameras`, `api.py:7076-7081`) ou na PRIMEIRA da tabela (`/api/embarcacoes/radar`,
        # `api.py:6074-6084`) — medido no aceite da 0.97.0: grade com duas embarcações e o "segundo radar"
        # de outra embarcação. O escopo vem da licença desta instalação, nunca do cadastro de fora.
        if rota.split("?")[0] in ("/api/cameras", "/api/embarcacoes/radar") and "embarcacao" not in rota:
            emb_desta = _emb_da_licenca_agora()
            if emb_desta:
                qual = "embarcacao_id" if rota.startswith("/api/embarcacoes/radar") else "embarcacao"
                rota = f"{rota}{'&' if '?' in rota else '?'}{qual}={quote(emb_desta)}"

        def _uma(qual: str, com_prova: bool) -> tuple[dict, str]:
            """Uma leitura HTTP. Devolve (dados, motivo da falha) — o motivo NUNCA se perde."""
            alvo = urlparse(qual)
            if not alvo.hostname:
                return {}, "endereço sem host"
            cab = {"Host": alvo.netloc, "X-LECSOR-Ponte": socket.gethostname(),
                   "Accept": "application/json", "Accept-Encoding": "identity"}
            if com_prova:
                try:
                    chave = str((licenca_modulo.ler() or {}).get("chave") or "").strip()
                    if chave:
                        cab["X-LECSOR-Terra-Local"] = chave
                except Exception:  # noqa: BLE001
                    pass
            cn = None
            try:
                cn = http.client.HTTPConnection(alvo.hostname, alvo.port or 80, timeout=20)
                cn.request("GET", rota, headers=cab)
                r = cn.getresponse()
                texto = r.read()
                if r.status != 200:
                    return {}, f"HTTP {r.status}"
                return json.loads(texto or b"{}"), ""
            except Exception as e:  # noqa: BLE001
                return {}, f"{type(e).__name__}"
            finally:
                if cn is not None:
                    try:
                        cn.close()
                    except Exception:  # noqa: BLE001
                        pass

        dados, erro = _uma(base, self._local())
        if eh_escopo:
            if dados:
                dados = dict(dados)
                dados["_de"] = "esta instalação"
                return dados
            outro = self._base_do_lado_terra() or ""
            if outro and urlparse(outro).hostname != urlparse(base).hostname:
                do_terra, erro_terra = _uma(outro, True)
                if do_terra:
                    do_terra = dict(do_terra)
                    do_terra["_de"] = "lado terra"
                    return do_terra
                erro = erro_terra or erro
        if not dados and erro:
            # o front NOMEIA a falha (RN-29(b)): nunca "não medido" por efeito de 401.
            return {"_erro": erro, "_rota": rota}
        return dados

    @staticmethod
    def _ler_json_do_bordo(caminho: Path):
        """Le um JSON do estado do bordo. Ausente/torto devolve `{}` (a tela nunca fica em branco)."""
        try:
            return json.loads(caminho.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return {}

    @staticmethod
    def _caminho_do_estado_do_agente(nome: str, env: str) -> Path:
        """Os mesmos caminhos que o agente usa, com as MESMAS variaveis de troca (`LECSOR_*`)."""
        trocado = (os.environ.get(env) or "").strip()
        return Path(trocado) if trocado else (RAIZ / "ordens" / nome)

    def _agente_do_bordo(self) -> dict:
        """O agente de ordens está vivo? Ele marca `ordens/agente-vivo.json` a cada rodada.

        Sem o sinal fresco o painel diz "sem sinal" — o mesmo que o silêncio do bordo significa para o
        admin no lado terra. O agente pergunta ao lado terra a cada poucos segundos; 3 minutos sem
        sinal já é agente parado (o agente espera a chave, e o log conta o motivo).
        """
        d = self._ler_json_do_bordo(self._caminho_do_estado_do_agente("agente-vivo.json",
                                                                     "LECSOR_AGENTE_ESTADO"))
        em = str((d or {}).get("em") or "")
        rodadas = (d or {}).get("rodadas")
        if not em:
            return {"no_ar": False, "em": "", "em_em_segundos": None, "em_idade_s": None,
                    "rodadas": None,
                    "motivo": "o agente de ordens ainda não deu sinal nesta máquina"}
        try:
            quando = dt.datetime.strptime(em, "%Y-%m-%dT%H:%M:%S")
            idade = max(0.0, (dt.datetime.now() - quando).total_seconds())
        except Exception:  # noqa: BLE001
            return {"no_ar": False, "em": em, "em_em_segundos": None, "em_idade_s": None,
                    "rodadas": rodadas,
                    "motivo": "não consegui ler a hora do último sinal do agente"}
        no_ar = idade <= 180.0
        # D14/RN-30(d) (dono, 23/12/2026 — "último sinal há 1798054491 s"): `em_em_segundos` é a IDADE
        # do último sinal, NUNCA um epoch; o nome explícito (`em_idade_s`) entra junto para a unidade
        # ficar dita no nome. Relógio adiantado vira 0 — idade negativa não existe.
        return {"no_ar": no_ar, "em": em, "em_em_segundos": round(idade, 1),
                "em_idade_s": round(idade, 1), "rodadas": rodadas,
                "motivo": "" if no_ar else f"o agente não dá sinal há {int(idade)} s"}

    @staticmethod
    def _app_do_bordo() -> dict:
        """O que o APP (Electron) fez nesta maquina — hoje: abre junto com o Windows?

        Dono (26/11/2026): "o app precisa sempre ligar automaticamente junto com o computador". Quem sabe o
        estado REAL e' o app: ele registra e mede pelo Windows (`setLoginItemSettings`/`getLoginItemSettings`)
        e passa o resultado por ambiente ao servidor local que ele mesmo sobe. Sem esse sinal (servidor
        rodando fora do app) a tela diz "sem medida" — nunca um "sim" de enfeite.
        """
        bruto = (os.environ.get("LECSOR_ABRE_COM_WINDOWS") or "").strip()
        origem = (os.environ.get("LECSOR_ABRE_COM_WINDOWS_ORIGEM") or "").strip()
        versao = (os.environ.get("LECSOR_VERSAO_APP") or "").strip()
        if bruto in ("0", "1"):
            ligado = bruto == "1"
            texto = ("esta maquina abre o app junto com o Windows"
                     if ligado else
                     "o Windows NAO esta' abrindo o app no boot — o app reafirma o registro a cada "
                     "abertura e usa o atalho de Inicializacao")
        else:
            ligado, texto = None, "sem medida: esta tela nao esta' rodando dentro do app de captura"
        return {"abre_com_windows": ligado, "origem": origem, "versao_app": versao, "texto": texto}

    def _no_ar_do_bordo(self) -> list:
        """O que ESTE bordo ligou e ainda não foi mandado parar (`ordens/ligados.json`)."""
        d = self._ler_json_do_bordo(self._caminho_do_estado_do_agente("ligados.json",
                                                                     "LECSOR_ORDENS_ESTADO"))
        saida = []
        for fluxo, info in (d or {}).items():
            if not isinstance(info, dict):
                continue
            desde = info.get("desde")
            try:
                quando = dt.datetime.fromtimestamp(float(desde)).astimezone().isoformat(timespec="seconds")
            except Exception:  # noqa: BLE001
                quando = ""
            saida.append({"fluxo": str(fluxo), "camera_id": str(info.get("camera_id") or ""),
                          "desde": quando, "ordem": str(info.get("ordem") or "")})
        return sorted(saida, key=lambda x: x.get("desde") or "")

    # ------------------------------------------------------- painel do bordo: o que ele mediu e faz
    def _processos_do_bordo(self) -> list:
        """O que ESTA maquina esta fazendo AGORA, fluxo por fluxo (dono, 23/11/2026).

        > "exibe as informacoes de saude e desempenho na tela, bem como os processos em andamento,
        >  como stremming, salvando video, ambos, etc..."

        Duas fontes reais — nada de suposicao:
          * `ordens/ligados.json` (o mesmo que o agente usa): o que o cliente/admin mandou subir;
          * `gravacao_continua` (o gravador full-time do radar no HD local): o que esta GRAVANDO.
        """
        processos: dict = {}

        def _pega(fluxo: str, camera: str) -> dict:
            chave = (fluxo or camera or "fluxo").strip() or "fluxo"
            return processos.setdefault(chave, {"fluxo": fluxo, "camera_id": camera, "rotulo": "",
                                                "transmitindo": False, "gravando": False,
                                                "desde": "", "ordem": "", "desde_gravacao": "",
                                                "hd": None, "observacao": ""})

        for x in self._no_ar_do_bordo():
            fluxo = str(x.get("fluxo") or "")
            p = _pega(fluxo, str(x.get("camera_id") or ""))
            # A MEDIDA, nao o desejo (064). O `ligados.json` e' o que o cliente/admin MANDOU subir; quando o
            # vivo morre (o `ffmpeg` cai e o mediamtx fica sem a path) o painel continuava dizendo "no ar"
            # porque so' lia a ordem — o dono (14/12/2026) via a coluna "Transmitindo" do radar de oleo
            # mentindo. Aqui a coluna passa a ser o MESMO que a tela do terra ve': a path no mediamtx.
            p["desejo"] = True
            medido = _fluxo_no_ar_neste_lado(fluxo)
            p["transmitindo"] = bool(medido)
            if medido is None:
                p["observacao"] = ("o cliente/admin mandou ligar (ligados.json), mas nao consegui medir "
                                   "o mediamtx desta maquina agora — sem medida")
            elif not medido:
                p["observacao"] = ("o cliente/admin mandou ligar (ligados.json), mas a imagem NAO esta "
                                   "chegando no mediamtx desta maquina (medido agora)")
            p["desde"] = x.get("desde") or ""
            p["ordem"] = x.get("ordem") or ""

        try:
            # UMA entrada por camera que grava (dono, 08/12/2026: *"o dashboard do app de captura mostra
            # apenas o radar de óleo gerando blocos no hd e apenas 1 processo ativo"*). Com a 032 as DUAS
            # cameras gravam, mas aqui se lia um resumo so' — o painel do app escrevia "1 processo ativo".
            for g in self._gravacoes_do_bordo():
                p = _pega(str(g.get("camera") or "radar"), str(g.get("camera_id") or ""))
                p["rotulo"] = str(g.get("camera_rotulo") or "")
                # A MEDIDA, nao o desejo (dono, 27/11/2026): o HD passou dias com 0 blocos e a tela
                # escrevia "radar — gravando · 0 bloco(s) no HD" porque aqui bastava o desejo ligado.
                p["gravando"] = bool(g.get("gravando"))
                if not p["gravando"]:
                    p["observacao"] = ("a gravacao full-time esta ligada (desejo do admin), mas o gravador "
                                       "NAO esta de pe — nada esta sendo gravado"
                                       + (": " + str(g.get("motivo")) if g.get("motivo") else ""))
                p["desde_gravacao"] = g.get("ultimo") or ""
                p["hd"] = {"diretorio": g.get("diretorio"), "blocos": g.get("blocos"),
                           "bytes": g.get("bytes"), "livre_bytes": g.get("livre_bytes"),
                           "total_bytes": g.get("total_bytes"),
                           "bloco_segundos": g.get("bloco_segundos")}
        except Exception as e:  # noqa: BLE001
            processos.setdefault("_gravacao", {}).update(
                {"fluxo": "(gravacao full-time)", "camera_id": "", "transmitindo": False,
                 "gravando": False, "observacao": f"nao consegui ler o gravador: {type(e).__name__}"})

        for p in processos.values():
            p["estado"] = ("transmitindo e gravando" if p["transmitindo"] and p["gravando"]
                           else "transmitindo" if p["transmitindo"]
                           else "gravando" if p["gravando"] else "parado")
            if not p["transmitindo"] and not p["gravando"] and not p.get("observacao"):
                p["observacao"] = "sem ordem do cliente/admin (e a gravacao full-time nao esta ligada)"
        return sorted(processos.values(), key=lambda p: (p["estado"] == "parado", p["fluxo"]))

    def _gravacoes_do_bordo(self) -> list:
        """O estado do gravador full-time POR CAMERA — nao so' o do radar.

        A queixa do dono (08/12/2026): *"o dashboard do app de captura mostra apenas o radar de óleo
        gerando blocos no hd e apenas 1 processo ativo"*. Com a 032 (o interruptor vale para TODAS as
        cameras) as duas gravam — o painel e' que lia UM `gravacao_continua.resumo()`. Aqui saem todas as
        cameras de `cameras_de_gravacao()` (o radar + as que o admin marcou), cada uma com a medida do
        proprio gravador (`resumo(nome).gravando`, nunca o desejo). Sem modulo da gravacao, lista vazia:
        "sem medida" a tela diz que nao ha gravacao — nunca inventa uma.
        """
        try:
            import gravacao_continua
        except Exception:  # noqa: BLE001 — sem o modulo, nao ha medida nenhuma
            return []
        try:
            nomes = [str(x) for x in (gravacao_continua.cameras_de_gravacao() or []) if str(x).strip()]
        except Exception:  # noqa: BLE001 — a falta da lista nao pode derrubar o painel
            nomes = []
        saida: list = []
        for nome in nomes:
            try:
                g = dict(gravacao_continua.resumo(nome) or {})
                # 074/RN-01: a cota vale para o TOTAL gravado (soma de todas as cameras). O
                # `cota_usada_pct` desta camera continua vindo, mas como DETALHE — quem manda no painel
                # e' o `gravacao_total` (o defeito medido em 28/12/2026: 95,82 GB com a cota "respeitada").
                g["cota_detalhe"] = True
                # 074/F11.2 (dono, 29/12/2026): o ESTADO do gravador DESTA camera (no ar / EM FREIO /
                # INCERTO) vai junto do resumo — a rail nao pode dizer "parada" quando o que existe e' um
                # orfao da versao anterior segurando o dispositivo. `incerto` e' um TERCEIRO valor, nunca um
                # sinônimo de parada ("nao repetir o '1 gravando' mentiroso").
                try:
                    _est = dict(gravacao_continua.estado_do_gravador(nome) or {})
                except Exception:  # noqa: BLE001 — sem estado medido, a camera nao ganha um estado inventado
                    _est = {}
                g["gravador_estado"] = _est
                g["incerto"] = bool(_est.get("incerto"))
                g["estado_da_gravacao"] = ("incerto" if g["incerto"]
                                           else ("gravando" if g.get("gravando") else "parada"))
                if g["incerto"]:
                    g["motivo"] = _est.get("motivo") or g.get("motivo") or "gravacao incerta"
            except Exception as e:  # noqa: BLE001 — uma camera que nao responde nao some da lista
                g = {"camera": nome, "ligada": True, "gravando": False,
                     "motivo": f"nao consegui ler o gravador desta camera ({type(e).__name__})"}
            if g.get("ligada"):
                saida.append(g)
        return saida

    def _internet_do_bordo(self) -> dict:
        """O CONSUMO DE INTERNET DESTA MAQUINA NO MES (dono, 11/12/2026).

        O livro-diario do `ground/consumo_de_rede.py`, alimentado na MESMA rodada que sobe a saude para
        o lado terra. Sem livro ainda (a versao que mede acabou de subir), devolve o resumo com o
        motivo: a tela diz "nao medido" — nunca um zero com cara de saude.
        """
        try:
            import consumo_de_rede
            return dict(consumo_de_rede.resumo() or {})
        except Exception as e:  # noqa: BLE001
            return {"medido": False, "dias": [],
                    "motivo": f"nao consegui ler o consumo de rede ({type(e).__name__})"}

    def _gravacao_do_bordo(self) -> dict:
        """O estado do gravador full-time do radar — o que o admin liga (`LECSOR_GRAVACAO_CONTINUA`)."""
        try:
            import gravacao_continua
            g = dict(gravacao_continua.resumo() or {})
            return {"ligada": bool(g.get("ligada")), "gravando": bool(g.get("gravando")),
                    "camera": g.get("camera") or "radar",
                    "camera_id": g.get("camera_id") or "", "camera_rotulo": g.get("camera_rotulo") or "",
                    "dispositivo": g.get("dispositivo") or "", "dispositivo_origem": g.get("dispositivo_origem") or "",
                    "nome_dispositivo": g.get("nome_dispositivo") or "", "motivo": g.get("motivo") or "",
                    "diretorio": g.get("diretorio") or "", "blocos": g.get("blocos"),
                    "bytes": g.get("bytes"), "livre_bytes": g.get("livre_bytes"),
                    "total_bytes": g.get("total_bytes"), "bloco_segundos": g.get("bloco_segundos"),
                    "primeiro": g.get("primeiro") or "", "ultimo": g.get("ultimo") or "", "erro": ""}
        except Exception as e:  # noqa: BLE001
            return {"ligada": False, "erro": f"nao consegui ler o gravador ({type(e).__name__})"}

    def _desempenho_do_bordo(self) -> dict:
        """O que o bordo MEDIU: entrada x saida por fluxo e o estado do link (dono, 23/11/2026).

        Fonte: `telemetria_minuto` (o que o proprio bordo fechou, minuto a minuto) e o proprio SRT
        (`producao.link_srt`) + a latencia de internet. **O que nao tem fonte nao vira numero**: o
        `fps` nao e' medido aqui e a tela diz "sem medida" — numero inventado e' pior que numero nenhum.
        """
        desde = (dt.datetime.now() - dt.timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M")
        fluxos: list = []
        erro = ""
        try:
            import producao
            with producao.conexao_banco() as c:
                linhas = [dict(x) for x in c.execute(
                    "SELECT fluxo_id, camera_id, minuto, entrada_kbps, saida_kbps, compressao_pct, "
                    "mb_enviados, segundos_no_ar FROM telemetria_minuto WHERE minuto >= ? "
                    "ORDER BY minuto DESC LIMIT 400", (desde,))]
            vistos: set = set()
            for l in linhas:                      # a linha mais NOVA de cada fluxo
                f = str(l.get("fluxo_id") or "")
                if f in vistos:
                    continue
                vistos.add(f)
                fluxos.append(l)
        except Exception as e:  # noqa: BLE001
            erro = f"nao consegui ler a telemetria ({type(e).__name__})"
        link: dict = {}
        agora_ts = time.time()
        guardado = _CACHE_DESEMPENHO_BORDO.get("link") or {}
        if guardado and agora_ts - float(_CACHE_DESEMPENHO_BORDO.get("link_em") or 0) < CACHE_DESEMPENHO_BORDO_S:
            link = dict(guardado)
        else:
            try:
                import producao
                link = dict(producao.link_srt() or {})
                link["latencia_internet_ms"] = (producao.latencia_internet() or {}).get("ms_medio")
            except Exception as e:  # noqa: BLE001
                link = {"erro": f"nao consegui ler o link ({type(e).__name__})"}
            _CACHE_DESEMPENHO_BORDO["link"] = dict(link)
            _CACHE_DESEMPENHO_BORDO["link_em"] = agora_ts
        link["medido_ha_s"] = round(max(0.0, agora_ts - float(_CACHE_DESEMPENHO_BORDO.get("link_em") or agora_ts)), 0)
        return {"medido": bool(fluxos), "fluxos": fluxos, "link": link, "erro": erro,
                "motivo": "" if fluxos else "esta maquina ainda nao fechou nenhum minuto de medicao"}

    def _configuracao_do_bordo(self) -> list:
        """A configuracao LOCAL autonoma: o que esta maquina ja fez sozinha (dono, 23/11/2026).

        > "apos a validacao da chave de acesso, o app inicia a sua configuracao local autonoma"

        A ordem e' a ordem em que acontece na vida real — e cada passo diz se ja' aconteceu, quando e
        o que deu. Sem chave, o passo 1 fica em aberto e os outros dizem que esperam por ela.
        """
        lic = licenca_modulo.resumo()
        try:
            import varredura_do_bordo
            v = dict(varredura_do_bordo.ultima() or {})
        except Exception:  # noqa: BLE001
            v = {}
        ag = self._agente_do_bordo()
        publicadas = list(v.get("publicadas") or [])
        return [
            {"passo": "Chave de licenca desta maquina", "feito": bool(lic.get("tem")),
             "em": lic.get("ativada_em") or lic.get("conferida_em") or "",
             "texto": (f"ligada a embarcacao {lic.get('embarcacao_nome') or lic.get('embarcacao_id')}"
                       f" ({lic.get('cliente_nome') or '—'})") if lic.get("tem")
                      else "em aberto: o aplicativo abre a tela da chave sozinho"},
            {"passo": "Varredura das cameras e entradas de video locais",
             "feito": bool(v.get("quando")), "em": v.get("quando") or "",
             "texto": (f"{v.get('vistos', 0)} dispositivo(s) visto(s); "
                       f"{(v.get('cadastradas') or []) and ', '.join(v.get('cadastradas') or []) or 'nenhuma nova'}"
                       f" cadastrada(s)") if v.get("quando") else "ainda nao rodou"},
            {"passo": "Publicacao do cadastro ao lado terra", "feito": bool(publicadas),
             "em": v.get("quando") or "",
             "texto": (f"{len(publicadas)} camera(s) publicada(s): {', '.join(publicadas)}") if publicadas
                      else (v.get("falhas_de_publicacao") and
                            "falhou: " + "; ".join(str(f.get('motivo') or '?')
                                                   for f in v.get("falhas_de_publicacao") or [])) or
                           "nada a publicar ainda"},
            {"passo": "Olhando as flags do lado terra e obedecendo", "feito": bool(ag.get("no_ar")),
             "em": ag.get("em") or "",
             "texto": ("no ar: o bordo pergunta ao lado terra e obedece" if ag.get("no_ar")
                       else (ag.get("motivo") or "sem sinal ainda"))},
        ]

    def _entrega_da_saude_do_bordo(self) -> dict:
        """O RESULTADO da última entrega da saúde gravado pelo agente (D14/RN-30(c)).

        Lê o mesmo arquivo que o agente escreve (`ordens/entrega-saude.json`). Sem arquivo a resposta é
        `medido: false` — a tela diz "nenhuma entrega medida ainda", nunca um verde de enfeite.
        """
        d = self._ler_json_do_bordo(self._caminho_do_estado_do_agente("entrega-saude.json",
                                                                      "LECSOR_ENTREGA_SAUDE_ESTADO"))
        em = str((d or {}).get("em") or "")
        idade = None
        if em:
            try:
                idade = max(0.0, (dt.datetime.now()
                                  - dt.datetime.strptime(em, "%Y-%m-%dT%H:%M:%S")).total_seconds())
            except Exception:  # noqa: BLE001
                idade = None
        return {"medido": bool(em), "ok": bool((d or {}).get("ok")), "em": em,
                "idade_segundos": round(idade, 1) if idade is not None else None,
                "status": (d or {}).get("status"), "motivo": str((d or {}).get("motivo") or ""),
                "base": str((d or {}).get("base") or ""),
                # 075 F10/RN-52 (dono, 29/12/2026 — *"nomeia a instalação de destino também"*): o CAMINHO
                # usado (anunciado | cache | diretorio) e o NOME da instalação de destino vão para a tela.
                "caminho": str((d or {}).get("caminho") or ""),
                "nome_do_destino": str((d or {}).get("nome_do_destino") or ""),
                "terra_id_do_destino": str((d or {}).get("terra_id_do_destino") or "")}

    def _gravador_do_bordo(self) -> dict:
        """O estado do gravador, POR CAMERA e nomeado (074/F13.3, dono 29/12/2026), nunca um freio global.

        O dono, verbatim: *"Se uma câmera está em freio e a outra gravando, o estado é por câmera e nomeado —
        nunca um freio global escondendo quem grava."* Antes desta fase o painel servia o estado de UMA camera
        (a padrao/radar) como se fosse o de todas — foi assim que o freio velho da subida apareceu como estado
        do gravador inteiro com as duas cameras gravando (residuo medido no aceite da 0.93.0).
        """
        try:
            import gravacao_continua
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "motivo": f"nao consegui medir o gravador ({type(e).__name__}: {e})"}
        try:
            nomes = [str(x) for x in (gravacao_continua.cameras_de_gravacao() or []) if str(x).strip()]
        except Exception:  # noqa: BLE001 — sem a lista, cai no estado da camera padrao
            nomes = []
        por: list = []
        for nome in nomes:
            try:
                e = dict(gravacao_continua.estado_do_gravador(nome) or {})
            except Exception:  # noqa: BLE001 — uma camera que nao responde nao inventa estado
                continue
            e["camera"] = nome
            por.append(e)
        try:
            base = dict(gravacao_continua.estado_do_gravador() or {})
        except Exception:  # noqa: BLE001
            base = {}
        base["por_camera"] = por
        em_freio = [e for e in por if e.get("freio")]
        incertas = [e for e in por if e.get("incerto")]
        # O freio NAO e' global: so' declara freio a tela quando ALGUMA camera esta' em freio de verdade, e o
        # texto NOMEIA quem esta' em freio (a outra gravando continua aparecendo no card "Gravando agora").
        base["freio"] = bool(em_freio)
        if em_freio:
            base["estado"] = "freio"
            base["texto"] = "; ".join(
                "%s EM FREIO (tentativa %s, espera %ss) — %s"
                % (e.get("camera"), e.get("tentativa"), e.get("espera_s"),
                   e.get("motivo") or "sem motivo medido") for e in em_freio)
            base["cameras_em_freio"] = [e.get("camera") for e in em_freio]
        elif incertas:
            base["incerto"] = True
            base["texto"] = "; ".join("gravacao INCERTA em %s — %s" % (e.get("camera"), e.get("motivo") or "")
                                      for e in incertas)
        return base

    def _orfaos_do_bordo(self) -> dict:
        """074/F10.2: o que a subida declarou sobre orfaos de OUTRA versao (encerrados/duvidas/versao).

        O dono: *"Encerrando, declara no log e no painel quantos orfaos foram encerrados e de que versao
        eram."* Nada e' estimado aqui: le' o que o gravador MEDIU na subida (`orfaos-da-atualizacao.json`).
        """
        try:
            import gravacao_continua
            return dict(gravacao_continua.orfaos_encerrados() or {})
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "motivo": f"nao consegui ler os orfaos da subida ({type(e).__name__}: {e})"}

    def _encode_do_bordo(self) -> dict:
        """O encoder vigente desta maquina (QuickSync ou software), o motivo da queda e o teto (074)."""
        try:
            import ingestao
            return dict(ingestao.estado_do_encode() or {})
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "motivo": f"nao consegui medir o encoder ({type(e).__name__}: {e})"}

    def _gravacao_total_do_bordo(self) -> dict:
        """O TOTAL gravado na pasta escolhida, somando TODAS as cameras, contra a cota (074/RN-01).

        E' a regua do painel: a cota do admin vale para a pasta inteira. Vem junto o alerta de disco por
        faixas (074/RN-03) — o aviso ANTES de lotar, nomeando o que ocupa.
        """
        try:
            import gravacao_continua
            tot = dict(gravacao_continua.total_gravado() or {})
            tot["alerta_de_disco"] = dict(gravacao_continua.alerta_de_disco(tot) or {})
            # 074/RN-02: o acervo abandonado vai NOMEADO na tela (tamanho e caminho) — nada e' movido nem
            # apagado: a decisao e' do dono, e o bordo so' alerta.
            tot["acervo_abandonado"] = dict(gravacao_continua.acervo_abandonado() or {})
            # 074/RN-17: o que o INSTALADOR preservou na atualizacao vai NOMEADO na tela e no log — quantos
            # blocos foram salvos antes de a pasta do aplicativo ser substituida. Sem marcador: nao declara.
            tot["acervo_preservado"] = dict(gravacao_continua.preservado_na_atualizacao() or {})
            return tot
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "motivo": f"nao consegui medir o total gravado ({type(e).__name__}: {e})"}

    def _resumo_do_bordo(self) -> dict:
        lic = licenca_modulo.resumo()
        token = bool((os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip())
        base = licenca_modulo.base_do_terra() or ""
        try:
            import varredura_do_bordo
            varredura = dict(varredura_do_bordo.ultima() or {})
        except Exception as e:  # noqa: BLE001
            varredura = {"ok": False, "motivo": f"não consegui ler a varredura ({type(e).__name__})"}
        try:
            import saude_do_bordo
            saude = dict(saude_do_bordo.retrato() or {})
        except Exception as e:  # noqa: BLE001
            saude = {"nao_medido": {"retrato": f"{type(e).__name__}: {e}"}}
        # D14/RN-30(c) (dono, 23/12/2026 — "Sem medidas de saúde ainda" com a máquina medida): a tela do
        # bordo lê `estado`/`resumo.estado` e o retrato não tem nenhum dos dois — a medida nascia e era
        # DESCARTADA. Entra a MESMA classificação do lado terra (`classificar_saude`), sobre a medida
        # desta própria máquina (idade 0 s).
        try:
            if (saude.get("nao_medido") or {}).get("retrato"):
                saude["estado"], saude["sinais"] = "problema", []
                saude["resumo"] = {"estado": "problema", "pior": "problema", "medido": False,
                                   "motivo": str((saude.get("nao_medido") or {}).get("retrato") or "")}
            else:
                _cl = classificar_saude(saude, 0.0)
                saude["estado"] = str(_cl.get("estado") or "")
                saude["sinais"] = list(_cl.get("sinais") or [])
                saude["resumo"] = {"estado": saude["estado"], "pior": str(_cl.get("pior") or ""),
                                   "medido": True, "sinais": len(saude["sinais"])}
        except Exception as e:  # noqa: BLE001
            saude["resumo"] = {"estado": "", "medido": False, "motivo": f"{type(e).__name__}: {e}"}
        lic_publica = {k: lic.get(k) for k in ("tem", "ativada", "embarcacao_id", "embarcacao_nome",
                                               "cliente_id", "cliente_nome", "validade_tipo",
                                               "validade_em", "estado", "texto", "motivo",
                                               "chave_ultimos4", "conferida_em", "ativada_em")}
        # D15/RN-38 (dono, 29/12/2026 — *"as telas nomeiam o descasamento"*): o token que veio dentro do
        # PACOTE pode ser de OUTRA embarcação. Antes a tela publicava só `presente: sim` e o 401 do lado
        # terra ficava MUDO. Aqui o painel NOMEIA a embarcação do token e o descasamento — nunca o VALOR
        # do token (a regra é uma só: `ferramentas.token_pode_valer_aqui`, D15/RN-33).
        emb_do_token = str(os.environ.get("LECSOR_EMBARCACAO") or "").strip()
        emb_da_licenca = str(lic.get("embarcacao_id") or "").strip() or emb_do_token
        descasa, motivo_token = False, ""
        if token:
            try:
                sys.path.insert(0, str(Path(__file__).resolve().parent))
                from ferramentas import token_pode_valer_aqui

                _vale, motivo_token = token_pode_valer_aqui(emb_do_token, emb_da_licenca)
                descasa = not _vale
            except Exception as e:  # noqa: BLE001
                motivo_token = f"{type(e).__name__}: {e}"
        # F15/RN-66 (dono, 30/12/2026 11:43): alem do descasamento NOMEADO, a tela declara a CAUSA e o
        # CAMINHO DE CURA desta maquina — e o alerta das recusas repetidas vem junto no payload (`alerta`).
        _causa_aqui, _acao_aqui = "", ""
        if token and descasa:
            _causa_aqui = motivo_token
            _acao_aqui = ("a instalação retoma o token pela chave sozinha na próxima entrega; se a recusa "
                          "repetir, esta máquina tem app anterior à retomada — instale o instalador novo "
                          "(0.104.0 ou mais)")
        elif not token:
            _causa_aqui = "não há token de ingestão desta embarcação nesta instalação"
            _acao_aqui = ("troque a chave na tela do terra: a ativação emite o token desta embarcação e a "
                          "entrega passa a sair")
        token_publico = {"presente": bool(token), "embarcacao": emb_do_token or emb_da_licenca,
                         "embarcacao_da_licenca": emb_da_licenca,
                         "descasa": bool(token) and descasa,
                         "motivo": motivo_token if (token and descasa) else "",
                         "causa": _causa_aqui, "acao": _acao_aqui}
        return {
            "ok": True,
            "maquina": licenca_modulo.maquina(),
            "licenca": lic_publica,
            "token": token_publico,
            # F15/RN-66: a recusa REPETIDA vira alerta nomeado (causa + ação que resolve) — nunca laço mudo.
            "alerta": alerta_de_entrega(),
            "lado_terra": {"base": base,
                           "texto": ("o cadastro desta máquina publica por aqui"
                                     if token else
                                     "falta o token de ingestão no pacote: o cadastro não publica")},
            "agente": self._agente_do_bordo(),
            # O app de captura em si: abre junto com o Windows? (dono, 26/11/2026)
            "app": self._app_do_bordo(),
            "varredura": varredura,
            "publicadas": list(varredura.get("publicadas") or []),
            "no_ar": self._no_ar_do_bordo(),
            "saude": saude,
            # D14/RN-30(c): o card de conexão do bordo mede a ENTREGA (última aceita / última recusa)
            # — nunca o simples fato de o token existir.
            "entrega_saude": self._entrega_da_saude_do_bordo(),
            # O CONSUMO DE INTERNET DO MES (dono, 11/12/2026: "quanto esta consumindo de internet no
            # mes"): o livro-diario do `ground/consumo_de_rede.py`, alimentado na MESMA rodada da saude.
            "internet": self._internet_do_bordo(),
            # O que esta maquina faz AGORA (transmitindo / gravando / os dois), o que ela MEDIU e a
            # configuracao local que ela mesma fez depois da chave (dono, 23/11/2026).
            "processos": self._processos_do_bordo(),
            "gravacao": self._gravacao_do_bordo(),
            # AS DUAS (ou N) GRAVACOES — o painel do bordo le' daqui (dono, 08/12/2026: a tela mostrava
            # "1 processo ativo" porque so' existia o `gravacao`, de UMA camera).
            "gravacoes": self._gravacoes_do_bordo(),
            # 074: a cota e' do TOTAL (soma de todas as cameras) — e' esta a conta que o painel mostra.
            "gravacao_total": self._gravacao_total_do_bordo(),
            # 074/F3: o estado do GRAVADOR (no ar, em FREIO com tentativa/motivo nomeado/espera, ou parado)
            # — o dono: "freio com backoff, erro nomeado na tela e no log".
            "gravador": self._gravador_do_bordo(),
            # 074: o ENCODER VIGENTE, o motivo da queda e o TETO de envios — a tela do bordo declara
            # (nunca "teto de 2" sem explicacao). Nao dispara sonda: le' o que ja' foi medido.
            "encode": self._encode_do_bordo(),
            # 074/F10.2: os ORFAOS da versao anterior que a subida encerrou (e de que versao eram) — o
            # instalador encerra a arvore antes de substituir a pasta, e o app declara o que sobrou/limpou.
            "orfaos": self._orfaos_do_bordo(),
            "desempenho": self._desempenho_do_bordo(),
            "configuracao": self._configuracao_do_bordo(),
        }

    def _identidades_de_terra(self, endereco: str = "", maquina: str = "") -> list:
        """D15/F12-b (RN-58, dono 30/12/2026): os terras que o DIRETÓRIO conhece como sendo ESTA máquina —
        pelo endereço que ela mede de si (`endereco_anunciavel()`) **e/ou** pela pegada dela (RN-45,
        `DESKTOP-...`). É ESTA a referência da troca de chave.

        O `terra_id` guardado (herdado da chave ANTIGA) **não** entra: era ele que, na máquina real, vetava
        a troca legítima (o Servidor 2 carregava `vps-principal` da chave da bancada e a chave nova aponta
        `servidor-2`, que é a própria máquina). A identidade herdada vira só declaração/auditoria.
        """
        end = str(endereco or "").strip().rstrip("/")
        if not end:
            try:
                end = str(endereco_anunciavel() or "").strip().rstrip("/")
            except Exception:  # noqa: BLE001
                end = ""
        maq = str(maquina or "").strip() or str(licenca_modulo.maquina() or "").strip()
        lista: list = []
        # (a) o DIRETÓRIO (fonte única): a chave é a credencial; a resposta só nomeia terras desta máquina.
        lic = licenca_modulo.ler() or {}
        try:
            base_alvo = str(endereco_do_diretorio(lic) or base_do_lado_terra() or "").strip().rstrip("/")
        except Exception:  # noqa: BLE001
            base_alvo = ""
        if base_alvo:
            try:
                resposta = licenca_modulo.pedir_ao_terra(
                    "/api/diretorio/identidades",
                    {"endereco": end, "maquina": maq, "chave": str(lic.get("chave") or ""),
                     "terra_id": str(lic.get("terra_id") or "")}, base=base_alvo) or {}
                for item in (resposta.get("identidades") or []):
                    tid = str((item or {}).get("id") or "").strip()
                    if tid and tid not in lista:
                        lista.append(tid)
            except Exception:  # noqa: BLE001
                pass
        # (b) o banco LOCAL — quando ESTA instalação é o diretório (ou o diretório não respondeu).
        try:
            with conexao() as c:
                for linha in terras_modulo.identidades_da_maquina(c, end, maq):
                    tid = str(linha.get("id") or "").strip()
                    if tid and tid not in lista:
                        lista.append(tid)
        except Exception:  # noqa: BLE001
            pass
        # (c) o que o ambiente declara.
        do_ambiente = (os.environ.get("LECSOR_TERRA_ID") or "").strip()
        if do_ambiente and do_ambiente not in lista:
            lista.append(do_ambiente)
        return lista

    def _ativacao_e_desta_maquina(self, maquina_da_requisicao) -> bool:
        """D15/F12: quem ASSENTA a identidade é a máquina de destino. Ativação sem `maquina` no corpo
        (técnico na própria tela) vale; com `maquina` de OUTRA máquina, quem assenta é ela — o diretório
        só resolve e responde (não é o dono da identidade do outro)."""
        pedida = str(maquina_da_requisicao or "").strip()
        if not pedida:
            return True
        return pedida == str(licenca_modulo.maquina() or "").strip()

    def _assentar_no_terra(self, chave: str, lic: dict,
            maquina_da_requisicao: str = "") -> tuple[int, dict]:
        """073 Bloco B — o fecho do papel TERRA: confere a identidade, GRAVA e ANUNCIA o endereco.

        A chave tem de resolver a identidade DESTA instalacao: chave de outra identidade e' recusada
        com erro claro e NADA e' gravado (o `licenca.json` atual fica intacto) — o isolamento da 070
        continua inteiro. O endereco anunciado e' o que a MAQUINA mede de si (ninguem digita IP); sem
        conseguir medir, o anuncio fica PENDENTE e EXPLICITO.
        """
        # D15/F12 (dono, 30/12/2026 09:50): a conferência usa as identidades DESTA máquina (o terra que
        # ela É), NUNCA a identidade do diretório contra si mesmo. Medido no aceite: o diretório
        # (`vps-principal`) recusava a chave cujo terra é `servidor-2` — a própria máquina que pedia.
        guardado_antes = str((licenca_modulo.ler() or {}).get("terra_id") or "").strip()
        conf = licenca_modulo.conferir_identidade_da_troca(lic.get("terra_id", ""),
                                                          self._identidades_de_terra(), guardado_antes)
        if not conf["ok"]:
            auditar(None, "licenca_recusada_no_terra",
                    f"identidade desta maquina {conf.get('esperado','')} x respondida "
                    f"{conf.get('respondido','')} ({licenca_modulo.pegada(chave)})",
                    self.client_address[0])
            return 403, {"erro": "esta chave é de outro terra: ela aponta para "
                                 f"{conf.get('respondido') or '(sem terra resolvido)'}"
                                 + (f", e esta máquina é {conf.get('esperado')}"
                                    if conf.get("esperado") else ", e esta máquina não é ele"),
                         "esperado": conf.get("esperado", ""), "respondido": conf.get("respondido", ""),
                         "mantida": bool(licenca_modulo.ler())}
        # A ATIVAÇÃO ACEITA é quem conta o uso (D15/F12): a recusa não deixa resíduo na chave nova.
        registrar_uso(str(lic.get("id") or ""),
                      str(maquina_da_requisicao or "").strip() or licenca_modulo.maquina())
        antes = dict(licenca_modulo.ler() or {})
        guardado = licenca_modulo.gravar({
            "chave": chave, "licenca_id": lic.get("id", ""),
            "embarcacao_id": lic.get("embarcacao_id", ""), "embarcacao_nome": lic.get("embarcacao_nome", ""),
            "cliente_id": lic.get("cliente_id", ""), "cliente_nome": lic.get("cliente_nome", ""),
            "validade_tipo": lic.get("validade_tipo", "indeterminada"),
            "validade_em": lic.get("validade_em", ""), "status": lic.get("status", "ativa"),
            "motivo": lic.get("motivo", ""), "maquina": licenca_modulo.maquina(),
            "terra_id": lic.get("terra_id", ""),
            # RN-22 — "servidor central" e' o DIRETORIO (a VPS), NUNCA o IP local desta maquina. Quando
            # quem respondeu nao devolve o diretorio (e' o caso do proprio diretorio respondendo), o que
            # esta maquina SABE e' com quem ela falou: o lado terra que eu acabei de consultar — e,
            # quando EU sou o diretorio, o meu proprio endereco medido.
            "diretorio": (lic.get("diretorio") or self._base_do_lado_terra() or endereco_anunciavel()),
            # 073 D8 (23/12/2026): o endereco GUARDADO nesta maquina e' o que ELA mediu de si — o mesmo
            # que vai ser anunciado. Antes gravava `lic["endereco"]` (o eco de quem validou a chave): o
            # "8085 fantasma" entrava assim e sobrevivia a re-ativacao; `endereco_do_terra()` o devolvia,
            # `eh_esta_maquina()` exige IP **e porta** e dava False (8765 x 8085), e o terra se declarava
            # bordo — `de_pe=false` e "esta maquina envia o cadastro para o lado terra" (medido no dono).
            "endereco": endereco_anunciavel(),
            "ativada_em": em_iso(), "conferida_em": em_iso(), "origem": "terra"})
        auditar(None, "licenca_guardada_no_terra",
                f"{guardado.get('licenca_id','')} -> {guardado.get('embarcacao_id','')} "
                f"({licenca_modulo.pegada(chave)})", self.client_address[0])
        # D15/F12: a troca legítima de embarcação neste terra fica AUDITADA nomeando de onde veio e para
        # onde foi (embarcação e terra), com a divergência de identidade declarada (RN-43/RN-45) — nunca
        # silenciada. A auditoria anterior (o uso) permanece: aqui não se apaga trilha.
        if (str(guardado.get("embarcacao_id") or "") != str(antes.get("embarcacao_id") or "")
                or str(guardado.get("terra_id") or "") != guardado_antes):
            auditar(None, "licenca_reativada_em_outra_embarcacao",
                    f"{antes.get('embarcacao_id') or '-'} -> {guardado.get('embarcacao_id') or '-'} "
                    f"(terra {guardado_antes or '-'} -> {guardado.get('terra_id') or '-'}; "
                    f"divergencia={'sim' if conf.get('divergencia') else 'nao'}; "
                    f"chave {licenca_modulo.pegada(chave)})", self.client_address[0])
        # RN-21 — o TOKEN DE INGESTAO entra na ATIVACAO, sem passo manual: tirado da CHAVE aqui (quando
        # esta maquina E' o diretorio) ou no lado terra configurado. E' o token que o bordo usa para
        # entregar; sem ele o anuncio nao levanta de pe e a ativacao NAO pode parecer completa.
        tk = (token_de_ingestao_da_chave(chave, guardado.get("embarcacao_id", ""))
              if not self._base_do_lado_terra()
              else licenca_modulo.pedir_ao_terra("/api/diretorio/token",
                                                 {"chave": chave,
                                                  "embarcacao_id": guardado.get("embarcacao_id", "")},
                                                 base=endereco_do_diretorio(guardado)))
        token = str((tk or {}).get("token") or "").strip()
        if token:
            # O token entra no AMBIENTE desta execucao (o anuncio le' daqui) e no arquivo de ambiente da
            # instalacao (o proximo boot le' de la). A EMBARCACAO vai junto: sem ela o anuncio nao
            # levanta de pe e a ativacao pareceria completa sem estar (RN-21).
            os.environ["LECSOR_TOKEN_INGESTAO"] = token
            if guardado.get("embarcacao_id"):
                os.environ["LECSOR_EMBARCACAO"] = str(guardado["embarcacao_id"])
            try:
                import ferramentas as ferramentas_modulo
                ferramentas_modulo.gravar_ambiente({"LECSOR_TOKEN_INGESTAO": token,
                                                    "LECSOR_EMBARCACAO": guardado.get("embarcacao_id", "")})
            except Exception as e:  # noqa: BLE001
                print("[api] aviso: token de ingestao nao guardado no ambiente:",
                      type(e).__name__, e, flush=True)
            auditar(None, "token_de_ingestao_provisionado", f"{guardado.get('embarcacao_id','')}",
                    self.client_address[0])
        onde = endereco_anunciavel()
        # RN-20: o auto-teste de escuta no PROPRIO endereco que vai ser anunciado — antes de anunciar.
        atende, motivo_escuta = escuta_no_endereco(onde) if onde else (False, "sem endereço medido")
        if not onde:
            anuncio = {"ok": False, "pendente": True,
                       "motivo": "não medi o endereço desta máquina; anúncio pendente"}
        elif not atende:
            # NAO anuncio um endereco onde nada escuta — o bordo entregaria no vazio (era o
            # "BORDO NUNCA VISTO" do PC do terra: anunciava 10.10.100.63:8085 escutando na 8765).
            anuncio = {"ok": False, "pendente": True,
                       "motivo": f"nada escuta em {onde} ({motivo_escuta}); anúncio pendente"}
        elif not self._base_do_lado_terra():
            # esta maquina E' o diretorio: o anuncio e' local (nao ha o que pedir pela rede a si mesma)
            with conexao() as c:
                anuncio = terras_modulo.anunciar(c, guardado.get("terra_id", ""), "", onde,
                                                 False, em_iso(), chave, licenca_modulo.maquina())
        else:
            anuncio = licenca_modulo.pedir_ao_terra("/api/diretorio/anunciar", {
                "terra_id": guardado.get("terra_id", ""), "chave": chave, "endereco": onde},
                base=endereco_do_diretorio(guardado))
        auditar(None, "terra_anunciou_endereco" if anuncio.get("ok") else "terra_anuncio_pendente",
                f"{guardado.get('terra_id','')} {onde or '(sem endereço)'} "
                f"{anuncio.get('erro') or anuncio.get('motivo') or ''}", self.client_address[0])
        return 200, {"ok": True, "guardado": True, "licenca": licenca_modulo.resumo(),
                     # RN-21: `token_ingestao=True` diz que a ativacao PROVISIONOU o token (o valor nao
                     # viaja de volta); `faltando` nomeia o que impede o anuncio de levantar de pe.
                     "token_ingestao": bool(token), "faltando": ([] if token else ["token de ingestão"]),
                     "anuncio": {"ok": bool(anuncio.get("ok")), "pendente": bool(anuncio.get("pendente")),
                                 "endereco": (anuncio.get("terra") or {}).get("endereco", "") or onde or "",
                                 "motivo": anuncio.get("erro") or anuncio.get("motivo") or ""}}

    def _licenca_atender(self, contar: bool) -> None:
        """Ativar (`contar=True`) ou revalidar (`contar=False`) — a MESMA rota, dois papeis.

        No LADO TERRA ele valida/registra; no BORDO ele pergunta ao lado terra e, se liberar, guarda o
        vinculo local. Sem rede, o bordo NAO perde o que ja' tinha: "mantém tudo normalmente".
        """
        d = self._corpo()
        chave = licenca_modulo.normalizar(d.get("chave", ""))
        if not chave:
            return self._json(422, {"erro": "chave incompleta", "formato": "XXXX-XXXX-XXXX-XXXX",
                                    "dica": "são 16 caracteres em 4 grupos — confira se copiou tudo"})
        if not self._base_do_lado_terra():
            codigo, corpo = licenca_do_terra({"chave": chave, "maquina": d.get("maquina")},
                                             contar=contar, deferir_uso=True)
            if not corpo.get("ok"):
                # chave invalida/inexistente: recusa com o erro de quem validou e NADA e' gravado (o
                # `licenca.json` desta maquina fica como estava) — e a recusa vai para a auditoria.
                if contar:
                    auditar(None, "licenca_recusada_no_terra",
                            f"{corpo.get('erro') or corpo.get('motivo') or 'recusada'} "
                            f"({licenca_modulo.pegada(chave)})", self.client_address[0])
                return self._json(codigo, corpo)
            lic = dict(corpo.get("licenca") or {})
            auditar(None, "licenca_ativada" if contar else "licenca_conferida",
                    f"{lic.get('id','')} -> {lic.get('embarcacao_id','')} "
                    f"({licenca_modulo.pegada(chave)})", self.client_address[0])
            if contar and sou_o_lado_terra() and self._ativacao_e_desta_maquina(d.get("maquina")):
                # 073 Bloco B: no LADO TERRA a ativacao tambem ASSENTA a identidade nesta maquina e
                # anuncia o proprio endereco — sem isto a chave era aceita e nada ficava guardado.
                # D15/F12 (dono, 30/12/2026 09:50): a ativacao de OUTRA maquina (o terra que pede pelo
                # diretorio) NAO leva a identidade do diretorio consigo — quem assenta e a maquina de
                # destino. Sem isto o diretorio compara a chave com a identidade DELE e recusa a troca
                # legitima (medido: `vps-principal` x `servidor-2`).
                return self._json(*self._assentar_no_terra(chave, lic, d.get("maquina")))
            return self._json(codigo, corpo)
        r = licenca_modulo.pedir_ao_terra("/api/licenca/ativar" if contar else "/api/licenca/validar",
                                          {"chave": chave, "maquina": licenca_modulo.maquina()})
        nova = r.get("licenca") if isinstance(r.get("licenca"), dict) else None
        if not r.get("ok"):
            if contar:
                return self._json(502 if r.get("sem_rede") else 403,
                                  {"erro": r.get("erro") or r.get("motivo") or "não foi possível ativar",
                                   "sem_rede": bool(r.get("sem_rede")), "licenca": nova})
            # revalidacao que nao passou: o que ja' esta' guardado continua valendo (nao paro por rede)
            return self._json(200, {"ok": False, "sem_rede": bool(r.get("sem_rede")),
                                    "motivo": r.get("motivo") or r.get("erro") or "não conferi agora",
                                    "licenca": licenca_modulo.resumo(), "guardado": bool(licenca_modulo.ler())})
        lic = dict(nova or {})
        if sou_o_lado_terra():
            # O TERRA (073): mesmo fecho do caminho local — identidade conferida, gravada e anunciada.
            # D15/F12: só quando a ativação é DESTA máquina (a de outra quem assenta é ela).
            if self._ativacao_e_desta_maquina(d.get("maquina")):
                return self._json(*self._assentar_no_terra(chave, lic, d.get("maquina")))
            return self._json(codigo, corpo)
        guardado = licenca_modulo.gravar({
            "chave": chave, "licenca_id": lic.get("id", ""),
            "embarcacao_id": lic.get("embarcacao_id", ""), "embarcacao_nome": lic.get("embarcacao_nome", ""),
            "cliente_id": lic.get("cliente_id", ""), "cliente_nome": lic.get("cliente_nome", ""),
            "validade_tipo": lic.get("validade_tipo", "indeterminada"),
            "validade_em": lic.get("validade_em", ""), "status": lic.get("status", "ativa"),
            "motivo": lic.get("motivo", ""), "maquina": licenca_modulo.maquina(),
            "terra_id": lic.get("terra_id", ""),
            # RN-22 — "servidor central" e' o DIRETORIO (a VPS), NUNCA o IP local desta maquina. Quando
            # quem respondeu nao devolve o diretorio (e' o caso do proprio diretorio respondendo), o que
            # esta maquina SABE e' com quem ela falou: o lado terra que eu acabei de consultar — e,
            # quando EU sou o diretorio, o meu proprio endereco medido.
            "diretorio": (lic.get("diretorio") or self._base_do_lado_terra() or endereco_anunciavel()),
            "endereco": lic.get("endereco", ""),
            "ativada_em": em_iso(), "conferida_em": em_iso(), "origem": "terra"})
        auditar(None, "licenca_guardada_no_bordo",
                f"{guardado.get('licenca_id','')} -> {guardado.get('embarcacao_id','')} "
                f"({licenca_modulo.pegada(chave)})", self.client_address[0])
        return self._json(200, {"ok": True, "guardado": True, "licenca": licenca_modulo.resumo()})

    # --------------------------------------------------------------------------------------------
    # A TROCA DE CHAVE FALA COM O SERVIDOR CENTRAL (D15/F7 — defeito medido no aceite da 0.96.0)
    # --------------------------------------------------------------------------------------------
    TETO_CENTRAL_S = 15

    def _validar_chave_no_central(self, chave_nova: str) -> dict:
        """D15/F7 (dono, 29/12/2026): valida a chave NOVA no SERVIDOR CENTRAL, com o endereço e o tempo.

        Ordem do checkpoint: *"valida no servidor central, teto de 15s"*. O defeito medido (aceite da
        0.96.0, 14:06): a troca mandava o POST **sem `base`** e o endereço acabava vindo **de dentro da
        chave nova** — o endereço do terra de DESTINO —, que depois da troca de IP da máquina não atendia:
        `TimeoutError` depois de 15 s, duas vezes, com o dono na frente. Aqui a ordem é a do resto do
        produto (RN-22): o **diretório** guardado e, sem ele, o lado terra que o ambiente declara; e, se o
        primeiro **não atender**, o OUTRO endereço do central é tentado — a mesma re-resolução que o
        D9/RN-25 faz na entrega recusada.

        Devolve a resposta do central (com `central`: endereço, segundos, teto e as tentativas) ou, sem
        nenhum central atendendo, `{"ok": False, "erro": <mensagem que NOMEIA o central, o endereço
        tentado, o tempo e o motivo medido>, "sem_rede": True}`. Nenhum valor de chave em log.
        """
        lic = licenca_modulo.ler() or {}
        candidatos: list = []
        for bruto in (endereco_do_diretorio(lic), base_do_lado_terra()):
            alvo = str(bruto or "").strip().rstrip("/")
            if alvo and alvo not in candidatos:
                candidatos.append(alvo)
        tentativas: list = []
        for alvo in candidatos:
            inicio = time.monotonic()
            try:
                resposta = licenca_modulo.pedir_ao_terra(
                    "/api/licenca/ativar", {"chave": chave_nova, "maquina": licenca_modulo.maquina()},
                    segundos=self.TETO_CENTRAL_S, base=alvo) or {}
            except Exception as e:  # noqa: BLE001
                resposta = {"ok": False,
                            "motivo": f"falha ao falar com o servidor central ({type(e).__name__})"}
            decorrido = time.monotonic() - inicio
            ok_agora = bool(resposta.get("ok"))
            cru = str(resposta.get("motivo") or resposta.get("erro") or ("ok" if ok_agora else "sem resposta"))
            tentativas.append({"endereco": alvo, "segundos": round(decorrido, 1),
                               "ok": ok_agora,
                               "motivo": cru.replace("lado terra", "servidor central")})
            if resposta.get("ok"):
                # D15/F12: a chave que o servidor central aceitou ainda tem de apontar para ESTE terra —
                # a conferência é da MÁQUINA QUE PEDE A TROCA (nunca do diretório consigo mesmo). É aqui
                # que a troca legítima de embarcação passa (`servidor-2` é esta máquina) e a chave de um
                # terra alheio é recusada nomeando a causa.
                terra_da_chave = str((resposta.get("licenca") or {}).get("terra_id") or "").strip()
                guardado = str((licenca_modulo.ler() or {}).get("terra_id") or "").strip()
                identidades = self._identidades_de_terra()
                conf = licenca_modulo.conferir_identidade_da_troca(terra_da_chave, identidades, guardado)
                # F12-b: a reativação desta máquina física na embarcação nova fica AUDITADA (RN-59) — a
                # pegada (RN-45) e o de/para nomeados; o herdado aparece como divergência, nunca como veto.
                if terra_da_chave and conf.get("divergencia"):
                    auditar(None, "licenca_reativada_em_outra_embarcacao",
                            "{} -> {} ({}; identidades={})".format(
                                guardado or "(sem)", terra_da_chave, licenca_modulo.maquina(),
                                ", ".join(identidades) or "(nenhuma)"),
                            "127.0.0.1")
                if terra_da_chave and not conf["ok"]:
                    auditar(None, "troca_de_chave_recusada_no_terra",
                            f"esta maquina {conf.get('esperado','')} x chave {conf.get('respondido','')}",
                            "127.0.0.1")
                    return {"ok": False, "erro": f"esta chave é de outro terra: ela aponta para "
                                                f"{conf.get('respondido')}"
                                                + (f", e esta máquina é {conf.get('esperado')}"
                                                   if conf.get("esperado") else ""),
                            "esperado": conf.get("esperado", ""), "respondido": conf.get("respondido", ""),
                            "mantida": True,
                            "central": {"endereco": alvo, "segundos": round(decorrido, 1),
                                        "teto": self.TETO_CENTRAL_S, "tentativas": tentativas}}
                resposta["central"] = {"endereco": alvo, "segundos": round(decorrido, 1),
                                       "teto": self.TETO_CENTRAL_S, "tentativas": tentativas}
                auditar(None, "troca_de_chave_validada_no_servidor_central",
                        f"{alvo} em {decorrido:.1f}s", "127.0.0.1")
                return resposta
            # D15/F12 (dono, 30/12/2026 — foto das 09:50): quando o servidor central RESPONDE e RECUSA, a
            # tela declara a CAUSA REAL que ele devolveu — nunca embrulha a recusa como "nao falei com o
            # SERVIDOR CENTRAL" (foi o que o dono leu: uma recusa de identidade com cara de falta de rede).
            if not resposta.get("sem_rede") and str(resposta.get("erro") or resposta.get("motivo") or "").strip():
                causa = str(resposta.get("erro") or resposta.get("motivo")).strip()
                auditar(None, "troca_de_chave_recusada_pelo_servidor_central",
                        f"{alvo} em {decorrido:.1f}s: {causa}", "127.0.0.1")
                return {"ok": False, "erro": causa, "motivo": causa, "recusada_pelo_central": True,
                        "central": {"endereco": alvo, "segundos": round(decorrido, 1),
                                    "teto": self.TETO_CENTRAL_S, "tentativas": tentativas}}
        detalhe = "; ".join(f"{t['endereco']} em {t['segundos']}s: {t['motivo']}" for t in tentativas) \
            or "nenhum endereço de servidor central configurado"
        mensagem = (f"nao falei com o SERVIDOR CENTRAL — {detalhe} "
                    f"(teto de {self.TETO_CENTRAL_S}s por tentativa; a chave atual continua valendo)")
        auditar(None, "troca_de_chave_sem_servidor_central", mensagem, "127.0.0.1")
        return {"ok": False, "erro": mensagem, "motivo": mensagem, "sem_rede": True,
                "central": {"teto": self.TETO_CENTRAL_S, "tentativas": tentativas}}

    def _trocar_licenca(self, u) -> None:
        """Trocar a chave DESTA maquina (dono, 22/12/2026): valida a nova no
        diretorio/terra ANTES e so' entao substitui; invalida/sem rede mantem a
        antiga funcionando. Quem pode: admin ou quem esta' na propria maquina."""
        if not ((u and u["papel"] in PAPEL_ADMIN) or self._local()):
            return self._json(403, {"erro": "só o admin (ou o técnico nesta máquina) troca a chave"})
        d = self._corpo()
        chave = licenca_modulo.normalizar(d.get("chave", ""))
        if not chave:
            return self._json(422, {"erro": "chave incompleta", "formato": "XXXX-XXXX-XXXX-XXXX",
                                    "mantida": bool(licenca_modulo.ler())})
        def ativar(nova: str) -> dict:
            if not self._base_do_lado_terra():
                _cod, corpo = licenca_do_terra(
                    {"chave": nova, "maquina": licenca_modulo.maquina()}, contar=True)
                if corpo.get("ok") and sou_o_lado_terra():
                    # 073 Bloco B: no TERRA a chave nova so' vale se resolver a identidade DESTA
                    # maquina. Chave de outra identidade e' recusada AQUI, antes de qualquer troca:
                    # a licenca atual fica intacta (aceite C5).
                    # F12-b (RN-58): a referência é o que o DIRETÓRIO conhece desta máquina (endereço
                    # medido + pegada) — a identidade herdada da chave antiga NÃO veta a troca.
                    guardado = str(licenca_modulo.ler().get("terra_id") or "").strip()
                    conf = licenca_modulo.conferir_identidade_da_troca(
                        (corpo.get("licenca") or {}).get("terra_id", ""),
                        self._identidades_de_terra(), guardado)
                    if not conf["ok"]:
                        return {"ok": False, "mantida": True,
                                "erro": "esta chave é de outro terra: ela aponta para "
                                        + str(conf.get("respondido") or "")
                                        + (f", e esta máquina é {conf.get('esperado')}"
                                           if conf.get("esperado") else ""),
                                "esperado": conf.get("esperado", ""),
                                "respondido": conf.get("respondido", "")}
                return corpo
            # D15/F7: a validação fala com o SERVIDOR CENTRAL (RN-22), com o endereço e o tempo medidos —
            # nunca com o endereço que veio dentro da chave nova (era o defeito do aceite da 0.96.0).
            medido = self._validar_chave_no_central(nova) or {}
            visto.clear()
            visto.update(medido)
            return medido
        visto: dict = {}
        r = licenca_modulo.trocar_chave(chave, ativar)
        if r.get("ok"):
            # F14/RN-61 (dono, 30/12/2026 — *"pareamento fechou, entrega nao"* / *"por que o agente de ordens
            # esta' sem sinal"*): a troca ACEITA retoma o token de ingestao da embarcacao NOVA NA HORA, pela
            # chave, e o grava no ambiente. Sem isto o processo EM EXECUCAO (de pe' desde antes da troca)
            # ficava com o token da embarcacao ANTIGA e `_token_do_bordo` passava a recusar a entrega do
            # proprio bordo ate' o proximo boot — medido no Servidor 2 em 30/12: chave trocada, anuncio
            # 14:22:28, e "nenhuma entrega medida". Best-effort: nada aqui derruba a troca (o motivo fica na
            # auditoria e na resposta, **nunca** o valor do token).
            try:
                _t = retomar_token_da_licenca(licenca_modulo.ler() or {})
                r["token_de_ingestao"] = {"ok": bool(_t.get("token")), "fonte": _t.get("fonte", ""),
                                          "motivo": _t.get("motivo", "")}
            except Exception as e:  # noqa: BLE001
                r["token_de_ingestao"] = {"ok": False, "fonte": "", "motivo": f"{type(e).__name__}: {e}"}
            if visto.get("central"):
                # F7.5: a troca ACEITA também declara em qual servidor central ela foi validada e em
                # quanto tempo (o mesmo número que a tela mostra quando falha).
                r["central"] = visto["central"]
            if sou_o_lado_terra() and not r.get("mesma"):
                # a identidade nova e' esta mesma: o terra reanuncia o proprio endereco com a chave nova.
                onde = endereco_anunciavel()
                if onde:
                    if not self._base_do_lado_terra():
                        with conexao() as c:
                            r["anuncio"] = terras_modulo.anunciar(
                                c, (r.get("licenca") or {}).get("terra_id", ""), "", onde, False,
                                em_iso(), chave, licenca_modulo.maquina())
                    else:
                        r["anuncio"] = licenca_modulo.pedir_ao_terra("/api/diretorio/anunciar", {
                            "terra_id": (r.get("licenca") or {}).get("terra_id", ""),
                            "chave": chave, "endereco": onde, "maquina": licenca_modulo.maquina()})
            auditar(u, "licenca_trocada_no_bordo",
                    f"{(r.get('licenca') or {}).get('embarcacao_id','')} "
                    f"({licenca_modulo.pegada(chave)})", self.client_address[0])
            return self._json(200, r)
        auditar(u, "licenca_troca_recusada",
                f"pegada {licenca_modulo.pegada(chave)} mantida={r.get('mantida')}",
                self.client_address[0])
        return self._json(502 if r.get("sem_rede") else 403, r)

    def _esquecer_licenca(self, u) -> None:
        """Desvincula ESTA maquina (trocar de barco). Nao e' o cliente quem decide.

        Quem pode: o admin (de qualquer lugar) ou quem esta' NA PROPRIA maquina — o usuario de captura
        logado, ou o pedido vindo de `127.0.0.1` (a tela da chave e' servida por este servidor e e'
        exatamente quem esta' sentado no PC; sem isto, "trocar a chave desta maquina" dava 403 numa
        instalacao nova, em que ninguem esta' logado ainda). Pedido de fora continua exigindo sessao."""
        if not ((u and u["papel"] in PAPEL_ADMIN) or self._local()):
            return self._json(403, {"erro": "só o admin (ou o usuário de captura nesta máquina)"})
        tinha = bool(licenca_modulo.ler())
        apagado = licenca_modulo.apagar()
        auditar(u, "licenca_esquecida", f"tinha={tinha} apagado={apagado}", self.client_address[0])
        return self._json(200, {"ok": True, "apagado": apagado, "tinha": tinha})

    def _licencas_do_painel(self) -> list:
        """A lista do painel do admin. Traz a CHAVE INTEIRA (decisao do dono de 19/11/2026: "sim, o
        admin pode ver e copiar") — por isso ela e' recuperavel no banco, e nunca vai para log."""
        with conexao() as c:
            terras_modulo.garantir_schema(c)
            linhas = c.execute("""SELECT l.*, e.nome AS embarcacao_nome, e.cliente_id AS cliente_id,
                                         cl.nome AS cliente_nome
                                  FROM licencas l
                                  LEFT JOIN embarcacoes e ON e.id = l.embarcacao_id
                                  LEFT JOIN clientes cl ON cl.id = e.cliente_id
                                  ORDER BY l.criada_em DESC""").fetchall()
            usos: dict = {}
            for r in c.execute("SELECT * FROM licenca_usos ORDER BY ultimo_em DESC"):
                usos.setdefault(r["licenca_id"], []).append(
                    {"maquina": r["maquina"], "primeiro_em": r["primeiro_em"], "ultimo_em": r["ultimo_em"]})
        saida = []
        for linha in linhas:
            st = licenca_modulo.estado(linha["validade_tipo"], linha["validade_em"],
                                       linha["status"], linha["motivo"])
            item = dict(linha)
            item.pop("chave_hash", None)
            cifrada = linha["chave_cifrada"] if "chave_cifrada" in linha.keys() else ""
            item.pop("chave_cifrada", None)
            # A MESMA chave, sempre (dono 22/12/2026): decifra a guardada; nunca gera outra.
            item["chave"] = (licenca_modulo.decifrar_chave(cifrada)
                             or licenca_modulo.normalizar(linha["chave"]))
            item["chave_recuperavel"] = bool(item["chave"])
            item.update(st)
            item["chave_ultimos4"] = (linha["chave_ultimos4"] if "chave_ultimos4" in linha.keys()
                                      and linha["chave_ultimos4"]
                                      else licenca_modulo.ultimos4(linha["chave"]))
            item["pega"] = licenca_modulo.pegada(linha["chave"]) if linha["chave"] else ""
            item["maquinas_usadas"] = usos.get(linha["id"], [])
            item["maquinas_em_uso"] = len(item["maquinas_usadas"])
            # 073 D3: `maquinas_livres` saiu — a licenca e' da EMBARCACAO e nao tem teto de PCs. Fica so' o
            # REGISTRO (`maquinas_em_uso`, com os nomes em `maquinas_usadas`).
            saida.append(item)
        return saida

    def _criar_licenca(self, u) -> None:
        """Gera a chave para UMA embarcacao. Tempo: `indeterminada` ou `ate <AAAA-MM-DD>`."""
        d = self._corpo()
        emb = str(d.get("embarcacao_id") or "").strip()
        if not emb:
            return self._json(422, {"erro": "informe a embarcação", "campos_faltando": ["embarcacao_id"]})
        tipo = str(d.get("validade_tipo") or "indeterminada").strip().lower()
        if tipo not in ("indeterminada", "ate"):
            return self._json(422, {"erro": "validade_tipo tem que ser 'indeterminada' ou 'ate'"})
        quando = str(d.get("validade_em") or "").strip()[:10]
        if tipo == "ate":
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", quando):
                return self._json(422, {"erro": "licença com prazo precisa de validade_em = AAAA-MM-DD"})
            if licenca_modulo.vencida(tipo, quando):
                return self._json(422, {"erro": "essa data já passou", "validade_em": quando})
        else:
            quando = ""
        try:
            maquinas = max(1, int(d.get("maquinas_max") or 1))
        except (TypeError, ValueError):
            return self._json(422, {"erro": "maquinas_max tem que ser um número (quantos PCs usam)"})
        with conexao() as c:
            if not c.execute("SELECT 1 FROM embarcacoes WHERE id=?", (emb,)).fetchone():
                return self._json(422, {"erro": "embarcacao_id inexistente",
                                        "dica": "cadastre a embarcação antes de gerar a licença"})
            terras_modulo.garantir_schema(c)
            chave = licenca_modulo.gerar()
            while c.execute("SELECT 1 FROM licencas WHERE chave_hash=?",
                            (licenca_modulo.hash_chave(chave),)).fetchone():
                chave = licenca_modulo.gerar()
            ident = "lic-" + secrets.token_hex(6)
            c.execute("""INSERT INTO licencas (id,chave,chave_hash,chave_ultimos4,chave_cifrada,embarcacao_id,
                                               validade_tipo,validade_em,maquinas_max,status,motivo,
                                               criada_por,criada_em)
                         VALUES (?,?,?,?,?,?,?,?,?,'ativa',?,?,?)""",
                      (ident, licenca_modulo.hash_chave(chave), licenca_modulo.hash_chave(chave), licenca_modulo.ultimos4(chave), licenca_modulo.cifrar_chave(chave),
                       emb, tipo, quando, maquinas, str(d.get("motivo") or ""),
                       (u["email"] if u else ""), em_iso()))
        auditar(u, "criar_licenca", f"{ident} -> {emb} ({licenca_modulo.pegada(chave)})",
                self.client_address[0])
        # O que o admin COPIA e entrega ao cliente e' a chave COM o endereco daquela embarcacao: e' o
        # que faz o bordo achar o lado terra sem ninguem configurar IP no PC de captura (decisao D3).
        # O ENDERECO EFETIVO (rodada 045): embarcacao -> empresa -> o da instalacao. E' o que a chave
        # leva ao bordo (D3) — e o unico caminho, porque o bordo nao descobre endereco novo sozinho.
        token, terra_obj = token_da_embarcacao(chave, emb)
        terra = str(terra_obj.get("endereco") or "")
        return self._json(201, {"id": ident, "chave": token,
                                "chave_base": chave, "embarcacao_id": emb, "terra_url": terra,
                                "terra_id": terra_obj.get("id", ""),
                                "terra_estado": terra_obj.get("estado", "pendente"),
                                "validade_tipo": tipo, "validade_em": quando, "maquinas_max": maquinas,
                                "formato": "XXXX-XXXX-XXXX-XXXX"})

    def _licenca_acao(self, u) -> None:
        """revogar / reativar / reemitir (chave nova) / atualizar (prazo e nº de PCs) /
        rotacionar_token (o token de ingestão da embarcação — D15/RN-37)."""
        partes = [p for p in urlparse(self.path).path.split("/") if p]
        if len(partes) < 4:
            return self._json(404, {"erro": "rota de licença desconhecida"})
        ident, acao = partes[2], partes[3]
        d = self._corpo()
        with conexao() as c:
            linha = c.execute("SELECT * FROM licencas WHERE id=?", (ident,)).fetchone()
        if not linha:
            return self._json(404, {"erro": "licença não encontrada"})
        if acao == "revogar":
            motivo = str(d.get("motivo") or "revogada pelo admin").strip()
            with conexao() as c:
                c.execute("""UPDATE licencas SET status='revogada', motivo=?, revogada_em=?, alterada_em=?
                             WHERE id=?""", (motivo, em_iso(), em_iso(), ident))
            auditar(u, "revogar_licenca", f"{ident} -> {linha['embarcacao_id']}: {motivo}",
                    self.client_address[0])
            return self._json(200, {"ok": True, "id": ident, "status": "revogada", "motivo": motivo})
        if acao == "reativar":
            with conexao() as c:
                c.execute("""UPDATE licencas SET status='ativa', motivo='', revogada_em='', alterada_em=?
                             WHERE id=?""", (em_iso(), ident))
            auditar(u, "reativar_licenca", f"{ident} -> {linha['embarcacao_id']}", self.client_address[0])
            return self._json(200, {"ok": True, "id": ident, "status": "ativa"})
        if acao == "reemitir":
            with conexao() as c:
                terras_modulo.garantir_schema(c)
                chave = licenca_modulo.gerar()
                while c.execute("SELECT 1 FROM licencas WHERE chave_hash=?",
                                (licenca_modulo.hash_chave(chave),)).fetchone():
                    chave = licenca_modulo.gerar()
                c.execute("""UPDATE licencas SET chave=?, chave_hash=?, chave_ultimos4=?, chave_cifrada=?,
                             status='ativa', motivo='', revogada_em='', alterada_em=? WHERE id=?""",
                          (licenca_modulo.hash_chave(chave), licenca_modulo.hash_chave(chave), licenca_modulo.ultimos4(chave), licenca_modulo.cifrar_chave(chave),
                           em_iso(), ident))
                c.execute("DELETE FROM licenca_usos WHERE licenca_id=?", (ident,))
            auditar(u, "reemitir_licenca", f"{ident} -> {linha['embarcacao_id']} "
                    f"(pegada nova {licenca_modulo.pegada(chave)})", self.client_address[0])
            token, _terra = token_da_embarcacao(chave, linha["embarcacao_id"])
            return self._json(200, {"ok": True, "id": ident, "chave": token, "status": "ativa",
                                    "dica": "a chave antiga parou de funcionar; digite esta no PC de captura"})
        if acao == "atualizar":
            tipo = str(d.get("validade_tipo") or linha["validade_tipo"]).strip().lower()
            if tipo not in ("indeterminada", "ate"):
                return self._json(422, {"erro": "validade_tipo tem que ser 'indeterminada' ou 'ate'"})
            quando = str(d.get("validade_em", linha["validade_em"]) or "").strip()[:10]
            if tipo == "ate" and not re.match(r"^\d{4}-\d{2}-\d{2}$", quando):
                return self._json(422, {"erro": "licença com prazo precisa de validade_em = AAAA-MM-DD"})
            if tipo == "indeterminada":
                quando = ""
            try:
                maquinas = max(1, int(d.get("maquinas_max", linha["maquinas_max"]) or 1))
            except (TypeError, ValueError):
                return self._json(422, {"erro": "maquinas_max tem que ser um número"})
            with conexao() as c:
                c.execute("""UPDATE licencas SET validade_tipo=?, validade_em=?, maquinas_max=?,
                             alterada_em=? WHERE id=?""", (tipo, quando, maquinas, em_iso(), ident))
            auditar(u, "atualizar_licenca",
                    f"{ident} -> {linha['embarcacao_id']}: {tipo} {quando} / {maquinas} PC(s)",
                    self.client_address[0])
            return self._json(200, {"ok": True, "id": ident, "validade_tipo": tipo,
                                    "validade_em": quando, "maquinas_max": maquinas})
        if acao == "rotacionar_token":
            # 075 D15/RN-37 (dono, 29/12/2026): o token de ingestão desta embarcação é SUBSTITUÍDO — o que
            # viajou dentro do instalador deixa de valer. As duas pontas retomam o novo pela chave.
            r = rotacionar_token_de_ingestao(str(linha["embarcacao_id"]))
            if not r.get("ok"):
                return self._json(422, r)
            auditar(u, "rotacionar_token_de_ingestao", f"{ident} -> {linha['embarcacao_id']}",
                    self.client_address[0])
            return self._json(200, {"ok": True, "id": ident, "embarcacao_id": linha["embarcacao_id"],
                                    "dica": "o token de ingestão antigo parou de valer; as duas pontas "
                                            "(o PC de captura e o lado terra) retomam o novo pela chave no "
                                            "próximo boot ou na próxima entrega"})
        return self._json(404, {"erro": f"ação desconhecida: {acao}",
                                "acoes": ["revogar", "reativar", "reemitir", "atualizar",
                                          "rotacionar_token"]})


def _fechar_minutos_em_loop() -> None:
    """Fecha o historico de producao a cada minuto (card de 30 dias depende disso rodando)."""
    while True:
        try:
            producao_pipeline.fechar_minutos()
        except Exception as e:
            print("[aviso] fechar_minutos:", type(e).__name__, e)
        time.sleep(60)


def _varredura_em_loop() -> None:
    """Varre os dispositivos desta maquina no boot e de tempo em tempo — sem nunca derrubar a API.

    So' roda em MAQUINA DE CAPTURA (a que tem embarcacao no pacote): o lado terra nao tem camera e nao
    teria o que cadastrar, e varrer la' seria trabalho a toa com resposta enganosa. Espera curta no
    inicio (a API precisa estar de pe' e o banco criado), depois usa o intervalo do ambiente
    (`LECSOR_ESPERA_DA_VARREDURA`, padrao 300 s). Falha vira aviso no log: a tela e a saude mostram.
    """
    if not licenca_modulo.embarcacao():
        print("[api] varredura do bordo: nao rodo aqui (esta maquina nao tem embarcacao: nao foi "
              "ativada com a chave de licenca e nao e' um computador de captura)", flush=True)
        return
    time.sleep(5)
    while True:
        try:
            import varredura_do_bordo
            r = varredura_do_bordo.varrer()
            if r.get("ok"):
                if r.get("cadastradas") or r.get("atualizadas"):
                    print(f"[api] varredura do bordo: +{len(r.get('cadastradas') or [])} "
                          f"~{len(r.get('atualizadas') or [])} camera(s) em {r.get('embarcacao_id')} "
                          f"(publicadas {len(r.get('publicadas') or [])})", flush=True)
            else:
                print(f"[api] varredura do bordo nao cadastrou nada: {r.get('motivo')}", flush=True)
            espera = varredura_do_bordo.intervalo()
        except Exception as e:  # noqa: BLE001
            print(f"[api] aviso: varredura do bordo falhou ({type(e).__name__}: {e})", flush=True)
            espera = 300
        time.sleep(espera)


def _publicar_cadastro_no_boot() -> None:
    """Publica no lado terra o cadastro das cameras desta maquina, e NAO DESISTE em silencio.

    Uma camera registrada nesta maquina so' era vista pelo cliente depois que o fluxo subia; camera
    cadastrada e parada ficava invisivel. Aqui o cadastro vai na subida (recupera tambem o caso das
    cameras registradas antes desta correcao) e continua sendo tentado de tempo em tempo enquanto
    alguma camera nao estiver publicada — antes ele tentava 5 vezes e ficava quieto, e o dono so'
    descobria pelo log de arquivo (18/11/2026: as cameras dele estavam no ar e fora da tela).
    """
    if not (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip():
        print("[api] aviso: sem token de ingestao no ambiente: o cadastro das cameras NAO vai ser "
              "publicado no lado terra (a camera nao aparece na tela do cliente). Confira o "
              "ambiente.json do pacote.", flush=True)
        return
    import repasse
    tentativa, pausa = 0, 30
    while True:
        tentativa += 1
        try:
            with conexao() as c:
                cams = [dict(x) for x in c.execute("SELECT * FROM cameras ORDER BY id")]
        except Exception as e:
            print(f"[api] aviso: leitura das cameras para publicar falhou ({type(e).__name__}: {e})", flush=True)
            return
        if not cams:
            return
        ok = sum(1 for cam in cams if repasse.publicar_cadastro(cam).get("ok"))
        if ok == len(cams):
            print(f"[api] cadastro de {ok} camera(s) publicado no lado terra", flush=True)
            return
        print(f"[api] cadastro: {ok}/{len(cams)} publicado(s) no lado terra; tentativa {tentativa}",
              flush=True)
        # 5 tentativas rapidas (o servidor do lado terra pode estar subindo junto) e depois de 5 em
        # 5 minutos, para o cadastro entrar sozinho quando o link voltar.
        if tentativa >= 5:
            pausa = 300
        time.sleep(pausa)


def principal() -> int:
    args = [a for a in sys.argv[1:]]
    semear = "--semear-demo" in args
    # A PORTA EFETIVA e' a do ARGUMENTO (o app abre o servidor assim: `desktop/servidor.js:218` passa
    # `portaApi` como argv) e o ambiente vem depois. Ela passa a valer TAMBEM no ambiente, porque e'
    # `LECSOR_PORTA_API` que `endereco_anunciavel()` le': sem isto o terra ESCUTAVA na 8765 e ANUNCIAVA
    # `:8085`, onde ninguem escuta — e o bordo entregava no vazio ("BORDO NUNCA VISTO", medido no PC do
    # terra em 22/12/2026, D8/RN-20).
    try:
        porta = next((int(a) for a in args if a.isdigit()),
                     int(os.environ.get("LECSOR_PORTA_API") or 8765))
    except ValueError:
        porta = 8765
    os.environ["LECSOR_PORTA_API"] = str(porta)
    # O ambiente do pacote (Supabase, token de ingestao, embarcacao, lado terra) entra aqui, do
    # arquivo que o instalador deixou no repositorio. Sem isto o servidor do PC de captura subia mudo
    # e o anuncio do cadastro ao lado terra falhava em silencio (medido 18/11/2026).
    faltando = carregar_ambiente()
    if faltando:
        print(f"[api] aviso: ambiente incompleto no pacote ({', '.join(faltando)}): "
              f"o anuncio do cadastro pode nao sair sem ele", flush=True)
    inicializar(semear)
    def _limpar_e_retomar_vivos() -> None:
        """Marca o envio morto E religa o que estava no ar (dono, 08/12/2026: *"a cam 1 nao
        transmite mais no player de transmissao ao vivo"*): marcar e' so' metade — sem a retomada,
        o que o admin tinha no ar nao volta sozinho. Em segundo plano porque a retomada mede a
        qualidade (SSIM) de cada fluxo e no boot isso nao pode atrasar a tela de login."""
        try:
            ing_limpar_vivos()
        except Exception as e:  # noqa: BLE001
            # limpeza e higiene: se o banco estiver ocupado nesse instante, a API sobe de todo jeito.
            # Antes isso derrubava o servico no boot e o aplicativo abria em branco, sem login.
            print(f"[api] aviso: limpeza/retomada de envios vivos falhou ({type(e).__name__}: {e}); seguindo",
                  flush=True)

    threading.Thread(target=_limpar_e_retomar_vivos, daemon=True).start()
    threading.Thread(target=_fechar_minutos_em_loop, daemon=True).start()
    # Publica o cadastro das cameras desta maquina no lado terra (best-effort, em segundo plano: nao
    # pode atrasar o boot da API).
    threading.Thread(target=_publicar_cadastro_no_boot, daemon=True).start()
    # 073 D8 (23/12/2026): a instalacao do TERRA JA' ATIVADA se cura no boot — provisiona o token que
    # falta (tirado da chave), corrige um endereco guardado que nao e' onde ela escuta (o "8085
    # fantasma") e SO' ENTAO anuncia, medindo a escuta antes. Em segundo plano: nada disso pode
    # atrasar a tela, e sem isto uma maquina ativada noutra versao ficava "faltando token" para sempre.
    threading.Thread(target=retomar_o_terra_no_boot, daemon=True).start()
    # 073 D13/RN-29(c): no papel TERRA ninguém escrevia o anel da saúde (o disco saía "não medido" e a
    # série, "sem série"). A própria instalação passa a medir a si mesma; o bordo já tem o agente.
    if (os.environ.get("LECSOR_PAPEL") or "").strip().lower() != "bordo":
        threading.Thread(target=_anel_da_saude_do_terra_em_loop, daemon=True).start()
    # 073 D9 (23/12/2026): o outro lado da entrega. A instalacao do BORDO JA' ATIVADA cujo endereco
    # guardado nao tem escuta (o cache velho preso numa porta onde ninguem atende — medido no notebook do
    # dono: `8085` fantasma com o terra em `8765`) pergunta de NOVO ao diretorio e regrava o endereco.
    # Em segundo plano: o boot/tela nao pode esperar por rede, e sem isto a entrega ficaria em
    # `WinError 10061` para sempre.
    threading.Thread(target=curar_o_bordo_no_boot, daemon=True).start()
    # VARREDURA DO BORDO (plano de 19/11/2026, Fase 2): no inicio do sistema o app olha a propria maquina,
    # cadastra a camera na embarcacao que o pacote ja' traz e publica em terra. Em segundo plano (nao
    # atrasa o boot) e repetida de tempo em tempo (cabo/USB que entrou depois).
    threading.Thread(target=_varredura_em_loop, daemon=True).start()
    # Vigia da transmissao a pedido do cliente: fecha a sessao sem batimento (tela fechada /
    # computador desligado), corta no tempo maximo e libera a camera quando ninguem mais esta' vendo.
    threading.Thread(target=vigiar_transmissoes, daemon=True).start()
    # VIGIA DO GRAVADOR DO HD (dono, 27/11/2026): com o desejo do admin LIGADO, o gravador tem de
    # estar de pe'. No PC real o laco morreu calado e nada o reergueu (o HD ficou sem blocos novos).
    threading.Thread(target=_gravador_em_loop, daemon=True).start()
    # gravacao que ficou com processo morto (a maquina reiniciou) e' marcada, sem apagar arquivo
    try:
        gravacao_modulo.limpar_orfas()
    except Exception as e:
        print(f"[api] aviso: limpeza das gravacoes falhou ({type(e).__name__}: {e})", flush=True)
    # O CACHE DO VIZINHO NAO SOBREVIVE AO BOOT (D6/T023, aprovado 18/12/2026): se o lado terra reiniciou,
    # o vizinho que estava na tela nao e' de ninguem — a linha e o arquivo saem na subida.
    try:
        _n = expurgar_cache_do_hd_na_subida()
        if _n:
            print(f"[api] cache do vizinho na subida: {_n} linha(s) apagada(s)", flush=True)
    except Exception as e:  # noqa: BLE001
        print("[api] aviso: cache do vizinho na subida:", type(e).__name__, e, flush=True)
    print(f"[ok] sistema em http://127.0.0.1:{porta}/  (bancada: /  ·  cliente: /app  ·  admin: /admin)")
    # por padrão o servidor fica SÓ no loopback da máquina; no lado terra ele precisa aceitar o
    # acesso do navegador do cliente, então o endereço vem do ambiente (LECSOR_BIND)
    # D8/RN-20: o TERRA tem de ser alcançável no endereço/porta que ANUNCIA — o bordo entrega ali. O
    # padrão do papel terra passa a aceitar a rede; quem precisa ficar só no loopback usa LECSOR_BIND
    # (medido no PC do terra: API escutava só em 127.0.0.1:8765 e anunciava 10.10.100.63:8085).
    padrao_bind = "0.0.0.0" if sou_o_lado_terra() else "127.0.0.1"
    endereco = (os.environ.get("LECSOR_BIND") or padrao_bind, porta)
    ThreadingHTTPServer(endereco, Handler).serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(principal())
