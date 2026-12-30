"""Chave de licenca do PC de captura (dono, 19/11/2026).

Pedido do dono, VERBATIM: *"quero apenas instalar o app no computador de captura, inserir a chave da
licenca e assim fazer a conexao com a empresa e embarcacao cadastradas, e a licenca pode ser
configuravel por tempo ou indeterminado"*.

Decisoes do dono (19/11/2026), todas registradas aqui porque mandam no desenho:
  * quantos PCs por licenca -> **NAO EXISTE LIMITE POR COMPUTADOR** (dono, 22/12/2026, verbatim: *"a licença e'
    da embarcação, não por computador. Bordo e terra são pontas do mesmo sistema e a mesma chave pareia todos os
    equipamentos daquela embarcação com o mesmo terra"*). A mesma chave ativa bordo, terra e quantos PCs a
    embarcação tiver; `maquinas_max` no admin virou REGISTRO de uso, nunca porteiro — aqui morava o `409` do
    limite de computadores;
  * sem internet por dias   -> **MANTEM TUDO NORMALMENTE**: nao existe corte por falta de rede. O
    corte acontece por VENCIMENTO ou REVOGACAO, e so' quando o app consegue falar com o lado terra
    (sem rede ele nem descobre que venceu — e nao para);
  * o token de ingestao continua **UNICO** (a licenca decide o BARCO, nao troca o token);
  * o admin **PODE ver e copiar a chave inteira** depois (por isso ela fica recuperavel no banco do
    lado terra).

Este modulo e' o unico lugar que sabe duas coisas: o FORMATO da chave e onde mora o arquivo do
vinculo no bordo (`<dados>/licenca.json`, ao lado do banco — sobrevive a atualizacao do app).
Quem GERA e quem REVOGA e' o lado terra (tabela `licencas`); o bordo so' guarda a resposta que
recebeu e a revalida de tempos em tempos, sempre por pedido de SAIDA (nunca aceita comando de fora).
"""

from __future__ import annotations

import base64
import hashlib
import hmac as _hmac
import json
import os
import socket
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

# Alfabeto sem `I` e sem `O` (os dois que mais se confundem com 1 e 0 digitados a mao), e a
# normalizacao troca as letras parecidas pelo digito: quem digitar `O` esta' querendo `0`.
ALFABETO = "0123456789ABCDEFGHJKMNPQRSTUVWXYZ"  # sem 0/O, 1/I/L: nada ambiguo ao digitar
TROCA = {"I": "1", "O": "0", "L": "1"}
GRUPOS, POR_GRUPO = 4, 4
TAMANHO = GRUPOS * POR_GRUPO          # 16 caracteres, 34^16 ~ 2^81: nao se adivinha por tentativa
VAR_ARQUIVO = "LECSOR_LICENCA"


def _limpo(texto: str) -> str:
    """So' o que a chave usa, em maiuscula, com as parecidas trocadas pelo digito."""
    saida = []
    for c in str(texto or "").upper():
        if c in TROCA:
            c = TROCA[c]
        if c in ALFABETO:
            saida.append(c)
    return "".join(saida)


def formatar(texto: str) -> str:
    """Junta de novo em `XXXX-XXXX-XXXX-XXXX` (o formato que o dono pediu para ler/ditar)."""
    limpo = _limpo(texto)
    return "-".join(limpo[i:i + POR_GRUPO] for i in range(0, len(limpo), POR_GRUPO))


def normalizar(texto: str) -> str:
    """Chave canonica CURTA (XXXX-XXXX-XXXX-XXXX) ou `""`.

    Aceita tambem o token longo legado `LECSOR1-...` ja emitido: extrai a chave curta
    de dentro dele. A identidade NAO mora mais na chave digitada (070, correcao
    21/12/2026): quem resolve empresa/embarcacao/terra e' o servidor/diretorio."""
    bruto = str(texto or "").strip()
    if bruto.startswith(PREFIXO + "-"):
        return ler_token(bruto).get("chave", "")
    limpo = _limpo(bruto)
    return formatar(limpo) if len(limpo) == TAMANHO else ""


def extrair_chave(texto: str) -> str:
    """A chave curta de um texto qualquer: curta digitada ou token longo legado."""
    return normalizar(texto)


def hash_chave(chave: str) -> str:
    """Hash completo para guardar no servidor SEM a chave em claro."""
    canonica = normalizar(chave)
    return hashlib.sha256(canonica.encode("utf-8")).hexdigest() if canonica else ""


def parece_chave(texto: str) -> bool:
    return bool(normalizar(texto))


def gerar() -> str:
    """Uma chave nova. `uuid4` (128 bits de aleatorio do sistema) e' cortado no tamanho da chave."""
    import secrets

    limpo = "".join(secrets.choice(ALFABETO) for _ in range(TAMANHO))
    return formatar(limpo)


# --------------------------------------------------------------------------------------------------
# Chave RECUPERAVEL cifrada (dono, 22/12/2026): "nao posso gerar outra chave, a chave do terra
# deve ser a mesma no bordo". Hash sozinho torna a chave irrecuperavel e quebra a decisao de
# 19/11 (admin ve e copia a chave inteira). A chave curta fica guardada CIFRADA no servidor
# (coluna chave_cifrada) e o admin a revela quantas vezes precisar: e' a MESMA no bordo e no
# terra. Gerar outra continua sendo ato explicito (reemitir).
# Cifra: stdlib apenas (o Python embutido nao traz cryptography). Encrypt-then-MAC com fluxo
# HMAC-SHA256 (contador) e tag HMAC; segredo do servidor em LECSOR_SEGREDO ou, sem ele, em
# arquivo segredo.key ao lado do banco (0600), gerado na primeira vez. Quem tem o banco sem o
# segredo nao le a chave; quem tem os dois e' o servidor.

def _segredo() -> bytes:
    do_ambiente = (os.environ.get("LECSOR_SEGREDO") or "").strip()
    if do_ambiente:
        return hashlib.sha256(("lecsor-segredo:" + do_ambiente).encode("utf-8")).digest()
    arquivo = caminho().parent / "segredo.key"
    try:
        bruto = arquivo.read_bytes().strip()
        if len(bruto) >= 32:
            return hashlib.sha256(b"lecsor-segredo:" + bruto).digest()
    except OSError:
        pass
    import secrets as _secrets
    novo = _secrets.token_bytes(32)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_bytes(novo)
    try:
        os.chmod(arquivo, 0o600)
    except OSError:
        pass
    return hashlib.sha256(b"lecsor-segredo:" + novo).digest()


def _fluxo(chave_mestra: bytes, nonce: bytes, tamanho: int) -> bytes:
    saida, contador = b"", 0
    while len(saida) < tamanho:
        saida += _hmac.new(chave_mestra, b"fluxo:" + nonce + contador.to_bytes(4, "big"),
                           hashlib.sha256).digest()
        contador += 1
    return saida[:tamanho]


def cifrar_chave(chave: str) -> str:
    """Chave curta cifrada para guardar no servidor (recuperavel pelo admin)."""
    canonica = normalizar(chave)
    if not canonica:
        return ""
    import secrets as _secrets
    mestra, nonce = _segredo(), _secrets.token_bytes(16)
    claro = canonica.encode("utf-8")
    cifrado = bytes(a ^ b for a, b in zip(claro, _fluxo(mestra, nonce, len(claro))))
    tag = _hmac.new(mestra, b"tag:" + nonce + cifrado, hashlib.sha256).digest()[:16]
    return "v1." + base64.urlsafe_b64encode(nonce + tag + cifrado).decode("ascii")


def decifrar_chave(cifrada: str) -> str:
    """A MESMA chave de volta, ou "" se ausente/adulterada/segredo trocado."""
    bruto = str(cifrada or "").strip()
    if not bruto.startswith("v1."):
        return ""
    try:
        dados = base64.urlsafe_b64decode(bruto[3:].encode("ascii"))
    except Exception:  # noqa: BLE001
        return ""
    if len(dados) < 33:
        return ""
    nonce, tag, cifrado = dados[:16], dados[16:32], dados[32:]
    mestra = _segredo()
    esperado = _hmac.new(mestra, b"tag:" + nonce + cifrado, hashlib.sha256).digest()[:16]
    if not _hmac.compare_digest(tag, esperado):
        return ""
    claro = bytes(a ^ b for a, b in zip(cifrado, _fluxo(mestra, nonce, len(cifrado))))
    return normalizar(claro.decode("utf-8", "replace"))


def pegada(chave: str) -> str:
    """Impressao da chave para procurar/auditar SEM precisar guardar a chave (nunca vai o valor)."""
    return hashlib.sha256(normalizar(chave).encode("utf-8")).hexdigest()[:16]


def ultimos4(chave: str) -> str:
    limpo = _limpo(chave)
    return limpo[-4:] if limpo else ""


# --------------------------------------------------------------------------------------------------
# A chave COM o endereco do lado terra dentro (dono, 07/12/2026 — rodada 030, decisao D3).
#
# Pedido do dono, VERBATIM: *"sim, chave de licenca, configuro a embarcacao com o endereco e a chave ja
# leva o endereco"*. O bordo NAO abre porta, entao o endereco tem de CHEGAR nele no provisionamento:
# quem o leva e' a chave. O que existe aqui e' um ENVELOPE (chave + endereco + embarcacao) com um
# digito de conferencia — nao e' segredo nem senha: quem autoriza continua sendo a chave, que o lado
# terra valida no banco. O digito existe so' para uma copia errada nao apontar o bordo para o lugar
# errado. Endereco vazio devolve a chave de sempre (instalacao antiga continua valendo, nada quebra).
# --------------------------------------------------------------------------------------------------
PREFIXO = "LECSOR1"


def _conferencia(corpo: str) -> str:
    return hashlib.sha256(corpo.encode("utf-8")).hexdigest()[:8]


def gerar_token(chave: str, endereco: str, embarcacao_id: str = "", cliente_id: str = "",
                terra_id: str = "", diretorio: str = "") -> str:
    """A chave COM a identidade (070): empresa, embarcacao e QUAL terra e' o dela, independente
    de endereco — gerar com endereco pendente e' permitido, o bordo resolve no diretorio.
    Sem endereco e sem identidade, devolve a chave de sempre (instalacao antiga nao quebra)."""
    canonica = normalizar(chave)
    if not canonica:
        return ""
    alvo = str(endereco or "").strip().rstrip("/")
    if not alvo and not str(terra_id or "").strip():
        return canonica
    payload = {"b": str(embarcacao_id or "").strip(), "e": alvo, "k": canonica,
               "c": str(cliente_id or "").strip(), "t": str(terra_id or "").strip(),
               "d": str(diretorio or "").strip().rstrip("/")}
    corpo = json.dumps(payload, separators=(",", ":"), sort_keys=True, ensure_ascii=False)
    b64 = base64.urlsafe_b64encode(corpo.encode("utf-8")).decode("ascii").rstrip("=")
    return f"{PREFIXO}-{b64}-{_conferencia(b64)}"


def ler_token(texto: str) -> dict:
    """O que o token carrega: `{"chave","endereco","embarcacao_id"}` — ou `{}` quando nao e' um token.

    A conferencia e' checada ANTES de aceitar: um caractere trocado na copia devolve `{}`.
    """
    bruto = str(texto or "").strip()
    if not bruto.startswith(PREFIXO + "-"):
        return {}
    corpo, _, conferencia = bruto[len(PREFIXO) + 1:].rpartition("-")
    if not corpo or not conferencia or _conferencia(corpo) != conferencia.lower():
        return {}
    try:
        dados = json.loads(base64.urlsafe_b64decode(corpo + "=" * (-len(corpo) % 4)).decode("utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    if not isinstance(dados, dict):
        return {}
    chave = normalizar(dados.get("k", ""))
    if not chave:
        return {}
    return {"chave": chave, "endereco": str(dados.get("e", "")).strip().rstrip("/"),
            "embarcacao_id": str(dados.get("b", "")).strip(),
            "cliente_id": str(dados.get("c", "")).strip(),
            "terra_id": str(dados.get("t", "")).strip(),
            "diretorio": str(dados.get("d", "")).strip().rstrip("/")}


def endereco_do_terra(texto: str = "") -> str:
    """O endereco do lado terra: o que veio DENTRO da chave (a chave manda) ou o da instalacao."""
    do_token = ler_token(texto) if texto else {}
    if do_token.get("endereco"):
        return do_token["endereco"]
    return str(ler().get("endereco") or "").strip().rstrip("/")


# --------------------------------------------------------------------------------------------------
# Maquina de captura: identificacao estavel, sem identificar pessoa (hostname + MAC hasheado).
# --------------------------------------------------------------------------------------------------

def maquina() -> str:
    try:
        nome = socket.gethostname()
    except Exception:  # noqa: BLE001
        nome = "pc"
    try:
        serial = f"{uuid.getnode():012x}"
    except Exception:  # noqa: BLE001
        serial = "sem-mac"
    return f"{nome}-{hashlib.sha256(serial.encode('utf-8')).hexdigest()[:8]}"


# --------------------------------------------------------------------------------------------------
# O arquivo do vinculo no bordo.
# --------------------------------------------------------------------------------------------------

def caminho() -> Path:
    """Onde mora o vinculo desta maquina.

    `LECSOR_LICENCA` manda (a bancada e as provas apontam para uma pasta temporaria); sem ele, e' ao
    lado do banco do app (`LECSOR_BANCO`) — a pasta do usuario, que sobrevive a atualizacao.
    """
    da_variavel = (os.environ.get(VAR_ARQUIVO) or "").strip()
    if da_variavel:
        return Path(da_variavel)
    try:
        from ferramentas import caminho_banco

        return caminho_banco().parent / "licenca.json"
    except Exception:  # noqa: BLE001
        return Path(__file__).resolve().parent.parent / "db" / "licenca.json"


def _ler_arquivo(arquivo: Path) -> dict:
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    return dados if isinstance(dados, dict) else {}


def ler() -> dict:
    """O vinculo guardado nesta maquina (vazio quando o app ainda nao foi ativado).

    Fallback (defeito 21/12/2026): licenca.json zerado/corrompido por queda de energia
    nao desativa a maquina se o .bak da ultima escrita valida existir."""
    caminho_arquivo = caminho()
    dados = _ler_arquivo(caminho_arquivo)
    if not dados or not (normalizar(dados.get("chave", ""))
                         or ler_token(dados.get("chave", ""))):
        reserva = _ler_arquivo(caminho_arquivo.with_suffix(".json.bak"))
        if reserva:
            dados = reserva
    if not isinstance(dados, dict):
        return {}
    do_token = ler_token(dados.get("chave", ""))
    if do_token:
        dados["chave"] = do_token["chave"]
        if do_token.get("endereco"):
            dados["endereco"] = do_token["endereco"]
        for campo in ("embarcacao_id", "cliente_id", "terra_id", "diretorio"):
            if do_token.get(campo):
                dados[campo] = do_token[campo]
        return dados
    if not normalizar(dados.get("chave", "")):
        return {}
    dados["chave"] = normalizar(dados["chave"])
    return dados


def gravar(dados: dict) -> dict:
    """Grava o vinculo local. Nada aqui e' segredo de camera: e' a chave de PRODUTO desta maquina."""
    arquivo = caminho()
    guardado = dict(dados or {})
    do_token = ler_token(guardado.get("chave", ""))
    if do_token:
        guardado["chave"] = do_token["chave"]
        if do_token.get("endereco") and not guardado.get("endereco"):
            guardado["endereco"] = do_token["endereco"]
        for campo in ("embarcacao_id", "cliente_id", "terra_id", "diretorio"):
            if do_token.get(campo) and not guardado.get(campo):
                guardado[campo] = do_token[campo]
    elif guardado.get("chave"):
        guardado["chave"] = normalizar(guardado["chave"])
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    # Escrita ATOMICA + backup (defeito 21/12/2026: queda de energia zerou o arquivo):
    # temporario no mesmo diretorio, fsync, .bak do anterior valido, rename atomico.
    anterior = _ler_arquivo(arquivo)
    if anterior and normalizar(anterior.get("chave", "")):
        reserva = arquivo.with_suffix(".json.bak")
        tmp_bak = arquivo.with_suffix(".json.bak.tmp")
        tmp_bak.write_text(json.dumps(anterior, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
        os.replace(tmp_bak, reserva)
    temporario = arquivo.with_suffix(".json.tmp")
    with open(temporario, "w", encoding="utf-8") as f:
        f.write(json.dumps(guardado, ensure_ascii=False, indent=2) + "\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temporario, arquivo)
    return guardado


def trocar_chave(chave_nova: str, ativar) -> dict:
    """Troca a chave desta maquina SEM nunca ficar sem licenca (dono, 22/12/2026:
    "depois que o bordo recebe a chave, ele nao da opcao de inserir outra chave").

    Valida a nova PRIMEIRO (`ativar(chave) -> {"ok": bool, "licenca": {...}}`, a
    ativacao no diretorio/terra). So' com ok substitui o vinculo, limpando cache de
    endereco/identidade do terra antigo; gravacoes e config local nao sao tocadas.
    Invalida ou sem rede: a licenca antiga continua valendo, intacta."""
    canonica = normalizar(chave_nova)
    if not canonica:
        return {"ok": False, "erro": "chave incompleta", "mantida": bool(ler())}
    atual = ler()
    if atual.get("chave") == canonica:
        return {"ok": True, "mesma": True, "licenca": resumo()}
    resposta = ativar(canonica) or {}
    if not resposta.get("ok"):
        return {"ok": False, "mantida": bool(atual),
                "sem_rede": bool(resposta.get("sem_rede")),
                "erro": resposta.get("erro") or resposta.get("motivo")
                        or "não foi possível validar a nova chave"}
    lic = dict(resposta.get("licenca") or {})
    gravar({"chave": canonica, "licenca_id": lic.get("id", ""),
            "embarcacao_id": lic.get("embarcacao_id", ""),
            "embarcacao_nome": lic.get("embarcacao_nome", ""),
            "cliente_id": lic.get("cliente_id", ""), "cliente_nome": lic.get("cliente_nome", ""),
            "validade_tipo": lic.get("validade_tipo", "indeterminada"),
            "validade_em": lic.get("validade_em", ""), "status": lic.get("status", "ativa"),
            "motivo": lic.get("motivo", ""), "maquina": maquina(),
            "terra_id": lic.get("terra_id", ""), "diretorio": lic.get("diretorio", ""),
            "endereco": lic.get("endereco", ""), "origem": "terra",
            "ativada_em": _hoje(), "conferida_em": _hoje()})
    return {"ok": True, "trocada": True, "licenca": resumo()}


def apagar() -> bool:
    """Esquece o vinculo desta maquina (o admin faz isso pela tela, nunca o cliente)."""
    arquivo = caminho()
    try:
        arquivo.unlink()
        return True
    except FileNotFoundError:
        return False
    except Exception:  # noqa: BLE001
        return False


def embarcacao() -> str:
    """A embarcacao DESTA maquina: a da licenca quando existe, senao a do pacote (`ambiente.json`).

    E' a fonte unica usada por tudo o que precisa saber "de que barco esta' maquina e'": a varredura
    que cadastra a camera, o repasse do cadastro, a telemetria e o agente de ordens. Instalacao
    antiga (sem licenca) continua valendo pela variavel de ambiente — nada e' apagado nem quebra.
    """
    lic = ler()
    if lic.get("embarcacao_id"):
        return str(lic["embarcacao_id"]).strip()
    return (os.environ.get("LECSOR_EMBARCACAO") or "").strip()


# --------------------------------------------------------------------------------------------------
# Estado da licenca (o que a tela mostra e o que decide parar a transmissao).
# --------------------------------------------------------------------------------------------------

def vencida(validade_tipo: str, validade_em: str, agora_iso: str = "") -> bool:
    """Licenca `ate <data>` vencida? `indeterminada` nunca vence (dono: "configuravel por tempo ou
    indeterminado"). A data e' comparada por dia (`AAAA-MM-DD`): vence no fim do dia combinado."""
    if str(validade_tipo or "").strip().lower() != "ate":
        return False
    limite = str(validade_em or "").strip()[:10]
    if not limite:
        return False
    hoje = (agora_iso or "")[:10] or _hoje()
    return limite < hoje


def _hoje() -> str:
    import datetime as dt

    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def dias_para_vencer(validade_tipo: str, validade_em: str) -> int | None:
    """Quantos dias faltam para vencer (`None` = indeterminada) — a tela avisa antes."""
    if str(validade_tipo or "").strip().lower() != "ate":
        return None
    limite = str(validade_em or "").strip()[:10]
    if not limite:
        return None
    import datetime as dt

    try:
        fim = dt.date.fromisoformat(limite)
    except ValueError:
        return None
    return (fim - dt.date.fromisoformat(_hoje())).days


def estado(validade_tipo: str, validade_em: str, status: str, motivo: str = "") -> dict:
    """O estado em uma palavra, com o texto pronto para a tela."""
    if str(status or "ativa").strip().lower() == "revogada":
        return {"estado": "revogada", "bloqueada": True,
                "texto": "licença revogada" + (f" ({motivo})" if motivo else "") +
                         " — fale com a LECSOR para liberar de novo"}
    if vencida(validade_tipo, validade_em):
        return {"estado": "vencida", "bloqueada": True,
                "texto": f"licença vencida em {str(validade_em or '')[:10]} — fale com a LECSOR"}
    faltam = dias_para_vencer(validade_tipo, validade_em)
    return {"estado": "ativa", "bloqueada": False, "dias_para_vencer": faltam,
            "texto": ("licença sem prazo (indeterminada)" if faltam is None
                      else f"licença ativa — vence em {faltam} dia(s)")}


def resumo() -> dict:
    """O que ESTA maquina tem guardado, sem precisar de rede (a tela abre offline e diz a verdade)."""
    lic = ler()
    if not lic:
        return {"tem": False, "ativada": False, "chave": "", "embarcacao_id": "",
                "texto": "esta máquina ainda não foi ativada"}
    st = estado(lic.get("validade_tipo", "indeterminada"), lic.get("validade_em", ""),
                lic.get("status", "ativa"), lic.get("motivo", ""))
    return {"tem": True, "ativada": True, "chave": lic.get("chave", ""),
            "chave_ultimos4": ultimos4(lic.get("chave", "")),
            "embarcacao_id": lic.get("embarcacao_id", ""),
            "embarcacao_nome": lic.get("embarcacao_nome", ""),
            "cliente_id": lic.get("cliente_id", ""), "cliente_nome": lic.get("cliente_nome", ""),
            "validade_tipo": lic.get("validade_tipo", "indeterminada"),
            "validade_em": lic.get("validade_em", ""),
            "endereco": lic.get("endereco", ""), "terra_id": lic.get("terra_id", ""),
            "diretorio": lic.get("diretorio", ""),
            "maquina": lic.get("maquina", "") or maquina(),
            "ativada_em": lic.get("ativada_em", ""), "origem": lic.get("origem", "terra"),
            **st}


# --------------------------------------------------------------------------------------------------
# Falar com o lado terra (sempre SAIDA: o bordo pergunta, terra responde).
# --------------------------------------------------------------------------------------------------

# --------------------------------------------------------------------------------------------------
# 075 F10/RN-51..RN-53 (dono, 29/12/2026) — A ORDEM DO ENDERECO DE ENTREGA DO BORDO.
# --------------------------------------------------------------------------------------------------
# O dono fechou, verbatim: *"16: tenta o anunciado com backoff curto e só então cai para o diretório —
# cair na primeira falha faz o terra local nunca receber em rede instável; 17: nomeia a instalação de
# destino também — tipo e endereço sem nome foi o que gerou a confusão de hoje; 18: endereço de dentro
# da chave nunca entrega — foi ele o fantasma .63 que travou a troca de chave"*.
TENTATIVAS_DO_ANUNCIADO = 2        # tentativas no terra ANUNCIADO antes de cair para o diretorio (RN-51)
BACKOFF_DO_ANUNCIADO_S = 2.0       # backoff curto entre as tentativas (RN-51)
CACHE_DA_RESOLUCAO_S = 30.0        # por quanto tempo a escolha do endereco de entrega vale (o agente
                                   # pergunta a cada rodada; sem cache ele bateria no diretorio sempre)
_ESCOLHA_EM = 0.0
_ESCOLHA_DE: dict = {}


def endereco_de_entrega(buscar=None, memorizar: bool = False) -> dict:
    """Onde o bordo ENTREGA — a ordem fechada pelo dono em 29/12/2026 (RN-51..RN-53).

    1. O TERRA ANUNCIADO para a EMBARCACAO desta chave, resolvido no DIRETORIO com a identidade
       conferida (`resolver_terra` -> `conferir_terra_esperado`; nunca adota o terra de outra embarcacao);
    2. a QUEDA para o DIRETORIO quando nao ha' anunciado para esta embarcacao;
    3. offline: o ULTIMO ENDERECO ANUNCIADO (`terra_cache_endereco`), que foi APRENDIDO do diretorio.
    O endereco que veio DENTRO DA CHAVE **nunca** entrega (RN-53) — ele nao entra nesta conta.

    Devolve `{ok, endereco, caminho, nome, terra_id, nota}`; `caminho` e' `anunciado` | `cache` |
    `diretorio` | `pendente` e `nome` e' o NOME da instalacao de destino (RN-52).

    O resultado vale por `CACHE_DA_RESOLUCAO_S` (o agente chama isto A CADA RODADA — bater no diretorio de
    5 em 5 s so' faria a entrega esperar). Com `buscar` injetado (prova) nao ha' cache.
    """
    global _ESCOLHA_EM, _ESCOLHA_DE
    if buscar is None and _ESCOLHA_DE and (time.time() - _ESCOLHA_EM) < CACHE_DA_RESOLUCAO_S:
        return dict(_ESCOLHA_DE)
    escolha = _calcular_endereco_de_entrega(buscar, memorizar)
    if buscar is None:
        _ESCOLHA_EM, _ESCOLHA_DE = time.time(), dict(escolha)
    return escolha


def _calcular_endereco_de_entrega(buscar=None, memorizar: bool = False) -> dict:
    """A conta de `endereco_de_entrega()` — separada so' para a escolha ficar cacheavel.

    `memorizar=True` (quem VAI ENTREGAR) aprende o endereco anunciado na licenca; `False` (a tela lendo) e'
    leitura pura — nada de reescrever o vinculo desta maquina.
    """
    lic = ler()
    esperado = str(lic.get("terra_id") or "").strip()
    anunciado = resolver_terra(buscar=buscar, gravar_cache=bool(memorizar))
    via = str(anunciado.get("caminho") or "").lower()
    end = str(anunciado.get("endereco") or "").strip().rstrip("/")
    # ARMADILHA MEDIDA (prova 093): sem diretorio guardado o `resolver_terra` devolve o endereco da PROPRIA
    # CHAVE como se fosse resolvido. Ele nunca vale como anunciado (RN-53) — so' passa quem veio do
    # diretorio ou quem ja' foi APRENDIDO dele (`terra_cache_endereco`).
    da_chave = str(lic.get("endereco") or "").strip().rstrip("/")
    aprendido = str(lic.get("terra_cache_endereco") or "").strip().rstrip("/")
    veio_do_diretorio = bool(not anunciado.get("sem_rede")
                             and (not da_chave or end != da_chave or (aprendido and end == aprendido)))
    if end and veio_do_diretorio and via in ("direto", "direto (porta liberada)", "anunciado"):
        return {"ok": True, "endereco": end, "caminho": "anunciado",
                "nome": str(anunciado.get("nome") or anunciado.get("terra_id") or esperado),
                "terra_id": str(anunciado.get("terra_id") or esperado), "nota": anunciado.get("nota") or ""}
    # 3) offline: SO' o endereco APRENDIDO do diretorio (o da chave nao vale — RN-53).
    cache = str(lic.get("terra_cache_endereco") or "").strip().rstrip("/")
    if cache and anunciado.get("sem_rede"):
        return {"ok": True, "endereco": cache, "caminho": "cache",
                "nome": str(lic.get("terra_nome") or esperado),
                "terra_id": esperado,
                "nota": "diretorio fora do ar: sigo no ultimo endereco ANUNCIADO ja' aprendido"}
    diretorio = str(lic.get("diretorio") or os.environ.get("LECSOR_DIRETORIO_URL") or "").strip().rstrip("/")
    if diretorio:
        return {"ok": True, "endereco": diretorio, "caminho": "diretorio", "nome": "diretório",
                "terra_id": esperado,
                "nota": "sem terra anunciado para esta embarcacao: a entrega cai no DIRETORIO "
                        "(o endereco de dentro da chave NAO entrega, RN-53)"}
    # NAO ha' ramo "entrego no que sobrou": sem anunciado, sem cache aprendido e sem diretorio, o bordo
    # NAO inventa destino (RN-53) — quem decide o resto e' a instalacao (instalacao antiga, sem diretorio).
    return {"ok": False, "endereco": "", "caminho": "pendente", "nome": "", "terra_id": esperado,
            "nota": "sem terra anunciado e sem diretorio: nao ha' onde entregar "
                    "(o endereco de dentro da chave NUNCA entrega, RN-53)"}


def base_do_terra(destino: str = "", revalidar: bool = False) -> str:
    """Endereco HTTP do lado terra — a mesma conta que o repasse usa, para nao existir duas.

    A CHAVE MANDA (D3, rodada 030): quando ela trouxe um endereco, e' ele que vale; o endereco da
    instalacao (`LECSOR_LADO_TERRA_API`/`LECSOR_DESTINO_SRT`) fica como o caso da chave antiga.

    ATENCAO (075 F10, 29/12/2026): esta funcao serve a CONFERENCIA da licenca, ao repasse e as perguntas do
    bordo — ela NAO e' a ordem de ENTREGA. Quem entrega (o retrato/saude do bordo) usa
    `endereco_de_entrega()`, que poe o TERRA ANUNCIADO desta embarcacao na frente e nunca entrega no
    endereco de dentro da chave (RN-51..RN-53). Mexer aqui move a conferencia da licenca junto — medido na
    prova 085: a resolucao nova reescrevia a licenca e o front do terra perdia a embarcacao.

    `revalidar=True` (D9/RN-25): quem JA' viu uma entrega RECUSADA (ou nao tem escuta no endereco atual)
    pede a verificacao ANTES de falar: uma nova resolucao no DIRETORIO e' forcada e o que ela responder
    passa a valer. Sem diretorio guardado o comportamento antigo e' mantido (nada inventado).
    """
    if revalidar:
        curado = curar_endereco_do_terra("revalidacao pedida por quem vai entregar")
        if curado.get("endereco"):
            return curado["endereco"]
    da_chave = endereco_do_terra()
    if da_chave:
        return da_chave
    # 070: endereco pendente resolve no diretorio (cache guarda o ultimo valido)
    if ler().get("diretorio"):
        resolvido = resolver_terra()
        if resolvido.get("endereco"):
            return resolvido["endereco"]
    try:
        from repasse import _api_lado_terra  # noqa: PLC0415

        return _api_lado_terra(destino or (os.environ.get("LECSOR_DESTINO_SRT") or ""))
    except Exception:  # noqa: BLE001
        return (os.environ.get("LECSOR_LADO_TERRA_API") or "").strip().rstrip("/")


def pedir_ao_terra(caminho_rota: str, corpo: dict, segundos: int = 15, base: str = "") -> dict:
    """POST para o lado terra. Devolve sempre um dicionario: `{"ok": False, "motivo": ...}` sem rede.

    Sem internet NAO e' erro fatal nesta funcao: o chamador decide. Regra do dono (19/11/2026):
    "mante'm tudo normalmente" — o bordo nao para por falta de rede.

    `base` (D8, 23/12/2026): quando quem chama JA' sabe para onde falar (o DIRETORIO guardado, por
    exemplo), ele passa o endereco. Sem isso vale o `base_do_terra()`, que comeca pelo `endereco`
    GRAVADO na licenca — e na instalacao do dono esse endereco era o "8085 fantasma", onde nada escuta:
    o pedido do token de ingestao ia para o vazio e a ativacao nunca parecia completa.
    """
    base = (base or base_do_terra()).strip().rstrip("/")
    if not base:
        return {"ok": False, "motivo": "sem endereço do lado terra configurado",
                "sem_rede": True}
    req = urllib.request.Request(f"{base}{caminho_rota}", data=json.dumps(corpo).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=segundos) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read() or b"{}")
        except Exception:  # noqa: BLE001
            return {"ok": False, "motivo": f"lado terra respondeu {e.code}"}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "motivo": f"nao falei com o lado terra ({type(e).__name__})",
                "sem_rede": True, "detalhe": str(e)}


def conferir_identidade_da_troca(terra_da_chave: str, identidades_desta_maquina, terra_guardado: str = "") -> dict:
    """D15/F12 (dono, 30/12/2026 09:50): a conferência da ATIVAÇÃO usa a identidade DESTA máquina.

    Defeito medido no aceite: o diretório comparava a chave NOVA (`terra_id` = `servidor-2`, o terra da
    embarcação `Bancada testes 2`) com a identidade DELE MESMO (`vps-principal`) e recusava — a chave
    apontava exatamente para a máquina que pedia a troca. Aqui a referência é o conjunto de identidades
    de terra desta máquina (os ids que o diretório aponta para o endereço que ela anuncia, mais o
    guardado): a chave é aceita quando o terra dela está entre elas.

    Nunca recusa por "esperado vazio": sem identidade conhecida desta máquina, aceita e a divergência é
    declarada (RN-43) — quem recusa de verdade é a chave que aponta um terra que NÃO é esta máquina.

    F12-b (dono, 30/12/2026): `identidades_desta_maquina` tem de vir do DIRETÓRIO (os terras que anunciam o
    endereço que ela mede de si, RN-58, e/ou a pegada dela, RN-45). O `terra_guardado` (herdado da chave
    ANTIGA) NÃO é referência: ele vira só declaração (`de`/`divergencia`), nunca veto.
    """
    chave = str(terra_da_chave or "").strip()
    guardado = str(terra_guardado or "").strip()
    iguais = [str(x or "").strip() for x in (identidades_desta_maquina or []) if str(x or "").strip()]
    # F12-b (dono, 30/12/2026): o `guardado` (o `terra_id` HERDADO da chave antiga) NÃO é referência — era
    # ele que vetava a troca legítima na máquina real (o terra do Servidor 2 carregava `vps-principal` e a
    # chave nova apontava `servidor-2`, que é a própria máquina). Ele segue só como DECLARAÇÃO (`de`).
    if not chave:
        # chave antiga/legada, sem terra resolvido: nada a conferir (não quebra o que já existe).
        return {"ok": True, "esperado": ", ".join(dict.fromkeys(iguais)), "respondido": "",
                "divergencia": bool(guardado), "de": guardado}
    if not iguais:
        return {"ok": True, "esperado": "", "respondido": chave, "divergencia": bool(guardado), "de": guardado,
                "nota": "sem identidade de terra medida nesta máquina; a chave segue (divergência "
                        "declarada) — quem decide o pareamento é o dono na tela"}
    ok = chave in iguais
    return {"ok": ok, "esperado": ", ".join(dict.fromkeys(iguais)), "respondido": chave,
            "divergencia": bool(guardado) and chave != guardado, "de": guardado,
            "motivo": ("" if ok else "a chave aponta um terra que não é esta máquina")}


def conferir_terra_esperado(esperado: str, respondido: str) -> dict:
    """070 T008: o bordo so' aceita o terra cuja identidade a chave dele espera.
    Sem identidade esperada (chave antiga) nao recusa — nada quebra no que ja' existe."""
    esperado = str(esperado or "").strip()
    respondido = str(respondido or "").strip()
    if esperado and respondido and esperado != respondido:
        return {"ok": False, "erro": "terra com identidade diferente da esperada pela chave",
                "esperado": esperado, "respondido": respondido}
    return {"ok": True, "esperado": esperado, "respondido": respondido}


def resolver_terra(buscar=None, gravar_cache: bool = True) -> dict:
    """070 T012: o bordo resolve o endereco do terra dele no diretorio, pela chave.

    Ordem: endereco ja' conhecido (chave/cache) vale offline; diretorio fora do ar com
    cache segue operando; sem cache e sem diretorio = pendente EXPLICITO (gravacao local
    intacta, nunca adota outro terra). Resolucao nova so' troca apos conferir identidade.
    `buscar(diretorio, corpo) -> dict` e' injetavel para prova sem rede.
    """
    lic = ler()
    esperado = str(lic.get("terra_id") or "").strip()
    cache = str(lic.get("terra_cache_endereco") or lic.get("endereco") or "").strip().rstrip("/")
    diretorio = str(lic.get("diretorio") or os.environ.get("LECSOR_DIRETORIO_URL")
                    or "").strip().rstrip("/")
    if not lic.get("chave"):
        return {"ok": False, "estado": "sem_chave", "endereco": "", "caminho": "pendente"}
    if not diretorio:
        return {"ok": bool(cache), "estado": "ativo" if cache else "pendente",
                "endereco": cache, "terra_id": esperado, "nome": "",
                "caminho": "direto" if cache else "pendente"}
    if buscar is None:
        def buscar(base, corpo):  # noqa: ANN001
            req = urllib.request.Request(
                f"{base}/api/diretorio/resolver", data=json.dumps(corpo).encode("utf-8"),
                headers={"Content-Type": "application/json"}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=10) as r:
                    return json.loads(r.read() or b"{}")
            except Exception as e:  # noqa: BLE001
                return {"ok": False, "sem_rede": True, "motivo": type(e).__name__}
    resp = buscar(diretorio, {"chave": lic["chave"]}) or {}
    if not resp.get("ok"):
        return {"ok": bool(cache), "estado": "ativo" if cache else "pendente",
                "endereco": cache, "terra_id": esperado, "sem_rede": True,
                "caminho": "cache" if cache else "pendente",
                "nota": "diretorio fora do ar; sigo com o ultimo endereco valido" if cache
                        else "endereco pendente: diretorio nao respondeu e nao ha cache"}
    conferencia = conferir_terra_esperado(esperado, resp.get("terra_id", ""))
    if not conferencia["ok"]:
        return {"ok": False, "estado": "recusado", "endereco": cache,
                "terra_id": esperado, "caminho": "pendente", **conferencia}
    endereco = str(resp.get("endereco") or "").strip().rstrip("/")
    if endereco:
        # F10: quem so' esta' LENDO a tela nao pode reescrever a licenca (`gravar_cache=False`) — medido na
        # prova 085: a resolucao da entrega reescrevia `terra_id`/`endereco` e o front do terra perdia a
        # embarcacao (a pagina passava a mostrar "sem sinal"). So' quem ENTREGA aprende o endereco.
        if gravar_cache:
            guardado = ler()
            guardado["terra_cache_endereco"] = endereco
            guardado["endereco"] = endereco
            if resp.get("terra_id"):
                guardado["terra_id"] = resp["terra_id"]
            gravar(guardado)
        return {"ok": True, "estado": resp.get("estado", "anunciado"), "endereco": endereco,
                "terra_id": resp.get("terra_id", esperado), "nome": str(resp.get("nome") or ""),
                "caminho": resp.get("caminho") or "direto"}
    return {"ok": False, "estado": "pendente", "endereco": cache, "terra_id": esperado,
            "caminho": "cache" if cache else "pendente",
            "nota": "endereco pendente: o terra ainda nao se anunciou"}


def curar_endereco_do_terra(motivo: str = "", buscar=None) -> dict:
    """D9/RN-25: forca uma NOVA resolucao no DIRETORIO e espera o resultado (o cache velho NAO decide).

    Diferente do `resolver_terra()` — que aceita o endereco guardado de saida — esta funcao existe para
    quando a entrega FOI RECUSADA ou o endereco nao tem escuta: o endereco que veio na chave nao e' mais
    levado em conta, o diretorio e' perguntado de novo e `endereco` + `terra_cache_endereco` sao
    REGRAVADOS com o que ele responder. A identidade continua conferida dentro do `resolver_terra()`
    (nunca se adota o terra de outra embarcacao), e SEM diretorio guardado nada e' inventado: devolve o
    endereco atual com `ok=False`.

    Devolve `{"ok", "endereco", "antes", "mudou", "estado", "caminho", "motivo"}` — `mudou` diz se quem
    chamou precisa tentar de novo (e' ele quem decide a retentativa, na rodada dele).
    """
    lic = ler()
    antes = str(lic.get("terra_cache_endereco") or lic.get("endereco") or "").strip().rstrip("/")
    diretorio = str(lic.get("diretorio") or os.environ.get("LECSOR_DIRETORIO_URL")
                    or "").strip().rstrip("/")
    if not str(lic.get("chave") or "").strip() or not diretorio:
        return {"ok": False, "endereco": antes, "antes": antes, "mudou": False, "motivo": motivo,
                "nota": "sem diretorio guardado: nao ha' de onde resolver o endereco de novo"}
    resolvido = resolver_terra(buscar=buscar)
    depois = str(resolvido.get("endereco") or "").strip().rstrip("/")
    return {"ok": bool(resolvido.get("ok")) and bool(depois), "endereco": depois or antes,
            "antes": antes, "mudou": bool(depois) and depois != antes, "motivo": motivo,
            "estado": resolvido.get("estado", ""), "caminho": resolvido.get("caminho", ""),
            "nota": "" if depois else "o diretorio nao devolveu endereco (nada foi inventado)"}
