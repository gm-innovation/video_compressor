#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""082 — o TERRA ja' ATIVADO se cura no boot (073 D8, 23/12/2026).

Defeito medido pelo dono/Muse no DESKTOP-83326N1 (23/12 09:32), com a 0.86.0 JA' instalada:

    "API escuta em 0.0.0.0:8765 (melhorou). /api/saude: sou_o_lado_terra=false, papel="esta maquina
     envia o cadastro para o lado terra". anuncio.de_pe=false, faltando token de ingestao, token=false.
     licenca.json: Notebook/servidor-2 ativa, diretorio VPS, endereco gravado http://10.10.100.63:8085,
     onde nada escuta."

Ou seja: a instalacao estava ATIVADA, mas (a) o papel nao era reconhecido pelo painel, (b) o token nao
existia (a ativacao foi feita quando a rota do token ainda nao existia no lado terra) e (c) o endereco
guardado era de uma PORTA FANTASMA (8085) — a API escutava na 8765.

Esta prova reproduz exatamente esse estado: licenca JA' gravada com endereco fantasma, SEM token no
ambiente, e mede o que o BOOT conserta sozinho — sem nenhum gesto de quem instala:

  1. o papel da instalacao manda: `sou_o_lado_terra=true` e a frase certa no painel;
  2. o token de ingestao e' provisionado pela CHAVE (e guardado no ambiente da instalacao);
  3. o endereco guardado passa a ser ONDE ESTA MAQUINA ESCUTA (nada de 8085 fantasma) e o anuncio
     e' registrado no lado terra nesse endereco;
  4. o bordo entrega nesse endereco e o front do terra muda para BORDO CONECTADO.

Rode:  python tests/test-082-o-terra-ja-ativado-se-cura-no-boot.py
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

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-082-")
BANCO_D = os.path.join(LONGE, "central.db")      # o lado terra / diretorio (a VPS)
BANCO_A = os.path.join(LONGE, "terra.db")
LIC_A = os.path.join(LONGE, "licenca.json")
AMB_A = os.path.join(LONGE, "ambiente-a.json")
CHAVE = "AZVC-44ZE-RCMX-7UBN"
FANTASMA = "http://10.10.100.63:8085"            # o endereco medido na maquina do dono (porta fantasma)
falhas: list[str] = []


def portas_livres(quantas: int) -> list[int]:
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


def porta_de(endereco: str) -> int:
    bruto = (endereco or "").strip().rstrip("/")
    for prefixo in ("http://", "https://"):
        if bruto.startswith(prefixo):
            bruto = bruto[len(prefixo):]
    if ":" in bruto:
        try:
            return int(bruto.rpartition(":")[2])
        except ValueError:
            return 0
    return 80


def anuncio_de(base: str) -> dict:
    return json_de(pedir(base + "/api/saude")[1]).get("anuncio") or {}


def semear_central(caminho: str) -> str:
    """A embarcacao, o terra dela e a licenca ATIVA no lado terra — o estado ANTES do terra ligar."""
    c = sqlite3.connect(caminho)
    c.row_factory = sqlite3.Row
    c.execute("INSERT OR REPLACE INTO clientes (id,nome,ativo) VALUES ('emp','Empresa Exemplo',1)")
    c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) "
              "VALUES ('emb-notebook','emp','Notebook','ativa')")
    import terras  # noqa: PLC0415
    tid = terras.criar(c, "Terra do Notebook", "fisico", terra_id="servidor-2")["terra"]["id"]
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id='emb-notebook'", (tid,))
    global CHAVE
    import licenca as licenca_modulo  # noqa: PLC0415
    CHAVE = licenca_modulo.normalizar(CHAVE)
    c.execute("INSERT OR REPLACE INTO licencas (id,chave,embarcacao_id,status,chave_hash,chave_ultimos4,"
              "validade_tipo,maquinas_max) VALUES ('lic-notebook',?,?,'ativa',?,?,'indeterminada',1)",
              (CHAVE, "emb-notebook", hashlib.sha256(CHAVE.encode()).hexdigest(), CHAVE[-4:]))
    c.commit()
    c.close()
    return str(tid)


def endereco_guardado(caminho: str) -> str:
    try:
        return str(json.loads(pathlib.Path(caminho).read_text(encoding="utf-8")).get("endereco") or "")
    except Exception:  # noqa: BLE001
        return ""


def token_no_ambiente(caminho: str) -> str:
    try:
        return str(json.loads(pathlib.Path(caminho).read_text(encoding="utf-8"))
                   .get("LECSOR_TOKEN_INGESTAO") or "").strip()
    except Exception:  # noqa: BLE001
        return ""


print("subindo o LADO TERRA central (D) ...")
log_d = open(os.path.join(LONGE, "central.log"), "wb")
log_a = open(os.path.join(LONGE, "terra.log"), "wb")
env_d = dict(os.environ, LECSOR_BANCO=BANCO_D, LECSOR_BIND="127.0.0.1", LECSOR_PORTA_API=str(PORTA_D),
             LECSOR_SEM_AMBIENTE="1", LECSOR_AMBIENTE_ARQUIVO=os.path.join(LONGE, "ambiente-d.json"),
             PYTHONUNBUFFERED="1")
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
    ok(pronto, "o lado terra central subiu")
    for _ in range(60):
        try:
            with sqlite3.connect(BANCO_D) as c:
                c.execute("SELECT 1 FROM clientes LIMIT 1")
            break
        except sqlite3.Error:
            time.sleep(0.5)
    terra_id = semear_central(BANCO_D)
    print(f"  ...  central semeada: emb-notebook, terra {terra_id}")

    # O ESTADO MEDIDO NO DONO: licenca JA' ATIVADA (endereco fantasma 8085), diretorio no central,
    # SEM token de ingestao em lugar nenhum. Nada aqui e' gesto de quem instala: e' o que ficou gravado.
    pathlib.Path(LIC_A).write_text(json.dumps({
        "chave": CHAVE, "licenca_id": "lic-notebook", "embarcacao_id": "emb-notebook",
        "embarcacao_nome": "Notebook", "cliente_id": "emp", "cliente_nome": "Empresa Exemplo",
        "validade_tipo": "indeterminada", "validade_em": "", "status": "ativa", "motivo": "",
        "maquina": "Engenharia01", "terra_id": terra_id, "diretorio": BASE_D,
        "endereco": FANTASMA, "ativada_em": "2026-12-22T12:00:00+00:00",
        "conferida_em": "2026-12-22T12:00:00+00:00", "origem": "terra"}, ensure_ascii=False, indent=2),
        encoding="utf-8")

    # A ABERTURA REAL DO APP: a porta vai por ARGUMENTO (desktop/servidor.js:218) e o PAPEL pelo ambiente
    # (desktop/configuracao.js:41 -> servidor.js:112). Sem token e sem endereco publico declarado.
    env_a = dict(os.environ, LECSOR_BANCO=BANCO_A, LECSOR_PAPEL="terra", LECSOR_LICENCA=LIC_A,
                 LECSOR_PORTA_LOCAL=str(PORTA_A), LECSOR_LADO_TERRA_API=BASE_D,
                 LECSOR_SEM_AMBIENTE="1", LECSOR_AMBIENTE_ARQUIVO=AMB_A, PYTHONUNBUFFERED="1")
    for descartavel in ("LECSOR_TOKEN_INGESTAO", "LECSOR_ENDERECO_PUBLICO", "LECSOR_PORTA_API",
                        "LECSOR_BIND", "LECSOR_EMBARCACAO"):
        env_a.pop(descartavel, None)
    print("subindo o TERRA local (A) — ja' ativado, com o endereco fantasma guardado ...")
    pa = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(PORTA_A)], cwd=str(RAIZ),
                          env=env_a, stdout=log_a, stderr=subprocess.STDOUT)
    pronto = False
    for _ in range(40):
        if pedir(BASE_A + "/api/saude", timeout=3)[0] == 200:
            pronto = True
            break
        time.sleep(0.5)
    ok(pronto, "o terra local subiu")

    # A CURA E' NO BOOT e em segundo plano — e o `sou_o_lado_terra` do painel fica verdadeiro ANTES dos
    # outros passos (o papel ja' vale na subida). Esperar SO' por ele mediria a prova no meio da cura
    # (foi o que aconteceu na primeira rodada: o token e o endereco ainda nao tinham sido arrumados).
    # A espera e' pelo estado FINAL: token provisionado, endereco corrigido e anuncio de pe'.
    def anunciado_no_central() -> str:
        with sqlite3.connect(BANCO_D) as c:
            c.row_factory = sqlite3.Row
            linha = c.execute("SELECT endereco FROM terras WHERE id=?", (terra_id,)).fetchone()
        return str((dict(linha).get("endereco") if linha else "") or "")

    an = {}
    for _ in range(60):
        an = anuncio_de(BASE_A)
        guardado_agora = endereco_guardado(LIC_A)
        if (an.get("de_pe") and an.get("sou_o_lado_terra") and token_no_ambiente(AMB_A)
                and porta_de(guardado_agora) == PORTA_A
                and porta_de(anunciado_no_central()) == PORTA_A):
            break
        time.sleep(0.5)

    print("\n(1) o PAPEL da instalacao manda (nao o endereco guardado)")
    ok(bool(an.get("sou_o_lado_terra")), f"o terra se reconhece como lado terra (veio {an.get('sou_o_lado_terra')!r})")
    ok("lado terra" in str(an.get("papel") or ""), f"o painel diz o papel certo (veio {an.get('papel')!r})")

    print("\n(2) o token de ingestao e' provisionado PELA CHAVE, sem passo manual")
    token = token_no_ambiente(AMB_A)
    ok(bool(an.get("token")) and bool(token),
       f"o token existe e ficou guardado no ambiente da instalacao ({len(token)} caracteres)")

    print("\n(3) o endereco guardado passa a ser ONDE ESTA MAQUINA ESCUTA (nada de 8085 fantasma)")
    guardado = endereco_guardado(LIC_A)
    print(f"  ...  endereco guardado depois do boot: {guardado!r} (antes: {FANTASMA!r})")
    ok(guardado != FANTASMA, "o endereco fantasma saiu da licenca")
    ok(porta_de(guardado) == PORTA_A,
       f"o endereco guardado aponta a porta em que este terra escuta ({porta_de(guardado)} x {PORTA_A})")
    no_lado_terra = anunciado_no_central()
    print(f"  ...  anuncio no lado terra: {no_lado_terra!r}")
    ok(porta_de(no_lado_terra) == PORTA_A,
       f"o lado terra guardou o anuncio no endereco que escuta ({no_lado_terra!r})")
    ok(bool(an.get("de_pe")) and not (an.get("faltando") or []),
       f"a saude do terra fica DE PE (de_pe={an.get('de_pe')}, faltando={an.get('faltando')})")

    print("\n(4) o bordo entrega nesse endereco e o front do terra diz BORDO CONECTADO")
    entrega = {"embarcacao_id": "emb-notebook",
               "retrato": {"maquina": "Engenharia01", "versao_app": "0.86.0", "cpu_pct": 9.0,
                           "discos": [{"nome": "hd do radar", "usado_pct": 71.2, "livre_gb": 120.5}]}}
    st, _ = pedir(BASE_A + "/api/saude-do-bordo", entrega, token=token)
    ok(st == 200, f"o bordo entrega a saude no endereco (HTTP {st})")
    d2 = json_de(pedir(BASE_A + "/terra/dados")[1])
    bordo = d2.get("bordo") or {}
    ok(bordo.get("estado") == "conectado", f"o front muda para BORDO CONECTADO (veio {bordo.get('estado')!r})")
    ok(bool(bordo.get("ultimo_sinal")), f"o front mostra o ultimo sinal (veio {bordo.get('ultimo_sinal')!r})")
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
