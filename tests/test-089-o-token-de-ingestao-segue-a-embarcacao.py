#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""075 D15 (prova) — o token de ingestão segue a EMBARCAÇÃO, nunca o pacote.

Ordem do dono (29/12/2026): *"o terra aceita o token que veio dentro do pacote e recusa o token da
embarcação da licença; front preso em BORDO NUNCA VISTO … não adotar token de outra embarcação e retomar
pela chave com sinal na tela; 401 dispara retomada do token e nova tentativa da mesma entrega."*

O que esta prova mede (o VERMELHO de hoje é cada asserção abaixo):

  A) a RÉGUA — um token de OUTRA embarcação (o que o instalador distribui) **não é adotado** nesta
     instalação, nem vindo do `ambiente.json`, nem herdado no env; e o token da embarcação DA licença
     continua sendo adotado;
  B) o TERRA de ponta a ponta — com o ambiente do pacote (token da embarcação `bancada`) e a licença da
     embarcação desta máquina: o que ele ACEITA é o token **da licença** (retomado pela chave), não o do
     pacote; e a entrega com o token da licença deixa o front `/terra/dados` em **BORDO CONECTADO**;
  C) o 401 na entrega **retoma o token pela chave e tenta de novo a MESMA entrega** (uma vez);
  D) o PORTÃO DO BUILD — o portão barra um `ambiente.json` que leve token de ingestão.

Roda contra a árvore de trabalho e, com `LECSOR_PROVA_PAC`, contra o código empacotado:

    python tests/test-089-o-token-de-ingestao-segue-a-embarcacao.py
"""
from __future__ import annotations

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
import urllib.parse
import urllib.request

# A raiz vem do PROPRIO arquivo: o A/B vermelho na base so' e' honesto porque o codigo sob prova e' o da
# copia, nunca o da arvore de trabalho.
RAIZ = pathlib.Path(__file__).resolve().parents[1]
PAC = pathlib.Path(os.environ["LECSOR_PROVA_PAC"]) if os.environ.get("LECSOR_PROVA_PAC") else None
FONTE = PAC or (RAIZ / "ground")
CASA = PAC.parent.parent if PAC else RAIZ
sys.path.insert(0, str(FONTE))
print(f"codigo sob prova: {'PACOTE ' + str(PAC) if PAC else 'arvore de trabalho'}")

LONGE = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-d15-"))
BANCO = str(LONGE / "pipeline.db")
LIC = LONGE / "licenca.json"
AMB_PACOTE = LONGE / "ambiente.json"          # o que o INSTALADOR deixou: token de OUTRA embarcacao
AMB_DA_LICENCA = LONGE / "ambiente-da-licenca.json"

# A embarcacao da LICENCA desta maquina e a embarcacao que o PACOTE distribuiu. Nenhum valor real de
# token entra aqui: os dois sao de prova, criados nesta prova.
EMB_LIC = "Bancada testes 2"
EMB_PACOTE = "bancada"
CHAVE = "AZVC-44ZE-RCMX-7UBN"
TOKEN_DO_PACOTE = "tok-do-pacote-de-outra-embarcacao-de-prova"
TOKEN_ERRADO = "tok-errado-nenhuma-embarcacao-de-prova"   # o que o bordo tem ANTES de retomar

falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def json_de(texto: str) -> dict:
    try:
        return json.loads(texto or "{}")
    except json.JSONDecodeError:
        return {}


s = socket.socket()
s.bind(("127.0.0.1", 0))
PORTA = s.getsockname()[1]
s.close()
BASE = f"http://127.0.0.1:{PORTA}"


def pedir(rota: str, dados: dict | None = None, token: str = "", timeout: float = 8.0) -> tuple[int, str]:
    corpo = json.dumps(dados).encode() if dados is not None else None
    req = urllib.request.Request(BASE + rota, data=corpo, method="POST" if corpo else "GET")
    if corpo:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return 0, f"{type(e).__name__}: {e}"


def parar(pr, timeout: float = 20.0) -> None:
    """Mata o terra e ESPERA o porto ficar LIVRE antes de subir o proximo.

    Sem isto o processo anterior ainda atendendo entrega a requisicao do seguinte e a prova mede o
    processo ERRADO (medido em 29/12/2026: a rotacao parecia nao valer porque quem respondia era o terra
    antigo, com o token antigo no env).
    """
    try:
        pr.kill()
    except Exception:  # noqa: BLE001
        pass
    try:
        pr.wait(timeout=timeout)
    except Exception:  # noqa: BLE001
        pass
    for _ in range(60):
        if pedir("/api/saude", timeout=1.0)[0] == 0:
            return
        time.sleep(0.25)


import licenca as lm  # noqa: E402
import ferramentas as fer  # noqa: E402

# --- o ambiente desta prova -------------------------------------------------
# A licenca DESTA instalacao: embarcacao "Bancada testes 2" (a da chave 7UBN), e o DIRETORIO e' esta
# propria maquina (e' o caso do Servidor 2: quem entrega e quem aceita tiram o token da MESMA chave).
LIC.write_text(json.dumps({
    "chave": lm.normalizar(CHAVE), "licenca_id": "lic-d15", "embarcacao_id": EMB_LIC,
    "embarcacao_nome": EMB_LIC, "cliente_id": "emp", "cliente_nome": "Empresa",
    "status": "ativa", "maquina": "Servidor2", "terra_id": "servidor-2",
    "diretorio": BASE, "endereco": BASE, "terra_cache_endereco": BASE,
    "ativada_em": "2026-12-29T12:00:00+00:00",
}, ensure_ascii=False, indent=2), encoding="utf-8")

# O `ambiente.json` do PACOTE (o que o instalador distribuiu): token da embarcacao `bancada`.
AMB_PACOTE.write_text(json.dumps({
    "LECSOR_TOKEN_INGESTAO": TOKEN_DO_PACOTE, "LECSOR_EMBARCACAO": EMB_PACOTE,
    "LECSOR_LADO_TERRA_API": BASE, "LECSOR_SUPABASE_URL": "https://exemplo.invalid",
}, ensure_ascii=False, indent=2), encoding="utf-8")

# O `ambiente.json` que a ATIVACAO pela chave grava: token da embarcacao DA licenca.
AMB_DA_LICENCA.write_text(json.dumps({
    "LECSOR_TOKEN_INGESTAO": "tok-da-embarcacao-da-licenca-de-prova",
    "LECSOR_EMBARCACAO": EMB_LIC, "LECSOR_LADO_TERRA_API": BASE,
}, ensure_ascii=False, indent=2), encoding="utf-8")

os.environ["LECSOR_LICENCA"] = str(LIC)
os.environ["LECSOR_BANCO"] = BANCO
os.environ["LECSOR_PORTA_API"] = str(PORTA)
os.environ["LECSOR_AMBIENTE_ARQUIVO"] = str(AMB_PACOTE)
os.environ.pop("LECSOR_SEM_AMBIENTE", None)
os.environ.pop("LECSOR_TOKEN_INGESTAO", None)
os.environ.pop("LECSOR_EMBARCACAO", None)

# =====================================================================================
print(f"\n(A) A REGUA — instalacao da embarcacao '{EMB_LIC}', pacote com token da '{EMB_PACOTE}'")
# =====================================================================================
os.environ["LECSOR_AMBIENTE_ARQUIVO"] = str(AMB_PACOTE)
os.environ.pop("LECSOR_TOKEN_INGESTAO", None)
os.environ.pop("LECSOR_EMBARCACAO", None)
faltando = fer.carregar_ambiente()
no_env = (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip()
print(f"  ...  token no env depois de ler o pacote: {'(vazio)' if not no_env else '(preenchido)'}; "
      f"embarcacao no env={os.environ.get('LECSOR_EMBARCACAO')!r}; faltando={json.dumps(faltando, ensure_ascii=False)[:160]}")
ok(no_env != TOKEN_DO_PACOTE,
   "A1 o token do PACOTE (embarcacao 'bancada') NAO foi adotado nesta instalacao (a licenca e' da "
   f"'{EMB_LIC}') — veio {(no_env or '(vazio)')!r}")
ok((os.environ.get("LECSOR_EMBARCACAO") or "") != EMB_PACOTE,
   f"A2 nem a embarcacao do pacote foi adotada (veio {os.environ.get('LECSOR_EMBARCACAO')!r})")
texto = json.dumps(faltando, ensure_ascii=False)
ok((EMB_PACOTE in texto or "descasad" in texto.lower()),
   f"A3 o motivo NOMEIA o descasamento (faltando={texto[:160]})")
ok(no_env == "" or no_env != TOKEN_DO_PACOTE,
   "A4 sem token adotado, o boot tem o que retomar pela chave (nada de token alheio valendo)")

# A5: o token da embarcacao DA licenca continua sendo adotado (sem falso positivo)
os.environ["LECSOR_AMBIENTE_ARQUIVO"] = str(AMB_DA_LICENCA)
os.environ.pop("LECSOR_TOKEN_INGESTAO", None)
os.environ.pop("LECSOR_EMBARCACAO", None)
fer.carregar_ambiente()
ok((os.environ.get("LECSOR_TOKEN_INGESTAO") or "").startswith("tok-da-embarcacao-da-licenca"),
   "A5 o token da embarcacao DA licenca continua sendo adotado (sem falso positivo)")

# A6: o env HERDADO do pacote (o launcher exporta o ambiente do pacote) tambem nao vale
os.environ["LECSOR_AMBIENTE_ARQUIVO"] = str(AMB_PACOTE)
os.environ["LECSOR_TOKEN_INGESTAO"] = TOKEN_DO_PACOTE
os.environ["LECSOR_EMBARCACAO"] = EMB_PACOTE
herdado = fer.carregar_ambiente()
depois = (os.environ.get("LECSOR_TOKEN_INGESTAO") or "").strip()
print(f"  ...  env herdado: antes={'(pacote)' if TOKEN_DO_PACOTE else '?'} depois={' (vazio)' if not depois else '(preenchido)'}; "
      f"faltando={json.dumps(herdado, ensure_ascii=False)[:160]}")
ok(depois != TOKEN_DO_PACOTE,
   "A6 o token HERDADO no env (do pacote, de outra embarcacao) foi descartado — nao e' so' o arquivo")
os.environ.pop("LECSOR_TOKEN_INGESTAO", None)
os.environ.pop("LECSOR_EMBARCACAO", None)

# =====================================================================================
print("\n(B) O TERRA de ponta a ponta — o que ele ACEITA e' o token DA LICENCA (retomado pela chave)")
# =====================================================================================
# Esquema do produto no banco de prova + a licenca da chave no registro do DIRETORIO (esta maquina).
ri = subprocess.run([sys.executable, "-c", "import api; api.inicializar()"],
                    capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(FONTE)), timeout=300)
print(f"  ...  esquema do produto aplicado no banco de prova (rc={ri.returncode})")
if ri.returncode != 0:
    print("      ", (ri.stderr or ri.stdout or "")[-300:])
con = sqlite3.connect(BANCO)
colunas = {x[1] for x in con.execute("PRAGMA table_info(licencas)")}
valores = {"id": "lic-d15", "chave": lm.hash_chave(CHAVE), "chave_hash": lm.hash_chave(CHAVE),
           "chave_ultimos4": CHAVE[-4:], "chave_cifrada": "", "embarcacao_id": EMB_LIC,
           "validade_tipo": "indeterminada", "validade_em": "", "maquinas_max": 5, "status": "ativa",
           "motivo": "", "criada_por": "prova", "criada_em": "2026-12-29T12:00:00"}
usar = {k: v for k, v in valores.items() if k in colunas}
con.execute(f"INSERT INTO licencas ({','.join(usar)}) VALUES ({','.join('?' * len(usar))})", tuple(usar.values()))
con.commit()
con.close()
print(f"  ...  licenca da chave {lm.pegada(CHAVE)} no diretorio desta maquina (embarcacao '{EMB_LIC}')")

env = dict(os.environ, LECSOR_BIND="127.0.0.1", LECSOR_PAPEL="terra", PYTHONUNBUFFERED="1")
env["LECSOR_AMBIENTE_ARQUIVO"] = str(AMB_PACOTE)       # o ambiente do PACOTE: token de OUTRA embarcacao
env.pop("LECSOR_TOKEN_INGESTAO", None)                 # como fica a instalacao MIGRADA
env.pop("LECSOR_EMBARCACAO", None)
env.pop("LECSOR_SEM_AMBIENTE", None)
log = open(LONGE / "terra.log", "wb")
print(f"subindo o TERRA em {BASE} (ambiente do pacote: token da '{EMB_PACOTE}'; licenca da '{EMB_LIC}')")
p = subprocess.Popen([sys.executable, str(FONTE / "api.py"), str(PORTA)], cwd=str(CASA),
                     env=env, stdout=log, stderr=subprocess.STDOUT)
token_da_licenca = ""
try:
    for _ in range(80):
        if pedir("/api/saude")[0] == 200:
            break
        time.sleep(0.5)
    else:
        print("RESULTADO: 1 falha(s) — VERMELHO\n  - o terra nao subiu")
        sys.exit(1)
    print("  ...  terra de pe'")

    # O token que o TERRA passou a aceitar: o da embarcacao DA LICENCA, criado no registro pela chave.
    token_da_licenca = ""
    try:
        con = sqlite3.connect(f"file:{BANCO}?mode=ro", uri=True)
        linha = con.execute("SELECT token FROM tokens_ingestao WHERE embarcacao_id=?", (EMB_LIC,)).fetchone()
        con.close()
        token_da_licenca = (linha[0] if linha else "") or ""
    except sqlite3.OperationalError as e:  # o registro so' nasce quando alguem RETOMA o token pela chave
        print(f"  ...  registro de token do diretorio: {e}")
    print(f"  ...  token da embarcacao da licenca no registro: {'(criado)' if token_da_licenca else '(NENHUM)'}")

    retrato = {"maquina": "Servidor2", "versao_app": "0.95.0", "cpu_pct": 7.0, "memoria_pct": 41.0,
               "quando": "2026-12-29T12:05:00+00:00", "discos": [], "individual": [],
               "cameras": [{"fluxo_id": "cam-01", "no_ar": True, "gravando": True, "gravando_medido": 1}]}

    print("\n  (B1) o token do PACOTE (outra embarcacao) NAO entrega")
    st, corpo = pedir("/api/saude-do-bordo", {"embarcacao_id": EMB_PACOTE, "retrato": retrato}, token=TOKEN_DO_PACOTE)
    print(f"        ...  entrega com o token do pacote: [{st}] {corpo[:90]}")
    ok(st != 200, f"o terra RECUSOU a entrega feita com o token do pacote (veio [{st}] — o defeito do dono)")

    print("\n  (B2) o token da EMBARCACAO DA LICENCA entrega (200) e o front fica BORDO CONECTADO")
    st, corpo = pedir("/api/saude-do-bordo", {"embarcacao_id": EMB_LIC, "retrato": retrato}, token=token_da_licenca)
    print(f"        ...  entrega com o token da licenca: [{st}] {corpo[:90]}")
    ok(st == 200 and json_de(corpo).get("ok") is True,
       f"a entrega com o token da embarcacao da licenca foi ACEITA (veio [{st}] {corpo[:80]})")
    d = json_de(pedir("/terra/dados")[1])
    bordo = d.get("bordo") or {}
    print(f"        ...  front: estado={bordo.get('estado')!r} ultimo_sinal={bordo.get('ultimo_sinal')!r}")
    ok(bordo.get("estado") == "conectado" and bool(bordo.get("ultimo_sinal")),
       f"o front diz BORDO CONECTADO com o ultimo sinal (veio {bordo.get('estado')!r} / "
       f"{bordo.get('ultimo_sinal')!r})")
finally:
    parar(p)

# =====================================================================================
print("\n(C) O 401 RETOMA O TOKEN pela chave e tenta de novo a MESMA entrega")
# =====================================================================================
sys.path.insert(0, str(FONTE))
os.environ["LECSOR_AMBIENTE_ARQUIVO"] = str(AMB_PACOTE)
envc = dict(os.environ)
envc.pop("LECSOR_TOKEN_INGESTAO", None)
envc.pop("LECSOR_EMBARCACAO", None)
os.environ.update(envc)
import agente_de_ordens as ago  # noqa: E402

logc = open(LONGE / "terra-c.log", "wb")
pc = subprocess.Popen([sys.executable, str(FONTE / "api.py"), str(PORTA)], cwd=str(CASA),
                      env={**env, "PYTHONUNBUFFERED": "1"}, stdout=logc, stderr=subprocess.STDOUT)
try:
    for _ in range(80):
        if pedir("/api/saude")[0] == 200:
            break
        time.sleep(0.5)
    os.environ["LECSOR_TOKEN_INGESTAO"] = TOKEN_ERRADO       # o bordo sai com um token que o terra recusa
    os.environ["LECSOR_EMBARCACAO"] = EMB_LIC
    r = ago.enviar_saude(BASE, TOKEN_ERRADO, EMB_LIC)
    print(f"  ...  enviar_saude com um token que o terra recusa devolveu: {json.dumps(r, ensure_ascii=False)[:160]}")
    ok(bool(r), "o 401 RETOMOU o token pela chave e a entrega saiu (veio resposta vazia = nao retomou)")
    con = sqlite3.connect(f"file:{BANCO}?mode=ro", uri=True)
    linhas = con.execute("SELECT count(*) FROM saude_bordo WHERE embarcacao_id=?", (EMB_LIC,)).fetchone()[0]
    con.close()
    ok(linhas >= 1, f"a entrega retomada ficou guardada em `saude_bordo` ({linhas} linha(s))")
finally:
    parar(pc)
    os.environ.pop("LECSOR_TOKEN_INGESTAO", None)

# =====================================================================================
print("\n(D) O PORTAO DO BUILD — o pacote NAO pode levar token de ingestao")
# =====================================================================================
portao = RAIZ / "tools" / "portao-do-ambiente.py"
if not portao.exists():
    ok(False, "D1 o portao do build existe (tools/portao-do-ambiente.py)")
else:
    r = subprocess.run([sys.executable, str(portao), str(AMB_PACOTE)], capture_output=True, text=True, timeout=60)
    print(f"  ...  portao com o ambiente COM token: rc={r.returncode} {(r.stdout or '').strip()[:110]}")
    ok(r.returncode != 0, "o portao BARRA um ambiente.json com token de ingestao (build para)")
    limpo = LONGE / "ambiente-limpo.json"
    limpo.write_text(json.dumps({"LECSOR_LADO_TERRA_API": BASE, "LECSOR_SUPABASE_URL": "https://x.invalid"}),
                     encoding="utf-8")
    r2 = subprocess.run([sys.executable, str(portao), str(limpo)], capture_output=True, text=True, timeout=60)
    print(f"  ...  portao com o ambiente SEM token: rc={r2.returncode} {(r2.stdout or '').strip()[:110]}")
    ok(r2.returncode == 0, "o portao PASSA um ambiente.json sem token (o pacote legitimo nao trava)")

# =====================================================================================
print("\n(E) A TELA NOMEIA o descasamento — a entrega CHEGOU e foi RECUSADA (D15/RN-38/39)")
# =====================================================================================
loge = open(LONGE / "terra-e.log", "wb")
pe = subprocess.Popen([sys.executable, str(FONTE / "api.py"), str(PORTA)], cwd=str(CASA),
                      env={**env, "PYTHONUNBUFFERED": "1"}, stdout=loge, stderr=subprocess.STDOUT)
try:
    for _ in range(80):
        if pedir("/api/saude")[0] == 200:
            break
        time.sleep(0.5)
    # A entrega do BORDO com o token do PACOTE (embarcacao de outro dono) bate no terra e e' RECUSADA.
    st, corpo = pedir("/api/saude-do-bordo", {"embarcacao_id": EMB_PACOTE, "retrato": retrato}, token=TOKEN_DO_PACOTE)
    j = json_de(corpo)
    print(f"        ...  o 401 responde com os nomes: apresentada={j.get('embarcacao_apresentada')!r} "
          f"da_licenca={j.get('embarcacao_da_licenca')!r} ({corpo[:80]})")
    ok(st == 401 and j.get("embarcacao_apresentada") == EMB_PACOTE and j.get("embarcacao_da_licenca") == EMB_LIC,
       f"E1 o 401 NOMEIA quem apresentou o token ({EMB_PACOTE!r}) e a embarcacao da licenca ({EMB_LIC!r})")
    le = json_de(pedir("/api/saude-do-bordo?embarcacao_id=" + urllib.parse.quote(EMB_LIC))[1])
    recusas = le.get("recusas") or {}
    print(f"        ...  a tela le' recusas={json.dumps({k: recusas.get(k) for k in ('apresentada','da_licenca','descasa','total')}, ensure_ascii=False)}")
    ok(bool(recusas.get("descasa")),
       "E2 a entrega recusada ficou REGISTRADA (a tela sabe que uma entrega chegou e foi recusada)")
    d = json_de(pedir("/terra/dados")[1])
    bordo = d.get("bordo") or {}
    print(f"        ...  /terra/dados agora: estado={bordo.get('estado')!r} "
          f"descasa={bordo.get('descasa')} recusada={json.dumps(bordo.get('entrega_recusada') or {}, ensure_ascii=False)[:120]}")
    # (E3) a TELA: a MESMA logica do front, medida no codigo sob prova, com um bordo que NUNCA entregou
    # (o defeito do dono era o texto generico "nenhuma entrega chegou" com a entrega RECUSADA por token).
    import front_do_terra as fdt  # noqa: PLC0415

    def _buscar(rota: str):
        if rota.startswith("/api/saude-do-bordo"):
            return {"recusas": recusas, "embarcacao_da_licenca": EMB_LIC, "equipamentos": [], "resumo": {}}
        return {"escopo": {}, "embarcacoes": []}

    b3 = fdt._bordo(_buscar, EMB_LIC)
    causa3 = str(b3.get("causa") or "")
    print(f"        ...  causa do front (bordo sem entrega + entrega recusada): {causa3[:150]}")
    ok(b3.get("estado") == "nunca_visto" and EMB_PACOTE in causa3 and EMB_LIC in causa3,
       "E3 a causa do 'BORDO NUNCA VISTO' NOMEIA as duas embarcacoes (nao so' 'nenhuma entrega chegou')")
finally:
    parar(pe)

# =====================================================================================
print("\n(F) A ROTACAO do token da bancada — o que viajou no instalador deixa de valer (D15/RN-37)")
# =====================================================================================
def token_no_registro() -> str:
    try:
        c2 = sqlite3.connect(f"file:{BANCO}?mode=ro", uri=True)
        linha = c2.execute("SELECT token FROM tokens_ingestao WHERE embarcacao_id=?", (EMB_LIC,)).fetchone()
        c2.close()
        return (linha[0] if linha else "") or ""
    except sqlite3.OperationalError:
        return ""


def subir_terra(apelido: str):
    lf = open(LONGE / f"terra-{apelido}.log", "wb")
    pr = subprocess.Popen([sys.executable, str(FONTE / "api.py"), str(PORTA)], cwd=str(CASA),
                          env={**env, "PYTHONUNBUFFERED": "1"}, stdout=lf, stderr=subprocess.STDOUT)
    for _ in range(80):
        if pedir("/api/saude")[0] == 200:
            return pr
        time.sleep(0.5)
    return pr


tok_velho = token_no_registro()
ok(bool(tok_velho), "F1 o registro ja' tem o token da embarcacao da licenca (o que a instalacao usa hoje)")

# A instalacao que esta NO AR hoje (com o token antigo no boot), para medir o efeito da rotacao sobre ela.
pf = subir_terra("f")
try:
    rot = json_de(subprocess.run(
        [sys.executable, "-c", "import json,api;print(json.dumps(api.rotacionar_token_de_ingestao(%r)))" % EMB_LIC],
        capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(FONTE)), timeout=300).stdout)
    print(f"  ...  rotacao pelo admin do diretorio: {json.dumps({k: rot.get(k) for k in ('ok','embarcacao_id')}, ensure_ascii=False)}")
    ok(rot.get("ok") is True and rot.get("embarcacao_id") == EMB_LIC,
       "F2 a rotacao do token da embarcacao da licenca rodou (rota do admin do diretorio)")
    tok_novo = token_no_registro()
    ok(bool(tok_novo) and tok_novo != tok_velho,
       "F3 o token do registro foi SUBSTITUIDO (o que viajou dentro do instalador parou de valer)")
    st_velho, _ = pedir("/api/saude-do-bordo", {"embarcacao_id": EMB_LIC, "retrato": retrato}, token=tok_velho)
    st_novo, _ = pedir("/api/saude-do-bordo", {"embarcacao_id": EMB_LIC, "retrato": retrato}, token=tok_novo)
    print(f"        ...  terra em pe' (do boot anterior a rotacao): token velho=[{st_velho}] token novo=[{st_novo}]")
    ok(st_velho == 401 and st_novo == 200,
       "F4 a rotacao vale JA' NA PROXIMA ENTREGA: o REGISTRO e' a fonte do lado terra, o token ANTIGO (o "
       f"que o instalador distribuiu) leva 401 e o novo entrega — medido: velho=[{st_velho}] novo=[{st_novo}]")
finally:
    parar(pf)

pf2 = subir_terra("f2")         # o boot RETOMA pela chave e passa a valer o token NOVO
try:
    st_velho, _ = pedir("/api/saude-do-bordo", {"embarcacao_id": EMB_LIC, "retrato": retrato}, token=tok_velho)
    st_novo, corpo = pedir("/api/saude-do-bordo", {"embarcacao_id": EMB_LIC, "retrato": retrato}, token=tok_novo)
    print(f"        ...  terra DEPOIS do boot: token velho=[{st_velho}] token novo=[{st_novo}] {corpo[:70]}")
    ok(st_velho == 401, f"F6 o token ANTIGO segue recusado depois do boot (veio [{st_velho}]) — a rotacao vale")
    ok(st_novo == 200, f"F7 e o token NOVO entrega (veio [{st_novo}]) — as duas pontas retomam pela chave")
finally:
    parar(pf2)

print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou — o token de ingestao segue a EMBARCACAO: o que o pacote distribui nao vale, "
      "o terra aceita o token da licenca, o 401 retoma pela chave e o build nao empacota token.")
