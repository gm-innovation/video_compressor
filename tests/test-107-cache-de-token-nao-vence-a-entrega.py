#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""107 — NENHUM CACHE DE TOKEN VENCE A ENTREGA (075 F15; ordem do dono, 30/12/2026 11:43).

Ordem do dono, verbatim: *"precisa resolver agora essa questão de cache, de usar token antigo, e cuidar pra
que isso não aconteça mais"*. E o detalhe que a frente tinha de provar:

  - *"nenhum cache de token sobrevive a troca de chave, troca de embarcação ou 401: token recusado é
    descartado na hora, retomado pela chave no diretório e a mesma entrega é repetida com o token novo.
    Cache velho nunca veta nem atrasa a entrega"* → **RN-65** e **RN-63**;
  - *"token do pacote/instalador nunca é apresentado como credencial válida"* → **RN-64** (e o portão do
    build, **RN-67**);
  - *"recusa repetida vira alerta nomeado com a ação que resolve"* → **RN-66**;
  - *"regressão permanente na suíte: troca de chave, troca de embarcação, rotação de token e 401 nunca
    deixam cache antigo mandando"*.

Estado montado = o REAL: DIRETORIO (VPS) + TERRA (Servidor 2) em bancos de verdade, `licenca.json` desta
máquina, `ambiente.json` desta instalação e o `_token_do_bordo`/`_descartar_token_recusado` do produto.

    python tests/test-107-cache-de-token-nao-vence-a-entrega.py
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import shutil
import sqlite3
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-098-")
DIR_T = pathlib.Path(LONGE) / "diretorio"        # a VPS (o diretorio/central)
TERRA_T = pathlib.Path(LONGE) / "terra"          # o Servidor 2 (o terra local)
for d in (DIR_T, TERRA_T):
    d.mkdir(parents=True, exist_ok=True)
DIR_BANCO, TERRA_BANCO = str(DIR_T / "pipeline.db"), str(TERRA_T / "pipeline.db")
TERRA_LIC = str(TERRA_T / "licenca.json")
AMBIENTE = pathlib.Path(LONGE) / "ambiente.json"

CHAVE = "AZVC-44ZE-RCMX-7UBN"                    # o pareamento do teste 2 (`Bancada testes 2` / Notebook)
ENDERECO_TERRA = "http://10.10.100.25:8765"      # o que o Servidor 2 mede de si
ENDERECO_VPS = "http://187.127.60.250:8085"      # o que a VPS mede de si
PEGADA = "DESKTOP-83326N1-50f06fba"              # RN-45: a identidade fisica do Servidor 2
EMB, EMB_VELHA = "Bancada testes 2", "bancada"

os.environ["LECSOR_PAPEL"] = "terra"
os.environ["LECSOR_LICENCA"] = TERRA_LIC
os.environ["LECSOR_BANCO"] = TERRA_BANCO
os.environ["LECSOR_LADO_TERRA_API"] = ENDERECO_VPS
os.environ["LECSOR_AMBIENTE_ARQUIVO"] = str(AMBIENTE)
os.environ.pop("LECSOR_TOKEN_INGESTAO", None)
os.environ.pop("LECSOR_EMBARCACAO", None)
os.environ.pop("LECSOR_TOKEN_ORIGEM", None)

FALHAS: list = []


def ok(cond, texto):
    print(("   OK  " if cond else "  FALHA") + " " + texto)
    if not cond:
        FALHAS.append(texto)


def _hash(chave: str) -> str:
    return hashlib.sha256(str(chave).strip().upper().encode("utf-8")).hexdigest()


def montar_banco(caminho: str) -> None:
    c = sqlite3.connect(caminho)
    for sql in sorted((RAIZ / "db").glob("schema*.sql")):
        try:
            c.executescript(sql.read_text(encoding="utf-8"))
            c.commit()
        except sqlite3.Error:
            c.rollback()
    c.close()
    try:
        with sqlite3.connect(caminho) as cc:
            cc.execute("ALTER TABLE embarcacoes ADD COLUMN uid TEXT DEFAULT ''")
    except sqlite3.Error:
        pass
    import terras as terras_modulo
    with sqlite3.connect(caminho) as cc:
        terras_modulo.garantir_schema(cc)


def semear_diretorio(caminho: str) -> None:
    c = sqlite3.connect(caminho)
    c.execute("INSERT INTO clientes (id,nome) VALUES ('lecsor','LECSOR (interno)')")
    c.execute("""INSERT INTO embarcacoes (id,cliente_id,nome,estado,uid,terra_id) VALUES
                 ('bancada','lecsor','Bancada de testes (propria)','em operacao','bancada','vps-principal'),
                 ('Bancada testes 2','lecsor','Notebook','em operacao','Bancada testes 2','servidor-2')""")
    cols = "id,nome,tipo,endereco,estado,criado_em,anunciado_em,maquina"
    for tid, nome, tipo, end, maq in (("vps-principal", "VPS principal", "vps", ENDERECO_VPS, ""),
                                      ("servidor-2", "Servidor 2", "fisico", ENDERECO_TERRA, PEGADA)):
        c.execute("INSERT INTO terras (" + cols + ") VALUES (?,?,?,?,?,?,?,?)",
                  (tid, nome, tipo, end, "anunciado", "2026-12-21T20:11:23+00:00",
                   "2026-12-30T14:22:28+00:00", maq))
    c.execute("""INSERT INTO licencas (id,chave,embarcacao_id,validade_tipo,validade_em,maquinas_max,
                                       status,motivo,chave_hash,chave_ultimos4)
                 VALUES ('lic-do-notebook',?,'Bancada testes 2','indeterminada','',1,'ativa','',?,?)""",
              (_hash(CHAVE), _hash(CHAVE), "7UBN"))
    c.commit()
    c.close()


montar_banco(DIR_BANCO)
montar_banco(TERRA_BANCO)
semear_diretorio(DIR_BANCO)

import licenca            # noqa: E402
import api                # noqa: E402


def central(rota: str, corpo: dict | None = None, base: str = "", segundos=None, **kw) -> dict:
    """O SERVIDOR CENTRAL de verdade: as mesmas rotas/funcoes do produto, no banco do diretorio."""
    corpo = corpo or {}
    guardado = api.BANCO
    try:
        api.BANCO = DIR_BANCO
        if rota == "/api/diretorio/token":
            return dict(api.token_de_ingestao_da_chave(str(corpo.get("chave") or ""),
                                                      str(corpo.get("embarcacao_id") or "")))
        return {"ok": False, "erro": "rota desconhecida na prova: " + str(rota)}
    finally:
        api.BANCO = guardado


licenca.pedir_ao_terra = central
api.endereco_anunciavel = lambda: ENDERECO_TERRA
licenca.maquina = lambda: PEGADA


def token_do_diretorio() -> str:
    r = central("/api/diretorio/token", {"chave": CHAVE, "embarcacao_id": EMB})
    return str(r.get("token") or "")


def rotacionar_no_diretorio() -> str:
    guardado = api.BANCO
    try:
        api.BANCO = DIR_BANCO
        api.rotacionar_token_de_ingestao(EMB)
    finally:
        api.BANCO = guardado
    return token_do_diretorio()


def escrever_licenca(emb: str) -> None:
    pathlib.Path(TERRA_LIC).write_text(json.dumps({
        "chave": CHAVE, "licenca_id": "lic-do-notebook", "embarcacao_id": emb,
        "embarcacao_nome": "Notebook", "cliente_id": "lecsor", "terra_id": "servidor-2",
        "diretorio": ENDERECO_VPS, "endereco": ENDERECO_TERRA, "maquina": PEGADA,
        "origem": "terra", "status": "ativa"}, ensure_ascii=False), encoding="utf-8")


class Porta:
    """O mínimo para a PORTA da entrega: o `_token_do_bordo` e' o código real do produto."""

    client_address = ("10.10.100.25", 5555)

    def __init__(self, token_apresentado: str):
        self.headers = {"Authorization": "Bearer " + str(token_apresentado or "")}

    def token_do_bordo(self) -> bool:
        return api.Handler._token_do_bordo(self)

    def causa_da_recusa(self) -> str:
        return str(getattr(self, "_motivo_do_token", "") or "")


def ler_ambiente() -> dict:
    try:
        return json.loads(AMBIENTE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


try:
    escrever_licenca(EMB)
    TOKEN_1 = token_do_diretorio()
    ok(bool(TOKEN_1), "o diretorio emite o token de ingestao da embarcacao da licenca")

    print("\n(A) o token do PACOTE nunca vale como credencial (RN-64)")
    # o estado do instalador antigo: o arquivo desta instalacao carrega um token que veio DENTRO do pacote
    # (nao nasceu da chave nesta instalacao) — e a embarcacao dele ate' coincide com a da licenca.
    AMBIENTE.write_text(json.dumps({"LECSOR_TOKEN_INGESTAO": "token-do-pacote-antigo",
                                    "LECSOR_EMBARCACAO": EMB}, ensure_ascii=False), encoding="utf-8")
    os.environ.pop("LECSOR_TOKEN_INGESTAO", None)
    os.environ.pop("LECSOR_EMBARCACAO", None)
    os.environ.pop("LECSOR_TOKEN_ORIGEM", None)
    import ferramentas as ferramentas_modulo
    ferramentas_modulo.carregar_ambiente()
    ok((os.environ.get("LECSOR_TOKEN_ORIGEM") or "").lower() == "pacote",
       "o token que veio do ARQUIVO e' marcado `pacote`")
    porta_pacote = Porta("token-do-pacote-antigo")
    ok(not porta_pacote.token_do_bordo(),
       "o token do PACOTE nao e' aceito como credencial — nem com a embarcacao certa")
    ok("pacote" in porta_pacote.causa_da_recusa().lower(),
       f"a recusa NOMEIA a origem: {porta_pacote.causa_da_recusa()[:120]}")
    porta_certo = Porta(TOKEN_1)
    ok(porta_certo.token_do_bordo(), "o token RETOMADO pela chave e' aceito (a entrega nao espera release)")

    print("\n(B) 401: o token recusado e' descartado na hora (ambiente E arquivo) — RN-65")
    os.environ["LECSOR_TOKEN_INGESTAO"] = "token-recusado-pelo-terra"
    os.environ["LECSOR_EMBARCACAO"] = EMB
    os.environ["LECSOR_TOKEN_ORIGEM"] = "retomado"
    AMBIENTE.write_text(json.dumps({"LECSOR_TOKEN_INGESTAO": "token-recusado-pelo-terra",
                                    "LECSOR_EMBARCACAO": EMB,
                                    "LECSOR_TOKEN_ORIGEM": "retomado"}, ensure_ascii=False),
                        encoding="utf-8")
    import agente_de_ordens
    agente_de_ordens._descartar_token_recusado()
    ok(not (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip(),
       "o token recusado sai do AMBIENTE na hora")
    ok(not str(ler_ambiente().get("LECSOR_TOKEN_INGESTAO") or "").strip(),
       "o token recusado sai do ARQUIVO (nao volta no proximo boot)")
    ok((os.environ.get("LECSOR_TOKEN_ORIGEM") or "").lower() == "pacote",
       "o ambiente passa a exigir retomada (`pacote`)")
    retomado = agente_de_ordens._retomar_token_pela_chave()
    ok(retomado == TOKEN_1, "a retomada pela chave devolve o token do diretorio (a MESMA entrega segue)")
    ok(Porta(retomado).token_do_bordo(), "a entrega repetida com o token retomado e' ACEITA")

    print("\n(C) ROTACAO do token no diretorio: o cache velho nao veta nem atrasa a entrega — RN-65")
    TOKEN_2 = rotacionar_no_diretorio()
    ok(TOKEN_2 and TOKEN_2 != TOKEN_1, "o diretorio rotaciona o token da embarcacao")
    # (C1) o terra que E' o diretorio (tem o REGISTRO do token — D15/RN-40): o registro manda na hora.
    c = sqlite3.connect(TERRA_BANCO)
    c.execute("""CREATE TABLE IF NOT EXISTS tokens_ingestao (
                    embarcacao_id TEXT PRIMARY KEY, token TEXT NOT NULL, criado_em TEXT NOT NULL)""")
    c.execute("INSERT OR REPLACE INTO tokens_ingestao (embarcacao_id,token,criado_em) VALUES (?,?,?)",
              (EMB, TOKEN_2, api.em_iso()))
    c.commit()
    c.close()
    os.environ["LECSOR_TOKEN_INGESTAO"] = TOKEN_1     # o cache velho, como o processo de pe'
    os.environ["LECSOR_TOKEN_ORIGEM"] = "retomado"
    api._ULTIMA_RETOMADA_POR_RECUSA = 0.0
    porta_velho = Porta(TOKEN_1)
    ok(not porta_velho.token_do_bordo(), "o token ROTACIONADO (cache velho) nao vale mais onde ha' registro")
    ok(bool(porta_velho.causa_da_recusa()), f"a recusa declara a causa: {porta_velho.causa_da_recusa()[:120]}")
    ok(Porta(TOKEN_2).token_do_bordo(), "o token VIGENTE e' aceito (a rotacao vale ja' na proxima entrega)")
    # (C2) o terra que NAO tem o registro e carrega o cache velho: retoma pela chave e aceita o vigente.
    c = sqlite3.connect(TERRA_BANCO)
    c.execute("DELETE FROM tokens_ingestao WHERE embarcacao_id=?", (EMB,))
    c.commit()
    c.close()
    os.environ["LECSOR_TOKEN_INGESTAO"] = TOKEN_1
    os.environ["LECSOR_TOKEN_ORIGEM"] = "retomado"
    api._ULTIMA_RETOMADA_POR_RECUSA = 0.0
    ok(Porta(TOKEN_2).token_do_bordo(),
       "o cache velho do terra NAO veta a entrega: ele descarta o cache e retoma pela chave na hora")
    ok((os.environ.get("LECSOR_TOKEN_INGESTAO") or "") == TOKEN_2,
       "e o cache desta maquina passa a ser o token vigente")
    novo = agente_de_ordens._retomar_token_pela_chave()
    ok(novo == TOKEN_2, "a retomada pela chave devolve o token VIGENTE (o rotacionado)")
    ok(Porta(novo).token_do_bordo(), "o token vigente e' aceito: a rotacao nao atrasa a entrega")

    print("\n(D) a recusa REPETIDA vira alerta nomeado com a acao que resolve — RN-66")
    for i in range(3):
        api.registrar_recusa_de_entrega("bancada", "token de outra embarcacao foi descartado, retomando a "
                                                   "chave e repetindo a mesma entrega")
    al = api.alerta_de_entrega()
    print(f"   >> alerta: {al}")
    ok(al.get("nome") == "BORDO COM TOKEN RECUSADO", "o alerta tem NOME")
    ok(int(al.get("recusas") or 0) >= 3, f"o alerta declara o numero de recusas: {al.get('recusas')}")
    ok(bool(al.get("desde")) and bool(al.get("ultima")), "o alerta declara desde quando e a ultima")
    ok("atualize" in str(al.get("acao") or "") or "instale" in str(al.get("acao") or ""),
       f"o alerta diz o que resolve: {str(al.get('acao'))[:120]}")
    ok(TOKEN_1 not in json.dumps(al, ensure_ascii=False) and TOKEN_2 not in json.dumps(al, ensure_ascii=False),
       "o alerta nao carrega VALOR de token (so nomes, numero e causa)")

    print("\n(E) o portao do build recusa pacote com credencial de bordo — RN-67")
    import subprocess
    origem = pathlib.Path(LONGE) / "ambiente-do-build.json"
    destino = pathlib.Path(LONGE) / "ambiente-do-pacote.json"
    origem.write_text(json.dumps({"LECSOR_TOKEN_INGESTAO": TOKEN_2, "LECSOR_EMBARCACAO": EMB,
                                  "LECSOR_TOKEN_ORIGEM": "retomado", "VITE_SUPABASE_URL": "x"}),
                      encoding="utf-8")
    r1 = subprocess.run([sys.executable, str(RAIZ / "tools" / "portao-do-ambiente.py"),
                         "--filtrar", str(origem), str(destino)], capture_output=True, text=True)
    filtrado = json.loads(destino.read_text(encoding="utf-8"))
    ok(r1.returncode == 0 and not (filtrado.get("LECSOR_TOKEN_INGESTAO") or filtrado.get("LECSOR_EMBARCACAO")
                                   or filtrado.get("LECSOR_TOKEN_ORIGEM")),
       "o filtro do portao tira token, embarcacao E origem do ambiente do pacote")
    r2 = subprocess.run([sys.executable, str(RAIZ / "tools" / "portao-do-ambiente.py"), str(origem)],
                        capture_output=True, text=True)
    ok(r2.returncode == 1, "o portao RECUSA (rc=1) o ambiente que levaria credencial de bordo")
    r3 = subprocess.run([sys.executable, str(RAIZ / "tools" / "portao-do-ambiente.py"), str(destino)],
                        capture_output=True, text=True)
    ok(r3.returncode == 0, "o portao APROVA o ambiente sem credencial de bordo")
finally:
    shutil.rmtree(LONGE, ignore_errors=True)

print("")
if FALHAS:
    print(f"FALHOU ({len(FALHAS)}):")
    for f in FALHAS:
        print("  - " + f)
    raise SystemExit(1)
print("PASSOU — nenhum cache de token vence a entrega (pacote, 401, rotacao, alerta e portao).")
raise SystemExit(0)
