#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.50.0 -> 0.51.0: A BANDA E O "NINGUEM ACOMPANHANDO" NO HD (a feature 018 — o pedido do dono de
03/12/2026: *"quando estou vendo as gravacoes do HD nao estou tendo a medicao da banda utilizada e tambem
nao esta' seguindo as regras de parar a transmissao quando nao tiver ninguem acompanhando, da masma forma
que as cameras ao vivo"*).

Mesmo desenho de `_tmp_0500_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape
(quem escapa para o arquivo e' o `json.dumps`).

    python tools/_tmp_0510_bump.py              # aplica
    python tools/_tmp_0510_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.50.0"
DEPOIS = "0.51.0"

# ------------------------------------------------------------------------------- a nota (dono, 03/12/2026)
NOTA = """**O trecho do HD passa a medir a banda e a parar sozinho quando ninguem esta' acompanhando.** O dono, 03/12/2026, sobre a 0.50.0 no ar: *"quando estou vendo as gravacoes do HD nao estou tendo a medicao da banda utilizada e tambem nao esta' seguindo as regras de parar a transmissao quando nao tiver ninguem acompanhando, da masma forma que as cameras ao vivo"*. Eram **dois lados do mesmo defeito**: o pedido do trecho do HD nao tinha **presenca** (batimento) e nao tinha **vazao** (banda).

**1) A banda MEDIDA do trecho.** O trecho do HD agora mostra quanta banda esta' consumindo, igual ao ao vivo. A conta e' a mesma dos blocos gravados — `bytes x 8 / segundos` em kbps — sobre o que **CHEGOU** de verdade, nunca sobre o alvo declarado pelo admin: o catalogo passa a publicar `bytes_chegados`, `kbps_medio` e `kbps_agora`, e a tela escreve *"· N kbps agora"* no trecho que esta' chegando (e o `kbps_agora` sobe e desce conforme o arquivo cresce). Medido na prova: um parcial de **1,5 MB em 30 s = 400 kbps** — a tela e a conta batem.

**2) Para sozinho quando ninguem acompanha.** A regra do AO VIVO agora vale igual no HD: a tela de Gravacoes manda o "estou aqui" enquanto esta' aberta; sem batimento por **60 s** (a mesma janela do ao vivo) o pedido e' **cancelado** com o motivo *"voce saiu da tela de Gravacoes por mais de 60 s (ou a tela foi fechada) — o envio do trecho foi cancelado"*. Cobre sair da tela, fechar a aba, fechar o computador e cair a conexao. O pedido **nao e' apagado** — vira `cancelado` com motivo e vai para a **auditoria imutavel** (`trecho_do_hd_sem_batimento`).

**3) O bordo para sem o app de captura mudar uma linha.** O pedido cancelado **sai da flag** que o bordo consulta (`/api/estado-desejado`), porque a flag so' leva o que esta' em `estado='pedido'` — e' assim que o bordo para de enviar **sozinho**. O app de captura segue **congelado** ate' a ida presencial.

**4) O parcial que ja' chegou a terra sai.** A regra do dono vale aqui: *"quando ele desligar o sistema ou sair da tela os arquivos serao apagados"*. O **arquivo** parcial vai embora quando o pedido e' encerrado sem ninguem acompanhando; o **pedido** continua no banco (a trilha e' imutavel).

**5) O que NAO muda.** O **ao vivo** (mesma janela de 60 s, mesmo motivo — a prova o mede como rede de caracterizacao), a fita e o gesto de marcar o trecho, o bordo (congelado), o admin e o streaming.

**6) A prova.** `tests/e2e-a-banda-e-o-ninguem-acompanhando-no-hd.py` sobe o lado terra **de verdade** (servidor, banco e HD proprios) e fala pelo **HTTP do cliente**: o pedido nasce com batimento, o "estou aqui" renova, outro cliente nao bate ponto no pedido alheio (403), o batimento velho cancela o pedido, **o parcial sai**, o cancelado **sai da flag** do bordo e a banda medida bate com a conta. Vermelho na 0.50.0 (**12 falhas**) -> **TUDO VERDE** depois (**19/19**). A regressao vai de 93 para **94 provas**.

**Fonte:** feature Reversa `018-a-banda-e-o-ninguem-acompanhando-no-hd` (o plano `.hermes/plans/2026-12-04-a-banda-e-o-niguem-acompanhando-no-hd.md`, 5 fases P0/P1)."""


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
print("NOTA[:160] =", repr(_m.NOTAS[DEPOIS][:160]))
if not sanidade():
    print("INCOMPLETO")
    sys.exit(1)
