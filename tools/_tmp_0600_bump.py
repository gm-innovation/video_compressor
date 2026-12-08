#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.59.0 -> 0.60.0: as rodadas 031 e 032 — o medidor do "no ar", a segunda camera e o selo do HD.

Pedido do dono, 08/12/2026: depois de *"marquei tambem 'USB Video (1)', mas no bordo so' esta' gravando
o radar de oleo"* e *"as imagens do radar estao sendo gravadas no hd, mas no painel admin esta' como
'parado'"*, ele mandou seguir com o pacote do PC de captura ("prossiga").

Mesmo desenho de `_tmp_0590_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape.

    python tools/_tmp_0600_bump.py              # aplica
    python tools/_tmp_0600_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\n"  # o publicar-releases.py esta' em LF (conferido: 0 CRLF em 08/12/2026)
ANTES = "0.59.0"
DEPOIS = "0.60.0"

# ------------------------------------------------------------------------------- a nota (dono, 08/12/2026)
NOTA = """**As rodadas 031 e 032 — o bordo parou de mentir sobre o que esta' gravando.** Desde a 0.59.0 o codigo andou em duas frentes e as duas mexeram no que o PC de captura CONTA e GRAVA. Este e' o pacote para o PC de captura.

**1) 031 — o medidor do "no ar".** O contador do que esta' no ar somava ingestao com `estado='erro'` (medido: 25 erros contados como "no ar", com `terra_url` vazio). Agora `ingestoes_no_ar` conta SO' os estados de fato no ar, nasceu `envios_mortos` (o que falhou e ficou) e a telemetria individual lista so' o AGORA. *Sem medida, a jornada e' "NAO MEDIDA" — nunca "OK".* De quebra: o pacote de terra do Linux voltou a ser construido (o `curl` do nome do asset do mediamtx usava o nome sem o `v` e morria com 404) e os DOIS pacotes de terra (Linux `.tar.gz` e Windows `.zip`) passaram a ir para a release.

**2) 032 — a segunda camera que grava.** O dono marcou a `USB Video (1)` no admin e so' o radar gravava. A medida mostrou que nao era a camera nem a lista (a `hd_cameras` chegou aplicada no bordo): era o INTERRUPTOR. `ligar()`/`desligar()` escreviam o desejo so' da camera de sempre (o arquivo sem sufixo e' do `radar`); as cameras novas tem o desejo proprio e ninguem o escrevia. Agora o interruptor vale para TODAS: cada camera com o seu desejo, o seu pid e o seu laco, o id do radar volta a se chamar `radar`, e desligar nao deixa nenhuma orfa.

**3) 032 — o selo do HD dizia "parado".** O dono viu o radar gravando no HD e o cartao do admin dizendo "parado". Medido: 33 blocos no disco, o ultimo escrito SEGUNDOS antes do retrato. A causa era o campo que faltava: o cartao escolhe o selo por `gravando`, e a linha do disco que o bordo publica no retrato nao levava esse campo. Agora a linha leva a MEDIDA (desejo + laco de pe' + bloco recente, por camera) — e o cartao mostra `gravando`, `desligada` ou "sem bloco" POR CAMERA, ao lado da caixa marcada (o pedido).

**O que a prova mede.** `tests/test-a-verdade-do-no-ar.py` (13 provas), `tests/test-a-segunda-camera-que-grava.py` (16) e `tests/test-o-selo-do-hd-diz-a-verdade.py` (8) — as tres VERMELHAS antes do conserto e verdes depois. A regressao inteira: **TUDO VERDE (117 provas), rc=0**.

**O que NAO muda.** O bordo continua gravando em blocos de 60 s e o acervo segue em `%LOCALAPPDATA%\\\\LECSOR\\\\hd`. Nada do que ja' foi gravado e' movido ou apagado. O sistema NAO usa LLM. Nada de camera/DVR entra no admin: IP e senha de camera IP so' existem no app de captura (o lado terra nunca ve nem o IP nem a senha) — e a aquisicao de video nunca sai por porta publicada, so' por dentro da VPN.

**Fonte:** features Reversa `031-o-medidor-do-no-ar-nao-mente` e `032-a-segunda-camera-que-grava`."""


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
    nota = json.loads('"' + json.dumps(NOTA, ensure_ascii=False)[1:-1] + '"')
    if "\n" not in nota:
        print("FALHA: a nota sairia SEM quebra real")
        raise SystemExit(1)
    _ok = sanidade()
    print(f"CONFERIDO: {DEPOIS} no lugar, nota com {len(nota.splitlines())} linhas" if _ok else "INCOMPLETO")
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
