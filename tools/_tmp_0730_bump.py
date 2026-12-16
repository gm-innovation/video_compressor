#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.72.0 -> 0.73.0: REEN (o `ligar` acha o seletor vivo depois da reenumeracao) e IDLO
(a divergencia de ID para de ser laco).

    python tools/_tmp_0730_bump.py              # aplica
    python tools/_tmp_0730_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"
if b"\r\n" in (RAIZ / "tools" / "publicar-releases.py").read_bytes():
    NL = "\r\n"  # o publicar-releases.py esta' em CRLF nesta maquina (medido 15/12/2026)
ANTES = "0.72.0"
DEPOIS = "0.73.0"

NOTA = """**O `ligar` acha o seletor VIVO depois de a placa reenumerar, e a divergencia de ID para de ser laco.** Este pacote leva ao **PC de captura** (o `.exe`) e ao **lado terra** (os `.tar.gz` e o `.zip`) as duas correcoes aprovadas do relatorio do Muse (16/12/2026).

**REEN — a placa USB reenumera e o `ligar` abria o seletor MORTO (`ground/ingestao.py`).** Quando o Windows religa a placa de captura, o sufixo da instancia muda (`&0` vira `&1`) e o ULTIMO envio guarda o seletor VELHO. Medido no bordo em 16/12/2026: a varredura atualizou o cadastro da Cam2 para `&1` e o `ligar` continuou abrindo `&0` — o ffmpeg morria em laco com `Error opening input files: I/O error`. Agora o `ligar` confere o seletor herdado contra a lista da maquina e, se ele morreu e o cadastro aponta outro, quem manda e' o CADASTRO. Quem PROVA a existencia e' o SELETOR (`@device_pnp_...`, unico por dispositivo — o `Alternative name` do dshow), nunca o nome amigavel: duas placas iguais aparecem com o mesmo nome ("USB Video Device") e o nome da outra faria o seletor morto parecer vivo. A lista sai de um **cache curto de 15 s** (`_dispositivos_agora`), porque `listar_dispositivos` roda um ffmpeg com 60 s de timeout DENTRO da API local. Sem medicao (ffmpeg fora do PATH) ninguem troca o dispositivo no escuro.

**IDLO — ID que o lado terra pede e nao existe no bordo virava laco (`ground/agente_de_ordens.py` + `ground/ingestao.py`).** Medido no bordo em 16/12/2026: o terra pedia `cam-01`, `cam-02` e `cam-device-pnp-usb-vid-0408-...`, que nao existem no cadastro desta maquina, e o agente chamava a API local e escrevia `NAO consegui ligar a camera ... (camera nao encontrada)` a cada ~4 s (11:28 a 12:04). Agora a divergencia e' **declarada UMA vez por versao do desejo**, com **TTL de 600 s** (reconfere sozinho quando a versao muda ou quando o prazo vence — sem depender de reiniciar o bordo), **provada por CODIGO estruturado** — o `ligar_camera` passou a devolver `codigo: "camera_nao_encontrada"` em vez de so' a frase — e **sobe no estado contado ao terra** (`divergencia: true` na acao e no estado). Falha TRANSITORIA (API local fora do ar) continua sendo tentada todo ciclo: nao se engole falha de rede como divergencia de cadastro.

**O que a prova mede.** `tests/test-bug-reen-ligar-camera-apos-reenumeracao.py` (11 pontos: `&0` morto -> abre o `&1` do cadastro; cadastro igual ao herdado nao paga a listagem; cadastro ausente e ffmpeg fora do PATH nao trocam no escuro; cache de 15 s) e `tests/test-bug-idlo-divergencia-de-id-sem-laco.py` (11 pontos: 4 ciclos = 1 chamada; versao nova tenta de novo; TTL vencido reconfere; a prova e' o codigo, nao a frase; falha transitoria nao vira divergencia). Os dois rodaram VERMELHOS antes do fix e VERDES depois; o `tests/test-bug-pcap-a-placa-de-captura-dorme.py` segue verde.

**O que NAO muda (declarado).** O **SENS** (gravador/vivo preto ou congelado nao detectados) esta **apenas DESENHADO**: o `CHG-001` (lateral do quadro ruim POR CAMERA, com leitor e limpeza) existe no repositorio mas **NAO foi aplicado** — o Muse exigiu o `CHG-002` completo com numeros antes de qualquer codigo, e o desenho com os numeros ja' esta no `bug.md`/`plan.html`. Segue **fora**: o rele fisico de power-cycle do VBUS (depende de aprovacao de compra e de codigo) e o alinhamento dos IDs das duas pontas (o `divergencia` sobe ao terra, mas nenhuma mudanca do lado terra esta neste pacote — tarefa sem dono). Nada em `desktop/`, `entrada/` ou `portal/` (legado descontinuado) e nenhum LLM no sistema. O pacote anterior (**0.72.0**) continua publicado na lista de releases — e' o pacote de volta se algo aparecer em campo.

**O aceite de campo (closure `production-service`).** Instalar no bordo e provar: (1) depois de uma reenumeracao da placa, o `ligar` abre o seletor do CADASTRO e a path fica `ready` com imagem (`YAVG` normal), sem editar banco na mao; (2) com um ID inexistente no pedido do terra, o log declara a divergencia UMA vez e o estado ao terra leva `divergencia: true`, sem laco.

**Fonte:** bugs `BUG-20261216-REEN-ligar-camera-reusa-fonte-velha` e `BUG-20261216-IDLO-laco-de-ids-inexistentes-terra-bordo` (Reversa)."""


def ler(p: pathlib.Path) -> str:
    with open(p, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def escrever(p: pathlib.Path, texto: str) -> None:
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(texto)


def sanidade() -> bool:
    ok = True
    s = ler(RAIZ / "tools" / "publicar-releases.py")
    if f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"' not in s:
        print(f"FALTA: VERSOES_PUBLICADAS com {DEPOIS}")
        ok = False
    if f'"{DEPOIS}": "' not in s:
        print(f"FALTA: a nota {DEPOIS} em publicar-releases.py")
        ok = False
    if f'"version": "{DEPOIS}"' not in ler(RAIZ / "desktop" / "package.json"):
        print(f"FALTA: desktop/package.json em {DEPOIS}")
        ok = False
    if (RAIZ / "VERSION").read_text(encoding="utf-8").strip() != DEPOIS:
        print(f"FALTA: VERSION com {DEPOIS}")
        ok = False
    return ok


if "--verificar" in sys.argv:
    _ok = sanidade()
    print(f"CONFERIDO: {DEPOIS} no lugar" if _ok else "INCOMPLETO")
    raise SystemExit(0 if _ok else 1)

arq = RAIZ / "tools" / "publicar-releases.py"
src = ler(arq)
orig = src
escapada = json.dumps(NOTA, ensure_ascii=False)[1:-1]

anc = "NOTAS = {" + NL
if src.count(anc) != 1:
    print(f"ABORTA: ancora `NOTAS = {{` esperava 1, achei {src.count(anc)}")
    sys.exit(2)
if f'"{DEPOIS}": ' in src:
    print(f"ja' estava: a nota {DEPOIS}")
else:
    src = src.replace(anc, anc + f'    "{DEPOIS}": "{escapada}",{NL}', 1)

anc2 = f'VERSOES_PUBLICADAS = ("{ANTES}"'
if f'VERSOES_PUBLICADAS = ("{DEPOIS}"' in src:
    print(f"ja' estava: VERSOES_PUBLICADAS com {DEPOIS}")
elif src.count(anc2) == 1:
    src = src.replace(anc2, f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"', 1)
else:
    print(f"ABORTA: ancora VERSOES_PUBLICADAS esperava 1, achei {src.count(anc2)}")
    sys.exit(2)

if src != orig:
    escrever(arq, src)
    print(f"OK publicar-releases.py: nota {DEPOIS} + VERSOES_PUBLICADAS")
else:
    print("OK publicar-releases.py: ja' estava")

pkg = RAIZ / "desktop" / "package.json"
txt = pkg.read_text(encoding="utf-8")
if f'"version": "{DEPOIS}"' in txt:
    print(f"OK desktop/package.json: ja' estava {DEPOIS}")
else:
    alvo_ver = f'"version": "{ANTES}"'
    if txt.count(alvo_ver) != 1:
        print(f"ABORTA: version {ANTES} esperava 1, achei {txt.count(alvo_ver)}")
        sys.exit(2)
    escrever(pkg, txt.replace(alvo_ver, f'"version": "{DEPOIS}"', 1))
    print(f"OK desktop/package.json: {DEPOIS}")

ver = RAIZ / "VERSION"
if ver.exists() and ver.read_text(encoding="utf-8").strip() == DEPOIS:
    print(f"OK VERSION: ja' estava {DEPOIS}")
else:
    escrever(ver, DEPOIS + "\n")
    print(f"OK VERSION: {DEPOIS}")

import ast  # noqa: E402

ast.parse(arq.read_text(encoding="utf-8"))
json.loads(pkg.read_text(encoding="utf-8"))
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("pr_", arq)
_m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_m)
if "\n" not in _m.NOTAS.get(DEPOIS, ""):
    print("ABORTA: a nota publicada nao tem quebra real")
    sys.exit(1)
print(f"OK ast.parse + json.loads + nota com {len(_m.NOTAS[DEPOIS].splitlines())} linhas")
if not sanidade():
    print("INCOMPLETO")
    sys.exit(1)
