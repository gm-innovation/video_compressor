#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""096 — A TROCA DE CHAVE PELA IDENTIDADE DO DIRETÓRIO (075 F12-b; defeito do dono, 30/12/2026).

O dono trocou a chave na tela do terra do Servidor 2, **já em v0.102.0**, e a troca foi recusada de novo:

    "A nova chave não foi aceita: esta chave é de outro terra: ela aponta para servidor-2, e esta máquina
     é vps-principal — a chave atual continua valendo e nada foi desligado."

O conserto da F12 tinha acertado o LUADO do diretório e errado a REFERÊNCIA: `_identidades_de_terra()` no
terra lia o `terra_id` do **próprio `licenca.json`** — que carrega a identidade herdada da chave ANTIGA
(`vps-principal`, da embarcação `bancada`) — e comparava a chave nova (`servidor-2`) com ela. No diretório
a `licenca_ativada | lic-be16a59b23eb -> Bancada testes 2` de **30/12 13:45:23** prova que o central ACEITOU;
a recusa nasceu no terra, depois.

REGRA (dono, 30/12/2026): *"quem decide o pareamento é o dono na tela; a conferência valida a chave no central
e reativa esta máquina física na nova embarcação, com auditoria, sem a identidade da chave antiga vetar a
troca. Chave de terra alheio de verdade continua recusada com causa real, e recusa não registra uso."*

Esta prova monta o **estado real** (era o que faltava): DUAS máquinas no mesmo processo — o DIRETÓRIO (com o
banco de verdade) e o TERRA (Servidor 2, `licenca.json` com a chave e o `terra_id` da chave antiga, banco
local SEM o `servidor-2`) — e dirige o **caminho da tela** (`_trocar_licenca` → `trocar_chave` →
`_validar_chave_no_central` → o diretório).

Rode:  python tests/test-096-a-troca-de-chave-pela-identidade-do-diretorio.py
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import sqlite3
import sys
import tempfile
import shutil

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-096-")
DIR_T = pathlib.Path(LONGE) / "diretorio"      # a VPS (o servidor central / diretorio)
TERRA_T = pathlib.Path(LONGE) / "terra"        # o Servidor 2 (o terra local do cliente)
for d in (DIR_T, TERRA_T):
    d.mkdir(parents=True, exist_ok=True)
DIR_BANCO, TERRA_BANCO = str(DIR_T / "pipeline.db"), str(TERRA_T / "pipeline.db")
TERRA_LIC = str(TERRA_T / "licenca.json")

# Chaves de PROVA (falsas, como nas 093/095) — nunca o valor de uma chave real.
CHAVE_VELHA = "AZVC-44ZE-RCMX-VR9U"     # a que o Servidor 2 carrega (embarcacao `bancada`)
CHAVE_NOVA = "AZVC-44ZE-RCMX-7UBN"      # o pareamento aprovado do teste 2 (`Bancada testes 2` / Notebook)
CHAVE_ALHEIA = "AZVC-44ZE-RCMX-9ZZZ"    # embarcacao cujo terra e' OUTRA maquina (`servidor-9`)
CHAVE_PEGADA = "AZVC-44ZE-RCMX-3QQQ"    # embarcacao cujo terra tem a PEGADA desta maquina (`servidor-3`)

ENDERECO_TERRA = "http://10.10.100.25:8765"       # o que o Servidor 2 mede de si
ENDERECO_VPS = "http://187.127.60.250:8085"       # o que a VPS mede de si
ENDERECO_OUTRO = "http://10.9.9.9:8765"
PEGADA = "DESKTOP-83326N1-50f06fba"               # RN-45: a identidade fisica do Servidor 2

os.environ["LECSOR_PAPEL"] = "terra"              # este processo e' o LADO TERRA (o Servidor 2)
os.environ["LECSOR_LADO_TERRA_API"] = ENDERECO_VPS
os.environ["LECSOR_LICENCA"] = TERRA_LIC
os.environ["LECSOR_BANCO"] = TERRA_BANCO
os.environ.pop("LECSOR_TERRA_ID", None)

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
    try:
        c.execute("ALTER TABLE embarcacoes ADD COLUMN uid TEXT DEFAULT ''")
    except sqlite3.Error:
        pass
    c.close()
    import terras as terras_modulo
    with sqlite3.connect(caminho) as cc:
        terras_modulo.garantir_schema(cc)


def semear_diretorio(caminho: str) -> None:
    c = sqlite3.connect(caminho)
    c.row_factory = sqlite3.Row
    c.execute("INSERT INTO clientes (id,nome) VALUES ('lecsor','LECSOR (interno)')")
    c.execute("""INSERT INTO embarcacoes (id,cliente_id,nome,estado,uid,terra_id) VALUES
                 ('bancada','lecsor','Bancada de testes (propria)','em operacao','bancada','vps-principal'),
                 ('Bancada testes 2','lecsor','Notebook','em operacao','Bancada testes 2','servidor-2'),
                 ('Embarcacao alheia','lecsor','Barco de outro','em operacao','alheia','servidor-9'),
                 ('PSV III','lecsor','PSV III','em operacao','psv3','servidor-3')""")
    # VPS corrigido (a correcao de 30/12 13:05); `servidor-2` pelo ENDERECO; `servidor-3` pela PEGADA;
    # `servidor-9` e' OUTRA maquina (endereco e pegada diferentes).
    # a coluna `maquina` (RN-45/RN-58) so' existe no codigo COM o conserto — a prova roda nos dois.
    tem_coluna = "maquina" in {r[1] for r in c.execute("PRAGMA table_info(terras)")}
    cols = "id,nome,tipo,endereco,estado,criado_em,anunciado_em" + (",maquina" if tem_coluna else "")
    for tid, nome, tipo, end, maq in (("vps-principal", "VPS principal", "vps", ENDERECO_VPS, ""),
                                      ("servidor-2", "Servidor 2", "fisico", ENDERECO_TERRA, ""),
                                      ("servidor-3", "Servidor 3", "fisico", ENDERECO_OUTRO, PEGADA),
                                      ("servidor-9", "Servidor 9", "fisico", ENDERECO_OUTRO,
                                       "DESKTOP-DE-OUTRA-0001")):
        vals = [tid, nome, tipo, end, "anunciado", "2026-12-21T20:11:23+00:00", "2026-12-29T18:53:19+00:00"]
        if tem_coluna:
            vals.append(maq)
        c.execute("INSERT INTO terras (" + cols + ") VALUES (" + ",".join("?" * len(vals)) + ")", vals)
    for lid, chave, emb, ult4 in (("lic-do-notebook", CHAVE_NOVA, "Bancada testes 2", "7UBN"),
                                  ("lic-da-bancada", CHAVE_VELHA, "bancada", "VR9U"),
                                  ("lic-da-alheia", CHAVE_ALHEIA, "Embarcacao alheia", "9ZZZ"),
                                  ("lic-do-psv3", CHAVE_PEGADA, "PSV III", "3QQQ")):
        c.execute("""INSERT INTO licencas (id,chave,embarcacao_id,validade_tipo,validade_em,maquinas_max,
                                           status,motivo,chave_hash,chave_ultimos4)
                     VALUES (?,?,?,'indeterminada','',1,'ativa','',?,?)""",
                  (lid, _hash(chave), emb, _hash(chave), ult4))
    c.commit()
    c.close()


def semear_terra_local(caminho: str) -> None:
    """O banco LOCAL do Servidor 2: ele conhece `vps-principal` (a identidade herdada) — e **não** conhece
    `servidor-2`. Era exatamente este o estado que derrubava a troca."""
    c = sqlite3.connect(caminho)
    tem_coluna = "maquina" in {r[1] for r in c.execute("PRAGMA table_info(terras)")}
    cols = "id,nome,tipo,endereco,estado,criado_em,anunciado_em" + (",maquina" if tem_coluna else "")
    vals = ["vps-principal", "VPS principal", "vps", ENDERECO_TERRA, "anunciado",
            "2026-12-21T19:59:07+00:00", "2026-12-30T12:47:21+00:00"] + ([""] if tem_coluna else [])
    c.execute("INSERT INTO terras (" + cols + ") VALUES (" + ",".join("?" * len(vals)) + ")", vals)
    c.commit()
    c.close()


montar_banco(DIR_BANCO)
montar_banco(TERRA_BANCO)
semear_diretorio(DIR_BANCO)
semear_terra_local(TERRA_BANCO)

import licenca            # noqa: E402
import api                # noqa: E402
import terras as terras_modulo  # noqa: E402

# o conserto da F12-b introduz `identidades_da_maquina`/`anunciar(maquina=)`: sem ele, a prova roda mas
# as secoes que dependem dessas APIs sao declaradas puladas — e a secao da TELA (B) tem de falhar.
TEM_F12B = hasattr(terras_modulo, "identidades_da_maquina")
print("   (este codigo tem a F12-b? %s)" % TEM_F12B)

# O estado do Servidor 2 ANTES da troca: a chave da bancada e o `terra_id` HERDADO dela.
def escrever_licenca_do_terra() -> None:
    pathlib.Path(TERRA_LIC).write_text(json.dumps({
        "chave": CHAVE_VELHA, "licenca_id": "lic-da-bancada", "embarcacao_id": "bancada",
        "embarcacao_nome": "Bancada de testes (propria)", "cliente_id": "lecsor",
        "terra_id": "vps-principal", "diretorio": ENDERECO_VPS, "endereco": ENDERECO_TERRA,
        "maquina": PEGADA, "origem": "terra", "status": "ativa"}, ensure_ascii=False), encoding="utf-8")


escrever_licenca_do_terra()

api.endereco_anunciavel = lambda: ENDERECO_TERRA      # o que ESTA maquina mede de si
licenca.maquina = lambda: PEGADA                      # RN-45: a pegada fisica (hostname+MACS)

_original_pedir = licenca.pedir_ao_terra


def central(rota: str, corpo: dict | None = None, base: str = "", segundos=None, **kw) -> dict:
    """O SERVIDOR CENTRAL de verdade: as mesmas rotas/funcoes do produto, rodando no banco do diretorio."""
    corpo = corpo or {}
    guardado = api.BANCO
    try:
        api.BANCO = DIR_BANCO
        if rota == "/api/diretorio/identidades":
            with api.conexao() as c:
                linhas = terras_modulo.identidades_da_maquina(c, corpo.get("endereco", ""),
                                                              corpo.get("maquina", ""))
            return {"ok": True, "identidades": [{"id": r["id"], "nome": r["nome"], "endereco": r["endereco"]}
                                                for r in linhas]}
        if rota == "/api/licenca/ativar":
            cod, r = api.licenca_do_terra({"chave": corpo.get("chave", ""),
                                           "maquina": corpo.get("maquina", "")},
                                          contar=True, deferir_uso=True)
            r = dict(r)
            r["ok"] = cod == 200 and bool(r.get("ok", cod == 200))
            return r
        if rota == "/api/diretorio/anunciar":
            with api.conexao() as c:
                return terras_modulo.anunciar(c, corpo.get("terra_id", ""), corpo.get("credencial", ""),
                                              corpo.get("endereco", ""), False, api.em_iso(),
                                              corpo.get("chave", ""), corpo.get("maquina", ""))
        return {"ok": False, "erro": "rota desconhecida na prova: " + str(rota)}
    finally:
        api.BANCO = guardado


licenca.pedir_ao_terra = central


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
        """A MESMA rotina real (ela usa `self._identidades_de_terra`, `self.TETO_CENTRAL_S` e a base)."""
        return api.Handler._validar_chave_no_central(self, chave_nova)

    def _identidades_de_terra(self, endereco: str = "", maquina: str = "") -> list:
        import inspect
        metodo = api.Handler._identidades_de_terra
        if "endereco" in inspect.signature(metodo).parameters:
            return metodo(self, endereco, maquina)
        return metodo(self)                 # código ANTIGO (antes da F12-b): a assinatura antiga


def _fim() -> int:
    print("\n== resultado ==")
    if FALHAS:
        print("FALHOU: %d" % len(FALHAS))
        for f in FALHAS:
            print("   - " + f)
        return 1
    print("OK: a troca legitima passa pela identidade do DIRETORIO; terra alheio segue recusado sem uso")
    return 0


def usos(lic_id: str) -> list:
    c = sqlite3.connect(DIR_BANCO)
    c.row_factory = sqlite3.Row
    linhas = [dict(r) for r in c.execute("SELECT * FROM licenca_usos WHERE licenca_id=?", (lic_id,))]
    c.close()
    return linhas


def auditoria(acao: str, banco: str = TERRA_BANCO) -> list:
    c = sqlite3.connect(banco)
    c.row_factory = sqlite3.Row
    linhas = [dict(r) for r in c.execute("SELECT * FROM auditoria_acesso WHERE acao=?", (acao,))]
    c.close()
    return linhas


def terra_no_diretorio(tid: str) -> dict:
    c = sqlite3.connect(DIR_BANCO)
    c.row_factory = sqlite3.Row
    r = c.execute("SELECT * FROM terras WHERE id=?", (tid,)).fetchone()
    c.close()
    return dict(r) if r else {}


try:
    print("\n(0) o estado montado e' o da MAQUINA REAL (o que faltava na prova anterior)")
    lic_local = licenca.ler()
    ok(lic_local.get("terra_id") == "vps-principal" and lic_local.get("embarcacao_id") == "bancada",
       f"o terra carrega a chave ANTIGA e a identidade herdada dela: {lic_local.get('embarcacao_id')} / "
       f"{lic_local.get('terra_id')}")
    c_local = sqlite3.connect(TERRA_BANCO)
    tem_serv2_local = c_local.execute("SELECT COUNT(*) FROM terras WHERE id='servidor-2'").fetchone()[0]
    c_local.close()
    ok(tem_serv2_local == 0, "o banco LOCAL do terra NAO conhece `servidor-2` (era este o estado que derrubava)")
    ok(terra_no_diretorio("servidor-2").get("endereco") == ENDERECO_TERRA,
       "o DIRETORIO conhece `servidor-2` no endereco que esta maquina mede de si")

    print("\n(A) a conferencia usa a identidade DESTA maquina, do DIRETORIO — nao a herdada")
    velha = licenca.conferir_terra_esperado("vps-principal", "servidor-2")
    ok(not velha["ok"], "a regra ANTIGA (identidade herdada x chave nova) recusa — e' a recusa da foto")
    if TEM_F12B:
        identidades = Tela(CHAVE_NOVA)._identidades_de_terra(ENDERECO_TERRA, PEGADA)
        ok("servidor-2" in identidades, f"as identidades desta maquina vem do DIRETORIO: {identidades}")
        conf = licenca.conferir_identidade_da_troca("servidor-2", identidades,
                                                    licenca.ler().get("terra_id"))
        ok(conf["ok"] and conf.get("divergencia"),
           f"a chave nova e' desta maquina (divergencia declarada, nao veto): {conf.get('esperado')}")
    else:
        print("  PULADO  (sem a F12-b; e' esta a diferenca que a secao (B) mede)")

    print("\n(B) a TELA: a troca legitima de embarcacao passa (o caminho real, o mesmo da foto)")
    tela = Tela(CHAVE_NOVA)
    api.Handler._trocar_licenca(tela, None)
    codigo, corpo = tela.resposta
    print(f"   >> a tela respondeu: HTTP {codigo} — {corpo.get('erro') or 'troca aceita'}")
    ok(codigo == 200 and corpo.get("ok"),
       "troca ACEITA na tela (era 'esta chave e' de outro terra: ... e esta maquina e' vps-principal')")
    agora = licenca.ler()
    ok(agora.get("embarcacao_id") == "Bancada testes 2" and agora.get("terra_id") == "servidor-2",
       f"a licenca desta maquina passa a `Bancada testes 2`/`servidor-2` (agora: "
       f"{agora.get('embarcacao_id')}/{agora.get('terra_id')})")
    ok(agora.get("maquina") == PEGADA, "a PEGADA desta maquina fica gravada na licenca (RN-45)")
    reativ = auditoria("licenca_reativada_em_outra_embarcacao")
    ok(len(reativ) == 1 and PEGADA in str(reativ[0].get("alvo") or ""),
       f"a reativacao fica AUDITADA com a pegada: {reativ[0].get('alvo') if reativ else '(vazio)'}")
    ok(terra_no_diretorio("servidor-2").get("maquina") == PEGADA,
       "o terra `servidor-2` passa a declarar a PEGADA desta maquina no diretorio")
    ok(len(usos("lic-do-notebook")) == 1 and usos("lic-do-notebook")[0]["maquina"] == PEGADA,
       "o uso e' contado UMA vez, na chave nova, com a pegada desta maquina")

    print("\n(C) chave de terra ALHEIO continua recusada com a causa real — e sem uso")
    escrever_licenca_do_terra()
    tela2 = Tela(CHAVE_ALHEIA)
    api.Handler._trocar_licenca(tela2, None)
    codigo2, corpo2 = tela2.resposta
    ok(codigo2 in (200, 403) and corpo2.get("ok") is not True
       and re.search(r"servidor-9|outra identidade|outro terra", str(corpo2.get("erro") or "")),
       f"chave do terra `servidor-9` recusada nomeando a causa (HTTP {codigo2}): {corpo2.get('erro')}")
    ok(corpo2.get("mantida") is True and licenca.ler().get("embarcacao_id") == "bancada",
       "a licenca atual continua valendo (nada foi trocado)")
    ok(len(usos("lic-da-alheia")) == 0, "a RECUSA nao conta uso na chave alheia")

    if not TEM_F12B:
        print("\n(D)(E)(F) PULADAS: dependem das APIs introduzidas pela F12-b")
    print("\n(D) troca aceita por PEGADA mesmo com o endereco diferente (RN-45 manda)") if TEM_F12B else None
    tela3 = Tela(CHAVE_PEGADA)
    api.Handler._trocar_licenca(tela3, None)
    codigo3, corpo3 = tela3.resposta
    ok(codigo3 == 200 and corpo3.get("ok"),
       f"chave cujo terra tem a PEGADA desta maquina e' aceita (HTTP {codigo3})")
    ok(licenca.ler().get("embarcacao_id") == "PSV III", "a licenca passa a `PSV III`/`servidor-3`")

    if not TEM_F12B:
        raise SystemExit(_fim())
    print("\n(E) RN-60: o diretorio NAO deixa outro terra roubar o endereco (o defeito de todo boot)")
    c = sqlite3.connect(DIR_BANCO)
    c.row_factory = sqlite3.Row
    # o boot do Servidor 2, carregando a chave da bancada (embarcacao -> terra `vps-principal`),
    # anunciando o ENDERECO DELE sob o id do VPS — foi assim que `vps-principal` ficou com
    # `10.10.100.25:8765` em 30/12 12:47 e de novo 13:44.
    r = terras_modulo.anunciar(c, "vps-principal", "", ENDERECO_TERRA, False, "2026-12-30T14:00:00+00:00",
                               CHAVE_VELHA, PEGADA)
    c.commit()
    linha_vps = dict(c.execute("SELECT * FROM terras WHERE id='vps-principal'").fetchone())
    linha_srv2 = dict(c.execute("SELECT * FROM terras WHERE id='servidor-2'").fetchone())
    c.close()
    ok(r.get("ok") is False and "já é anunciado por servidor-2" in str(r.get("erro") or ""),
       f"o anuncio do endereco de outra maquina e' RECUSADO e o conflito declarado: {r.get('erro')}")
    ok(linha_vps["endereco"] == ENDERECO_VPS and linha_srv2["endereco"] == ENDERECO_TERRA,
       "cada terra mantem o proprio endereco (o VPS deixa de ser roubado a cada boot)")

    print("\n(F) sem identidade nenhuma medida: a chave SEGUE e a divergencia e declarada")
    conf2 = licenca.conferir_identidade_da_troca("servidor-7", [], "vps-principal")
    ok(conf2["ok"] and conf2.get("divergencia") is True and not conf2.get("esperado"),
       "sem identidade conhecida nao ha' veto — a divergencia e' declarada (quem decide e' o dono)")
finally:
    licenca.pedir_ao_terra = _original_pedir
    shutil.rmtree(LONGE, ignore_errors=True)

sys.exit(_fim())
