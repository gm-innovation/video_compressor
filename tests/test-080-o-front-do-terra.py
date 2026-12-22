#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""080f — o FRONT PROPRIO do terra (073 D7, pedido do dono em 22/12/2026). PROVA VERMELHA antes do codigo.

Pedido (verbatim): *"precisamos desse front próprio do terra, até mesmo porque não faz sentido abrir o admin,
dessa forma eu nem tenho como saber se está funcionando corretamente, se está se comunicando com a embarcação
correta, etc..."*

Topologia (dois servidores de VERDADE, a mesma da prova do D5):
  [A] o servidor LOCAL do PC do terra (8798) -> serve o front e encaminha o que nao e' dele para
  [B] o lado terra (8799), alcancado pelo IP DE REDE (em campo o pedido chega de fora).

A prova mede HOJE (vermelha) e depois do codigo (verde):
  (1) o destino do papel `terra` e' o FRONT, nao o `/admin`            -> C16
  (2) `GET /terra` no servidor LOCAL entrega a tela com os 6 blocos    -> C17..C22
  (3) `GET /terra/dados` entrega o contrato dos 6 blocos               -> C17..C22
  (4) sem o bordo, o estado e' ULTIMO RETRATO (com hora), nao "agora"  -> C25 / RN-18
  (5) a barra de disco vem ROTULADA (usado + pct + livre)              -> C26 / RN-19
  (6) estado errado e' explicito (nada de verde generico)              -> C23
  (7) invariantes: remoto continua 401 e a ativacao nao pede credencial -> C24

Rode:  python tests/test-080-o-front-do-terra.py
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-080f-")
BANCO_B = os.path.join(LONGE, "lado-terra.db")
BANCO_A = os.path.join(LONGE, "terra-local.db")
LIC_A = os.path.join(LONGE, "licenca.json")
PORTA_A, PORTA_B = None, None  # sorteadas em `portas_livres()` (nunca fixas: porta presa por outro
                               # processo ja' fez esta prova medir um servidor QUE NAO ERA O DELA)


def porta_livre() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def portas_livres(quantas: int) -> list[int]:
    """Portas DISTINTAS de uma vez (duas chamadas seguidas podem devolver a MESMA porta)."""
    soquetes, portas = [], []
    for _ in range(quantas):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.bind(("127.0.0.1", 0))
        soquetes.append(s)
        portas.append(s.getsockname()[1])
    for s in soquetes:
        s.close()
    return portas


PORTA_A, PORTA_B = portas_livres(2)
BASE_A = f"http://127.0.0.1:{PORTA_A}"


def _ip_de_rede() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:  # noqa: BLE001
        return "127.0.0.1"
    finally:
        s.close()


BASE_B = f"http://{_ip_de_rede()}:{PORTA_B}"
CHAVE = "ABCD-EFGH-IJKL-MNOP"

falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def pedir(url: str, timeout: float = 10.0) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            return e.code, ""
    except Exception:  # noqa: BLE001
        return 0, ""


def json_de(texto: str) -> dict:
    try:
        return json.loads(texto or "{}")
    except Exception:  # noqa: BLE001
        return {}


def semear(caminho: str) -> str:
    """A embarcacao, o terra dela e a licenca ATIVA — o minimo para o papel terra existir."""
    c = sqlite3.connect(caminho)
    c.row_factory = sqlite3.Row
    c.execute("INSERT OR REPLACE INTO clientes (id,nome,ativo) VALUES ('emp','Empresa Exemplo',1)")
    c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) "
              "VALUES ('emb-a','emp','OSV Exemplo I','ativa')")
    import terras  # noqa: PLC0415
    tid = terras.criar(c, "Terra do OSV Exemplo I", "fisico")["terra"]["id"]
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id='emb-a'", (tid,))
    import licenca as licenca_modulo  # noqa: PLC0415
    global CHAVE
    CHAVE = licenca_modulo.normalizar(CHAVE)
    c.execute("INSERT OR REPLACE INTO licencas (id,chave,embarcacao_id,status,chave_hash,chave_ultimos4,"
              "validade_tipo,maquinas_max) VALUES ('lic-emb-a',?,?,'ativa',?,?,'indeterminada',1)",
              (CHAVE, "emb-a", hashlib.sha256(CHAVE.encode()).hexdigest(), CHAVE[-4:]))
    c.commit()
    c.close()
    return tid


print("subindo o LADO TERRA (B) e o servidor LOCAL do terra (A) ...")
log_b = open(os.path.join(LONGE, "lado-terra.log"), "wb")
log_a = open(os.path.join(LONGE, "terra-local.log"), "wb")
env_b = dict(os.environ, LECSOR_BANCO=BANCO_B, LECSOR_PAPEL="terra", LECSOR_BIND="0.0.0.0",
             LECSOR_PORTA_API=str(PORTA_B), PYTHONUNBUFFERED="1")
pb = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(PORTA_B)], cwd=str(RAIZ),
                      env=env_b, stdout=log_b, stderr=subprocess.STDOUT)
pa = None
try:
    pronto = False
    for _ in range(40):
        if pedir(BASE_B + "/api/saude", timeout=3)[0] == 200:
            pronto = True
            break
        time.sleep(0.5)
    ok(pronto, "o lado terra subiu")
    # O `/api/saude` responde ANTES de o boot terminar de aplicar `db/schema*.sql`: semear na corrida
    # dava "no such table: clientes". Espera o esquema de verdade (a tabela `clientes` existir).
    esquema_ok = False
    for _ in range(60):
        try:
            with sqlite3.connect(BANCO_B) as c:
                c.execute("SELECT 1 FROM clientes LIMIT 1")
            esquema_ok = True
            break
        except sqlite3.Error:
            time.sleep(0.5)
    ok(esquema_ok, "o esquema do lado terra esta' aplicado (tabela `clientes` existe)")
    tid = semear(BANCO_B)
    print(f"  ...  semeado: licenca {CHAVE} (embarcacao emb-a, terra {tid})")

    pathlib.Path(LIC_A).write_text(json.dumps({
        "chave": CHAVE, "terra_id": tid, "embarcacao_id": "emb-a",
        "endereco": f"http://10.9.9.9:{PORTA_A}"}), encoding="utf-8")
    env_a = dict(os.environ, LECSOR_BANCO=BANCO_A, LECSOR_LICENCA=LIC_A, LECSOR_PAPEL="terra",
                 LECSOR_BIND="127.0.0.1", LECSOR_PORTA_API=str(PORTA_A), LECSOR_LADO_TERRA_API=BASE_B,
                 LECSOR_ENDERECO_PUBLICO=f"http://10.9.9.9:{PORTA_A}", LECSOR_TERRA_ID=tid,
                 PYTHONUNBUFFERED="1")
    pa = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(PORTA_A)], cwd=str(RAIZ),
                          env=env_a, stdout=log_a, stderr=subprocess.STDOUT)
    pronto = False
    for _ in range(40):
        if pedir(BASE_A + "/api/saude", timeout=3)[0] == 200:
            pronto = True
            break
        time.sleep(0.5)
    ok(pronto, "o servidor LOCAL do terra subiu")

    # ---------------------------------------------------------------- (1) destino do papel terra
    print("\n(1) o destino do papel `terra` (C16) — pedido do dono: o FRONT, nao o /admin")
    st, txt = pedir(BASE_A + "/api/licenca")
    painel = json_de(txt).get("painel", "")
    ok(st == 200 and painel.startswith("/terra"),
       f"o servidor diz que o painel DESTE papel e' o front do terra (veio painel={painel!r}, HTTP {st})")

    # ---------------------------------------------------------------- (2) a tela do front
    print("\n(2) a tela do front no servidor LOCAL (C17..C22)")
    st, html = pedir(BASE_A + "/terra")
    ok(st == 200, f"GET /terra responde 200 pelo servidor local (HTTP {st})")
    blocos = {
        "identidade": r"identidade",
        "bordo": r"bordo",
        "cameras/radar": r"c[âa]meras?.{0,40}(radar|gravando)",
        "anuncio/conexao": r"(anunciad|diretorio|diret[óo]rio|como este terra)",
        "saude do terra": r"(sa[úu]de|disco|vers[ãa]o instalada)",
        "erros e recusas": r"(erros e recusas|recusad)",
    }
    for nome, padrao in blocos.items():
        ok(bool(re.search(padrao, html, re.I)), f"a tela tem o bloco {nome}")
    ok(bool(re.search(r"usado", html, re.I)), "a barra de disco vem ROTULADA (diz 'usado') (C26)")

    # ---------------------------------------------------------------- (3) o contrato dos dados
    print("\n(3) o contrato dos dados do front (C17..C22)")
    st, txt = pedir(BASE_A + "/terra/dados")
    d = json_de(txt)
    ok(st == 200 and bool(d), f"GET /terra/dados responde 200 com JSON (HTTP {st})")
    for chave in ("identidade", "bordo", "equipamentos", "conexao", "saude", "recusas"):
        ok(isinstance(d.get(chave), (dict, list)), f"o contrato traz `{chave}`")
    idt = d.get("identidade") or {}
    ok(idt.get("empresa") and idt.get("embarcacao"),
       f"a identidade diz empresa e embarcacao (veio {idt.get('empresa')!r}/{idt.get('embarcacao')!r})")
    ok(str(idt.get("chave_ultimos4") or "") == CHAVE[-4:],
       f"a identidade mostra os 4 ultimos da chave (veio {idt.get('chave_ultimos4')!r})")
    conex = d.get("conexao") or {}
    ok("endereco_anunciado" in conex and ("caminho" in conex or "em_linguagem_simples" in conex),
       "a conexao traz endereco anunciado e caminho de conexao (sem jargao)")
    saude = d.get("saude") or {}
    disco = saude.get("disco") or {}
    ok(isinstance(disco, dict) and "usado_pct" in disco and ("livre_gb" in disco or "total_gb" in disco),
       f"a saude traz o disco com usado E livre/total (veio {disco}) (C26)")
    ok("versao" in saude, "a saude traz a versao instalada")

    # ---------------------------------------------------------------- (4) estado do bordo = ultimo retrato
    print("\n(4) sem o bordo, o estado e' ULTIMO RETRATO com hora, nunca 'agora' (C25 / RN-18)")
    bordo = d.get("bordo") or {}
    ok(bordo.get("estado") in ("conectado", "sem_sinal", "nunca_visto"),
       f"o bordo tem estado declarado (veio {bordo.get('estado')!r})")
    ok("ultimo_sinal" in bordo or "retrato" in bordo,
       "o bordo diz QUANDO foi o ultimo sinal (nada de 'agora' inventado)")
    eqs = d.get("equipamentos") or []
    ok(isinstance(eqs, list), f"os equipamentos vem em lista (veio {type(eqs).__name__})")
    if eqs:
        primeiro = eqs[0] or {}
        ok(("gravando" in primeiro) and ("gravando_retrato" in primeiro or "retrato_em" in primeiro or "medido_agora" in primeiro),
           f"cada equipamento separa o que e' do bordo do que o terra MEDE (veio {sorted(primeiro)})")

    # ---------------------------------------------------------------- (5) estado errado explicito
    print("\n(5) estado errado e' explicito (C23)")
    ok(bool(re.search(r"erro|sem sinal|pendente|n[ãa]o anunciad|recusad", html + txt, re.I)),
       "a tela/dados acusam o estado errado em vez de ficar verde")

    # ---------------------------------------------------------------- (6) invariantes
    print("\n(6) invariantes do pedido (C24)")
    for rota in ("/api/frota-resumo", "/api/empresas"):
        st, txt = pedir(BASE_B + rota)
        ok(st == 401, f"acesso REMOTO continua 401 em {rota} (veio {st})")
    lic = (RAIZ / "licenca" / "index.html").read_text(encoding="utf-8")
    ok(not re.search(r"needs? password|type=[\"']password[\"']", lic, re.I),
       "a ativacao nao pede senha")
    ok(not re.search(r'id="ip"|endereço IP</label', lic, re.I),
       "a ativacao nao pede endereco IP")
finally:
    for p in (pa, pb):
        if p is not None:
            p.terminate()
            try:
                p.wait(timeout=10)
            except Exception:  # noqa: BLE001
                p.kill()
    log_a.close()
    log_b.close()

print("\nRESULTADO:", "tudo passou" if not falhas else f"{len(falhas)} falha(s):")
for f in falhas:
    print("  -", f)
print("(logs:", LONGE, ")")
sys.exit(1 if falhas else 0)
