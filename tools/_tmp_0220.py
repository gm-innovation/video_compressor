#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.21.0 -> 0.22.0: nota de release, lista de versoes publicadas e desktop/package.json.

Nada aqui e' "mecanico": o script confere cada ancoragem e ABORTA se achar diferente do esperado
(arquivo CRLF — trocar `\n` por `\r\n` quebra a contagem de ocorrencia).
"""
from __future__ import annotations

import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"

# ---------------------------------------------------------------- a nota (texto do dono)
NOTA = (
    "**O tipo da câmera volta a aparecer na tela, a tela para de piscar e a varredura vira um botão.**\\n\\n"
    "Pedido do dono (26/11/2026): \\\"eu aplico novo tipo à câmera, mas não está persistindo\\\" · "
    "\\\"quando a página atualiza, parece que remonta toda a página, isso é horrível, eu estou fazendo algo "
    "e do nada a página 'pisca' e eu perco o que estou fazendo\\\" · \\\"nesta tela preciso também de um botão "
    "para refazer varredura ... o app de captura precisa refazer a varredura das câmeras, mas apenas inclui "
    "as que não estão aparecendo, não remonta tudo pra não perder as configurações já feitas\\\".\\n\\n"
    "**1. O tipo nunca deixou de ser gravado — quem mentia era a LEITURA.** A gravação sempre esteve certa; "
    "a rota que monta a árvore do painel (`/api/empresas`) lia as câmeras SEM a coluna `tipo`, e o cartão "
    "caía no palpite pelo nome — por isso a câmera que o admin marcava como radar voltava a \\\"câmera comum\\\" "
    "ao repintar. O `SELECT` do painel passou a trazer o `tipo` e o cartão mostra exatamente o que foi escolhido. "
    "A varredura do bordo continua podendo PROPÔR o nome, mas o tipo definido pelo admin nunca é sobrescrito.\\n\\n"
    "**2. A tela para de piscar.** A ação do usuário (aplicar tipo, aplicar qualidade, salvar nome, "
    "ativar/desativar, desligar, remover) passou a refazer SÓ o cartão afetado — os outros cartões e o "
    "resto da tela continuam sendo os mesmos elementos. E o auto-refresh de 15 s não repinta mais a tela de "
    "trabalho: quando chega novidade, ele avisa (\\\"há mudança nova — clique em Atualizar\\\"); o botão "
    "\\\"Atualizar\\\" continua sendo o único jeito de repintar de propósito. Campos que mudam sozinhos (uso da "
    "licença, hora da última varredura) saíram da impressão digital que decide se \\\"mudou\\\".\\n\\n"
    "**3. A varredura vira botão.** O cartão da embarcação ganhou \\\"refazer varredura\\\": só entram as "
    "câmeras que ainda não aparecem; nada já configurado é mexido (o nome, o tipo e a qualidade ficam). "
    "O pedido viaja como configuração publicada (chave `varrer`, da embarcação) — o lado terra continua "
    "NUNCA abrindo conexão para o bordo: o bordo olha a configuração, roda a varredura e confirma. Cada "
    "pedido é uma versão nova, para o bordo não confundir pedido velho com novo, e o cartão mostra a hora "
    "do pedido esperando o bordo.\\n\\n"
    "**4. O que não muda:** a varredura automática continua com o intervalo dela (o botão é um pedido "
    "EXTRA), a câmera que sumiu NÃO é apagada (some da lista, o cadastro fica), o histórico de quem pediu "
    "o quê fica registrado, e o lado terra segue sem saber IP nem senha de câmera.\\n\\n"
    "Provas: `tests/test-tipo-lido-do-banco.py` (**novo** — o tipo aplicado pelo admin volta IGUAL na área "
    "única, vale para radar/FLIR, um tipo fora da lista é recusado, e `/api/cameras` e `/api/empresas` "
    "concordam), `tests/test-varredura-a-pedido.py` (**novo** — o pedido é da embarcação, cada pedido é uma "
    "versão nova, a câmera que já existia mantém nome/tipo/alvo, a que sumiu não é apagada e pedir de novo "
    "não duplica), `tests/test-tela-sem-piscar-e-varredura.py` (**novo** — navegador de verdade: o cartão é "
    "marcado no DOM, a ação e o timer de 15 s NÃO trocam os outros cartões, e o botão publica o pedido), "
    "mais `tests/e2e-admin-unificado.py`, `tools/regressao-0130.py` e "
    "`python -m unittest discover -s tests -p \\\"test_*.py\\\"`."
)

# ---------------------------------------------------------------- publicar-releases.py
def ler(p: pathlib.Path) -> str:
    """Le' SEM traduzir fim de linha (CRLF tem de sobreviver)."""
    with open(p, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def gravar(p: pathlib.Path, texto: str) -> None:
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(texto)


# Modo conferencia (re-executavel, exit 0): prova que o bump ESTA' no lugar, SEM mexer em nada.
# `python tools/_tmp_0220.py --verificar`
if "--verificar" in sys.argv:
    _ok = True
    _s = ler(RAIZ / "tools" / "publicar-releases.py")
    for _precisa in ('"0.22.0": "**O tipo da câmera', 'VERSOES_PUBLICADAS = ("0.22.0", "0.21.0"'):
        if _precisa not in _s:
            print("FALTA: " + _precisa[:46])
            _ok = False
    if '"version": "0.22.0"' not in ler(RAIZ / "desktop" / "package.json"):
        print("FALTA: desktop/package.json em 0.22.0")
        _ok = False
    print("CONFERIDO: 0.22.0 no lugar" if _ok else "INCOMPLETO")
    raise SystemExit(0 if _ok else 1)


arq = RAIZ / "tools" / "publicar-releases.py"
src = ler(arq)
orig = src

# IDEMPOTENTE DE PROPOSITO: o script tem de poder ser rodado DE NOVO (mesmo comando) sem estragar
# nada — e' o que permite reconferir depois. Ele so' falha se o estado final ficar ERRADO.
anc = "NOTAS = {" + NL
if src.count(anc) != 1:
    print(f"ABORTA: ancora `NOTAS = {{` esperava 1, achei {src.count(anc)}")
    sys.exit(2)
if '"0.22.0": ' in src:
    print("ja' estava: a nota 0.22.0")
else:
    src = src.replace(anc, anc + f'    "0.22.0": "{NOTA}",{NL}', 1)

anc2 = 'VERSOES_PUBLICADAS = ("0.21.0"'
if 'VERSOES_PUBLICADAS = ("0.22.0"' in src:
    print("ja' estava: VERSOES_PUBLICADAS com 0.22.0")
elif src.count(anc2) == 1:
    src = src.replace(anc2, 'VERSOES_PUBLICADAS = ("0.22.0", "0.21.0"', 1)
else:
    print(f"ABORTA: ancora VERSOES_PUBLICADAS esperava 1, achei {src.count(anc2)}")
    sys.exit(2)

if src != orig:
    arq.write_text(src, encoding="utf-8", newline="")
    print("OK publicar-releases.py: nota 0.22.0 + VERSOES_PUBLICADAS")
else:
    print("OK publicar-releases.py: ja' estava")

# ---------------------------------------------------------------- desktop/package.json
pkg = RAIZ / "desktop" / "package.json"
txt = pkg.read_text(encoding="utf-8")
if '"version": "0.22.0"' in txt:
    print("OK desktop/package.json: ja' estava 0.22.0")
else:
    alvo_ver = '"version": "0.21.0"'
    if txt.count(alvo_ver) != 1:
        print("ABORTA: version 0.21.0 esperava 1, achei %d" % txt.count(alvo_ver))
        sys.exit(2)
    txt = txt.replace('"version": "0.21.0"', '"version": "0.22.0"', 1)
    pkg.write_text(txt, encoding="utf-8", newline="")
    print("OK desktop/package.json: 0.22.0")

# ---------------------------------------------------------------- sanidade
import ast  # noqa: E402

ast.parse(arq.read_text(encoding="utf-8"))
import json  # noqa: E402

json.loads(pkg.read_text(encoding="utf-8"))
print("OK ast.parse + json.loads")
