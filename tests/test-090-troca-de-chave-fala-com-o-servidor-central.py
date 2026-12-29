#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""090 — a TROCA DE CHAVE fala com o SERVIDOR CENTRAL e diz o que mediu (D15/F7, 29/12/2026).

Defeito medido pelo dono no ACEITE da 0.96.0 (29/12/2026 14:06-14:11, Servidor 2 terra, 10.10.100.25):

    "trocar a chave do terra para a chave da embarcacao bancada falha duas vezes com «nao falei com o
     lado terra (TimeoutError)». No mesmo minuto, o navegador da mesma maquina abre
     http://187.127.60.250:8085 e carrega o painel central ... Rede da maquina e central estao de pe; o
     timeout e' do app."

Causa por arquivo:linha: `_trocar_licenca.ativar` mandava o POST **sem `base`** (`ground/api.py`), e o
endereco acabava vindo do **cache da propria licenca** (`licenca.base_do_terra` -> `endereco_do_terra`,
`ground/licenca.py`) — o endereco do terra de DESTINO, que depois da troca de IP da maquina ficou fora do
ar. A regra do resto do produto (RN-22, `endereco_do_diretorio`, a MESMA que a retomada do token usa) nao
era consultada: a troca pendurava o teto inteiro num endereco que nao atende.

Esta prova mede, com um CENTRAL de verdade respondendo `/api/licenca/ativar`:

  (A) o DEFEITO DO DONO — a licenca presa no endereco que nao atende (o "preto" `192.0.2.1`, TEST-NET-1:
      o connect fica pendurado ate' o teto e estoura) e o diretorio apontando o CENTRAL VIVO. A troca tem
      de ACERTAR o central, trocar a chave e declarar o endereco e o tempo (vermelho no codigo antigo:
      o POST ia para o endereco do cache e pendurava 15 s).
  (B) a RE-RESOLUCAO (F7.2) — diretorio guardado fora do ar + o lado terra que o ambiente declara VIVO: a
      troca tenta o guardado, depois o do ambiente, e ACERTA (duas tentativas declaradas).
  (C) a FALHA DECLARADA (F7.3) — nenhum central atende: a troca falha dizendo "SERVIDOR CENTRAL", os
      enderecos tentados, os segundos e o motivo medido, sem a expressao "lado terra", e a chave antiga
      continua valendo (nada e' trocado).

Rode:  python tests/test-090-troca-de-chave-fala-com-o-servidor-central.py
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

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-090-")
BANCO_CENTRAL = os.path.join(LONGE, "central.db")        # o SERVIDOR CENTRAL (o diretorio, na VPS)
BANCO_A = os.path.join(LONGE, "maquina-a.db")            # a maquina do DEFEITO (terra do dono)
BANCO_B = os.path.join(LONGE, "maquina-b.db")
BANCO_C = os.path.join(LONGE, "maquina-c.db")
LIC_A = os.path.join(LONGE, "licenca-a.json")
LIC_B = os.path.join(LONGE, "licenca-b.json")
LIC_C = os.path.join(LONGE, "licenca-c.json")

CHAVE_VELHA = "AZVC-44ZE-RCMX-7UBN"                     # a chave que ja' estava nesta maquina
CHAVE_NOVA = "MHKP-2TTD-9QWR-4VXE"                      # a chave da EMBARCACAO BANCADA
EMB = "emb-bancada2"
TOKEN = "tok-prova-090-fixo"
PRETO = "http://192.0.2.1:8085"                         # RFC 5737/TEST-NET-1: nao atende, connect pendura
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


PORTA_CENTRAL, PORTA_A, PORTA_B, PORTA_C, MORTA_1, MORTA_2 = portas_livres(6)
BASE_CENTRAL = f"http://127.0.0.1:{PORTA_CENTRAL}"
BASE_A = f"http://127.0.0.1:{PORTA_A}"
BASE_B = f"http://127.0.0.1:{PORTA_B}"
BASE_C = f"http://127.0.0.1:{PORTA_C}"
MORTO_1 = f"http://127.0.0.1:{MORTA_1}"                 # porta fechada: recusa na hora
MORTO_2 = f"http://127.0.0.1:{MORTA_2}"
BASE_TERRA_DO_CENTRAL = f"http://127.0.0.1:{PORTA_A}"   # onde o central acha o terra desta embarcacao


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def pedir(url: str, dados: dict | None = None, timeout: float = 30.0) -> tuple[int, str]:
    corpo = json.dumps(dados).encode("utf-8") if dados is not None else None
    req = urllib.request.Request(url, data=corpo, method="POST" if corpo else "GET")
    if corpo:
        req.add_header("Content-Type", "application/json")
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


def ler_licenca(caminho: str) -> dict:
    try:
        return json.loads(pathlib.Path(caminho).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def semear_central(caminho: str) -> None:
    """O CENTRAL: empresa, embarcacao BANCADA, o terra dela (servidor-2) e a licenca da CHAVE NOVA."""
    import terras  # noqa: PLC0415
    import licenca as licenca_modulo  # noqa: PLC0415
    c = sqlite3.connect(caminho)
    c.row_factory = sqlite3.Row
    c.execute("INSERT OR REPLACE INTO clientes (id,nome,ativo) VALUES ('emp','Empresa Exemplo',1)")
    c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) "
              "VALUES (?, 'emp','Bancada testes 2','ativa')", (EMB,))
    tid = terras.criar(c, "Servidor 2", "fisico", terra_id="servidor-2")["terra"]["id"]
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id=?", (tid, EMB))
    c.execute("UPDATE terras SET endereco=?, estado='anunciado' WHERE id=?",
              (BASE_TERRA_DO_CENTRAL, tid))
    ch = licenca_modulo.normalizar(CHAVE_NOVA)
    c.execute("INSERT OR REPLACE INTO licencas (id,chave,embarcacao_id,status,chave_hash,chave_ultimos4,"
              "validade_tipo,maquinas_max) VALUES ('lic-bancada',?,?,'ativa',?,?,'indeterminada',1)",
              (ch, EMB, hashlib.sha256(ch.encode()).hexdigest(), ch[-4:]))
    c.execute("CREATE TABLE IF NOT EXISTS tokens_ingestao (embarcacao_id TEXT PRIMARY KEY, token TEXT NOT NULL,"
              " criado_em TEXT NOT NULL)")
    c.execute("INSERT OR REPLACE INTO tokens_ingestao VALUES (?,?,?)", (EMB, TOKEN, "2026-12-29T14:00:00+00:00"))
    c.commit()
    c.close()


def escrever_licenca(caminho: str, endereco: str, diretorio: str) -> None:
    """A maquina ATIVADA com a chave velha: `endereco` e' o cache (no defeito do dono, o que NAO atende)."""
    import licenca as licenca_modulo  # noqa: PLC0415
    pathlib.Path(caminho).write_text(json.dumps({
        "chave": licenca_modulo.normalizar(CHAVE_VELHA), "licenca_id": "lic-velha",
        "embarcacao_id": "emb-antiga", "embarcacao_nome": "Embarcacao antiga", "cliente_id": "emp",
        "cliente_nome": "Empresa Exemplo", "validade_tipo": "indeterminada", "validade_em": "",
        "status": "ativa", "motivo": "", "maquina": "Servidor2", "terra_id": "servidor-2",
        "diretorio": diretorio, "endereco": endereco, "terra_cache_endereco": endereco,
        "ativada_em": "2026-12-29T13:00:00+00:00", "conferida_em": "2026-12-29T13:00:00+00:00",
        "origem": "terra"}, ensure_ascii=False, indent=2), encoding="utf-8")


def escrever_licenca_vazia(caminho: str) -> None:
    """Antes do boot: sem chave e sem diretorio, para a CURA DE BOOT nao mexer no estado sob prova."""
    pathlib.Path(caminho).write_text("{}", encoding="utf-8")


def subir(banco: str, porta: int, log: str, licenca: str, lado_terra: str) -> subprocess.Popen:
    env = dict(os.environ, LECSOR_BANCO=banco, LECSOR_BIND="127.0.0.1", LECSOR_PORTA_API=str(porta),
               LECSOR_SEM_AMBIENTE="1", LECSOR_AMBIENTE_ARQUIVO=os.path.join(LONGE, f"amb-{porta}.json"),
               LECSOR_LICENCA=licenca, LECSOR_LADO_TERRA_API=lado_terra, LECSOR_TOKEN_INGESTAO=TOKEN,
               LECSOR_LICENCA_ONZE="", PYTHONUNBUFFERED="1")
    for fora in ("LECSOR_TERRA_ID", "LECSOR_EMBARCACAO", "LECSOR_ENDERECO_PUBLICO"):
        env.pop(fora, None)
    arq = open(log, "wb")
    return subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)], cwd=str(RAIZ),
                            env=env, stdout=arq, stderr=subprocess.STDOUT)


def esperar(base: str, vezes: int = 60) -> bool:
    for _ in range(vezes):
        if pedir(base + "/api/saude", timeout=3)[0] == 200:
            return True
        time.sleep(0.5)
    return False


def esperar_banco(banco: str) -> None:
    for _ in range(60):
        try:
            with sqlite3.connect(banco) as c:
                c.execute("SELECT 1 FROM clientes LIMIT 1")
            return
        except sqlite3.Error:
            time.sleep(0.5)


print("subindo o SERVIDOR CENTRAL e as 3 maquinas sob prova ...")
pc = subir(BANCO_CENTRAL, PORTA_CENTRAL, os.path.join(LONGE, "central.log"), os.path.join(LONGE, "sem.json"),
           "")
processos = [pc]
try:
    ok(esperar(BASE_CENTRAL), "o servidor central subiu")
    esperar_banco(BANCO_CENTRAL)
    semear_central(BANCO_CENTRAL)
    print(f"  ...  central em {BASE_CENTRAL}; a licenca da BANCADA ({CHAVE_NOVA[-4:]}) e o terra "
          f"servidor-2 (anunciado em {BASE_TERRA_DO_CENTRAL})")

    # As 3 maquinas sob prova sobem com a licenca VAZIA (o boot nao cura nada antes da hora: o estado
    # medido no dono — o cache velho na licenca — e' escrito DEPOIS do boot, como estava la').
    for caminho in (LIC_A, LIC_B, LIC_C):
        escrever_licenca_vazia(caminho)
    pa = subir(BANCO_A, PORTA_A, os.path.join(LONGE, "a.log"), LIC_A, BASE_CENTRAL)
    pb = subir(BANCO_B, PORTA_B, os.path.join(LONGE, "b.log"), LIC_B, BASE_CENTRAL)
    pcc = subir(BANCO_C, PORTA_C, os.path.join(LONGE, "c.log"), LIC_C, MORTO_2)
    processos += [pa, pb, pcc]
    ok(esperar(BASE_A), "a maquina A subiu (a do defeito do dono)")
    ok(esperar(BASE_B), "a maquina B subiu")
    ok(esperar(BASE_C), "a maquina C subiu")

    print("\n(A) DEFEITO DO DONO: a licenca presa no endereco que NAO atende e o central VIVO")
    escrever_licenca(LIC_A, PRETO, BASE_CENTRAL)
    print(f"  ...  licenca: endereco={PRETO} (nao atende) e diretorio={BASE_CENTRAL} (o central)")
    t0 = time.monotonic()
    cod, corpo = pedir(BASE_A + "/api/licenca/trocar", {"chave": CHAVE_NOVA})
    levou = time.monotonic() - t0
    j = json_de(corpo)
    print(f"  ...  troca: http {cod} em {levou:.1f}s; {json.dumps(j, ensure_ascii=False)[:400]}")
    ok(cod == 200 and bool(j.get("ok")), "a troca ACERTA o servidor central (vermelho no codigo antigo)")
    lic = ler_licenca(LIC_A)
    ok(str(lic.get("chave", "")).replace("-", "") == CHAVE_NOVA.replace("-", ""),
       f"a chave desta maquina passou a ser a NOVA (veio {lic.get('chave')!r})")
    central = j.get("central") or {}
    tentativas = central.get("tentativas") or []
    usados = [str(t.get("endereco") or "") for t in tentativas]
    print(f"  ...  central: {json.dumps(central, ensure_ascii=False)}")
    ok(BASE_CENTRAL in usados, f"a validacao foi feita NO CENTRAL (tentados: {usados})")
    ok(PRETO not in usados, "o endereco do cache velho (o que NAO atende) NAO foi usado")
    ok(int(central.get("teto") or 0) == 15, f"a troca declara o teto de 15 s (veio {central.get('teto')!r})")
    ok(bool(tentativas) and bool(tentativas[-1].get("ok")), "a tentativa vencedora esta' declarada com ok")
    ok(str(lic.get("endereco") or "") == BASE_TERRA_DO_CENTRAL,
       f"o endereco do cache velho foi SUBSTITUIDO pelo que o central respondeu (veio {lic.get('endereco')!r})")

    print("\n(B) RE-RESOLUCAO (F7.2): o diretorio guardado fora do ar e o do ambiente VIVO")
    escrever_licenca(LIC_B, MORTO_1, MORTO_1)
    print(f"  ...  licenca: diretorio={MORTO_1} (porta fechada) e o ambiente declara {BASE_CENTRAL}")
    cod, corpo = pedir(BASE_B + "/api/licenca/trocar", {"chave": CHAVE_NOVA})
    j = json_de(corpo)
    central = j.get("central") or {}
    tentativas = central.get("tentativas") or []
    usados = [str(t.get("endereco") or "") for t in tentativas]
    print(f"  ...  troca: http {cod}; tentativas={json.dumps(tentativas, ensure_ascii=False)}")
    ok(cod == 200 and bool(j.get("ok")), "a troca acerta o central VIVO depois do endereco guardado falhar")
    ok(usados[:2] == [MORTO_1, BASE_CENTRAL],
       f"tentou o guardado e DEPOIS o do ambiente, nesta ordem (veio {usados})")
    ok(str(ler_licenca(LIC_B).get("chave") or "").replace("-", "") == CHAVE_NOVA.replace("-", ""),
       "a chave foi trocada tambem na maquina B")

    print("\n(C) FALHA DECLARADA (F7.3): nenhum central atende — a tela NOMEIA o que foi tentado")
    escrever_licenca(LIC_C, MORTO_1, MORTO_1)
    cod, corpo = pedir(BASE_C + "/api/licenca/trocar", {"chave": CHAVE_NOVA})
    j = json_de(corpo)
    erro = str(j.get("erro") or "")
    print(f"  ...  troca: http {cod}; erro={erro!r}")
    ok(cod == 502 and not j.get("ok"), "a troca falha declarando sem-rede (http 502)")
    ok("SERVIDOR CENTRAL" in erro.upper(), "a mensagem NOMEIA o servidor central")
    ok(MORTO_1 in erro and MORTO_2 in erro, "a mensagem nomeia OS ENDERECOS tentados")
    ok("lado terra" not in erro.lower(), "a mensagem NAO diz 'lado terra' (o que confundia o dono)")
    ok("teto de 15s" in erro, "a mensagem declara o teto medido (15 s)")
    ok("em " in erro and "s:" in erro, "a mensagem declara o TEMPO de cada tentativa")
    ok(str(ler_licenca(LIC_C).get("chave") or "").replace("-", "") == CHAVE_VELHA.replace("-", ""),
       "a chave antiga CONTINUA valendo (nada foi trocado na falha)")
finally:
    for p in processos:
        p.terminate()

print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou")
