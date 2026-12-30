#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""097 — A TROCA RETOMA O TOKEN NA HORA (075 F14; medição do dono, 30/12/2026 11:23–11:30).

O dono mediu a máquina real e resumiu: **"pareamento fechou, entrega não"**.

  - terra do Servidor 2 em v0.103.0, **troca de chave ACEITA**, embarcação `Notebook`/`Bancada testes 2`,
    endereço anunciado `http://10.10.100.25:8765`, anúncio 14:22:28;
  - bordo do notebook com **"agente de ordens sem sinal, token de ingestão presente, nada transmitindo"**,
    **0 de 1 câmeras gravando**, radar desligada, **"nenhuma entrega medida ainda"**.

MECANISMO (medido no `/api/bordo` do Servidor 2 e no código): o processo do terra estava **de pé desde
antes da troca** e guardava o token de ingestão da embarcação **ANTIGA** (`bancada`) — o token que, antes da
troca, era o certo. Depois da troca, `_token_do_bordo` (ground/api.py) montava o `esperado` com esse token
VELHO, e o token **correto** do bordo (o da embarcação nova, retomado pela chave) era recusado **para
sempre**: o bordo levava 401, retomava pela chave (D15/RN-34), recebia o MESMO token certo e levava 401 de
novo — "nenhuma entrega medida". A troca aceita **não retomava** o token da embarcação nova.

REGRA (dono, 30/12/2026): *"quem decide o pareamento é o dono na tela"* — e a troca aceita tem de deixar a
entrega pronta. Conserto: **F14/RN-61** (a troca aceita retoma o token da embarcação NOVA na hora, pela
chave, e o grava no ambiente), **F14/RN-63** (a regra do descarte D15/RN-33 vale a CADA entrega, não só no
boot: token de outra embarcação nunca é o esperado) e **F14/RN-62** (sem token desta embarcação a recusa
NOMEIA a causa, em vez de dizer "token de ingestão inválido").

Estado montado = o real: DUAS máquinas no mesmo processo (o DIRETÓRIO e o TERRA/Servidor 2), dirigindo o
caminho da tela (`_trocar_licenca`) e a porta da entrega (`_token_do_bordo`). Rode:

    python tests/test-097-a-troca-retoma-o-token-na-hora.py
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

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-097-")
DIR_T = pathlib.Path(LONGE) / "diretorio"      # a VPS (o servidor central / diretorio)
TERRA_T = pathlib.Path(LONGE) / "terra"        # o Servidor 2 (o terra local do cliente)
for d in (DIR_T, TERRA_T):
    d.mkdir(parents=True, exist_ok=True)
DIR_BANCO, TERRA_BANCO = str(DIR_T / "pipeline.db"), str(TERRA_T / "pipeline.db")
TERRA_LIC = str(TERRA_T / "licenca.json")

# Chaves de PROVA (falsas, como nas 093/095/096) — nunca o valor de uma chave real.
CHAVE_VELHA = "AZVC-44ZE-RCMX-VR9U"     # a que o Servidor 2 carregava (embarcacao `bancada`)
CHAVE_NOVA = "AZVC-44ZE-RCMX-7UBN"      # o pareamento do teste 2 (`Bancada testes 2` / Notebook)
ENDERECO_TERRA = "http://10.10.100.25:8765"       # o que o Servidor 2 mede de si
ENDERECO_VPS = "http://187.127.60.250:8085"       # o que a VPS mede de si
PEGADA = "DESKTOP-83326N1-50f06fba"               # RN-45: a identidade fisica do Servidor 2
EMB_VELHA, EMB_NOVA = "bancada", "Bancada testes 2"

os.environ["LECSOR_PAPEL"] = "terra"          # este processo e' o LADO TERRA (o Servidor 2)
os.environ["LECSOR_LICENCA"] = TERRA_LIC
os.environ["LECSOR_BANCO"] = TERRA_BANCO
os.environ["LECSOR_LADO_TERRA_API"] = ENDERECO_VPS     # para onde este terra fala (o diretorio)
os.environ["LECSOR_AMBIENTE_ARQUIVO"] = str(pathlib.Path(LONGE) / "ambiente.json")
os.environ.pop("LECSOR_TOKEN_INGESTAO", None)
os.environ.pop("LECSOR_EMBARCACAO", None)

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
    tem_coluna = "maquina" in {r[1] for r in c.execute("PRAGMA table_info(terras)")}
    cols = "id,nome,tipo,endereco,estado,criado_em,anunciado_em" + (",maquina" if tem_coluna else "")
    for tid, nome, tipo, end, maq in (("vps-principal", "VPS principal", "vps", ENDERECO_VPS, ""),
                                      ("servidor-2", "Servidor 2", "fisico", ENDERECO_TERRA, PEGADA)):
        vals = [tid, nome, tipo, end, "anunciado", "2026-12-21T20:11:23+00:00",
                "2026-12-30T14:22:28+00:00"]
        if tem_coluna:
            vals.append(maq)
        c.execute("INSERT INTO terras (" + cols + ") VALUES (" + ",".join("?" * len(vals)) + ")", vals)
    for lid, chave, emb, ult4 in (("lic-do-notebook", CHAVE_NOVA, EMB_NOVA, "7UBN"),
                                  ("lic-da-bancada", CHAVE_VELHA, EMB_VELHA, "VR9U")):
        c.execute("""INSERT INTO licencas (id,chave,embarcacao_id,validade_tipo,validade_em,maquinas_max,
                                           status,motivo,chave_hash,chave_ultimos4)
                     VALUES (?,?,?,'indeterminada','',1,'ativa','',?,?)""",
                  (lid, _hash(chave), emb, _hash(chave), ult4))
    c.commit()
    c.close()


montar_banco(DIR_BANCO)
montar_banco(TERRA_BANCO)
semear_diretorio(DIR_BANCO)

import licenca            # noqa: E402
import api                # noqa: E402


def central(rota: str, corpo: dict | None = None, base: str = "", segundos=None, **kw) -> dict:
    """O SERVIDOR CENTRAL de verdade: as mesmas rotas/funcoes do produto, rodando no banco do diretorio."""
    corpo = corpo or {}
    guardado = api.BANCO
    try:
        api.BANCO = DIR_BANCO
        if rota == "/api/diretorio/token":
            return dict(api.token_de_ingestao_da_chave(str(corpo.get("chave") or ""),
                                                       str(corpo.get("embarcacao_id") or "")))
        if rota == "/api/licenca/ativar":
            cod, r = api.licenca_do_terra({"chave": corpo.get("chave", ""),
                                           "maquina": corpo.get("maquina", "")},
                                          contar=True, deferir_uso=True)
            r = dict(r)
            r["ok"] = cod == 200 and bool(r.get("ok", cod == 200))
            return r
        if rota == "/api/diretorio/anunciar":
            import terras as terras_modulo
            with api.conexao() as c:
                return terras_modulo.anunciar(c, corpo.get("terra_id", ""), corpo.get("credencial", ""),
                                              corpo.get("endereco", ""), False, api.em_iso(),
                                              corpo.get("chave", ""), corpo.get("maquina", ""))
        if rota == "/api/diretorio/identidades":
            import terras as terras_modulo
            with api.conexao() as c:
                linhas = terras_modulo.identidades_da_maquina(c, corpo.get("endereco", ""),
                                                              corpo.get("maquina", ""))
            return {"ok": True, "identidades": [{"id": r["id"], "nome": r["nome"], "endereco": r["endereco"]}
                                                for r in linhas]}
        return {"ok": False, "erro": "rota desconhecida na prova: " + str(rota)}
    finally:
        api.BANCO = guardado


licenca.pedir_ao_terra = central
api.endereco_anunciavel = lambda: ENDERECO_TERRA      # o que ESTA maquina mede de si
licenca.maquina = lambda: PEGADA                      # RN-45: a pegada fisica (hostname+MACS)


def token_da_emb(emb: str) -> str:
    """O token de ingestao da embarcacao, tirado da CHAVE no DIRETORIO (a fonte do produto)."""
    chave = CHAVE_NOVA if emb == EMB_NOVA else CHAVE_VELHA
    r = central("/api/diretorio/token", {"chave": chave, "embarcacao_id": emb})
    return str(r.get("token") or "")


TOKEN_ANTIGO = token_da_emb(EMB_VELHA)     # o do pacote/ambiente do Servidor 2 (embarcacao ANTIGA)
TOKEN_CERTO = token_da_emb(EMB_NOVA)       # o da embarcacao da licenca NOVA


def escrever_licenca(emb: str, terra_id: str, chave: str, lic_id: str) -> None:
    pathlib.Path(TERRA_LIC).write_text(json.dumps({
        "chave": chave, "licenca_id": lic_id, "embarcacao_id": emb,
        "embarcacao_nome": "Notebook" if emb == EMB_NOVA else "Bancada de testes (propria)",
        "cliente_id": "lecsor", "terra_id": terra_id, "diretorio": ENDERECO_VPS,
        "endereco": ENDERECO_TERRA, "maquina": PEGADA, "origem": "terra", "status": "ativa"},
        ensure_ascii=False), encoding="utf-8")


class Tela:
    """O mínimo do handler que o caminho da tela `_trocar_licenca` toca — o resto é o código real."""

    client_address = ("10.10.100.25", 4444)
    TETO_CENTRAL_S = 15

    def __init__(self, chave: str):
        self.chave = chave
        self.resposta: tuple = ()

    def _corpo(self) -> dict:
        return {"chave": self.chave}

    def _local(self) -> bool:
        return True

    def _base_do_lado_terra(self) -> str:
        return ENDERECO_VPS

    def _json(self, codigo: int, corpo: dict):
        self.resposta = (codigo, corpo)
        return codigo

    def _validar_chave_no_central(self, chave_nova: str) -> dict:
        return api.Handler._validar_chave_no_central(self, chave_nova)

    def _identidades_de_terra(self, endereco: str = "", maquina: str = "") -> list:
        return api.Handler._identidades_de_terra(self, endereco, maquina)


class Porta:
    """O mínimo para a PORTA da entrega: o `_token_do_bordo` e' o codigo real."""

    client_address = ("10.10.100.25", 5555)

    def __init__(self, token_apresentado: str):
        self.headers = {"Authorization": "Bearer " + str(token_apresentado or "")}

    def token_do_bordo(self) -> bool:
        return api.Handler._token_do_bordo(self)

    def causa_da_recusa(self) -> str:
        return str(getattr(self, "_motivo_do_token", "") or "")


def auditoria(acao: str) -> list:
    c = sqlite3.connect(TERRA_BANCO)
    c.row_factory = sqlite3.Row
    linhas = [dict(r) for r in c.execute("SELECT * FROM auditoria_acesso WHERE acao=?", (acao,))]
    c.close()
    return linhas


def saudes_no_terra(emb: str) -> list:
    c = sqlite3.connect(TERRA_BANCO)
    c.row_factory = sqlite3.Row
    linhas = [dict(r) for r in c.execute("SELECT * FROM saude_bordo WHERE embarcacao_id=?", (emb,))]
    c.close()
    return linhas


try:
    print("\n(0) o estado montado e' o da MAQUINA REAL: o terra JA' VINHA DE PE' com o token da embarcacao "
          "ANTIGA")
    escrever_licenca(EMB_VELHA, "vps-principal", CHAVE_VELHA, "lic-da-bancada")
    os.environ["LECSOR_EMBARCACAO"] = EMB_VELHA
    os.environ["LECSOR_TOKEN_INGESTAO"] = TOKEN_ANTIGO
    lic_local = licenca.ler()
    ok(lic_local.get("embarcacao_id") == EMB_VELHA,
       f"o terra carrega a chave ANTIGA e a embarcacao dela: {lic_local.get('embarcacao_id')}")
    ok(bool(TOKEN_ANTIGO) and bool(TOKEN_CERTO) and TOKEN_ANTIGO != TOKEN_CERTO,
       "os dois tokens da mesma chave/embarcacao sao distintos (o antigo nao vale para a embarcacao nova)")
    porta = Porta(TOKEN_ANTIGO)
    ok(porta.token_do_bordo(), "antes da troca a entrega da embarcacao ATUAL passa (o terra estava certo)")

    print("\n(A) a TROCA aceita pelo dono na tela (o mesmo caminho da foto, 14:22:28)")
    tela = Tela(CHAVE_NOVA)
    api.Handler._trocar_licenca(tela, None)
    codigo, corpo = tela.resposta
    print(f"   >> a tela respondeu: HTTP {codigo} — {corpo.get('erro') or 'troca aceita'}")
    ok(codigo == 200 and corpo.get("ok") is not False,
       f"a troca de embarcacao foi ACEITA: {corpo.get('embarcacao_id') or corpo.get('erro')}")
    ok(licenca.ler().get("embarcacao_id") == EMB_NOVA, "a licenca desta maquina passa a ser da embarcacao NOVA")

    print("\n(B) a troca RETOMA o token da embarcacao NOVA na hora (era o que faltava)")
    env_token = (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip()
    ok(env_token == TOKEN_CERTO,
       "o token do ambiente deixa de ser o da embarcacao ANTIGA e passa a ser o da NOVA (retomado pela chave)")
    ok(env_token != TOKEN_ANTIGO, "o token antigo nao sobrevive a troca (era ele que derrubava a entrega)")
    ok(os.environ.get("LECSOR_EMBARCACAO") == EMB_NOVA,
       f"a embarcacao que acompanha o token vira a da licenca: {os.environ.get('LECSOR_EMBARCACAO')!r}")
    ret = corpo.get("token_de_ingestao") or {}
    print(f"   >> retomada declarada na troca: {ret}")
    ok(ret.get("ok") is True and ret.get("fonte"),
       f"a propria resposta da troca declara a retomada (fonte={ret.get('fonte')!r}, sem valor de token)")
    linhas = auditoria("token_de_ingestao_retomado")
    ok(bool(linhas), f"a retomada fica na auditoria: {len(linhas)} linha(s)")
    ambiente = json.loads((pathlib.Path(LONGE) / "ambiente.json").read_text(encoding="utf-8")) \
        if (pathlib.Path(LONGE) / "ambiente.json").exists() else {}
    ok(ambiente.get("LECSOR_TOKEN_INGESTAO") == TOKEN_CERTO,
       "o token retomado e' GRAVADO no ambiente desta instalacao (sobrevive ao reinicio)")

    print("\n(C) a ENTREGA do bordo na embarcacao NOVA: a porta aceita o token CERTO (a foto dizia "
          "'nenhuma entrega medida')")
    porta_bordo = Porta(TOKEN_CERTO)
    aceita = porta_bordo.token_do_bordo()
    ok(aceita, "o token CORRETO do bordo (o da embarcacao da licenca) passa a ser ACEITO")
    if aceita:
        r = api.receber_saude_do_bordo(EMB_NOVA, {"maquina": "DESKTOP-83326N1", "versao_app": "0.103.0",
                                                  "cpu_pct": 7.0}, "EQUIP-1", "Notebook", "0.103.0")
        ok(not r.get("erro"), f"a saude do bordo entra no terra (entrega MEDIDA): {r}")
        ok(bool(saudes_no_terra(EMB_NOVA)),
           f"o terra guarda a saude desta embarcacao: {len(saudes_no_terra(EMB_NOVA))} linha(s)")

    print("\n(D) o processo que AINDA carrega o token da embarcacao ANTIGA (o estado medido): a regra do "
          "descarte vale a CADA entrega")
    # o estado real do Servidor 2 nas fotos: o app de pe' desde antes da troca, com o token da embarcacao
    # antiga no ambiente. A entrega do bordo NAO pode depender de reiniciar a maquina.
    os.environ["LECSOR_EMBARCACAO"] = EMB_VELHA
    os.environ["LECSOR_TOKEN_INGESTAO"] = TOKEN_ANTIGO
    ok(Porta(TOKEN_CERTO).token_do_bordo(),
       "mesmo com o token ANTIGO no ambiente, o token CERTO do bordo e' aceito (a entrega nao espera boot)")
    os.environ["LECSOR_EMBARCACAO"] = EMB_VELHA
    os.environ["LECSOR_TOKEN_INGESTAO"] = TOKEN_ANTIGO
    porta_velha = Porta(TOKEN_ANTIGO)
    ok(not porta_velha.token_do_bordo(), "o token da embarcacao antiga nao vale na embarcacao nova")
    causa = porta_velha.causa_da_recusa()
    print(f"   >> causa declarada: {causa[:180]}")
    ok(EMB_VELHA in causa and EMB_NOVA in causa,
       "a causa nomeia AS DUAS embarcacoes (a do token e a da licenca), nunca o valor do token")
    ok("inválido nesta instalação" not in causa,
       "a recusa nao mente mais com 'token de ingestao invalido nesta instalacao' quando a causa e' o descasamento")
    ok((os.environ.get("LECSOR_TOKEN_INGESTAO") or "") == TOKEN_CERTO,
       "a propria recusa ja' deixa o ambiente retomado (a proxima entrega nao paga de novo)")
finally:
    shutil.rmtree(LONGE, ignore_errors=True)

print("\n== resultado ==")
if FALHAS:
    print("FALHOU: %d" % len(FALHAS))
    for f in FALHAS:
        print("   - " + f)
    sys.exit(1)
print("OK: a troca aceita retoma o token da embarcacao nova na hora; a entrega do bordo e' aceita e MEDIDA")
sys.exit(0)
