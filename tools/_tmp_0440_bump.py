#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.43.0 -> 0.44.0: os tres ajustes de bordo (a PSI do bloco, o fim da sombra, a janela).

Mesmo desenho do `_tmp_0430_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape
(quem escapa para o arquivo e' o `json.dumps`) — o defeito que a 0.36.0 passou a BARRAR (`nota_esta_legivel`).

    python tools/_tmp_0440_bump.py              # aplica
    python tools/_tmp_0440_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.43.0"
DEPOIS = "0.44.0"

# ------------------------------------------------------------------------------- a nota (dono, 01/12/2026)
NOTA = """**Os tres ajustes que faltavam no app de captura antes de congelar: o bloco volta a gastar o que a qualidade pediu, o disco para de guardar a gravacao em dobro e o console do Windows para de piscar.** O dono, 01/12/2026: *\"nos temos que pensar que nao poderemos ficar atualizando o app de captura, para atualizarmos teremos que ir pessoalmente a cada embarcacao e atualizar via pen drive... temos ainda algo a corrigir no app de captura?\"*.

**1) A PSI do bloco (a revisao do bitrate).** O dono: *\"vamos aproveitar e fazer uma revisao, esta dando uns 100kbps de diferenca pra mais na qualidade selecionada\"*. O bloco TS leva agora a PSI mais barata: `pat_period=1` no muxer do bloco, e `pat_period=1:sdt_period=1` quando o muxer aceita a lista. Medido com o ffmpeg do produto: 907,2 -> 880,1 kbps (-27,1). A RESTRICAO foi medida antes de codar: dentro do `tee` (o estado de fabrica, o rele' do vivo) o `:` separa opcao e nao ha escape para o valor — cabe UM par, e o segundo vira opcao do muxer externo (`Unknown option 'sdt_period'`); por isso o spec do rele' leva so' o `pat_period` (que devolve 27,1 dos 27,6 kbps; a SDT devolve 1,5). O mp4 (acervo desligado) segue sem a opcao: ela e' do muxer mpegts.

**2) O fim da sombra (D-01).** O dono: *\"D-01 tem que manter o mesmo arquivo\"*. O bloco fechado entra no acervo e SAI do disco — o que fica e' UM arquivo, nao a sobra. O produto ja' le o acervo (`blocos()`, `pedaco_do_acervo()`), que guarda o trecho BYTE A BYTE (provado no teste); a sombra existia so' enquanto o produto nao lia. Medido: os mesmos 250.792 B de blocos ocupavam 501.584 B no disco com a sombra e ocupam 250.792 B agora. O anel continua o de sempre (cota do admin ou espaco livre menos reserva), entao nao ha' crescimento sem limite. O caminho `apagar=False` fica para a bancada medir os dois.

**3) A janela preta.** `desktop/servidor.js` sobe mediamtx, a api e o gravador com `spawn`: sem `windowsHide` o Windows abre a janela de console a cada filho e a REABRE a cada reinicio automatico — num PC de bordo, sem ninguem olhando. Os DOIS `spawn` (a subida e o reinicio) agora escondem a janela.

**Provas:** `tests/test-acervo-continuo-no-bordo.py` (as duas formas do comando, o mp4 intocado, o bloco fechado fora do disco, a sombra por parametro e o pedaco byte a byte) e `tests/test-app-sobe-o-servidor-local.py` (os dois `spawn` escondem a janela, com o `subir()` de verdade), mais a suite completa — que agora tem o teste do app de captura DENTRO da lista (86 -> 87 provas): prova fora da lista apodrece em silencio.

**Fonte:** feature Reversa `011-os-tres-ajustes-de-bordo`."""


def ler(p: pathlib.Path) -> str:
    """Le' SEM traduzir fim de linha (CRLF tem de sobreviver)."""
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
