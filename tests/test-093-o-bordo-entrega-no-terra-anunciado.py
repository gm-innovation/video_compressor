#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""093 — o BORDO entrega no TERRA ANUNCIADO da própria embarcação, caindo para o diretório (075 F10/RN-42).

Defeito medido pelo dono no aceite de 29/12/2026 (17:21, Servidor 2 terra = 10.10.100.25:8765):

    "o bordo entrega no servidor central e não no terra anunciado desta embarcação; o último retrato no
     Servidor 2 é das 15:53 — 87 min na foto das 17:21. Tela certa com dado velho não é aceite."

Causa por arquivo:linha (antes desta frente): `licenca.base_do_terra` (`ground/licenca.py:502-529`) começava
por `endereco_do_terra()` (`:249-254`) — **o endereço que veio DENTRO da chave vencia tudo** — e o
diretório só era perguntado DEPOIS. O dono fechou as dúvidas 16–18 (29/12/2026):

    16: tenta o anunciado com backoff curto e só então cai para o diretório
    17: nomeia a instalação de destino também
    18: endereço de dentro da chave nunca entrega — foi ele o fantasma .63 que travou a troca de chave

Esta prova mede, com um DIRETÓRIO de verdade respondendo `/api/diretorio/resolver` e um TERRA ANUNCIADO de
verdade recebendo a entrega:

  (A) O DEFEITO DO DONO — a chave traz o endereço do central (`192.0.2.1`, TEST-NET-1: nada atende) e o
      diretório anuncia o terra desta embarcação. A entrega tem de sair NO ANUNCIADO e ser ACEITA (200)
      — vermelho no código antigo, que entrega (ou tenta) no endereço da chave.
  (B) o NOME da instalação de destino na declaração (RN-52).
  (C) sem anúncio para esta embarcação: a entrega CAI para o DIRETÓRIO (RN-51) — e nunca para o endereço
      de dentro da chave (RN-53).
  (D) offline: sem diretório e sem cache aprendido, não há onde entregar (declarado); com o último endereço
      anunciado já APRENDIDO, a entrega segue nele (caminho `cache`).

Rode:  python tests/test-093-o-bordo-entrega-no-terra-anunciado.py
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-093-")
LIC = os.path.join(LONGE, "licenca.json")

CHAVE = "AZVC-44ZE-RCMX-7UBN"
EMB = "bancada-1"
TERRA_ID = "servidor-2"
NOME_DO_TERRA = "Servidor 2 (bancada)"
FANTASMA = "http://192.0.2.1:8085"          # o endereço que veio DENTRO da chave: NADA atende (TEST-NET-1)

RECEBIDAS: list = []                        # o que o TERRA ANUNCIADO recebeu
DIRETORIO_RESPOSTA: dict = {}               # o que o diretório responde hoje


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # noqa: ANN002, ANN003
        pass

    def _json(self, codigo: int, dados: dict) -> None:
        corpo = json.dumps(dados).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        corpo = self.rfile.read(n) if n else b""
        try:
            dados = json.loads(corpo or b"{}")
        except Exception:  # noqa: BLE001
            dados = {}
        if self.path.startswith("/api/diretorio/resolver"):
            if not DIRETORIO_RESPOSTA:
                self.send_response(503)
                self.end_headers()
                return
            self._json(200, DIRETORIO_RESPOSTA)
            return
        if self.path.startswith("/api/saude-do-bordo"):
            RECEBIDAS.append({"rota": self.path, "dados": dados,
                              "token": self.headers.get("Authorization") or "",
                              "em": time.strftime("%H:%M:%S")})
            self._json(200, {"ok": True})
            return
        self._json(404, {"erro": "rota de prova"})


def _subir() -> tuple[ThreadingHTTPServer, int]:
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


print("subindo o DIRETORIO e o TERRA ANUNCIADO de prova ...")
DIR, PORTA_DIR = _subir()
TERRA, PORTA_TERRA = _subir()
BASE_DIR = f"http://127.0.0.1:{PORTA_DIR}"
BASE_TERRA = f"http://127.0.0.1:{PORTA_TERRA}"
ANUNCIADO = {"ok": True, "estado": "anunciado", "terra_id": TERRA_ID, "nome": NOME_DO_TERRA,
             "endereco": BASE_TERRA, "caminho": "direto"}

falhas: list = []


def ok(cond: bool, o_que: str) -> None:
    print(("  OK   " if cond else "  FALHA") + f" — {o_que}")
    if not cond:
        falhas.append(o_que)


def escrever_licenca(dados: dict) -> None:
    """Grava o vínculo DESTA máquina e zera a escolha memorizada (a prova mede a escolha de agora)."""
    pathlib.Path(LIC).write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    os.environ["LECSOR_LICENCA"] = LIC
    for _mod, _nome, _valor in ((licenca, "_ESCOLHA_EM", 0.0), (licenca, "_ESCOLHA_DE", {}),
                                (agente_de_ordens, "_ENTREGA_ESCOLHIDA", {})):
        setattr(_mod, _nome, _valor)


def escolha() -> dict:
    """A escolha do endereco de entrega — `{}` no codigo ANTIGO, onde a funcao (ainda) nao existe."""
    f = getattr(licenca, "endereco_de_entrega", None)
    return f() if callable(f) else {}


os.environ["LECSOR_LICENCA"] = LIC
os.environ["LECSOR_ENTREGA_SAUDE_ESTADO"] = os.path.join(LONGE, "entrega-saude.json")

import licenca          # noqa: E402
import agente_de_ordens  # noqa: E402

try:
    print("\n(A) o DEFEITO DO DONO: a chave aponta o central e o terra anunciado está de pé")
    DIRETORIO_RESPOSTA.clear()
    DIRETORIO_RESPOSTA.update(ANUNCIADO)
    escrever_licenca({"chave": CHAVE, "embarcacao_id": EMB, "terra_id": TERRA_ID,
                      "endereco": FANTASMA, "diretorio": BASE_DIR, "maquina": "bordo-de-prova"})
    escolhido = escolha()
    ok(escolhido.get("endereco") == BASE_TERRA,
       f"a entrega vai no TERRA ANUNCIADO {BASE_TERRA} (e não no endereço da chave {FANTASMA})")
    ok(escolhido.get("caminho") == "anunciado", "o caminho declarado é `anunciado`")
    ok(escolhido.get("nome") == NOME_DO_TERRA,
       f"a instalação de destino sai NOMEADA (RN-52): {escolhido.get('nome')!r}")
    ok(agente_de_ordens.base_do_lado_terra() == BASE_TERRA,
       "`base_do_lado_terra()` (quem de fato ENVIA do bordo) aponta o anunciado")
    # A ENTREGA de verdade, pela função que o agente usa na rodada (ela grava o resultado que a tela lê).
    agente_de_ordens.enviar_saude(BASE_TERRA, "tok-de-prova", EMB, curar=False)
    ok(len(RECEBIDAS) >= 1 and RECEBIDAS[0]["dados"].get("embarcacao_id") == EMB,
       "a entrega no ANUNCIADO foi ACEITA (o terra anunciado recebeu o POST do bordo)")
    _reg = json.loads(pathlib.Path(os.environ["LECSOR_ENTREGA_SAUDE_ESTADO"]).read_text(encoding="utf-8"))
    ok(_reg.get("caminho") == "anunciado" and _reg.get("nome_do_destino") == NOME_DO_TERRA,
       "o resultado da entrega declara o caminho e o destino (é o que a tela dos dois lados desenha)")

    print("\n(B) a queda: sem terra anunciado para esta embarcação, a entrega vai para o DIRETÓRIO")
    DIRETORIO_RESPOSTA.clear()
    DIRETORIO_RESPOSTA.update({"ok": True, "estado": "pendente", "terra_id": "", "endereco": "",
                               "caminho": "pendente"})
    escrever_licenca({"chave": CHAVE, "embarcacao_id": EMB, "terra_id": TERRA_ID,
                      "endereco": FANTASMA, "diretorio": BASE_DIR, "maquina": "bordo-de-prova"})
    escolhido = escolha()
    ok(escolhido.get("endereco") == BASE_DIR and escolhido.get("caminho") == "diretorio",
       f"sem anunciado, entrega no DIRETÓRIO ({BASE_DIR}) — o endereço da chave não entra")
    ok(escolhido.get("endereco") != FANTASMA, "o endereço de dentro da chave NÃO é usado (RN-53)")

    print("\n(C) RN-53: o endereço de dentro da chave NUNCA entrega")
    DIRETORIO_RESPOSTA.clear()
    DIRETORIO_RESPOSTA.update({"ok": False, "erro": "chave não encontrada"})
    escrever_licenca({"chave": CHAVE, "embarcacao_id": EMB, "terra_id": TERRA_ID,
                      "endereco": FANTASMA, "diretorio": "", "maquina": "bordo-de-prova"})
    escolhido = escolha()
    ok(escolhido.get("endereco") == "" and escolhido.get("caminho") == "pendente",
       "sem anúncio e sem diretório: não há onde entregar (declarado, nada inventado)")
    ok(agente_de_ordens.base_do_lado_terra() != FANTASMA,
       "nem por isso o bordo entrega no endereço da chave")

    print("\n(D) offline: o último endereço ANUNCIADO já aprendido continua valendo")
    DIRETORIO_RESPOSTA.clear()          # diretório fora do ar (503)
    escrever_licenca({"chave": CHAVE, "embarcacao_id": EMB, "terra_id": TERRA_ID,
                      "endereco": FANTASMA, "diretorio": BASE_DIR,
                      "terra_cache_endereco": BASE_TERRA, "maquina": "bordo-de-prova"})
    escolhido = escolha()
    ok(escolhido.get("endereco") == BASE_TERRA and escolhido.get("caminho") == "cache",
       f"diretório mudo: sigo no endereço anunciado aprendido ({BASE_TERRA})")
    ok(escolhido.get("endereco") != FANTASMA, "o endereço de dentro da chave segue fora da conta")
finally:
    for s in (DIR, TERRA):
        s.shutdown()
    shutil.rmtree(LONGE, ignore_errors=True)

print("\n== resultado ==")
if falhas:
    print(f"  {len(falhas)} falha(s):")
    for f in falhas:
        print(f"   - {f}")
    sys.exit(1)
print("  tudo verde")
