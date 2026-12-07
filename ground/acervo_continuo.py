# -*- coding: utf-8 -*-
"""O acervo continuo — UM arquivo que cresce (F2 da feature 010, 01/12/2026).

O dono decidiu (D-01, 01/12/2026): "D-01 tem que manter o mesmo arquivo". O bloco
do ffmpeg continua sendo a unidade de COMPRESSAO; o que muda e' o ARMAZENAMENTO —
o app ANEXA cada bloco fechado a este arquivo e apaga o bloco.

O relogio entre os blocos TEM de continuar. Medido na F1 (`probe0200-continuo.py`):
os dois blocos com o relogio comecando em zero (o `cat` cru) dao um arquivo de
20 s de duracao com o tempo voltando no meio; com o relogio continuo
(`-output_ts_offset`), 40 s e monotono, as duas resolucoes no mesmo arquivo e o
decodificador inteiro sem erro. Por isso o gravador nao pode mais usar
`-reset_timestamps 1` e o proximo processo le daqui o offset do relogio.

Layout por camera (a pasta do acervo ja existe — `gravacao_continua.diretorio()`):

    <acervo>/<camera>/acervo.ts     o arquivo unico (cresce)
    <acervo>/<camera>/acervo.idx    "inicio_iso<TAB>offset<TAB>bytes<TAB>segundos" por trecho
    <acervo>/<camera>/estado.json   {"offset_ts": "<segundos>"} p/ o proximo `-output_ts_offset`

O indice e' um TSV append-only: `ler_indice()` devolve os trechos na ordem, e
`recortar()` (o anel) remove os trechos da FRENTE quando o espaco aperta.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import re
import shutil
import os as _os, sys as _sys  # noqa: E402  (a pasta do ground no caminho — ver ground/sem_janela.py)
if _os.path.dirname(_os.path.abspath(__file__)) not in _sys.path:
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import sem_janela  # noqa: E402  (nenhuma janela de console no Windows; ver ground/sem_janela.py)

# o que sai do nome da camera vira pasta (nada de `:`/`\` nem acento)
_NAO_SEGURO = re.compile(r"[^A-Za-z0-9._-]+")


def _slug(camera: str) -> str:
    nome = _NAO_SEGURO.sub("-", (camera or "").strip()).strip("-._")
    return nome or "radar"


def pasta(acervo, camera: str) -> pathlib.Path:
    """A pasta da camera dentro do acervo (a mesma raiz que o gravador ja usa)."""
    return pathlib.Path(acervo) / _slug(camera)


def caminho(acervo, camera: str) -> pathlib.Path:
    """O ARQUIVO unico desta camera (o que cresce)."""
    return pasta(acervo, camera) / "acervo.ts"


def caminho_indice(acervo, camera: str) -> pathlib.Path:
    return pasta(acervo, camera) / "acervo.idx"


def caminho_estado(acervo, camera: str) -> pathlib.Path:
    return pasta(acervo, camera) / "estado.json"


# --------------------------------------------------------------------------- o estado do relogio
def offset_ts(acervo, camera: str) -> str:
    """O `-output_ts_offset` para o ffmpeg que vai subir (0 no primeiro; depois, onde o arquivo parou).

    E' o que faz o bloco novo se integrar ao arquivo com o tempo CONTINUANDO, em vez de
    voltar ao zero (a prova vermelha da F1).
    """
    try:
        d = json.loads(caminho_estado(acervo, camera).read_text(encoding="utf-8"))
        v = float(d.get("offset_ts") or 0.0)
    except Exception:
        v = 0.0
    return ("%.3f" % max(0.0, v))


def marcar_offset(acervo, camera: str, segundos: float, ultimo_bloco: str = "") -> None:
    """Guarda onde o relogio do arquivo parou (o proximo processo continua daqui) e qual bloco ja' entrou."""
    p = caminho_estado(acervo, camera)
    p.parent.mkdir(parents=True, exist_ok=True)
    atual = {}
    try:
        atual = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        atual = {}
    atual["offset_ts"] = float(segundos)
    if ultimo_bloco:
        atual["ultimo_bloco"] = ultimo_bloco
    p.write_text(json.dumps(atual, ensure_ascii=False), encoding="utf-8")


def ultimo_bloco(acervo, camera: str) -> str:
    """O nome do ultimo bloco que entrou no acervo (para nao anexar o mesmo duas vezes)."""
    try:
        return str(json.loads(caminho_estado(acervo, camera).read_text(encoding="utf-8")).get("ultimo_bloco") or "")
    except Exception:
        return ""


def ja_entrou(acervo, camera: str, nome: str) -> bool:
    """O bloco `nome` ja' esta' dentro do acervo? (o appender nao pode anexar duas vezes)."""
    nome = pathlib.Path(nome).name
    if ultimo_bloco(acervo, camera) == nome:
        return True
    return any(pathlib.Path(str(it.get("bloco") or "")).name == nome for it in ler_indice(acervo, camera))


# --------------------------------------------------------------------------- o indice
def ler_indice(acervo, camera: str) -> list[dict]:
    """Os trechos que o arquivo tem, do mais antigo ao mais novo."""
    p = caminho_indice(acervo, camera)
    if not p.exists():
        return []
    itens = []
    for linha in p.read_text(encoding="utf-8").splitlines():
        c = linha.split("\t")
        if len(c) < 4:
            continue
        try:
            itens.append({"inicio": c[0], "offset": int(c[1]), "bytes": int(c[2]),
                          "segundos": float(c[3]), "bloco": (c[4] if len(c) > 4 else "")})
        except ValueError:
            continue
    return itens


def _gravar_indice(acervo, camera: str, itens: list[dict]) -> None:
    p = caminho_indice(acervo, camera)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".idx.novo")
    with tmp.open("w", encoding="utf-8") as f:
        for it in itens:
            f.write("%s\t%d\t%d\t%.3f\t%s\n"
                    % (it["inicio"], it["offset"], it["bytes"], it["segundos"], it.get("bloco") or ""))
    os.replace(tmp, p)


def duracao_segundos(caminho_bloco) -> float:
    """A duracao real de um bloco (pelo ffprobe), 0.0 se nao der para medir."""
    ffprobe = (os.environ.get("LECSOR_FFPROBE") or "ffprobe")
    import subprocess
    try:
        r = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration",
                            "-of", "default=nw=1:nk=1", str(caminho_bloco)],
                           capture_output=True, text=True, timeout=30)
        return max(0.0, float((r.stdout or "0").strip().splitlines()[0]))
    except Exception:
        return 0.0


def anexar(acervo, camera: str, bloco, inicio: str, segundos: float | None = None,
           apagar: bool = True) -> dict:
    """ANEXA um bloco fechado ao arquivo unico. Devolve o trecho gravado.

    `inicio` e' o instante do bloco (ISO). `segundos` sai do ffprobe quando nao vem —
    e' o que o proximo `-output_ts_offset` avanca. `apagar=True` (o padrao da D-01: o bloco vira o
    arquivo) remove o bloco depois de anexar; `apagar=False` deixa o bloco no disco (a prova em
    bancada e a sombra, em que o produto da 0.42.0 continua lendo os blocos).
    """
    bloco = pathlib.Path(bloco)
    if segundos is None:
        segundos = duracao_segundos(bloco)
    destino = caminho(acervo, camera)
    destino.parent.mkdir(parents=True, exist_ok=True)
    itens = ler_indice(acervo, camera)
    offset = itens[-1]["offset"] + itens[-1]["bytes"] if itens else 0
    # o que ja' esta' no arquivo tem de bater com o indice (se nao, alguem mexeu por fora)
    try:
        no_arquivo = destino.stat().st_size
    except OSError:
        no_arquivo = 0
    if no_arquivo != offset:
        if not itens and no_arquivo == 0:
            pass
        else:
            raise ValueError("acervo fora de sincronia com o indice: arquivo=%d indice=%d"
                             % (no_arquivo, offset))
    with destino.open("ab") as f, bloco.open("rb") as g:
        shutil.copyfileobj(g, f, 1 << 20)
    escrito = destino.stat().st_size - offset
    item = {"inicio": inicio, "offset": offset, "bytes": escrito, "segundos": float(segundos or 0.0),
            "bloco": bloco.name}
    itens.append(item)
    _gravar_indice(acervo, camera, itens)
    marcar_offset(acervo, camera, _ultimo_ts(itens), ultimo_bloco=bloco.name)
    if apagar:
        try:
            bloco.unlink()
        except OSError:
            pass
    return item


def _ultimo_ts(itens: list[dict]) -> float:
    """O relogio de saida do arquivo (a soma das duracoes) — o ponto de partida do proximo processo."""
    return sum(float(i.get("segundos") or 0.0) for i in itens)


def _com_fuso(v) -> dt.datetime:
    """ISO com ou sem fuso como datetime NO FUSO LOCAL — o eixo do tempo e' UM so' (0.59.0).

    O nome do bloco passou a carregar o fuso (o erro de 3h do dono, 07/12/2026); o indice do acervo
    tem trechos de antes e de depois. Ler os dois lados com o MESMO eixo evita comparar naive com aware.
    """
    t = dt.datetime.fromisoformat(str(v))
    return t if t.tzinfo else t.astimezone()


def achar(acervo, camera: str, quando: str) -> dict | None:
    """O trecho que contem o instante ISO pedido (o que a fita/linha do tempo pergunta)."""
    try:
        alvo = _com_fuso(quando)
    except Exception:
        return None
    itens = ler_indice(acervo, camera)
    for i, it in enumerate(itens):
        try:
            ini = _com_fuso(it["inicio"])
        except Exception:
            continue
        fim = ini + dt.timedelta(seconds=float(it.get("segundos") or 0.0))
        if i + 1 < len(itens):
            try:
                fim = _com_fuso(itens[i + 1]["inicio"])
            except Exception:
                pass
        if ini <= alvo < fim:
            return it
    return None


def recortar(acervo, camera: str, manter_bytes: int) -> dict:
    """O ANEL: o que passa de `manter_bytes` sai pela FRENTE do arquivo (D-01: e' um so').

    Quando o pedaco morto ja' e' metade do arquivo, o arquivo e' reescrito com o que
    sobrou e o indice e' rebaseado (medido na F1: 1 h de reescrita = 8,19 s / 10 GB de IO;
    por isso a compactacao so' acontece quando vale a pena — abaixo disso, basta soltar
    os trechos do indice, sem tocar nos bytes).
    """
    itens = ler_indice(acervo, camera)
    if not itens:
        return {"ok": True, "soltos": 0, "compactou": False}
    manter_bytes = max(0, int(manter_bytes))
    total = sum(int(i["bytes"]) for i in itens)
    if total <= manter_bytes:
        return {"ok": True, "soltos": 0, "compactou": False}
    # quais ficam (do fim para o comeco, ate' caber)
    ficam, soma = [], 0
    for it in reversed(itens):
        if soma + int(it["bytes"]) > manter_bytes and ficam:
            break
        ficam.insert(0, it)
        soma += int(it["bytes"])
    soltos = itens[: len(itens) - len(ficam)]
    if not soltos:
        return {"ok": True, "soltos": 0, "compactou": False}
    morto = total - soma
    destino = caminho(acervo, camera)
    compactou = False
    # SO' reescreve quando o morto ja' e' metade do arquivo (ou o arquivo inteiro e' morto)
    if morto * 2 >= total or soma == 0:
        tmp = destino.with_suffix(".ts.novo")
        base = int(ficam[0]["offset"]) if ficam else 0
        with destino.open("rb") as g, tmp.open("wb") as f:
            g.seek(base)
            shutil.copyfileobj(g, f, 1 << 20)
        os.replace(tmp, destino)
        itens = []
        for it in ficam:
            novo = dict(it)
            novo["offset"] = int(it["offset"]) - base
            itens.append(novo)
        compactou = True
    else:
        itens = ficam
    _gravar_indice(acervo, camera, itens)
    if compactou:
        marcar_offset(acervo, camera, _ultimo_ts(itens))
    return {"ok": True, "soltos": len(soltos), "compactou": compactou,
            "bytes_soltos": morto, "bytes_ficaram": soma}


def resumo(acervo, camera: str) -> dict:
    """O estado do acervo desta camera (o que a tela do admin mostra)."""
    itens = ler_indice(acervo, camera)
    destino = caminho(acervo, camera)
    try:
        no_disco = destino.stat().st_size
    except OSError:
        no_disco = 0
    return {"camera": camera, "arquivo": str(destino), "existe": destino.exists(),
            "trechos": len(itens), "bytes": no_disco,
            "bytes_vivos": sum(int(i["bytes"]) for i in itens),
            "inicio": itens[0]["inicio"] if itens else "",
            "ultimo": itens[-1]["inicio"] if itens else "",
            "segundos": _ultimo_ts(itens)}
