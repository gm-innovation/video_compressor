#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.24.0 -> 0.25.0: nota de release, lista de versoes publicadas e desktop/package.json.

Nada aqui e' "mecanico": o script confere cada ancoragem e ABORTA se achar diferente do esperado.

    python tools/_tmp_0250_bump.py              # aplica
    python tools/_tmp_0250_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.24.0"
DEPOIS = "0.25.0"

# ---------------------------------------------------------------- a nota (pedido do dono, 26/11/2026)
NOTA = (
    "**O painel do app de captura fica do tamanho do admin, diz o que NAO conseguiu medir e um pedido de "
    "trecho que o barco nao responde para de parecer travado.**\\n\\n"
    "Pedido do dono (26/11/2026): \\\"o dashboard do app de captura nao esta' com o layout padrao como o do "
    "admin ... nao esta' exibindo as informacoes de cpu, memoria e rede ... o app precisa sempre ligar "
    "automaticamente junto com o computador\\\" · \\\"esse 'chegando...' parece que esta' travado\\\". "
    "Decisoes dele: **P1** o pedido fecha sozinho em 10 min · **P2** largura total · **P3** autostart sempre "
    "ligado, sem opcao de desligar · **P4** apagar agora o pedido preso e os dados de teste da VPS, "
    "mantendo os 4 usuarios.\\n\\n"
    "**1. O \\\"chegando...\\\" travado (P1).** O pedido de um trecho do HD ficava `pedido` para SEMPRE "
    "quando nao havia bordo no ar, e a tela so' sabia escrever \\\"chegando...\\\". Agora o pedido TEM prazo "
    "(`LECSOR_MINUTOS_SEM_RESPOSTA_HD`, padrao **10 min**): vencido, ele vira `sem_resposta` **com o motivo "
    "escrito**, sai da fila do bordo e a tela mostra a **idade** (\\\"ha' X min\\\") com o botao voltando a "
    "**pedir** — e a tela de Gravacoes se atualiza sozinha a cada 15 s enquanto ha' pedido vivo. NADA e' "
    "apagado: o pedido fica no historico e a virada entra na **auditoria** "
    "(`trecho_do_hd_sem_resposta`). Repetir o pedido do mesmo bloco tambem nao cria pedido duplicado para o "
    "bordo.\\n\\n"
    "**2. O painel do bordo e' do tamanho da tela (P2).** A carta do app de captura era "
    "`min(880px, 96vw)` centralizada; virou **largura total**, como o dashboard do admin. CPU, memoria, "
    "disco e rede (as quatro curvas e a ficha) seguem ali — e quando a maquina nao conseguiu medir, a tela "
    "escreve \\\"**nao medido — <motivo medido>**\\\" em vez de um traco mudo, e a curva vazia diz **por que** "
    "esta' vazia (`/api/bordo/serie` devolve o `motivo` e o painel mostra o numero de agora no lugar do "
    "\\\"—\\\").\\n\\n"
    "**3. O app SEMPRE sobe com o Windows (P3).** Quem sabe o estado real e' o proprio app: ele registra e "
    "MEDE pelo Windows (`setLoginItemSettings`/`getLoginItemSettings`), reafirma o registro a cada abertura "
    "e, se o registro nao pegar, cria o atalho `LECSOR - app de captura.lnk` na pasta Inicializacao. Nao ha' "
    "mais caixa para desmarcar (o item de menu so' MOSTRA). O painel le isso por "
    "`LECSOR_ABRE_COM_WINDOWS`: sem o sinal, a linha diz \\\"**sem medida**\\\" — nunca um \\\"sim\\\" de "
    "enfeite.\\n\\n"
    "**4. A limpeza de agora (P4).** `tools/limpar-dados-de-teste.py` apaga **somente** o que tem prefixo "
    "`teste-` (o `hd_catalogo` que o dono viu como \\\"esse bloco\\\", a gravacao de terra, a transmissao de "
    "teste, o pedido preso `8b8e2c59ea7a70b5`) e **mantem** empresas, embarcacoes, cameras e os **4 "
    "usuarios** dos 4 tipos de cliente. Modo seco por padrao; com `--confirmar` apaga e grava UMA linha na "
    "auditoria (`dados_de_teste_apagados`).\\n\\n"
    "Provas: `tests/test-pedido-do-hd-sem-resposta.py` (**novo** — servidor de verdade: o pedido nasce com "
    "idade, repetir nao duplica, o vencido vira `sem_resposta` com motivo, nada e' apagado e o mesmo trecho "
    "pode ser pedido de novo) e, na tela, a secao nova de "
    "`tests/e2e-pagina-unica-de-gravacoes.py` (o pedido vencido aparece como \\\"o bordo nao respondeu\\\" com "
    "botao de pedir) e de `tests/e2e-dashboard-de-verdade-e-card-compacto.py` (o painel do bordo ocupa a "
    "largura toda, mostra \\\"Abre junto com o Windows\\\" e diz \\\"sem medida\\\" quando nao ha' sinal), mais "
    "`tools/regressao-0130.py` e `python -m unittest discover -s tests -p \\\"test_*.py\\\"`."
)


def ler(p: pathlib.Path) -> str:
    """Le' SEM traduzir fim de linha (CRLF tem de sobreviver)."""
    with open(p, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def sanidade() -> bool:
    _ok = True
    _s = ler(RAIZ / "tools" / "publicar-releases.py")
    for _precisa in (f'"version": "{DEPOIS}"',
                     f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"'):
        if _precisa in _s:
            continue
    if f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"' not in _s:
        print(f"FALTA: VERSOES_PUBLICADAS com {DEPOIS}")
        _ok = False
    if f'"{DEPOIS}": "' not in _s:
        print(f"FALTA: a nota {DEPOIS} em publicar-releases.py")
        _ok = False
    if f'"version": "{DEPOIS}"' not in ler(RAIZ / "desktop" / "package.json"):
        print(f"FALTA: desktop/package.json em {DEPOIS}")
        _ok = False
    return _ok


if "--verificar" in sys.argv:
    _ok = sanidade()
    print(f"CONFERIDO: {DEPOIS} no lugar" if _ok else "INCOMPLETO")
    raise SystemExit(0 if _ok else 1)


arq = RAIZ / "tools" / "publicar-releases.py"
src = ler(arq)
orig = src

# IDEMPOTENTE DE PROPOSITO: rodar de novo (mesmo comando) nao pode estragar nada.
anc = "NOTAS = {" + NL
if src.count(anc) != 1:
    print(f"ABORTA: ancora `NOTAS = {{` esperava 1, achei {src.count(anc)}")
    sys.exit(2)
if f'"{DEPOIS}": ' in src:
    print(f"ja' estava: a nota {DEPOIS}")
else:
    src = src.replace(anc, anc + f'    "{DEPOIS}": "{NOTA}",{NL}', 1)

anc2 = f'VERSOES_PUBLICADAS = ("{ANTES}"'
if f'VERSOES_PUBLICADAS = ("{DEPOIS}"' in src:
    print(f"ja' estava: VERSOES_PUBLICADAS com {DEPOIS}")
elif src.count(anc2) == 1:
    src = src.replace(anc2, f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"', 1)
else:
    print(f"ABORTA: ancora VERSOES_PUBLICADAS esperava 1, achei {src.count(anc2)}")
    sys.exit(2)

if src != orig:
    with open(arq, "w", encoding="utf-8", newline="") as fh:
        fh.write(src)
    print(f"OK publicar-releases.py: nota {DEPOIS} + VERSOES_PUBLICADAS")
else:
    print("OK publicar-releases.py: ja' estava")

# ---------------------------------------------------------------- desktop/package.json
pkg = RAIZ / "desktop" / "package.json"
txt = pkg.read_text(encoding="utf-8")
if f'"version": "{DEPOIS}"' in txt:
    print(f"OK desktop/package.json: ja' estava {DEPOIS}")
else:
    alvo_ver = f'"version": "{ANTES}"'
    if txt.count(alvo_ver) != 1:
        print(f"ABORTA: version {ANTES} esperava 1, achei {txt.count(alvo_ver)}")
        sys.exit(2)
    txt = txt.replace(alvo_ver, f'"version": "{DEPOIS}"', 1)
    with open(pkg, "w", encoding="utf-8", newline="") as fh:
        fh.write(txt)
    print(f"OK desktop/package.json: {DEPOIS}")

# ---------------------------------------------------------------- sanidade
import ast  # noqa: E402

ast.parse(arq.read_text(encoding="utf-8"))
import json  # noqa: E402

json.loads(pkg.read_text(encoding="utf-8"))
print("OK ast.parse + json.loads")
if not sanidade():
    print("INCOMPLETO")
    sys.exit(1)
