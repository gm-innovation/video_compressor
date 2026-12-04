#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump 0.56.0 -> 0.57.0: A TELA DE GRAVACOES (feature 024 — o pedido do dono de 04/12/2026:
*"pra que 2 botoes para baixar o arquivo? ... deveria ser apenas um botao"* · *"eu selecionei um trecho, o
video esta' rodando, mas a agulha esta' parada"* · *"eu sai da tela ... e quando retornei, ainda estava
transmitindo ... ela deveria ter parado apos 1 minuto fora da pagina, como na pagina de visualizacao"*).

Mesmo desenho de `_tmp_0560_bump.py`: a nota entra no `publicar-releases.py` com UMA camada de escape.

    python tools/_tmp_0570_bump.py              # aplica
    python tools/_tmp_0570_bump.py --verificar  # so' confere
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NL = "\r\n"
ANTES = "0.56.0"
DEPOIS = "0.57.0"

# ------------------------------------------------------------------------------- a nota (dono, 04/12/2026)
NOTA = """**A tela de Gravacoes: o baixar do trecho (um botao so') e o HD que para com a tela fora.** O dono, 04/12/2026: *"pra que 2 botoes para baixar o arquivo? clico no botao baixar trecho, ele carrega e aí aparece o botao baixar o arquivo. deveria ser apenas um botao, quando o arquivo termina de carregar, abre a janela para definir onde salvar e o nome do arquivo. quando clico em baixar o arquivo, abre uma pagina de erro"* · *"eu selecionei um trecho, o video esta' rodando, mas a agulha esta' parada"* · *"eu sai da tela e fiquei bastante tempo sem abri-la, e quando retornei, ainda estava transmitindo, mesmo que seja o que ja' esta' salvo na vps, ela deveria ter parado apos 1 minuto fora da pagina, como na pagina de visualizacao, as regras devem ser as mesmas, nao pode ficar consumindo a banda de bordo sem necessidade"*.

**1) O "baixar o arquivo" dava 404 — causa medida e reproduzida.** O link do arquivo juntado e' um `GET /api/hd/intervalo?chave=...&camera_id=...`, e o ramo que o tratava (`if self.command == "GET"`) estava **dentro do `do_POST`** — codigo MORTO, porque o `do_POST` nunca ve GET. O GET caia no servidor de arquivos estaticos e devolvia a **pagina crua `404 File not found`** (reproduzido na VPS com `curl`). A rota do GET passou para o `do_GET`, com a **mesma** checagem de login e de permissao da camera do POST: sem sessao, JSON `401`; chave invalida, `422`; arquivo pronto, o MP4.

**2) Um botao so'.** O "baixar o trecho (N min)" era a acao (pede os blocos ao bordo) e o "baixar o arquivo" era um SEGUNDO clique. Agora o botao de trecho pede e, quando o arquivo fica **pronto**, o download **dispara sozinho**, com o nome sugerido (`trecho-<camera>-<dia>-<hhmm>-<N>min.mp4`) — um clique, e a caixa de salvar e' a do navegador. Um link discreto "baixar de novo" fica para repetir.

**3) A agulha parada com o video rodando.** A bandeira `S.agulhaDoUsuario` (feature 021: a agulha e' do usuario a partir do clique) so' baixava quando o `<video>` **trocava de bloco** — e quando o trecho escolhido cai no bloco que **JA'** esta' carregado o bloco nao troca, a bandeira nunca baixa e o `agulhaDoVideo` fica congelado. Agora a bandeira baixa no **`seeked`** (o instante em que o video alcanca o ponto clicado): a agulha fica onde o dono clicou e volta a acompanhar o filme em seguida.

**4) O HD para com a tela fora — as mesmas regras do ao vivo.** O `pagehide` so' dispara ao FECHAR a aba; trocar de tela DENTRO do app nao o disparava, e o `<video>` do HD seguia tocando com a aba escondida. Agora sair da tela de Gravacoes e esconder a aba chamam o `pararOEencerrarHd` (para o player e cancela o pedido em voo) — a mesma regra do ao vivo. E a janela de **60 s** do lado terra passou a alcancar o pedido **nunca batido**: a consulta exigia `batimento_em <> ''`, entao um pedido que nunca recebeu o "estou aqui" escapava da regra e so' caia na janela de 10 min (`sem_resposta`). Agora e' `COALESCE(NULLIF(batimento_em,''), criado_em)`.

**5) O que a prova mede.** `tests/e2e-o-baixar-do-trecho-e-o-hd-que-nao-para.py` sobe o **terra de verdade** (como processo, banco e HD proprios) e o **cliente HTTP de verdade**: (a) o GET do intervalo passa a ser SERVIDO (sem sessao, JSON 401, nao HTML; com sessao e o arquivo juntado, o MP4; chave invalida, 422); (b) o vigia CANCELA o pedido nunca batido com 70 s de vida; (c) o front tem o `pararOEencerrarHd` no `visibilitychange` e no `trocarTela`, o download que dispara sozinho (e o segundo botao que nao existe mais) e a agulha que volta a ser do video no `seeked`. **Vermelho** sem o fix (11 falhas medidas); **verde** com ele. A regressao vai de 99 para **100 provas**.

**6) O que NAO muda.** O app de captura a bordo segue **congelado** — esta rodada e' toda do **lado terra e da tela** (nenhuma linha do bordo muda). O pedido cancelado NAO e' apagado (vai a auditoria, que e' imutavel) e o arquivo parcial que ja' chegou a terra sai, como na regra do dono.

**Fonte:** feature Reversa `024-a-tela-de-gravacoes` (o plano `.hermes/plans/2026-12-04-gravacoes-a-agulha-e-o-nao-parar.md`)."""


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
