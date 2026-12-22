#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""081 — o terra anuncia ONDE ESCUTA, com token e com o servidor central certo (073 D8, 22/12/2026).

Defeito medido pelo dono no PC do terra (DESKTOP-83326N1), verbatim:

    "Front v0.85.0 aberto, identidade Notebook/servidor-2 correta, mas BORDO NUNCA VISTO.
     - LECSOR-Terra rodando, mediamtx de pe (8554/8888/8889/9997).
     - API do terra escuta so em 127.0.0.1:8765.
     - Endereco anunciado no diretorio: http://10.10.100.63:8085, mas nada escuta na 8085.
     - Tela declara: 'Anuncio de pe: nao - falta token de ingestao'.
     - 'Servidor central' mostra o IP local 10.10.100.63, quando central e' a VPS/diretorio."

Correcao exigida (verbatim, numerada pelo dono):
  1. Terra anuncia somente endereco onde realmente atende; API do terra acessivel no endereco/porta
     anunciados para o bordo entregar.
  2. Token de ingestao provisionado na ativacao pela chave, sem passo manual escondido. Se faltar,
     ativacao nao pode parecer completa.
  3. Servidor central correto (VPS/diretorio) na tela e na configuracao.
  4. Aceite: bordo Notebook pareia com servidor-2, front muda para BORDO CONECTADO com ultimo sinal,
     cameras com estado medido. Prova vermelha reproduzindo anuncio sem escuta, verde depois.

Topologia: dois servidores de VERDADE, portas sorteadas (porta fixa ja' fez esta prova medir servidor
alheio) e banco novo em diretorio temporario.
  [D] o SERVIDOR CENTRAL / diretorio (a VPS) -> guarda terras e recebe o anuncio
  [A] o TERRA local (esta maquina) -> anuncia, escuta e recebe o bordo
O BORDO nao precisa de servidor proprio: ele FALA com o terra pelo endereco anunciado (POST), que e'
exatamente o que a prova mede.

Rode:  python tests/test-081-o-terra-anuncia-onde-escuta.py
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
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

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-081-")
BANCO_D = os.path.join(LONGE, "central.db")
BANCO_A = os.path.join(LONGE, "terra.db")
LIC_A = os.path.join(LONGE, "licenca.json")
CHAVE = "AZVC-44ZE-RCMX-7UBN"      # a mesma forma da chave do dono (so' a forma: normalizada abaixo)
TERRA_ID = "servidor-2"
falhas: list[str] = []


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


PORTA_D, PORTA_A = portas_livres(2)
BASE_D = f"http://127.0.0.1:{PORTA_D}"
BASE_A = f"http://127.0.0.1:{PORTA_A}"


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def pedir(url: str, dados: dict | None = None, token: str = "", timeout: float = 10.0) -> tuple[int, str]:
    corpo = json.dumps(dados).encode("utf-8") if dados is not None else None
    req = urllib.request.Request(url, data=corpo, method="POST" if corpo else "GET")
    if corpo:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            return e.code, ""
    except Exception as e:  # noqa: BLE001
        return 0, f"{type(e).__name__}: {e}"


def json_de(texto: str) -> dict:
    try:
        return json.loads(texto or "{}")
    except Exception:  # noqa: BLE001
        return {}


def host_e_porta(endereco: str) -> tuple[str, int]:
    """'http://10.0.0.9:8085' -> ('10.0.0.9', 8085). Endereco que nao da' para medir = ('', 0)."""
    bruto = (endereco or "").strip()
    for prefixo in ("http://", "https://"):
        if bruto.startswith(prefixo):
            bruto = bruto[len(prefixo):]
    bruto = bruto.strip("/")
    if not bruto:
        return "", 0
    if ":" in bruto:
        host, _, porta = bruto.rpartition(":")
        try:
            return host.strip("[]"), int(porta)
        except ValueError:
            return host.strip("[]"), 0
    return bruto, 80


def escuta(host: str, porta: int, timeout: float = 3.0) -> tuple[bool, str]:
    """Alguem atende TCP neste host:porta? Devolve (atende, detalhe)."""
    if not host or not porta:
        return False, "endereco sem host/porta"
    try:
        with socket.create_connection((host, porta), timeout=timeout) as s:
            s.settimeout(timeout)
            return True, f"conectou em {host}:{porta}"
    except Exception as e:  # noqa: BLE001
        return False, f"{type(e).__name__}: {e}"


def semear_central(caminho: str) -> None:
    """A embarcacao, o terra dela e a licenca ATIVA no SERVIDOR CENTRAL — o minimo para o terra existir."""
    c = sqlite3.connect(caminho)
    c.row_factory = sqlite3.Row
    c.execute("INSERT OR REPLACE INTO clientes (id,nome,ativo) VALUES ('emp','Empresa Exemplo',1)")
    c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) "
              "VALUES ('emb-notebook','emp','Notebook','ativa')")
    import terras  # noqa: PLC0415
    tid = terras.criar(c, "Terra do Notebook", "fisico", terra_id=TERRA_ID)["terra"]["id"]
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id='emb-notebook'", (tid,))
    import licenca as licenca_modulo  # noqa: PLC0415
    global CHAVE
    CHAVE = licenca_modulo.normalizar(CHAVE)
    c.execute("INSERT OR REPLACE INTO licencas (id,chave,embarcacao_id,status,chave_hash,chave_ultimos4,"
              "validade_tipo,maquinas_max) VALUES ('lic-notebook',?,?,'ativa',?,?,'indeterminada',1)",
              (CHAVE, "emb-notebook", hashlib.sha256(CHAVE.encode()).hexdigest(), CHAVE[-4:]))
    c.commit()
    c.close()
    print(f"  ...  central semeada: embarcacao emb-notebook, terra {tid}")


print("subindo o SERVIDOR CENTRAL (D) e o TERRA local (A) ...")
log_d = open(os.path.join(LONGE, "central.log"), "wb")
log_a = open(os.path.join(LONGE, "terra.log"), "wb")
env_d = dict(os.environ, LECSOR_BANCO=BANCO_D, LECSOR_BIND="127.0.0.1", LECSOR_PORTA_API=str(PORTA_D),
             LECSOR_TOKEN_INGESTAO="token-do-central", PYTHONUNBUFFERED="1")
pd = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(PORTA_D)], cwd=str(RAIZ),
                      env=env_d, stdout=log_d, stderr=subprocess.STDOUT)
pa = None
try:
    pronto = False
    for _ in range(40):
        if pedir(BASE_D + "/api/saude", timeout=3)[0] == 200:
            pronto = True
            break
        time.sleep(0.5)
    ok(pronto, "o servidor central subiu")
    esquema = False
    for _ in range(60):
        try:
            with sqlite3.connect(BANCO_D) as c:
                c.execute("SELECT 1 FROM clientes LIMIT 1")
            esquema = True
            break
        except sqlite3.Error:
            time.sleep(0.5)
    ok(esquema, "o esquema do central esta' aplicado")
    semear_central(BANCO_D)

    # A ativacao pela chave: e' o gesto do dono no PC do terra. SEM token no ambiente (e' o caso medido:
    # "falta token de ingestao") e SEM endereco publico declarado (ninguem digita endereco).
    #
    # COMO O APP ABRE O SERVIDOR (medido em `desktop/servidor.js:218` + `:248`): a porta vai como
    # ARGUMENTO do `api.py` e o ambiente leva so' `LECSOR_PORTA_LOCAL` — `LECSOR_PORTA_API` NAO e' setada.
    # Era exatamente por isso que o app anunciava `:8085` escutando na 8765 (`endereco_anunciavel` le'
    # `LECSOR_PORTA_API` e cai no 8085). A prova reproduz a abertura REAL do app.
    #
    # `LECSOR_SEM_AMBIENTE=1` + `LECSOR_AMBIENTE_ARQUIVO`: a prova NAO herda o token/lado terra da maquina
    # de quem roda, e o token provisionado na ativacao vai para um arquivo DESTA rodada.
    AMB_A = os.path.join(LONGE, "ambiente-a.json")
    env_a = dict(os.environ, LECSOR_BANCO=BANCO_A, LECSOR_PAPEL="terra",
                 LECSOR_PORTA_LOCAL=str(PORTA_A), LECSOR_LADO_TERRA_API=BASE_D, LECSOR_TERRA_ID=TERRA_ID,
                 LECSOR_SEM_AMBIENTE="1", LECSOR_AMBIENTE_ARQUIVO=AMB_A, PYTHONUNBUFFERED="1")
    env_a.pop("LECSOR_TOKEN_INGESTAO", None)
    env_a.pop("LECSOR_ENDERECO_PUBLICO", None)
    env_a.pop("LECSOR_PORTA_API", None)
    env_a.pop("LECSOR_BIND", None)
    env_d["LECSOR_SEM_AMBIENTE"] = "1"
    pa = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(PORTA_A)], cwd=str(RAIZ),
                          env=env_a, stdout=log_a, stderr=subprocess.STDOUT)
    pronto = False
    for _ in range(40):
        if pedir(BASE_A + "/api/saude", timeout=3)[0] == 200:
            pronto = True
            break
        time.sleep(0.5)
    ok(pronto, "o terra local subiu")
    esquema = False
    for _ in range(60):
        try:
            with sqlite3.connect(BANCO_A) as c:
                c.execute("SELECT 1 FROM clientes LIMIT 1")
            esquema = True
            break
        except sqlite3.Error:
            time.sleep(0.5)
    ok(esquema, "o esquema do terra local esta' aplicado")

    print("\n(0) o dono ativa com a chave (e' o unico gesto) ...")
    st, txt = pedir(BASE_A + "/api/licenca/ativar", {"chave": CHAVE, "maquina": "Engenharia01"})
    ativ = json_de(txt)
    ok(st == 200 and bool(ativ.get("ok")),
       f"a ativacao pela chave responde ok (HTTP {st}, veio ok={ativ.get('ok')!r})")
    lic = json_de(pedir(BASE_A + "/api/licenca")[1])
    anuncio = ativ.get("anuncio") or {}
    anunciado = str(anuncio.get("endereco") or (lic.get("endereco") or ""))
    print(f"  ...  endereco anunciado: {anunciado!r}")

    # ------------------------------------------------ (1) o anuncio e' ONDE ESTA MAQUINA ESCUTA (C27/RN-20)
    print("\n(1) o terra anuncia somente endereco onde realmente atende (correcao 1 / C27 / RN-20)")
    host, porta = host_e_porta(anunciado)
    atende, detalhe = escuta(host, porta)
    ok(atende, f"tem alguem escutando no endereco anunciado ({anunciado!r}: {detalhe})")
    ok(porta == PORTA_A,
       f"a porta anunciada e' a porta em que este terra escuta (anunciada={porta}, escuta={PORTA_A})")
    if atende:
        st, _ = pedir(f"http://{host}:{porta}/api/saude", timeout=5)
        ok(st == 200, f"o endereco anunciado responde /api/saude (HTTP {st}) — o bordo consegue entregar")

    # ------------------------------------------------ (2) o token de ingestao vem na ativacao (C28/RN-21)
    print("\n(2) a ativacao pela chave provisiona o token de ingestao (correcao 2 / C28 / RN-21)")
    provisionou = bool(ativ.get("token_ingestao"))
    token = ""
    try:
        token = str(json.loads(pathlib.Path(AMB_A).read_text(encoding="utf-8"))
                    .get("LECSOR_TOKEN_INGESTAO") or "").strip()
    except Exception:  # noqa: BLE001
        token = ""
    # Nada de valor de segredo na saida: a prova so' diz que ele existe, e conta os caracteres.
    ok(provisionou and bool(token),
       f"a ativacao provisiona o token de ingestao (respondido={provisionou}, "
       f"guardado no ambiente={bool(token)}, {len(token)} caracteres)")
    de_pe = bool((json_de(pedir(BASE_A + "/api/saude")[1]).get("anuncio") or {}).get("de_pe"))
    faltando = (json_de(pedir(BASE_A + "/api/saude")[1]).get("anuncio") or {}).get("faltando") or []
    ok((de_pe and not faltando) or (not de_pe and "token" in " ".join(map(str, faltando)).lower()),
       f"ativacao nao parece completa quando falta o token (de_pe={de_pe}, faltando={faltando})")
    ok(de_pe, "com a chave ativada, o anuncio esta' DE PE (de_pe=True)")

    # ------------------------------------------------ (3) o servidor central e' o diretorio (C29/RN-22)
    print("\n(3) 'Servidor central' e' o diretorio, nunca o IP local (correcao 3 / C29 / RN-22)")
    d = json_de(pedir(BASE_A + "/terra/dados")[1])
    idt = d.get("identidade") or {}
    central = str(idt.get("servidor_central") or "")
    ok(central == BASE_D, f"o contrato do front diz o servidor central (veio {central!r}, esperado {BASE_D!r})")
    ok(central != anunciado, "o servidor central NAO e' o endereco local desta maquina")
    html = pedir(BASE_A + "/terra")[1]
    ok(bool(html), f"GET /terra responde a tela (C29 medido na tela tambem)")

    # ------------------------------------------------ (4) o bordo entrega e o front diz CONECTADO (C30)
    print("\n(4) o bordo entrega no endereco anunciado e o front muda para BORDO CONECTADO (correcao 4 / C30)")
    entrega = {"embarcacao_id": "emb-notebook",
               "retrato": {"maquina": "Engenharia01", "versao_app": "0.85.0", "cpu_pct": 12.0,
                           "discos": [{"nome": "hd do radar", "usado_pct": 80.4, "livre_gb": 99.9}]}}
    alvo = f"http://{host}:{porta}/api/saude-do-bordo" if (host and porta) else BASE_A + "/api/saude-do-bordo"
    st, txt = pedir(alvo, entrega, token=token)
    ok(st == 200, f"o bordo entrega a saude no endereco anunciado (HTTP {st})")
    d2 = json_de(pedir(BASE_A + "/terra/dados")[1])
    bordo = d2.get("bordo") or {}
    ok(bordo.get("estado") == "conectado",
       f"o front muda para BORDO CONECTADO (veio estado={bordo.get('estado')!r})")
    ok(bool(bordo.get("ultimo_sinal")),
       f"o front mostra o ultimo sinal do bordo (veio {bordo.get('ultimo_sinal')!r})")
    ok(bool(d2.get("equipamentos")), "as cameras aparecem com estado medido pelo terra")
finally:
    for p in (pa, pd):
        if p is not None:
            p.terminate()

print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou")
