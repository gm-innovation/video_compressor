#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.22.0 -> 0.23.0: nota de release, lista de versoes publicadas e desktop/package.json.

Nada aqui e' "mecanico": o script confere cada ancoragem e ABORTA se achar diferente do esperado
(arquivo CRLF — trocar `\\n` por `\\r\\n` quebra a contagem de ocorrencia).

    python tools/_tmp_0230_bump.py              # aplica
    python tools/_tmp_0230_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.22.0"
DEPOIS = "0.23.0"

# ---------------------------------------------------------------- a nota (texto do dono)
NOTA = (
    "**O admin liga e para a câmera no ao vivo, e o monitoramento diz se está sendo gravado a bordo.**\\n\\n"
    "Pedido do dono (26/11/2026): \\\"eu devo poder ligar e parar a câmera também, 'imagens gravadas a bordo' "
    "não faz sentido, só preciso no monitoramento saber se está sendo gravado a bordo, não preciso ver as "
    "imagens\\\" · \\\"mas não são as imagens gravadas, é ao vivo, preciso poder selecionar a "
    "empresa>embarcação>câmera\\\". Decisões dele para esta rodada: **2.A** (o admin é plateia da MESMA sessão "
    "do cliente) e **botão ligar/desligar + indicador** para a gravação contínua do radar.\\n\\n"
    "**1. A tela \\\"Imagens gravadas a bordo\\\" saiu da área do admin.** Ela não fazia sentido ali: o admin "
    "não precisa ver o arquivo, precisa saber se o bordo está gravando. A tela e o item de menu saíram do "
    "admin — e as ROTAS continuam no ar (`/api/hd/catalogo|pedir|baixar`), que são as que servem o cliente "
    "(Radar de óleo (HD)) e o observador Petrobras/IBAMA.\\n\\n"
    "**2. O admin liga e para a câmera no ao vivo (2.A).** O \\\"Ver ao vivo\\\" do monitoramento deixou de ser "
    "só leitura: a operação (admin/operador/técnico) abre a MESMA sessão que o cliente abre, com a empresa, a "
    "embarcação e as câmeras daquela embarcação. Enquanto a janela estiver aberta a sessão vive (batimento); "
    "ao fechar a tela, a câmera PARA — nada fica no ar sem plateia — e o botão \\\"parar\\\" encerra na hora. A "
    "Auditoria registra que quem ligou foi a OPERAÇÃO (\\\"transmissao_pedida ... — operacao\\\"), com o e-mail. "
    "Papel sem permissão (observador) continua recusado.\\n\\n"
    "**3. \\\"Gravando a bordo\\\" no monitoramento — ou \\\"não medido\\\".** Faltava a medida: a coluna existia no "
    "banco, mas o computador de captura não contava no retrato de estado, então terra mostrava zero com cara "
    "de saúde. Agora o bordo conta `gravando` por câmera e a tela separa os três casos de verdade: "
    "\\\"gravando a bordo: N câmera(s)\\\", \\\"gravando a bordo: não\\\" e **\\\"não medido\\\"** (quando o bordo não "
    "contou — nunca um \\\"desligado\\\" inventado).\\n\\n"
    "**4. Botão da gravação contínua do radar.** O cartão da embarcação ganhou ligar/desligar a gravação "
    "contínua do radar (o radar grava o tempo todo no HD do bordo; quando o disco enche, o bloco mais antigo "
    "sai). É da EMBARCAÇÃO (recusa `camera_id`), valor 0/1, e nasce DESLIGADA. O lado terra continua NUNCA "
    "abrindo conexão para bordo: o admin PUBLICA a configuração e o bordo OLHA e aplica, escrevendo o desejo "
    "no HD. Sem dispositivo de vídeo na máquina, o bordo responde que não há o que gravar — nunca finge um "
    "\\\"ligado\\\" que não grava.\\n\\n"
    "**5. O que não muda:** o cliente continua ligando a transmissão dele como sempre; as rotas de HD do "
    "cliente e do observador continuam iguais; o lado terra segue sem saber IP nem senha de câmera; e a "
    "regra do encerramento segue valendo.\\n\\n"
    "Provas: `tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` (**novo** — servidor de "
    "verdade: a tela saiu e as rotas ficam; o admin liga (201) e o desejo vira `ligar` pela plateia dele; a "
    "Auditoria guarda `— operacao`; PARAR volta a `parar`; observador segue 403; o bordo conta `gravando` e "
    "o monitoramento diz N câmeras ou **não medido**; o botão publica `gravacao_continua` e o bordo aplica "
    "no HD, desligando também; valor fora de 0/1 e pedido com `camera_id` são recusados), mais "
    "`tests/e2e-admin-unificado.py`, `tools/regressao-0130.py` e "
    "`python -m unittest discover -s tests -p \\\"test_*.py\\\"`."
)


def ler(p: pathlib.Path) -> str:
    """Le' SEM traduzir fim de linha (CRLF tem de sobreviver)."""
    with open(p, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def gravar(p: pathlib.Path, texto: str) -> None:
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(texto)


def sanidade() -> bool:
    _ok = True
    _s = ler(RAIZ / "tools" / "publicar-releases.py")
    for _precisa in (f'"{DEPOIS}": "**O admin liga e para',
                     f'VERSOES_PUBLICADAS = ("{DEPOIS}", "{ANTES}"'):
        if _precisa not in _s:
            print("FALTA: " + _precisa[:60])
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
    arq.write_text(src, encoding="utf-8", newline="")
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
    pkg.write_text(txt, encoding="utf-8", newline="")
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
