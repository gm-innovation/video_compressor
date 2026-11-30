#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.30.0 -> 0.31.0: nota de release, lista de versoes publicadas, `desktop/package.json` e o
`VERSION` da raiz (a versao que o lado terra le' para comparar com a do bordo).

    python tools/_tmp_0310_bump.py              # aplica
    python tools/_tmp_0310_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.30.0"
DEPOIS = "0.31.0"

# ------------------------------------------------------------------------------- a nota (dono, 30/11/2026)
NOTA = (
    "**O bordo deixou de ligar a camera — e a causa era a migracao que nunca rodava no caminho vivo.**\\n\\n"
    "Palavras do dono (30/11/2026, depois de 2 dias com o sistema ligado no PC de captura): *\\\"aparentemente "
    "esta' gravando e tem 3868 blocos no hd, porem, tento religar as cameras no painel do cliente e a resposta "
    "que tenho e' a seguinte: 'a maquina de captura nao concluiu o pedido (sem resposta)'\\\"*.\\n\\n"
    "Os logs que ele mandou fecharam o caso por MEDICAO:\\n\\n"
    "```\\n"
    "api-erro.log      -> sqlite3.OperationalError: no such column: pid_criado_em  (42.958 linhas)\\n"
    "                     ingestao.py:1291 (_camera_em_uso) <- api.py:4870 (ing_ligar_camera) <- ligar_camera\\n"
    "agente-ordens.log -> NAO consegui ligar a camera (RemoteDisconnected: Remote end closed connection) x64\\n"
    "gravador.log      -> gravando normal (3.868 blocos) — o defeito NAO era a gravacao\\n"
    "```\\n\\n"
    "Duas causas, as duas no produto:\\n\\n"
    "1. **A migracao nao rodava onde o defeito acontecia.** A 0.30.0 passou a precisar da coluna "
    "`pid_criado_em` na tabela `ingestoes` (identidade do processo: um pid sozinho nao e' identidade), mas o "
    "`garantir_schema()` (o `ALTER TABLE`) so' era chamado em `iniciar()` e `listar()`. O caminho que o bordo "
    "usa de verdade — `ligar_camera -> ao_vivo -> _camera_em_uso` — NUNCA chamava. Num banco criado por "
    "versao anterior (o caso de todo PC de captura ja' instalado) o primeiro clique do cliente morria com "
    "`no such column: pid_criado_em`, e a API FECHAVA a conexao sem responder (`RemoteDisconnected`). "
    "Agora a migracao roda no caminho vivo (`_migrar_uma_vez()` em seis funcoes) **e no boot** — se o boot "
    "nao conseguir migrar, o servidor nao sobe (melhor nao subir do que servir schema velho);\\n"
    "2. **Nenhum pedido pode terminar sem resposta.** O `handle_one_request` deixou de propagar a excecao "
    "da rota: fechar a aba (`BrokenPipeError`/`ConnectionAbortedError`/`ConnectionResetError`) nao e' erro, "
    "e qualquer outra excecao vira **500 com o motivo escrito** no corpo e no log. Era o que produzia o "
    "`RemoteDisconnected` no agente do bordo.\\n\\n"
    "**A mesma rodada fecha a FILA DE ORDENS ORFA** — a segunda causa do *\\\"pedido (sem resposta)\\\"*. "
    "Medido no banco real: **12 ordens `iniciar` paradas em `estado='pedido'`** (a ultima atendida em "
    "27/11 16:21:32Z), porque o bordo le' a **FLAG** (`/api/estado-desejado`) e nunca mais pergunta a fila "
    "antiga (`/api/ordens`) desde a 0.7.0. O vigia do lado terra (`SEGUNDOS_SEM_RESPOSTA = 30`) fechava a "
    "sessao do CLIENTE por causa dessa ordem velha — com o bordo VIVO e gravando. Passa a valer: **a "
    "leitura da flag e' a entrega** — a ordem pendente vira `entregue` (com hora, na auditoria) no instante "
    "em que o bordo le' a flag; a fila para de acumular orfa e o vigia volta a julgar pelo que realmente "
    "aconteceu. A sessao do cliente so' cai se o bordo nunca souber do pedido ou se ele ficar MUDO.\\n\\n"
    "**E o furo dos testes foi fechado junto** (dono, 30/11/2026: *\\\"e como isso passou nos testes?\\\"* / "
    "*\\\"precisa fazer os testes de ponta a ponta quando ha' uma nova versao, exatamente pra ver se nada "
    "falta ou quebra\\\"*): a regressao rodava com banco NOVO e o unico teste da coluna chamava "
    "`garantir_schema()` antes de conferir — a suite media *\\\"a migracao funciona quando e' chamada\\\"*, "
    "nunca *\\\"a migracao e' chamada onde o erro acontece\\\"*. Entra na suite: a prova VERMELHA do banco "
    "no schema ANTIGO (`tests/test-bordo-que-nao-liga-a-camera.py`) e a prova da ordem orfa "
    "(`tests/test-fila-de-ordens-e-reaper.py`). E o E2E ao vivo da flag deixa de poder passar sem medir: "
    "sem dispositivo de video a prova FALHA (antes ele so' imprimia \\\"NAO MEDIDO\\\" e dava OK)."
)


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
print("OK ast.parse + json.loads")
if not sanidade():
    print("INCOMPLETO")
    sys.exit(1)
