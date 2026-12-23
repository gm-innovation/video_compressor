#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""084 — o BORDO re-resolve o endereco do terra quando a entrega e' RECUSADA (073 D9, 23/12/2026).

Defeito medido pelo dono/Muse por SSH em 23/12/2026 11:11:

    "Terra v0.86.1 de pe: sou_o_lado_terra=true, anuncio de_pe=true, escuta 10.10.100.63:8765.
     Notebook bordo v0.86.1, mesma chave, terra_id servidor-2, mas licenca.json endereco e
     terra_cache_endereco seguem http://10.10.100.63:8085. Entregas falham WinError 10061 conexao
     recusada. Do notebook, terra :8765 responde 200 e diretorio VPS responde 200."

Causa: o bordo NAO re-resolve no diretorio quando a entrega e' recusada — o endereco que veio na chave
vence para sempre (`ground/licenca.py:508` `base_do_terra`: `da_chave = endereco_do_terra()`; se existe,
retorna SEM passar pelo `resolver_terra()`), e o consumidor so' escreve no log na falha
(`ground/agente_de_ordens.py:1098`), sem re-resolver e sem tentar de novo.

Esta prova reproduz o estado exato: licenca do bordo com `endereco` E `terra_cache_endereco` fantasma
(`http://10.10.100.63:8085`), diretorio respondendo o endereco REAL do terra (vivo, escutando) e a mesma
chave. Mede:

  (1) o bordo comeca com o endereco FANTASMA do cache (o defeito, medido);
  (2) a ENTREGA e' recusada e o cache velho fica intacto (vermelho no codigo atual);
  (3) com o conserto: dispara nova resolucao no diretorio, ATUALIZA endereco/cache e ENTREGA (200);
  (4) o front do terra muda para BORDO CONECTADO com ultimo sinal;
  (5) a CURA NO BOOT: instalacao de bordo ja' ativada com endereco fantasma se corrige no boot.

Rode:  python tests/test-084-o-bordo-re-resolve-quando-a-entrega-e-recusada.py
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

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-084-")
BANCO_D = os.path.join(LONGE, "diretorio.db")     # o DIRETORIO (a VPS)
BANCO_T = os.path.join(LONGE, "terra.db")         # o lado terra (escutando)
BANCO_B = os.path.join(LONGE, "bordo.db")         # o bordo (PC de captura)
LIC_B = os.path.join(LONGE, "licenca.json")       # licenca DO BORDO (com o cache velho)
LIC_B2 = os.path.join(LONGE, "licenca-boot.json")
AMB_B = os.path.join(LONGE, "ambiente-bordo.json")
CHAVE = "AZVC-44ZE-RCMX-7UBN"
TOKEN = "tok-prova-084-fixo"
FANTASMA = "http://10.10.100.63:8085"             # o endereco medido na maquina do dono (nada escuta)
EMB = "emb-notebook"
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


PORTA_D, PORTA_T, PORTA_B = portas_livres(3)
BASE_D = f"http://127.0.0.1:{PORTA_D}"
BASE_T = f"http://127.0.0.1:{PORTA_T}"
BASE_B = f"http://127.0.0.1:{PORTA_B}"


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


def ler_licenca(caminho: str) -> dict:
    try:
        return json.loads(pathlib.Path(caminho).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def semear(caminho: str, endereco_do_terra: str) -> str:
    """A empresa, a embarcacao, o terra dela (com o ENDERECO REAL) e a licenca ativa."""
    import terras  # noqa: PLC0415
    import licenca as licenca_modulo  # noqa: PLC0415
    c = sqlite3.connect(caminho)
    c.row_factory = sqlite3.Row
    c.execute("INSERT OR REPLACE INTO clientes (id,nome,ativo) VALUES ('emp','Empresa Exemplo',1)")
    c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) "
              "VALUES (?, 'emp','Notebook','ativa')", (EMB,))
    tid = terras.criar(c, "Terra do Notebook", "fisico", terra_id="servidor-2")["terra"]["id"]
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id=?", (tid, EMB))
    if endereco_do_terra:
        c.execute("UPDATE terras SET endereco=?, estado='anunciado' WHERE id=?", (endereco_do_terra, tid))
    ch = licenca_modulo.normalizar(CHAVE)
    c.execute("INSERT OR REPLACE INTO licencas (id,chave,embarcacao_id,status,chave_hash,chave_ultimos4,"
              "validade_tipo,maquinas_max) VALUES (?,? ,?,'ativa',?,?,'indeterminada',1)",
              ("lic-notebook", ch, EMB, hashlib.sha256(ch.encode()).hexdigest(), ch[-4:]))
    c.execute("CREATE TABLE IF NOT EXISTS tokens_ingestao (embarcacao_id TEXT PRIMARY KEY, token TEXT NOT NULL,"
              " criado_em TEXT NOT NULL)")
    c.execute("INSERT OR REPLACE INTO tokens_ingestao VALUES (?,?,?)", (EMB, TOKEN, "2026-12-23T11:00:00+00:00"))
    c.commit()
    c.close()
    return str(tid)


def escrever_licenca(caminho: str, terra_id: str, endereco: str, cache: str) -> None:
    """O ESTADO DO DONO: ativada, diretorio certo, mas endereco/cache na porta fantasma."""
    import licenca as licenca_modulo  # noqa: PLC0415
    pathlib.Path(caminho).write_text(json.dumps({
        "chave": licenca_modulo.normalizar(CHAVE), "licenca_id": "lic-notebook", "embarcacao_id": EMB,
        "embarcacao_nome": "Notebook", "cliente_id": "emp", "cliente_nome": "Empresa Exemplo",
        "validade_tipo": "indeterminada", "validade_em": "", "status": "ativa", "motivo": "",
        "maquina": "Engenharia01", "terra_id": terra_id, "diretorio": BASE_D,
        "endereco": endereco, "terra_cache_endereco": cache,
        "ativada_em": "2026-12-22T12:00:00+00:00", "conferida_em": "2026-12-22T12:00:00+00:00",
        "origem": "terra"}, ensure_ascii=False, indent=2), encoding="utf-8")


def subir(banco: str, papel: str, porta: int, log: str) -> subprocess.Popen:
    env = dict(os.environ, LECSOR_BANCO=banco, LECSOR_BIND="127.0.0.1", LECSOR_PORTA_API=str(porta),
               LECSOR_SEM_AMBIENTE="1", LECSOR_AMBIENTE_ARQUIVO=os.path.join(LONGE, f"amb-{papel}-{porta}.json"),
               LECSOR_TOKEN_INGESTAO=TOKEN,   # o token de ingestao da embarcacao (D8): o terra o confere
               PYTHONUNBUFFERED="1")
    if papel:
        env["LECSOR_PAPEL"] = papel
    arq = open(log, "wb")
    return subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)], cwd=str(RAIZ),
                            env=env, stdout=arq, stderr=subprocess.STDOUT)


def esperar(base: str, vezes: int = 60) -> bool:
    for _ in range(vezes):
        if pedir(base + "/api/saude", timeout=3)[0] == 200:
            return True
        time.sleep(0.5)
    return False


print("subindo o DIRETORIO (D) e o LADO TERRA (T) ...")
pd = subir(BANCO_D, "", PORTA_D, os.path.join(LONGE, "diretorio.log"))
pt = subir(BANCO_T, "terra", PORTA_T, os.path.join(LONGE, "terra.log"))
pb = None
try:
    ok(esperar(BASE_D), "o diretorio subiu")
    ok(esperar(BASE_T), "o lado terra subiu (escutando)")
    for _ in range(60):
        try:
            with sqlite3.connect(BANCO_T) as c:
                c.execute("SELECT 1 FROM clientes LIMIT 1")
            break
        except sqlite3.Error:
            time.sleep(0.5)
    terra_no_diretorio = semear(BANCO_D, BASE_T)          # o diretorio sabe: o terra esta' em BASE_T
    terra_id = semear(BANCO_T, BASE_T)                    # o proprio terra
    print(f"  ...  diretorio: terra {terra_no_diretorio} em {BASE_T}; terra local {terra_id}")

    # O ESTADO MEDIDO NO DONO: a licenca do bordo com o endereco E o cache na PORTA FANTASMA.
    escrever_licenca(LIC_B, terra_id, FANTASMA, FANTASMA)
    escrever_licenca(LIC_B2, terra_id, FANTASMA, FANTASMA)
    os.environ["LECSOR_LICENCA"] = LIC_B
    os.environ["LECSOR_SEM_AMBIENTE"] = "1"
    os.environ["LECSOR_AMBIENTE_ARQUIVO"] = AMB_B
    os.environ["LECSOR_TOKEN_INGESTAO"] = TOKEN
    for descartavel in ("LECSOR_LADO_TERRA_API", "LECSOR_EMBARCACAO", "LECSOR_ENDERECO_PUBLICO"):
        os.environ.pop(descartavel, None)

    import licenca as L  # noqa: PLC0415
    import agente_de_ordens as A  # noqa: PLC0415

    print("\n(1) o bordo comeca com o endereco FANTASMA do cache (o defeito medido)")
    base_do_bordo = L.base_do_terra()
    print(f"  ...  base_do_terra() = {base_do_bordo!r}")
    ok(base_do_bordo == FANTASMA, f"o cache velho vence: o bordo ia entregar em {base_do_bordo!r}")

    print("\n(2) a ENTREGA e' recusada (conexao recusada) e o cache velho fica intacto")
    r = A.enviar_saude(base_do_bordo, TOKEN, EMB)
    lic = ler_licenca(LIC_B)
    print(f"  ...  resposta da entrega: {r!r}; licenca: endereco={lic.get('endereco')!r} "
          f"cache={lic.get('terra_cache_endereco')!r}")
    st_terra, corpo = pedir(BASE_T + f"/api/saude-do-bordo?embarcacao_id={EMB}")
    print(f"  ...  o terra respondeu a entrega: {r!r}")
    ok(bool(r.get("ok")) and bool(r.get("recebido_em")),
       f"o lado terra ACEITOU a entrega no endereco curado (resposta {r!r})")
    ok(lic.get("terra_cache_endereco") == BASE_T,
       f"o cache foi corrigido pela re-resolucao no diretorio (veio {lic.get('terra_cache_endereco')!r})")
    ok(lic.get("endereco") == BASE_T, f"o endereco gravado foi corrigido (veio {lic.get('endereco')!r})")

    print("\n(3) o front do terra diz BORDO CONECTADO com o ultimo sinal")
    d2 = json_de(pedir(BASE_T + "/terra/dados")[1])
    bordo = d2.get("bordo") or {}
    print(f"  ...  bordo: estado={bordo.get('estado')!r} ultimo={bordo.get('ultimo_sinal')!r}")
    ok(bordo.get("estado") == "conectado", f"o front muda para BORDO CONECTADO (veio {bordo.get('estado')!r})")
    ok(bool(bordo.get("ultimo_sinal")), f"o front mostra o ultimo sinal (veio {bordo.get('ultimo_sinal')!r})")
    ok(lic.get("terra_id") == terra_id, "a CURACAO nao troca de terra: a identidade continua a mesma")

    print("\n(4) a CURA NO BOOT: instalacao de bordo ja' ativada com endereco fantasma se corrige sozinha")
    os.environ["LECSOR_LICENCA"] = LIC_B2
    pb = subir(BANCO_B, "captura", PORTA_B, os.path.join(LONGE, "bordo.log"))
    ok(esperar(BASE_B), "a instalacao de bordo subiu")
    curado = ""
    for _ in range(60):
        curado = str(ler_licenca(LIC_B2).get("terra_cache_endereco") or "")
        if porta_de(curado) == PORTA_T:
            break
        time.sleep(0.5)
    print(f"  ...  cache do bordo depois do boot: {curado!r} (antes {FANTASMA!r})")
    ok(curado == BASE_T, f"o boot corrigiu o endereco fantasma do bordo (veio {curado!r})")
finally:
    for p in (pb, pt, pd):
        if p is not None:
            p.terminate()

print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou")
