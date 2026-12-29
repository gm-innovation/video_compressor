#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""092 — A PENDENCIA DECLARA IDADE E ORIGEM, e a limpeza do cadastro de teste tem CAMINHO NOMEADO (Fase 9 da
075, adendo do aceite da 0.98.0, 29/12/2026 16:46).

Fotos do dono (admin 0.98.0, 16:46/16:47):

    "Notebook — Bancada testes 2" com selo "sem retorno do bordo"; `vivo-standby-1901` MARCADA para gravar
    ("1 de 1 marcadas", "HD: sem medição") com a câmera 0 no ar; varredura "pedido:
    2026-12-22T17:13:07+00:00 — aguardando o bordo" (4 dias); "publicada LIGADA / bordo: aguardando";
    "escolha publicada — aguardando o bordo".

Ordem do dono (verbatim): *"câmera de bordo que não reporta mais não pode seguir marcada nem aguardando sem
declaração de idade e origem, e limpeza de cadastro de teste precisa de caminho nomeado com backup, como a
limpeza de 28/12."* Respostas 12–15: marcação fica declarando idade e origem; idade desde o carimbo do
pedido e origem = quem publicou (usuário do admin e máquina, os dois nomeados); **a varredura EXPIRA
declarando a idade**; a limpeza é **botão no admin com backup e auditoria**.

Causa por arquivo:linha (medida):
  * `admin/admin.js:4512-4515` — `marcadasAgora` DERIVADO (`escolhidas.length ? … : c.tipo==='radar'`) e o
    selo só contava "N de M marcadas" (nem origem, nem idade);
  * `admin/admin.js:4391-4395` — a nota da varredura imprimia o carimbo CRU e "aguardando o bordo", sem
    idade nem origem (o pedido de 4 dias parecia de agora);
  * `admin/admin.js:4435` / `:4628-4629` — "bordo: aguardando" sem idade;
  * `admin/admin.js:3086` — o selo dizia só "sem retorno do bordo";
  * `ground/api.py:config_publicada()` — a resposta levava `origem`/`atualizado_em`, mas sem `idade_s` nem o
    teto da pendência;
  * a limpeza do cadastro de teste só existia no roteiro solto (`tools/limpar-cameras-teste.py`).

Rode:  python tests/test-092-a-pendencia-declara-idade-e-origem.py
"""
from __future__ import annotations

import datetime as dt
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

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-092-")
BANCO = os.path.join(LONGE, "pipeline.db")
LICENCA = os.path.join(LONGE, "sem.json")
NOSSA = "emb-bancada"
NOVA = "emb-nova"
OK_EMB = "emb-ja-aplicou"
PROVA = "vivo-standby-1901"
AGORA = dt.datetime.now(dt.timezone.utc)
QUATRO_DIAS = (AGORA - dt.timedelta(days=4)).isoformat()
UM_MINUTO = (AGORA - dt.timedelta(minutes=1)).isoformat()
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


PORTA = portas_livres(1)[0]
BASE = f"http://127.0.0.1:{PORTA}"


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def pedir(url: str, timeout: float = 30.0) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            return e.code, ""
    except Exception as e:  # noqa: BLE001
        return 0, f"{type(e).__name__}: {e}"


def postar(url: str, corpo: dict, timeout: float = 60.0) -> tuple[int, str]:
    dados = json.dumps(corpo).encode("utf-8")
    req = urllib.request.Request(url, data=dados, method="POST",
                                 headers={"Content-Type": "application/json"})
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


def esperar(vezes: int = 60) -> bool:
    for _ in range(vezes):
        if pedir(BASE + "/api/saude", timeout=3)[0] == 200:
            return True
        time.sleep(0.5)
    return False


def esperar_banco() -> None:
    for _ in range(60):
        try:
            with sqlite3.connect(BANCO) as c:
                c.execute("SELECT 1 FROM clientes LIMIT 1")
            return
        except sqlite3.Error:
            time.sleep(0.5)


def subir() -> subprocess.Popen:
    env = dict(os.environ, LECSOR_BANCO=BANCO, LECSOR_BIND="127.0.0.1", LECSOR_PORTA_API=str(PORTA),
               LECSOR_SEM_AMBIENTE="1", LECSOR_AMBIENTE_ARQUIVO=os.path.join(LONGE, "amb.json"),
               LECSOR_LICENCA=LICENCA, PYTHONUNBUFFERED="1")
    for fora in ("LECSOR_TERRA_ID", "LECSOR_LADO_TERRA_API", "LECSOR_EMBARCACAO", "LECSOR_PAPEL",
                 "LECSOR_ENDERECO_PUBLICO", "LECSOR_TOKEN_INGESTAO"):
        env.pop(fora, None)
    arq = open(os.path.join(LONGE, "api.log"), "wb")
    return subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(PORTA)],
                            cwd=str(RAIZ), env=env, stdout=arq, stderr=subprocess.STDOUT)


def semear() -> None:
    """O cadastro do teste: a embarcação da foto (câmera de prova + reais), a embarcação com pedido NOVO e a
    que JÁ APLICOU. Mais o pedido de varredura de 4 dias, publicado por um admin NOMEADO."""
    c = sqlite3.connect(BANCO)
    c.row_factory = sqlite3.Row
    c.execute("INSERT OR REPLACE INTO clientes (id,nome,ativo) VALUES ('emp','Empresa Exemplo',1)")
    for eid, nome in ((NOSSA, "Notebook — Bancada testes 2"), (NOVA, "Bancada nova"), (OK_EMB, "Já aplicou")):
        c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) VALUES (?,'emp',?,'ativa')",
                  (eid, nome))
    # a câmera de PROVA (a que o teste criou) e duas REAIS — uma delas DUPLICADA por rótulo
    for cid, rotulo, tipo in ((PROVA, "vivo-standby-1901", "camera"),
                              ("cam-real-1", "AFN-USB", "camera"),
                              ("cam-real-2", "AFN-USB", "camera")):
        c.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,fluxo_id,rotulo,tipo,ativo,local)"
                  " VALUES (?,?,?,?,?,1,'')", (cid, NOSSA, "fluxo-" + cid, rotulo, tipo))
    # a câmera de prova tem TRANSMISSÃO (é o que a faz "viva" na bancada) — e a duplicata também não pode
    # ser escolhida por engano: a que tem tráfego é a `cam-real-1`.
    c.execute("INSERT INTO transmissoes (id,embarcacao_id,camera_id,criada_em,batimento_em)"
              " VALUES ('t1',?,?,'2026-12-22T17:00:00+00:00','2026-12-22T17:00:00+00:00')",
              (NOSSA, "cam-real-1"))
    # O PEDIDO DE VARREDURA DE 4 DIAS (a foto): publicado pelo admin nomeado, nunca aplicado.
    c.execute("INSERT OR REPLACE INTO config_bordo (embarcacao_id,camera_id,chave,valor,versao,origem,"
              "atualizado_em) VALUES (?,'','varrer','',7,'alexandre@lecsor.com.br',?)", (NOSSA, QUATRO_DIAS))
    # um pedido NOVO (1 min) que ainda não foi aplicado: pendência de verdade, mas dentro do teto.
    c.execute("INSERT OR REPLACE INTO config_bordo (embarcacao_id,camera_id,chave,valor,versao,origem,"
              "atualizado_em) VALUES (?,'','varrer','',3,'alexandre@lecsor.com.br',?)", (NOVA, UM_MINUTO))
    # um pedido NOVO e JÁ APLICADO pelo bordo: não é pendência nenhuma.
    c.execute("INSERT OR REPLACE INTO config_bordo (embarcacao_id,camera_id,chave,valor,versao,origem,"
              "atualizado_em) VALUES (?,'','varrer','',2,'alexandre@lecsor.com.br',?)", (OK_EMB, UM_MINUTO))
    c.execute("INSERT INTO config_aplicada_bordo (embarcacao_id,camera_id,chave,valor,versao,motivo,"
              "atualizado_em,maquina) VALUES (?,'','varrer','',2,'varredura feita: 1 camera nova',?,'PC-1')",
              (OK_EMB, UM_MINUTO))
    c.commit()
    c.close()


print("subindo a instalação (banco de prova) ...")
proc = subir()
try:
    ok(esperar(), "a instalação subiu")
    esperar_banco()
    semear()

    # ---------------------------------------------------------------- 9.B — a varredura expira com idade
    print("== 9.2/RN-47 — a varredura de 4 dias EXPIRA declarando a idade e a origem")
    _, txt = pedir(BASE + "/api/config?embarcacao_id=" + NOSSA)
    cfg = json_de(txt)
    varrer = next((x for x in (cfg.get("chaves") or []) if x.get("chave") == "varrer"), {})
    ok(bool(varrer), "a resposta da config traz a chave `varrer` desta embarcação")
    ok(varrer.get("origem") == "alexandre@lecsor.com.br",
       "a origem do pedido vem NOMEADA (o usuário do admin que publicou)")
    idade = varrer.get("idade_s")
    ok(isinstance(idade, int) and idade >= 3 * 86400,
       f"a idade do pedido vem DECLARADA em segundos (medido: {idade})")
    ok(varrer.get("pendente") is True, "sem aplicação do bordo, o pedido segue pendente")
    ok(varrer.get("expirada") is True,
       "passado o teto (24 h), o pedido de varredura EXPIRA — ruído, não pendência")

    _, txt2 = pedir(BASE + "/api/config?embarcacao_id=" + NOVA)
    varrer_nova = next((x for x in (json_de(txt2).get("chaves") or []) if x.get("chave") == "varrer"), {})
    ok(varrer_nova.get("pendente") is True and varrer_nova.get("expirada") is False,
       "pedido NOVO (1 min) segue pendente e NÃO expirado")

    _, txt3 = pedir(BASE + "/api/config?embarcacao_id=" + OK_EMB)
    varrer_ok = next((x for x in (json_de(txt3).get("chaves") or []) if x.get("chave") == "varrer"), {})
    ok(varrer_ok.get("pendente") is False,
       "pedido que o bordo JÁ aplicou não é pendência (nada de \"aguardando\" eterno)")

    # ------------------------------------------------- 9.D — a limpeza nomeada: em seco, e com backup
    print("== 9.4/RN-48 — a limpeza do cadastro de teste: em SECO, depois com BACKUP e AUDITORIA")
    st, txt4 = postar(BASE + "/api/limpeza-de-teste", {"embarcacao_id": NOSSA, "confirmar": False})
    seco = json_de(txt4)
    ok(st in (200, 201), f"a rota da limpeza respondeu ({st})")
    ok(seco.get("seco") is True, "a limpeza responde em SECO por padrão")
    ok(PROVA in (seco.get("sair") or []), f"a câmera de prova ({PROVA}) entra no que sairia")
    ok(any(x in (seco.get("sair") or []) for x in ("cam-real-1", "cam-real-2")),
       "a DUPLICATA por rótulo entra no que sairia")
    ok(len(seco.get("sair") or []) == 2,
       f"o que sai é só a prova e a duplicata (medido: {seco.get('sair')})")
    with sqlite3.connect(BANCO) as c:
        vivas = [r[0] for r in c.execute("SELECT id FROM cameras WHERE embarcacao_id=?", (NOSSA,))]
    ok(PROVA in vivas, "em SECO nada é apagado (o dono vê antes de decidir)")
    ok(not list(pathlib.Path(LONGE).glob("*.antes-limpeza-*")),
       "em SECO nem o backup é feito (o backup é do ato de apagar)")

    st2, txt5 = postar(BASE + "/api/limpeza-de-teste", {"embarcacao_id": NOSSA, "confirmar": True})
    feito = json_de(txt5)
    ok(st2 in (200, 201), f"a limpeza com confirmação respondeu ({st2})")
    with sqlite3.connect(BANCO) as c:
        depois = [r[0] for r in c.execute("SELECT id FROM cameras WHERE embarcacao_id=?", (NOSSA,))]
    ok(PROVA not in depois, "a câmera de prova saiu do cadastro")
    ok("cam-real-1" in depois, "a câmera de verdade com tráfego FICA (a duplicata sai, não a boa)")
    ok(len(depois) == 1, f"sobrou só a câmera de verdade (medido: {depois})")
    ok(bool(feito.get("backup")), f"o backup foi feito ANTES de apagar ({feito.get('backup')})")
    ok(bool(feito.get("backup")) and pathlib.Path(str(feito.get("backup"))).is_file(),
       "o arquivo de backup existe no disco (consistente, pela API do sqlite)")
    caminho_backup = str(feito.get("backup") or "")
    n_backup = -1
    if caminho_backup and pathlib.Path(caminho_backup).is_file():
        with sqlite3.connect(caminho_backup) as cb:
            n_backup = cb.execute("SELECT COUNT(*) FROM cameras WHERE embarcacao_id=?",
                                  (NOSSA,)).fetchone()[0]
    ok(n_backup == 3, f"o backup tem o cadastro de ANTES (3 câmeras; medido: {n_backup})")
    with sqlite3.connect(BANCO) as c:
        aud = c.execute(
            "SELECT COUNT(*) FROM auditoria_acesso WHERE acao='dados_de_teste_apagados'").fetchone()[0]
    ok(aud >= 1, "a limpeza deixa UMA linha na auditoria (a trilha de quem apagou o que)")

    # ----------------------------------------------------- fonte: a TELA declara idade e origem (arquivo:linha)
    print("== a TELA do admin declara idade e origem (conferência na fonte, arquivo:linha)")
    js = (RAIZ / "admin" / "admin.js").read_text(encoding="utf-8")
    ok("function idadeHumana(" in js and "function deQuemEQuando(" in js,
       "a tela tem os dois declaradores (idade e origem)")
    ok("EXPIRADO" in js and "idadeHumana(pedidoVarrer.idade_s)" in js,
       "a nota da varredura declara a idade e o EXPIRADO (não só o carimbo cru)")
    ok("'sem retorno do bordo' + (carimbo" in js,
       "o selo de silêncio declara a idade do último retrato")
    ok("/api/limpeza-de-teste" in js and "limpar cadastro de teste" in js,
       "o botão da limpeza (caminho nomeado) existe na tela do admin")
finally:
    try:
        proc.terminate()
        proc.wait(timeout=15)
    except Exception:  # noqa: BLE001
        try:
            proc.kill()
        except Exception:  # noqa: BLE001
            pass

print()
if falhas:
    print("== resultado ==\nFALHOU (%d):" % len(falhas))
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("== resultado ==\nOK — a pendência declara idade e origem, e a limpeza do teste tem caminho nomeado.")
