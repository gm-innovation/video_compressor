#!/usr/bin/env python3
"""Onde esta' o ffmpeg (e o ffprobe) que o sistema deve usar.

O aplicativo instalado EMBUTE o ffmpeg (`resources/ffmpeg/ffmpeg.exe`) e o entrega aos processos
filhos pela variavel `LECSOR_FFMPEG`, com a pasta tambem no PATH. Ordem de resolucao:

1. a variavel do app (`LECSOR_FFMPEG` / `LECSOR_FFPROBE`) — o binario embutido;
2. o que estiver no PATH da maquina (`shutil.which`);
3. o nome puro (`ffmpeg`), ultimo recurso: o erro sobe com a mensagem do proprio sistema.

Nunca devolve um caminho que nao existe: se a variavel aponta para arquivo ausente, cai para o PATH.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
import os as _os, sys as _sys  # noqa: E402  (a pasta do ground no caminho — ver ground/sem_janela.py)
if _os.path.dirname(_os.path.abspath(__file__)) not in _sys.path:
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import sem_janela  # noqa: E402  (nenhuma janela de console no Windows; ver ground/sem_janela.py)

VAR_FFMPEG = "LECSOR_FFMPEG"
VAR_FFPROBE = "LECSOR_FFPROBE"
VAR_BANCO = "LECSOR_BANCO"


def _da_variavel(variavel: str) -> str:
    valor = os.environ.get(variavel, "").strip()
    return valor if valor and Path(valor).exists() else ""


def caminho_ffmpeg() -> str:
    """O ffmpeg a executar (embutido > PATH > nome puro)."""
    return _da_variavel(VAR_FFMPEG) or shutil.which("ffmpeg") or "ffmpeg"


def caminho_ffprobe() -> str:
    """O ffprobe a executar (embutido > PATH > nome puro)."""
    return _da_variavel(VAR_FFPROBE) or shutil.which("ffprobe") or "ffprobe"


def caminho_banco() -> Path:
    """O banco do acompanhamento. Fonte unica: o app aponta `LECSOR_BANCO` para a pasta do usuario
    (o banco sobrevive a atualizacao/reinstalacao); sem a variavel, e' o `db/` ao lado do codigo."""
    valor = os.environ.get(VAR_BANCO, "").strip()
    if valor:
        return Path(valor)
    return Path(__file__).resolve().parent.parent / "db" / "pipeline.db"


def onde_vem(qual: str = "ffmpeg") -> dict:
    """De onde vem o binario e qual versao — para a tela dizer, em vez de adivinhar."""
    embutido = _da_variavel(VAR_FFMPEG if qual == "ffmpeg" else VAR_FFPROBE)
    caminho = caminho_ffmpeg() if qual == "ffmpeg" else caminho_ffprobe()
    if embutido:
        origem = "embutido no app"
    elif caminho != qual:
        origem = "PATH da maquina"
    else:
        origem = "nenhum (nem embutido, nem PATH)"
    d = {"qual": qual, "origem": origem, "caminho": caminho if origem != "nenhum (nem embutido, nem PATH)" else ""}
    try:
        r = subprocess.run([caminho, "-hide_banner", "-version"], capture_output=True, text=True, timeout=30)
        primeira = (r.stdout or "").splitlines()[0] if r.stdout else ""
        d["versao"] = primeira.split(" Copyright")[0].strip()
    except Exception as e:  # noqa: BLE001
        d["versao"] = ""
        if origem == "nenhum (nem embutido, nem PATH)":
            d["erro"] = str(e)
    return d


def resumo() -> dict:
    """Os dois binarios de uma vez (usado pelo `/api/dispositivos` e pelo estado do servidor)."""
    return {"ffmpeg": onde_vem("ffmpeg"), "ffprobe": onde_vem("ffprobe")}


# ------------------------------------------------------------------ ambiente do pacote (plug & play)
# O instalador grava `ambiente.json` DENTRO do pacote (Supabase, token de ingestao, embarcacao). Ele
# nasce em `ground/ambiente.json`; o app lia so' `ambiente.json` na raiz do repositorio e por isso o
# servidor subia SEM token nem embarcacao — e o anuncio do cadastro ao lado terra falhava em silencio
# ("sem lado terra/token de ingestao"), deixando a camera fora de "Tempo real", "Producao" e da tela
# do cliente (medido 18/11/2026). Aqui o proprio python carrega o arquivo, em qualquer uma das duas
# posicoes, sem sobrepor o que ja' veio do ambiente (bancada e systemd mandam).
AMBIENTE_ARQUIVOS = (("ambiente.json",), ("ground", "ambiente.json"))


def caminhos_do_ambiente() -> list[Path]:
    sobrescrito = (os.environ.get("LECSOR_AMBIENTE_ARQUIVO") or "").strip()
    if sobrescrito:
        # Prova/bancada: o arquivo de ambiente desta execucao e' OUTRO (nunca o do pacote — a prova nao
        # pode herdar o token nem o lado terra da maquina de quem roda).
        return [Path(sobrescrito)]
    raiz = Path(__file__).resolve().parent.parent
    return [raiz.joinpath(*partes) for partes in AMBIENTE_ARQUIVOS]


def gravar_ambiente(chaves: dict, remover=None) -> str:
    """Grava chaves no `ambiente.json` desta instalacao (D8/RN-21: o token de ingestao entra na ATIVACAO).

    Preserva o que ja' estava e escreve no arquivo que existe (cria `ground/ambiente.json` se nenhum
    existir). E' assim que o token provisionado na ativacao sobrevive ao reinicio, sem ninguem editar
    arquivo a mao.
    """
    import json

    caminhos = caminhos_do_ambiente()
    alvo = next((p for p in caminhos if p.exists()), caminhos[-1] if caminhos else None)
    if alvo is None:
        return ""
    dados: dict = {}
    try:
        if alvo.exists():
            lido = json.loads(alvo.read_text(encoding="utf-8"))
            if isinstance(lido, dict):
                dados = lido
    except Exception:  # noqa: BLE001
        dados = {}
    for chave, valor in (chaves or {}).items():
        if str(valor or "").strip():
            dados[chave] = str(valor).strip()
    # F15/RN-65 (dono, 30/12/2026 11:43 — *"token recusado é descartado na hora"*): a remocao tem de
    # apagar a chave do arquivo de verdade (o `if` acima nunca remove) — senao o token recusado volta a
    # ser apresentado no proximo boot.
    for chave in (remover or []):
        dados.pop(str(chave), None)
    alvo.parent.mkdir(parents=True, exist_ok=True)
    alvo.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(alvo)


def embarcacao_da_licenca() -> str:
    """A embarcacao DESTA instalacao, lida da LICENCA (D15/RN-33). `""` quando nao ha' licenca.

    A licenca e' a unica fonte que diz de que barco esta maquina e' (D8/RN-20); o `ambiente.json` do
    pacote NAO diz — ele carrega a embarcacao de quem gerou o instalador. Import tardio para nao criar
    ciclo (`licenca` importa `ferramentas`).
    """
    try:
        import licenca

        return str((licenca.ler() or {}).get("embarcacao_id") or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def token_pode_valer_aqui(emb_do_token: str, emb_da_licenca: str = "") -> tuple[bool, str]:
    """D15/RN-33 (dono, 29/12/2026): *"nao adotar token de outra embarcacao"*.

    Regra com nome proprio (uma so', usada por quem le o ambiente e por quem RETOMA o token): o token de
    ingestao vale quando a embarcacao que o acompanha e' a DESTA instalacao.

      - sem licenca (instalacao antiga, ainda sem chave): nada e' descartado — vale a regra antiga;
      - com licenca: token de OUTRA embarcacao (o que o instalador distribui) e' DESCARTADO;
      - token sem embarcacao declarada tambem e' descartado: nao da' para provar de quem ele e', e a
        chave reemite o certo.

    Devolve `(vale, motivo)`. O motivo NOMEIA as embarcacoes — **nunca** o valor do token.
    """
    minha = (emb_da_licenca or embarcacao_da_licenca()).strip()
    dono = (emb_do_token or "").strip()
    if not minha:
        return True, ""
    if not dono:
        return False, ("o token de ingestao do pacote nao diz de que embarcacao e' e esta instalacao e' da "
                       f"'{minha}' — descartado, retomando pela chave")
    if dono != minha:
        return False, (f"o token em uso e' da embarcacao '{dono}' e a licenca e' da '{minha}' — "
                       "descartado, retomando o token pela chave")
    return True, ""


def descartar_token_de_outra_embarcacao() -> str:
    """Aplica a regra acima ao que esta' no AMBIENTE agora. Devolve o motivo do descarte (`""` se nada).

    Vale para os DOIS caminhos: o token que veio do `ambiente.json` e o que o pacote exportou no env do
    processo (o launcher do app le o arquivo e o filho herda). Descartar aqui e' o que faz o boot retomar
    o token pela chave em vez de seguir com o de outra embarcacao.
    """
    token = (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip()
    if not token:
        return ""
    vale, motivo = token_pode_valer_aqui(os.environ.get("LECSOR_EMBARCACAO", ""))
    if vale:
        return ""
    os.environ.pop("LECSOR_TOKEN_INGESTAO", None)
    os.environ.pop("LECSOR_EMBARCACAO", None)
    return motivo


def carregar_ambiente() -> dict:
    """Le o `ambiente.json` do pacote para o ambiente do processo. Devolve o que FALTOU, para a tela.

    `LECSOR_SEM_AMBIENTE=1` desliga a leitura. Serve para as PROVAS: sem isto, toda prova que sobe um
    servidor proprio herda o lado terra (VPS), o token e o Supabase do `ambiente.json` que esta' no
    repositorio, e passa a falar com a producao em vez de responder em casa — foi medido em 19/11/2026
    (`tests/test-escopos-de-acesso.py` com 17 falhas por isso: as listas vinham vazias, do lado terra).

    D15/RN-33 (29/12/2026): o TOKEN DE INGESTAO do pacote so' vale para a embarcacao dele — quando a
    embarcacao do arquivo (ou do env) nao e' a da licenca DESTA instalacao, ele e' DESCARTADO e o motivo
    volta em `faltando` para a tela nomear o descasamento. O boot entao retoma o token pela chave.
    """
    import json

    faltando: dict = {}
    if os.environ.get("LECSOR_SEM_AMBIENTE", "").strip() == "1":
        return faltando
    for arquivo in caminhos_do_ambiente():
        try:
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        if not isinstance(dados, dict):
            continue
        for chave, valor in dados.items():
            if isinstance(valor, str) and valor.strip() and not os.environ.get(chave, "").strip():
                os.environ[chave] = valor.strip()
    descarte = descartar_token_de_outra_embarcacao()
    # F15/RN-64 (dono, 30/12/2026 11:43 — *"token do pacote/instalador nunca é apresentado como credencial
    # válida: pacote nasce sem token, bordo só usa token retomado pela licença ou emitido para a embarcação
    # dele"*): o token que veio no ARQUIVO (ou herdado do processo que subiu o app) não nasceu da chave
    # NESTA instalação — ele é marcado `pacote` e nunca vale como credencial. Só a retomada/ativação marca
    # `retomado`. O portão do build (D15/RN-35) já impede que o instalador leve token; esta marca protege o
    # caso do arquivo que sobreviveu de uma instalação antiga.
    if (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip() \
            and not (os.environ.get("LECSOR_TOKEN_ORIGEM") or "").strip():
        os.environ["LECSOR_TOKEN_ORIGEM"] = "pacote"
    if descarte:
        faltando["LECSOR_TOKEN_INGESTAO"] = descarte
    for chave in ("LECSOR_TOKEN_INGESTAO", "LECSOR_EMBARCACAO", "LECSOR_LADO_TERRA_API"):
        if not os.environ.get(chave, "").strip() and chave not in faltando:
            faltando[chave] = "ausente"
    return faltando


def meus_enderecos() -> set:
    """Os IPs desta maquina: loopback, os do nome do host e o que a rota de saida usa."""
    import socket

    meus = {"127.0.0.1", "localhost", "::1", "0.0.0.0"}
    try:
        meus.add(socket.gethostbyname(socket.gethostname()))
        meus.update(socket.gethostbyname_ex(socket.gethostname())[2])
    except Exception:  # noqa: BLE001
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)   # nao envia nada: so' descobre a rota
        s.connect(("8.8.8.8", 80))
        meus.add(s.getsockname()[0])
        s.close()
    except Exception:  # noqa: BLE001
        pass
    return meus


def minha_porta() -> int:
    """A porta em que ESTE servidor atende: `LECSOR_PORTA_API`, o argumento (`api.py 8085`), 8765.

    O lado terra sobe por systemd como `python3 ground/api.py 8085` e o pacote do PC de captura pelo
    `LECSOR_PORTA_API` — sao as duas formas em uso, e sem saber a porta nao da' para distinguir "esta
    maquina" de "outra maquina com o mesmo IP" (a prova levanta um lado terra falso em 127.0.0.1).
    """
    try:
        v = os.environ.get("LECSOR_PORTA_API")
        if v:
            return int(v)
    except Exception:  # noqa: BLE001
        pass
    try:
        import sys

        for a in list(getattr(sys, "argv", []))[1:]:
            if str(a).strip().isdigit():
                return int(str(a).strip())
    except Exception:  # noqa: BLE001
        pass
    return 8765


def eh_esta_maquina(url: str) -> bool:
    """O endereco aponta para ESTE servidor? (evita o servidor encaminhar para si mesmo).

    O `ambiente.json` do pacote traz `LECSOR_LADO_TERRA_API`. Numa instalacao cujo papel E' o lado terra
    esse endereco e' o dela propria — e o servidor passou a encaminhar as proprias telas para si, dando
    502 em `/admin/` (medido 18/11/2026, logo depois de ligar a leitura do ambiente no boot).

    Precisa ser IP **e porta** deste servidor: so' o IP nao basta. Numa prova com um lado terra falso em
    `127.0.0.1:<outra porta>` o anuncio seria engolido como "esta maquina" e o cadastro nunca chegaria.
    """
    from urllib.parse import urlparse

    try:
        u = urlparse(url)
        host = (u.hostname or "").strip().lower()
    except Exception:  # noqa: BLE001
        return False
    if not host or host not in {h.lower() for h in meus_enderecos()}:
        return False
    porta = u.port or (443 if (u.scheme or "").lower() == "https" else 80)
    return porta == minha_porta()


if __name__ == "__main__":  # prova rapida na linha de comando
    import json

    print(json.dumps(resumo(), ensure_ascii=False, indent=2))
