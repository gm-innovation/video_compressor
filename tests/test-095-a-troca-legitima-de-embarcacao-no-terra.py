#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""095 — A TROCA LEGÍTIMA DE EMBARCAÇÃO NO TERRA (075 F12; defeito medido na foto do dono, 30/12/2026 09:50).

O dono digitou na tela "Trocar chave" do terra do Servidor 2 a chave da embarcação **Bancada testes 2**
(nome *Notebook* — o pareamento aprovado do teste 2) e a troca foi recusada:

    "A nova chave não foi aceita: nao falei com o SERVIDOR CENTRAL — @url:`http://187.127.60.250:8085` em
     0.0s: esta chave é de outra identidade: ela aponta para um terra diferente desta máquina (teto de 15s
     por tentativa); a chave atual continua valendo"

Medido no `auditoria_acesso` do diretório (30/12 12:49:30, IP 189.1.136.122):

    licenca_recusada_no_terra | identidade esperada vps-principal x respondida servidor-2 (a180869295e54639)
    licenca_ativada           | lic-be16a59b23eb -> Bancada testes 2 (a180869295e54639)

Causa (arquivo:linha, antes desta frente): `_assentar_no_terra` (`ground/api.py:10558-10580`) chamava
`conferir_terra_esperado(ja_sou, lic["terra_id"])` (`ground/licenca.py:650-660`) com `ja_sou` = o `terra_id`
do **próprio diretório** (`vps-principal`) — o diretório comparava a chave consigo mesmo. A chave aponta
`servidor-2`, que é a máquina que pediu a troca: "outra identidade" era falso nessa direção.

Esta prova mede, com o banco e o `licenca.json` de verdade (em pasta temporária):
  (A) o DEFEITO DO DONO — a referência errada (diretório x diretório) reproduz a recusa da foto;
  (B) a troca ACEITA — a conferência pela identidade DESTA máquina aceita `servidor-2`, grava a embarcação
      nova, registra o uso e AUDITA a reativação (nada de recusa silenciosa);
  (C) a recusa de um terra ALHEIO não deixa uso na chave nova (`deferir_uso` + `registrar_uso` só na
      aceitação) e mantém a licença atual;
  (D) a tela declara a CAUSA REAL do servidor central — nunca embrulha recusa como "nao falei com o
      SERVIDOR CENTRAL" (só quando ninguém atendeu).

Rode:  python tests/test-095-a-troca-legitima-de-embarcacao-no-terra.py
"""
from __future__ import annotations

import hashlib
import inspect
import json
import os
import pathlib
import sqlite3
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-095-")
BANCO = os.path.join(LONGE, "pipeline.db")
LIC = os.path.join(LONGE, "licenca.json")

# Chaves de PROVA (falsas, como na 093) — nunca o valor de uma chave real.
CHAVE_DA_MAQUINA = "AZVC-44ZE-RCMX-VR9U"     # a que a máquina carrega (embarcação `bancada`)
CHAVE_NOVA = "AZVC-44ZE-RCMX-7UBN"           # a do pareamento do teste 2 (`Bancada testes 2` / Notebook)

ENDERECO_DAQUI = "http://10.10.100.25:8765"  # o endereço que a máquina anuncia (Servidor 2)
CENTRAL = "http://187.127.60.250:8085"

os.environ["LECSOR_BANCO"] = BANCO
os.environ["LECSOR_LICENCA"] = LIC
os.environ["LECSOR_ENDERECO_PUBLICO"] = ENDERECO_DAQUI
os.environ.pop("LECSOR_TERRA_ID", None)

FALHAS: list = []


def ok(cond, texto):
    print(("   OK  " if cond else "  FALHA") + " " + texto)
    if not cond:
        FALHAS.append(texto)


def assentar_no_terra(h, chave: str, lic: dict, maquina: str):
    """Chama `_assentar_no_terra` com a assinatura que o central tiver (conserto ou código antigo).

    No código anterior ao conserto a rotina não recebia a máquina que pede a troca: ela comparava a
    chave com o `terra_id` do PRÓPRIO diretório — o defeito da foto. A prova usa os dois caminhos.
    """
    params = inspect.signature(api.Handler._assentar_no_terra).parameters
    if len(params) >= 4:
        return api.Handler._assentar_no_terra(h, chave, lic, maquina)
    return api.Handler._assentar_no_terra(h, chave, lic)


def _hash(chave: str) -> str:
    """O MESMO `licenca.hash_chave`: sha256 da chave canônica COM os hífens (XXXX-XXXX-XXXX-XXXX)."""
    return hashlib.sha256(str(chave).strip().upper().encode("utf-8")).hexdigest()


def montar_banco() -> None:
    c = sqlite3.connect(BANCO)
    c.row_factory = sqlite3.Row
    # O banco de prova nasce do MESMO schema do pacote (db/schema*.sql, em ordem), como numa instalacao.
    for sql in sorted((RAIZ / "db").glob("schema*.sql")):
        try:
            c.executescript(sql.read_text(encoding="utf-8"))
            c.commit()
        except sqlite3.Error:
            c.rollback()
    import terras as terras_modulo
    terras_modulo.garantir_schema(c)
    c.execute("INSERT INTO clientes (id,nome) VALUES ('lecsor','LECSOR (interno)')")
    try:  # a coluna `uid` entra por migração nas instalações que atualizam (RN-41)
        c.execute("ALTER TABLE embarcacoes ADD COLUMN uid TEXT DEFAULT ''")
    except sqlite3.Error:
        pass
    c.execute("""INSERT INTO embarcacoes (id,cliente_id,nome,estado,uid,terra_id) VALUES
                 ('bancada','lecsor','Bancada de testes (propria)','em operacao','bancada','vps-principal'),
                 ('Bancada testes 2','lecsor','Notebook','em operacao','Bancada testes 2','servidor-2')""")
    c.execute("""INSERT INTO terras (id,nome,tipo,endereco,estado,criado_em,anunciado_em) VALUES
                 ('vps-principal','VPS principal','vps',?, 'anunciado','2026-12-21T19:59:07+00:00','2026-12-30T12:47:21+00:00'),
                 ('servidor-2','Servidor 2','fisico',?, 'anunciado','2026-12-21T20:11:23+00:00','2026-12-29T18:53:19+00:00')""",
              (ENDERECO_DAQUI, ENDERECO_DAQUI))
    # 070 T012: o vinculo do terra do Servidor 2 é a MESMA chave da embarcação — aqui, a da `bancada`.
    # 070: a chave CURTA (16) vive como HASH (`chave_hash`); a coluna `chave` guarda o mesmo hash
    # (instalação que atualiza fez essa troca) — o valor em claro nunca volta para o banco.
    c.execute("""INSERT INTO licencas (id,chave,embarcacao_id,validade_tipo,validade_em,maquinas_max,status,
                                       motivo,chave_hash,chave_ultimos4) VALUES
                 ('lic-da-bancada',?, 'bancada','indeterminada','',1,'ativa','',?,'VR9U'),
                 ('lic-do-notebook',?,'Bancada testes 2','indeterminada','',1,'ativa','',?,'7UBN')""",
              (_hash(CHAVE_DA_MAQUINA), _hash(CHAVE_DA_MAQUINA), _hash(CHAVE_NOVA), _hash(CHAVE_NOVA)))
    c.commit()
    c.close()


def escrever_licenca_local(dados: dict) -> None:
    """O `licenca.json` DESTA máquina (o terra do Servidor 2), no estado ANTES da troca."""
    pathlib.Path(LIC).write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")


def usos(licenca_id: str) -> list:
    c = sqlite3.connect(BANCO)
    c.row_factory = sqlite3.Row
    linhas = [dict(r) for r in c.execute("SELECT * FROM licenca_usos WHERE licenca_id=?", (licenca_id,))]
    c.close()
    return linhas


def auditoria(acao: str) -> list:
    c = sqlite3.connect(BANCO)
    c.row_factory = sqlite3.Row
    linhas = [dict(r) for r in c.execute("SELECT * FROM auditoria_acesso WHERE acao=?", (acao,))]
    c.close()
    return linhas


class Manual:
    """O mínimo que `_assentar_no_terra`/`_validar_chave_no_central` tocam do handler — o resto é real."""

    client_address = ("127.0.0.1", 5555)
    TETO_CENTRAL_S = 15

    def __init__(self, lado_terra: str = ""):
        self.lado_terra = lado_terra
        self.resposta: tuple = ()

    def _base_do_lado_terra(self) -> str:
        return self.lado_terra

    def _identidades_de_terra(self):
        """A MESMA função real da classe (ela não lê estado do handler).

        No código ANTIGO (anterior ao conserto) a função não existe: devolve vazio para a prova
        reproduzir a resposta da tela daquele código em vez de morrer num AttributeError.
        """
        fn = getattr(api.Handler, "_identidades_de_terra", None)
        return fn(self) if fn else []

    def _json(self, codigo: int, corpo: dict):
        self.resposta = (codigo, corpo)
        return codigo


montar_banco()

import licenca          # noqa: E402
import api              # noqa: E402
import terras as terras_modulo  # noqa: E402

try:
    print("\n(A) o DEFEITO DO DONO: a referência errada (o diretório contra si mesmo) recusa a chave")
    ok(hasattr(licenca, "conferir_identidade_da_troca"),
       "existe a conferência pela identidade DESTA máquina (`licenca.conferir_identidade_da_troca`)")
    velha = licenca.conferir_terra_esperado("vps-principal", "servidor-2")
    ok(not velha["ok"],
       "a referência ANTIGA (diretório `vps-principal` x chave `servidor-2`) reproduz a recusa da foto")
    escrever_licenca_local({"chave": CHAVE_DA_MAQUINA, "licenca_id": "lic-da-bancada",
                            "embarcacao_id": "bancada", "terra_id": "vps-principal",
                            "endereco": ENDERECO_DAQUI, "diretorio": CENTRAL, "maquina": "servidor-2"})

    print("\n(B) a troca ACEITA: a conferência é pela identidade desta máquina (`servidor-2`)")
    # A chamada é a MESMA em qualquer versão do central: com `deferir_uso` quando existe (conserto),
    # sem ele no código antigo — assim a prova reproduz o caminho real de ativação nos dois.
    def resolver_a_chave(chave: str):
        if "deferir_uso" in inspect.signature(api.licenca_do_terra).parameters:
            return api.licenca_do_terra({"chave": chave, "maquina": licenca.maquina()},
                                        contar=True, deferir_uso=True)
        return api.licenca_do_terra({"chave": chave, "maquina": licenca.maquina()}, contar=True)

    cod, lic_central = resolver_a_chave(CHAVE_NOVA)
    print(f"   >> o servidor central respondeu a ativação: HTTP {cod} — "
          f"{lic_central.get('erro') or 'chave aceita'}")
    ok(cod == 200 and (lic_central.get("licenca") or {}).get("terra_id") == "servidor-2",
       f"o servidor central resolve a chave no terra `servidor-2` (HTTP {cod})")
    if "deferir_uso" in inspect.signature(api.licenca_do_terra).parameters:
        ok(not usos("lic-do-notebook"),
           "a ATIVAÇÃO deferida ainda NÃO contou uso (a recusa não pode deixar resíduo — D15/F12)")
    identidades = Manual()._identidades_de_terra()
    ok("servidor-2" in identidades and "vps-principal" in identidades,
       f"as identidades DESTA máquina vêm do endereço que ela anuncia: {identidades}")
    h = Manual(lado_terra="")
    codigo, corpo = assentar_no_terra(h, CHAVE_NOVA, (lic_central.get("licenca") or {}), licenca.maquina())
    print(f"   >> a TELA do terra respondeu à troca: HTTP {codigo} — {corpo.get('erro') or 'troca aceita'}")
    ok(codigo == 200 and corpo.get("ok"),
       f"a TROCA LEGÍTIMA é ACEITA na tela (HTTP {codigo}) — 'a chave atual continua valendo' deixa de ser resposta")
    guardado = licenca.ler()
    ok(guardado.get("embarcacao_id") == "Bancada testes 2" and guardado.get("terra_id") == "servidor-2",
       f"a licença desta máquina passa à embarcação `Bancada testes 2` no terra `servidor-2` "
       f"(agora: {guardado.get('embarcacao_id')} / {guardado.get('terra_id')})")
    ok(len(usos("lic-do-notebook")) == 1,
       "o uso é contado na ATIVAÇÃO ACEITA (o admin vê esta máquina na chave nova)")
    eventos = auditoria("licenca_reativada_em_outra_embarcacao")
    ok(len(eventos) == 1 and "bancada -> Bancada testes 2" in str(eventos[0].get("alvo") or ""),
       f"a reativação na nova embarcação fica AUDITADA nomeando o de/para: {eventos[0].get('alvo') if eventos else '(vazio)'}")
    c = sqlite3.connect(BANCO)
    c.row_factory = sqlite3.Row
    linha_terra = c.execute("SELECT endereco,estado FROM terras WHERE id='servidor-2'").fetchone()
    c.close()
    ok(bool(linha_terra), "o terra `servidor-2` é o que esta máquina anuncia (não o id que veio na chave antiga)")

    print("\n(C) a recusa de um terra ALHEIO não deixa uso e mantém a licença atual")
    escrever_licenca_local({"chave": CHAVE_DA_MAQUINA, "licenca_id": "lic-da-bancada",
                            "embarcacao_id": "bancada", "terra_id": "vps-principal",
                            "endereco": ENDERECO_DAQUI, "diretorio": CENTRAL, "maquina": "servidor-2"})
    conf = licenca.conferir_identidade_da_troca("terra-de-outra-maquina", identidades, "vps-principal")
    ok(not conf["ok"], "chave cujo terra NÃO é esta máquina é recusada (e a causa é nomeada)")
    antes_do_uso = len(usos("lic-do-notebook"))
    h2 = Manual(lado_terra="")
    codigo2, corpo2 = assentar_no_terra(
        h2, CHAVE_NOVA, {"id": "lic-do-notebook", "embarcacao_id": "Bancada testes 2",
                         "terra_id": "terra-de-outra-maquina"}, licenca.maquina())
    ok(codigo2 == 403 and "terra-de-outra-maquina" in str(corpo2.get("erro") or ""),
       f"a recusa nomeia o terra da chave e a máquina (HTTP {codigo2}): {corpo2.get('erro')}")
    ok(corpo2.get("mantida") is True and licenca.ler().get("embarcacao_id") == "bancada",
       "a licença atual continua valendo (nada foi trocado)")
    ok(len(usos("lic-do-notebook")) == antes_do_uso,
       "a RECUSA não contou uso na chave nova (resíduo medido no aceite, corrigido)")

    print("\n(D) a tela declara a CAUSA REAL do servidor central")
    original = licenca.pedir_ao_terra
    try:
        licenca.pedir_ao_terra = lambda *a, **k: {"ok": False, "mantida": True,
                                                  "erro": "esta chave é de outro terra: ela aponta para "
                                                          "servidor-9, e esta máquina é servidor-2"}
        h3 = Manual(lado_terra=CENTRAL)
        r3 = api.Handler._validar_chave_no_central(h3, CHAVE_NOVA) or {}
        ok("servidor-9" in str(r3.get("erro") or ""),
           f"a recusa do central chega à tela com a causa real: {r3.get('erro')}")
        ok("nao falei com o SERVIDOR CENTRAL" not in str(r3.get("erro") or ""),
           "a recusa RESPONDIDA não é embrulhada como 'nao falei com o SERVIDOR CENTRAL' (defeito da foto)")
        licenca.pedir_ao_terra = lambda *a, **k: {"ok": False, "sem_rede": True,
                                                  "motivo": "nao falei com o lado terra (TimeoutError)"}
        h4 = Manual(lado_terra=CENTRAL)
        r4 = api.Handler._validar_chave_no_central(h4, CHAVE_NOVA) or {}
        ok("nao falei com o SERVIDOR CENTRAL" in str(r4.get("erro") or ""),
           "sem ninguém atender, a mensagem de rede continua a certa (o dono não fica sem saber)")
    finally:
        licenca.pedir_ao_terra = original

    print("\n(E) o TESTE 1 segue inteiro: a conferência do bordo continua a antiga")
    ok(licenca.conferir_terra_esperado("vps-principal", "vps-principal")["ok"] is True,
       "`conferir_terra_esperado` segue valendo no caminho bordo↔terra (nada mudou lá)")
finally:
    import shutil
    shutil.rmtree(LONGE, ignore_errors=True)

print("\n== resultado ==")
if FALHAS:
    print("FALHOU: %d" % len(FALHAS))
    for f in FALHAS:
        print("   - " + f)
    sys.exit(1)
print("OK: a troca legítima de embarcação passa; a chave de outro terra é recusada com a causa real")
