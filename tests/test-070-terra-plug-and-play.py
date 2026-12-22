#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""070 — Lado terra plug & play: lista de terras, identidade, diretorio, caminho direto.

Prova das fases 1-4 (T001-T015) sobre os modulos de verdade, banco temporario:
    python tests/test-070-terra-plug-and-play.py
"""
from __future__ import annotations

import os
import subprocess
import pathlib
import sqlite3
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-070-")
os.environ["LECSOR_LICENCA"] = str(pathlib.Path(LONGE) / "licenca.json")

import licenca  # noqa: E402
import terras  # noqa: E402

falhas: list[str] = []


def exigir(cond, texto: str) -> None:
    print(("  OK   " if cond else "  FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def banco() -> sqlite3.Connection:
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE clientes (id TEXT PRIMARY KEY, nome TEXT, terra_url TEXT DEFAULT '')")
    c.execute("""CREATE TABLE embarcacoes (id TEXT PRIMARY KEY, cliente_id TEXT, nome TEXT,
                 terra_url TEXT DEFAULT '')""")
    c.execute("CREATE TABLE licencas (id TEXT PRIMARY KEY, embarcacao_id TEXT, chave TEXT)")
    return c


c = banco()
terras.garantir_schema(c)
terras.garantir_schema(c)  # idempotente
cols = {r[1] for r in c.execute("PRAGMA table_info(embarcacoes)")}
exigir("terra_id" in cols, "T001 schema: embarcacoes ganha terra_id")
r = terras.criar(c, "Terra do cliente B", "fisico")
exigir(r["ok"] and r["terra"]["estado"] == "pendente" and r["terra"]["endereco_pendente"],
       "T001 terra fisico nasce pendente, sem endereco e sem cair na VPS")
exigir(bool(r["terra"].get("credencial")), "T001 credencial nasce com o terra (devolvida uma vez)")
exigir("credencial_hash" not in terras.listar(c)[0], "T001 hash da credencial nunca sai na lista")
exigir(not terras.criar(c, "Terra do cliente B", "fisico")["ok"], "T001 id duplicado recusado")

# T002 migracao
c2 = banco()
c2.execute("INSERT INTO clientes VALUES ('emp-a','Empresa A','')")
c2.execute("INSERT INTO clientes VALUES ('emp-b','Empresa B','https://terra-b.exemplo')")
c2.execute("INSERT INTO embarcacoes VALUES ('emb-1','emp-a','PSV 1','')")
c2.execute("INSERT INTO embarcacoes VALUES ('emb-2','emp-b','PSV 2','')")
c2.execute("INSERT INTO embarcacoes VALUES ('emb-3','emp-a','PSV 3','https://so-dela.exemplo')")
rel = terras.migrar(c2, "http://187.127.60.250:8085")
exigir(terras.terra_da_embarcacao(c2, "emb-1")["id"] == "vps-principal",
       "T002 sem endereco aponta explicitamente para VPS principal")
exigir(terras.terra_da_embarcacao(c2, "emb-2")["endereco"] == "https://terra-b.exemplo",
       "T002 herda o terra da empresa (regra 045 preservada)")
exigir(terras.terra_da_embarcacao(c2, "emb-3")["endereco"] == "https://so-dela.exemplo",
       "T002 terra_url proprio vira item da lista")
exigir(bool(rel["embarcacoes"]) and terras.ultimo_relatorio_migracao(c2) == rel,
       "T002 relatorio do migrado guardado para conferencia")
rel2 = terras.migrar(c2, "http://187.127.60.250:8085")
exigir(not rel2["embarcacoes"] and not rel2["empresas"], "T002 migracao idempotente")

# T005 fase 1 na API de verdade (processo separado, banco temporario)
pasta = pathlib.Path(LONGE) / "api"
pasta.mkdir(exist_ok=True)
codigo = '''
import api, terras
api.inicializar()
with api.conexao() as c:
    c.execute("INSERT INTO clientes (id,nome,terra_url) VALUES ('emp','Emp','')")
    c.execute("INSERT INTO embarcacoes (id,cliente_id,nome,terra_url) VALUES ('emb','emp','PSV','')")
    terras.migrar(c, "http://vps.exemplo:8085")
    r = terras.criar(c, "Fisico B", "fisico")
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id='emb'", (r["terra"]["id"],))
assert api.endereco_do_terra("emb") == "", "pendente nao pode virar VPS"
arv = api.arvore_do_painel({"papel": "admin", "id": 1, "cliente_id": ""})
emb = [e for emp in arv["empresas"] for e in emp["embarcacoes"] if e["id"] == "emb"][0]
assert emb["terra"]["estado"] == "pendente" and emb["terra"]["endereco_pendente"], emb["terra"]
assert any(t["id"] == "vps-principal" for t in arv["terras"]), arv["terras"]
print("api-070-ok")
'''
env = dict(os.environ, LECSOR_BANCO=str(pasta / "pipeline.db"))
r = subprocess.run([sys.executable, "-c", codigo], cwd=str(RAIZ / "ground"), env=env,
                   capture_output=True, text=True, timeout=120)
exigir(r.returncode == 0 and "api-070-ok" in r.stdout,
       "T005 API: pendente explicito, arvore expoe lista e terra efetivo " + (r.stderr[-300:] if r.returncode else ""))

# T006 identidade no token, mesmo pendente
tok = licenca.gerar_token("ABCD-EFGH-JKLM-NPQR", "", "emb-a", "emp-a", "terra-b", "http://vps.exemplo")
lido = licenca.ler_token(tok)
exigir(lido.get("terra_id") == "terra-b" and lido.get("cliente_id") == "emp-a"
       and lido.get("embarcacao_id") == "emb-a" and lido.get("endereco") == "",
       "T006 token carrega empresa+embarcacao+terra esperado sem endereco (pendente)")
exigir(licenca.gerar_token("ABCD-EFGH-JKLM-NPQR", "") == licenca.normalizar("ABCD-EFGH-JKLM-NPQR"),
       "T006 chave antiga sem identidade continua a de sempre")

# T007 conferencia do lado terra (API de verdade)
codigo2 = (
    "import os, api, terras, licenca\n"
    "api.inicializar()\n"
    "with api.conexao() as c:\n"
    "    c.execute(\"INSERT INTO clientes (id,nome) VALUES ('emp','Emp')\")\n"
    "    ta = terras.criar(c, 'Terra A', 'fisico', 'https://a.exemplo')['terra']\n"
    "    tb = terras.criar(c, 'Terra B', 'fisico', 'https://b.exemplo')['terra']\n"
    "    c.execute(\"INSERT INTO embarcacoes (id,cliente_id,nome,terra_id) VALUES ('emb-a','emp','A',?)\", (ta['id'],))\n"
    "    chave = licenca.gerar()\n"
    "    c.execute(\"INSERT INTO licencas (id,chave,embarcacao_id,validade_tipo,validade_em,maquinas_max,status) VALUES ('lic-a',?,'emb-a','indeterminada','',1,'ativa')\", (chave,))\n"
    "os.environ['LECSOR_TERRA_ID'] = tb['id']\n"
    "cod, corpo = api.licenca_do_terra({'chave': chave, 'maquina': 'pc-a'})\n"
    "assert cod == 403 and 'não pertence' in corpo['erro'], (cod, corpo)\n"
    "with api.conexao() as c:\n"
    "    ev = [e[0] for e in c.execute('SELECT evento FROM diretorio_eventos')]\n"
    "assert 'recusa_identidade_terra' in ev, ev\n"
    "os.environ['LECSOR_TERRA_ID'] = ta['id']\n"
    "cod, corpo = api.licenca_do_terra({'chave': chave, 'maquina': 'pc-a'})\n"
    "assert cod == 200 and corpo['licenca']['terra_id'] == ta['id'], (cod, corpo)\n"
    "print('identidade-070-ok')\n"
)
pasta2 = pathlib.Path(LONGE) / "api2"
pasta2.mkdir(exist_ok=True)
env2 = dict(os.environ, LECSOR_BANCO=str(pasta2 / "pipeline.db"))
r2 = subprocess.run([sys.executable, "-c", codigo2], cwd=str(RAIZ / "ground"), env=env2,
                    capture_output=True, text=True, timeout=120)
exigir(r2.returncode == 0 and "identidade-070-ok" in r2.stdout,
       "T007 terra B recusa token da embarcacao A (auditado); terra A aceita "
       + (r2.stderr[-300:] if r2.returncode else ""))

exigir(not licenca.conferir_terra_esperado("terra-a", "terra-b")["ok"],
       "T008 bordo recusa terra com identidade diferente da esperada")
exigir(licenca.conferir_terra_esperado("", "terra-b")["ok"],
       "T008 chave antiga sem identidade nao quebra")

# T010/T011 diretorio
c3 = banco()
terras.garantir_schema(c3)
c3.execute("INSERT INTO clientes (id,nome) VALUES ('emp','Emp')")
ta = terras.criar(c3, "Terra A", "fisico")["terra"]
tb = terras.criar(c3, "Terra B", "fisico", "https://b.exemplo")["terra"]
c3.execute("INSERT INTO embarcacoes (id,cliente_id,nome,terra_id) VALUES ('emb-a','emp','A',?)", (ta["id"],))
c3.execute("INSERT INTO licencas (id,embarcacao_id,chave) VALUES ('lic-a','emb-a','CHAVE-A')")
exigir(terras.resolver(c3, "CHAVE-A")["estado"] == "pendente",
       "T011 antes do anuncio, resolucao devolve pendente (nunca o terra B)")
exigir(not terras.anunciar(c3, ta["id"], "credencial-errada", "https://a.exemplo")["ok"],
       "T010 anuncio com credencial errada recusado")
exigir(terras.anunciar(c3, ta["id"], ta["credencial"], "https://a.exemplo", True)["ok"],
       "T010 terra se anuncia com a credencial dele")
res = terras.resolver(c3, "CHAVE-A")
exigir(res["endereco"] == "https://a.exemplo" and res["terra_id"] == ta["id"],
       "T011 bordo resolve so' o terra dele")
exigir(not terras.resolver(c3, "CHAVE-INEXISTENTE")["ok"], "T011 chave desconhecida recusada")

# T012 bordo resolve com cache/pendente
licenca.gravar({"chave": "ABCD-EFGH-JKLM-NPQR", "embarcacao_id": "emb-a",
                "terra_id": "terra-a", "diretorio": "http://vps.exemplo"})
r = licenca.resolver_terra(buscar=lambda b, c: {"ok": True, "estado": "pendente",
                                                "terra_id": "terra-a", "endereco": ""})
exigir(r["estado"] == "pendente" and not r["endereco"], "T012 sem anuncio: pendente explicito")
r = licenca.resolver_terra(buscar=lambda b, c: {"ok": True, "estado": "anunciado",
                                                "terra_id": "terra-b",
                                                "endereco": "https://b.exemplo"})
exigir(r["estado"] == "recusado", "T012 resolucao para outro terra e' recusada no bordo")
r = licenca.resolver_terra(buscar=lambda b, c: {"ok": True, "estado": "anunciado",
                                                "terra_id": "terra-a",
                                                "endereco": "https://a.exemplo",
                                                "caminho": "direto (porta liberada)"})
exigir(r["ok"] and r["endereco"] == "https://a.exemplo", "T012 resolve e guarda cache")
r = licenca.resolver_terra(buscar=lambda b, c: {"ok": False, "sem_rede": True})
exigir(r["ok"] and r["caminho"] == "cache" and r["endereco"] == "https://a.exemplo",
       "T012 diretorio fora do ar com cache segue operando")

eventos = [e[0] for e in c3.execute("SELECT evento FROM diretorio_eventos ORDER BY id")]
exigir(all(e in eventos for e in ("resolucao_pendente", "anuncio_recusado", "anuncio",
                                  "resolucao", "resolucao_recusada")),
       f"T013 auditoria registra anuncio/resolucao/recusa/pendente {eventos}")

exigir(res["caminho"] == "direto (porta liberada)",
       "T014 porta liberada e' o caminho preferencial declarado na resolucao/saude")

# T015 gate G4: HTTP de verdade — anuncio, resolucao direta, bordo aponta direto (sem VPS no video)
import json as _json
import socket as _socket
import time as _time
import urllib.request as _url

pasta4 = pathlib.Path(LONGE) / "api4"
pasta4.mkdir(exist_ok=True)
env4 = dict(os.environ, LECSOR_BANCO=str(pasta4 / "pipeline.db"), LECSOR_SEM_AMBIENTE="1")
env4.pop("LECSOR_LADO_TERRA_API", None)
_s = _socket.socket()
_s.bind(("127.0.0.1", 0))
porta4 = _s.getsockname()[1]
_s.close()
proc4 = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta4)],
                         cwd=str(RAIZ), env=env4, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
try:
    base4 = f"http://127.0.0.1:{porta4}"
    for _ in range(60):
        try:
            with _url.urlopen(base4 + "/api/saude", timeout=2) as _r:
                if _r.status == 200:
                    break
        except Exception:  # noqa: BLE001
            _time.sleep(0.5)
    con4 = sqlite3.connect(str(pasta4 / "pipeline.db"))
    con4.row_factory = sqlite3.Row
    con4.execute("INSERT INTO clientes (id,nome) VALUES ('emp','Emp')")
    t4 = terras.criar(con4, "Fisico G4", "fisico")["terra"]
    con4.execute("INSERT INTO embarcacoes (id,cliente_id,nome,terra_id) VALUES ('emb-g4','emp','G4',?)",
                 (t4["id"],))
    con4.execute("INSERT INTO licencas (id,chave,embarcacao_id,validade_tipo,validade_em,maquinas_max,status) "
                 "VALUES ('lic-g4','CHAVE-G4','emb-g4','indeterminada','',1,'ativa')")
    con4.commit()
    con4.close()

    def post4(rota, corpo):
        req = _url.Request(base4 + rota, data=_json.dumps(corpo).encode(),
                           headers={"Content-Type": "application/json"}, method="POST")
        try:
            with _url.urlopen(req, timeout=10) as r:
                return r.status, _json.loads(r.read() or b"{}")
        except Exception as e:  # noqa: BLE001
            return getattr(e, "code", 0), {}

    cod, corpo = post4("/api/diretorio/resolver", {"chave": "CHAVE-G4"})
    exigir(cod == 200 and corpo.get("estado") == "pendente",
           "T015/G4 HTTP: antes do anuncio, pendente")
    cod, corpo = post4("/api/diretorio/anunciar",
                       {"terra_id": t4["id"], "credencial": t4["credencial"],
                        "endereco": "https://terra-cliente.exemplo:8085", "porta_liberada": True})
    exigir(cod == 200 and corpo.get("ok"), "T015/G4 HTTP: terra anuncia com porta liberada")
    cod, corpo = post4("/api/diretorio/resolver", {"chave": "CHAVE-G4"})
    exigir(cod == 200 and corpo.get("endereco") == "https://terra-cliente.exemplo:8085"
           and corpo.get("caminho") == "direto (porta liberada)",
           "T015/G4 HTTP: resolucao entrega endereco direto; diretorio so' traduziu identidade")
finally:
    proc4.terminate()
    try:
        proc4.wait(timeout=10)
    except Exception:  # noqa: BLE001
        proc4.kill()

# Correcao 21/12/2026: chave CURTA digitavel (defeito visto pelo dono no admin)
import re as _re
for _ in range(50):
    _k = licenca.gerar()
    assert _re.fullmatch(r"[0-9A-HJ-KM-NP-Z]{4}(-[0-9A-HJ-KM-NP-Z]{4}){3}", _k), _k
    assert not set(_k) & set("OIL"), _k
exigir(True, "chave curta: 16 significativos XXXX-XXXX-XXXX-XXXX, sem 0/O 1/I/L ambiguos")
_curta = licenca.gerar()
_legado = licenca.gerar_token(_curta, "https://terra.exemplo", "emb-a", "emp-a", "terra-a", "http://vps.exemplo")
exigir(len(_legado) > 60 and licenca.extrair_chave(_legado) == _curta,
       "token longo legado LECSOR1- continua aceito e extrai a chave curta")

codigo3 = (
    "import os, api, terras, licenca\n"
    "api.inicializar()\n"
    "with api.conexao() as c:\n"
    "    c.execute(\"INSERT INTO clientes (id,nome) VALUES ('emp','Emp')\")\n"
    "    t = terras.criar(c, 'Fisico Curta', 'fisico')['terra']\n"
    "    c.execute(\"INSERT INTO embarcacoes (id,cliente_id,nome,terra_id) VALUES ('emb','emp','PSV',?)\", (t['id'],))\n"
    "    chave = licenca.gerar()\n"
    "    c.execute(\"INSERT INTO licencas (id,chave,chave_hash,chave_ultimos4,embarcacao_id,validade_tipo,validade_em,maquinas_max,status) VALUES ('lic','',?,?,'emb','indeterminada','',2,'ativa')\", (licenca.hash_chave(chave), licenca.ultimos4(chave)))\n"
    "    claro = c.execute(\"SELECT chave FROM licencas WHERE id='lic'\").fetchone()[0]\n"
    "    assert claro == '', 'chave nao pode ficar em claro no servidor'\n"
    "cod, corpo = api.licenca_do_terra({'chave': chave, 'maquina': 'pc-1'})\n"
    "assert cod == 200 and corpo['licenca']['terra_id'] == t['id'], (cod, corpo)\n"
    "assert corpo['licenca']['embarcacao_id'] == 'emb' and corpo['licenca']['cliente_id'] == 'emp'\n"
    "legado = licenca.gerar_token(chave, '', 'emb', 'emp', t['id'], '')\n"
    "cod, corpo = api.licenca_do_terra({'chave': licenca.extrair_chave(legado), 'maquina': 'pc-2'})\n"
    "assert cod == 200, (cod, corpo)\n"
    "cod, corpo = api.licenca_do_terra({'chave': licenca.gerar(), 'maquina': 'pc-x'})\n"
    "assert cod == 404, (cod, corpo)\n"
    "with api.conexao() as c:\n"
    "    assert terras.resolver(c, chave)['estado'] == 'pendente'\n"
    "    assert terras.anunciar(c, t['id'], t['credencial'], 'https://cliente.exemplo:8085', True)['ok']\n"
    "    r = terras.resolver(c, legado)\n"
    "    assert r['endereco'] == 'https://cliente.exemplo:8085' and r['caminho'] == 'direto (porta liberada)', r\n"
    "    assert not terras.resolver(c, licenca.gerar())['ok']\n"
    "    ev = [e[0] for e in c.execute('SELECT evento FROM diretorio_eventos')]\n"
    "    assert 'resolucao_recusada' in ev, ev\n"
    "print('chave-curta-ok')\n"
)
pasta3 = pathlib.Path(LONGE) / "api3"
pasta3.mkdir(exist_ok=True)
env3 = dict(os.environ, LECSOR_BANCO=str(pasta3 / "pipeline.db"))
r3 = subprocess.run([sys.executable, "-c", codigo3], cwd=str(RAIZ / "ground"), env=env3,
                    capture_output=True, text=True, timeout=120)
exigir(r3.returncode == 0 and "chave-curta-ok" in r3.stdout,
       "chave curta: ativacao+identidade do servidor, legado longo ativa/resolve, "
       "pendente->anuncio->direto, errada recusada/auditada, hash sem claro "
       + (r3.stderr[-400:] if r3.returncode else ""))


# Correcao 22/12/2026: chave RECUPERAVEL, a MESMA no bordo e no terra (dono).
codigo4 = (
    "import os, sqlite3, licenca, terras, api\n"
    "chave = licenca.gerar()\n"
    "cifrada = licenca.cifrar_chave(chave)\n"
    "assert cifrada and chave not in cifrada and licenca.decifrar_chave(cifrada) == chave\n"
    "assert licenca.decifrar_chave(cifrada[:-2] + 'AA') == '', 'adulterada tem que falhar'\n"
    "with api.conexao() as c:\n"
    "    c.execute(\"CREATE TABLE IF NOT EXISTS clientes (id TEXT PRIMARY KEY, nome TEXT)\")\n"
    "    c.execute(\"CREATE TABLE IF NOT EXISTS embarcacoes (id TEXT PRIMARY KEY, nome TEXT, cliente_id TEXT)\")\n"
    "    c.execute(\"CREATE TABLE IF NOT EXISTS licencas (id TEXT PRIMARY KEY, chave TEXT, embarcacao_id TEXT, validade_tipo TEXT, validade_em TEXT, maquinas_max INTEGER, status TEXT, motivo TEXT, criada_em TEXT)\")\n"
    "    c.execute(\"CREATE TABLE IF NOT EXISTS licenca_usos (licenca_id TEXT, maquina TEXT, primeiro_em TEXT, ultimo_em TEXT)\")\n"
    "    c.execute(\"INSERT OR IGNORE INTO clientes (id,nome) VALUES ('cli','Cliente')\")\n"
    "    c.execute(\"INSERT INTO embarcacoes (id,nome,cliente_id) VALUES ('emb','Notebook','cli')\")\n"
    "    antiga = licenca.gerar()\n"
    "    c.execute(\"INSERT INTO licencas (id,chave,embarcacao_id,validade_tipo,validade_em,maquinas_max,status,motivo,criada_em) VALUES ('lic-antiga',?,'emb','indeterminada','',1,'ativa','','2026-12-22')\", (antiga,))\n"
    "    terras.garantir_schema(c)\n"
    "    linha = c.execute(\"SELECT chave_cifrada FROM licencas WHERE id='lic-antiga'\").fetchone()\n"
    "    assert licenca.decifrar_chave(linha[0]) == antiga, 'migracao: claro antigo vira cifrada recuperavel'\n"
    "    so_hash = licenca.gerar()\n"
    "    c.execute(\"INSERT INTO licencas (id,chave,chave_hash,chave_ultimos4,chave_cifrada,embarcacao_id,validade_tipo,validade_em,maquinas_max,status,motivo,criada_em) VALUES ('lic-hash',?,?,?,'','emb','indeterminada','',1,'ativa','','2026-12-22')\", (licenca.hash_chave(so_hash), licenca.hash_chave(so_hash), licenca.ultimos4(so_hash)))\n"
    "    c.commit()\n"
    "class Falso: pass\n"
    "lista = api.Handler._licencas_do_painel(Falso())\n"
    "por_id = {i['id']: i for i in lista}\n"
    "assert por_id['lic-antiga']['chave'] == antiga and por_id['lic-antiga']['chave_recuperavel']\n"
    "assert por_id['lic-hash']['chave'] == '' and not por_id['lic-hash']['chave_recuperavel']\n"
    "assert 'chave_cifrada' not in por_id['lic-antiga'] and 'chave_hash' not in por_id['lic-antiga']\n"
    "cod, corpo = api.licenca_do_terra({'chave': por_id['lic-antiga']['chave'], 'maquina': 'pc-bordo'})\n"
    "assert cod == 200 and corpo['licenca']['embarcacao_id'] == 'emb', (cod, corpo)\n"
    "print('chave-recuperavel-ok')\n"
)
pasta4 = pathlib.Path(LONGE) / "api4"
pasta4.mkdir(exist_ok=True)
env4 = dict(os.environ, LECSOR_BANCO=str(pasta4 / "pipeline.db"),
            LECSOR_LICENCA=str(pasta4 / "licenca.json"), LECSOR_SEGREDO="segredo-de-teste-070")
r4 = subprocess.run([sys.executable, "-c", codigo4], cwd=str(RAIZ / "ground"), env=env4,
                    capture_output=True, text=True, timeout=120)
exigir(r4.returncode == 0 and "chave-recuperavel-ok" in r4.stdout,
       "chave recuperavel: mesma chave lida de volta pela API e ativa o bordo, "
       "migracao do claro antigo, so-hash irrecuperavel sinalizado "
       + (r4.stderr[-400:] if r4.returncode else ""))
_admin = (RAIZ / "admin" / "admin.js").read_text(encoding="utf-8")
exigir("antigo.textContent === texto" in _admin and "UMA única vez" in _admin
       and "gere outra chave para ver uma nova" not in _admin,
       "admin: recado deduplicado e mensagem unica do legado so-hash")


# Correcao 22/12/2026: TROCAR CHAVE no bordo (dono: "depois que o bordo recebe a
# chave, ele nao da opcao de inserir outra chave"). Valida antes, substitui so' com
# ok, invalida mantem a antiga, gravacoes intactas, escrita atomica com .bak.
codigo5 = (
    "import json, os, pathlib, licenca\n"
    "pasta = pathlib.Path(os.environ['LECSOR_LICENCA']).parent\n"
    "grav = pasta / 'gravacoes'; grav.mkdir(exist_ok=True)\n"
    "(grav / 'trecho.mp4').write_bytes(b'video-de-verdade')\n"
    "antiga, nova = licenca.gerar(), licenca.gerar()\n"
    "licenca.gravar({'chave': antiga, 'embarcacao_id': 'emb-a', 'terra_id': 'terra-a',"
    " 'endereco': 'http://terra-a', 'terra_cache_endereco': 'http://terra-a'})\n"
    "def recusa(chave): return {'ok': False, 'erro': 'chave nao encontrada'}\n"
    "r = licenca.trocar_chave(nova, recusa)\n"
    "assert not r['ok'] and r['mantida'] and licenca.ler()['chave'] == antiga, r\n"
    "def aceita(chave):\n"
    "    assert chave == nova\n"
    "    return {'ok': True, 'licenca': {'id': 'lic-b', 'embarcacao_id': 'emb-b',"
    " 'embarcacao_nome': 'Notebook', 'terra_id': 'terra-b', 'endereco': '',"
    " 'diretorio': 'http://diretorio'}}\n"
    "r = licenca.trocar_chave(nova, aceita)\n"
    "assert r['ok'] and r['trocada'] and licenca.ler()['chave'] == nova, r\n"
    "assert licenca.ler()['embarcacao_id'] == 'emb-b' and licenca.ler()['terra_id'] == 'terra-b'\n"
    "assert 'terra_cache_endereco' not in licenca.ler(), 'cache do terra antigo limpo'\n"
    "assert (grav / 'trecho.mp4').read_bytes() == b'video-de-verdade', 'gravacoes intactas'\n"
    "bak = pathlib.Path(os.environ['LECSOR_LICENCA'] + '.bak')\n"
    "assert json.loads(bak.read_text())['chave'] == antiga, '.bak guarda a anterior'\n"
    "assert not pathlib.Path(os.environ['LECSOR_LICENCA'] + '.tmp').exists(), 'sem temporario'\n"
    "pathlib.Path(os.environ['LECSOR_LICENCA']).write_bytes(bytes(483))\n"
    "assert licenca.ler()['chave'] == antiga, 'arquivo zerado cai no .bak, nao desativa'\n"
    "print('trocar-chave-ok')\n"
)
pasta5 = pathlib.Path(LONGE) / "troca5"
pasta5.mkdir(exist_ok=True)
env5 = dict(os.environ, LECSOR_LICENCA=str(pasta5 / "licenca.json"))
r5 = subprocess.run([sys.executable, "-c", codigo5], cwd=str(RAIZ / "ground"), env=env5,
                    capture_output=True, text=True, timeout=120)
exigir(r5.returncode == 0 and "trocar-chave-ok" in r5.stdout,
       "trocar chave: valida substitui e resolve nova identidade, invalida mantem antiga, "
       "gravacoes intactas, escrita atomica com .bak e fallback do arquivo zerado "
       + (r5.stderr[-400:] if r5.returncode else ""))
_bordo = (RAIZ / "bordo" / "index.html").read_text(encoding="utf-8")
_tela = (RAIZ / "licenca" / "index.html").read_text(encoding="utf-8")
exigir("btn-trocar-chave" in _bordo and "Trocar chave" in _bordo
       and "/api/licenca/trocar" in _tela and "cancelar-troca" in _tela
       and "a chave atual continua valendo" in _tela,
       "UI: botao Trocar chave no painel do bordo; tela valida antes, cancelar mantem tudo")


print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s)")
    sys.exit(1)
print("RESULTADO: tudo passou (parcial, cresce por fase).")
