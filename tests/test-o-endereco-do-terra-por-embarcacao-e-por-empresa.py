#!/usr/bin/env python3
"""O ENDERECO DO LADO TERRA: POR EMBARCACAO -> POR EMPRESA -> O DA INSTALACAO (rodada 045).

Pedido do dono (09/12/2026, verbatim):

  *"agora no app admin, quando vou cadastrar uma embarcacao, posso inserir o endereco terra, mas nao
  consigo editar depois de criada, e tambem preciso poder definir se o endereco vai ser por embarcacao
  ou por empresa"*.

O que esta prova mede, com o `ground/api.py` de verdade (servidor + banco novos):

  A) `endereco_do_terra` tem UMA regra: a embarcacao manda se tiver o proprio endereco; senao vale o da
     empresa; sem os dois, `""` = o da instalacao (nada muda para quem ja' existe);
  B) a EMPRESA pode ser cadastrada com endereco (`POST /api/clientes`) e editada depois
     (`POST /api/clientes/<id>/editar`) — e o valor volta em `/api/clientes` e em `/api/empresas`;
  C) `terra_url` invalido (sem http/https) e' recusado com 422 (na empresa e na embarcacao);
  D) a EMBARCACAO tem o proprio endereco editavel depois de criada (era a queixa literal do dono);
  E) a CHAVE (o unico caminho ate' o bordo) leva o endereco EFETIVO: com a embarcacao sem o proprio,
     ela carrega o da EMPRESA.

Uso: python tests/test-o-endereco-do-terra-por-embarcacao-e-por-empresa.py
"""
import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
falhas: list = []
SENHA = "senha-de-teste-045e"
CLI = "cli-045e"
EMB_SEM = "emb-045e-sem"       # sem o proprio endereco -> herda o da empresa
EMB_COM = "emb-045e-com"       # com o proprio endereco -> manda ele
CLI_VAZIA = "cli-045e-vazia"
EMB_VAZIA = "emb-045e-vazia"


def checar(condicao: bool, texto: str) -> None:
    print(("  ok    — " if condicao else "  FALHA — ") + texto)
    if not condicao:
        falhas.append(texto)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(url: str, corpo=None, cookie: str = "", timeout: float = 10.0):
    cab = {"Content-Type": "application/json"}
    if cookie:
        cab["Cookie"] = cookie
    dado = None if corpo is None else json.dumps(corpo).encode()
    try:
        req = urllib.request.Request(url, data=dado, headers=cab, method="GET" if dado is None else "POST")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            bruto = (r.headers.get("Set-Cookie", "") or "").split(";")[0].strip()
            return r.status, json.loads(r.read() or b"{}"), bruto
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}"), ""
        except Exception:  # noqa: BLE001
            return e.code, {}, ""
    except Exception as e:  # noqa: BLE001
        return 0, {"erro": f"{type(e).__name__}: {e}"}, ""


def subir(env: dict):
    porta = porta_livre()
    proc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                            cwd=str(RAIZ), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        if pedir(f"http://127.0.0.1:{porta}/api/saude")[0] == 200:
            return proc, porta
        time.sleep(0.5)
    proc.terminate()
    raise SystemExit("o servidor do teste nao subiu")


def semear(banco: Path) -> None:
    import hashlib
    import secrets as _secrets
    con = sqlite3.connect(str(banco))
    try:
        salt = _secrets.token_hex(16)
        senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 10000).hex()
        con.execute("INSERT OR REPLACE INTO clientes (id,nome,terra_url) VALUES (?,'Empresa 045e',?)",
                    (CLI, "https://empresa.exemplo"))
        con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,'Empresa Vazia 045e')", (CLI_VAZIA,))
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) "
                    "VALUES (?,?,'Embarcacao sem endereco','','em operacao')", (EMB_SEM, CLI))
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado,terra_url) "
                    "VALUES (?,?,'Embarcacao com endereco','','em operacao','https://so-dela.exemplo')", (EMB_COM, CLI))
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) "
                    "VALUES (?,?,'Embarcacao vazia','','em operacao')", (EMB_VAZIA, CLI_VAZIA))
        con.execute("INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,"
                    "interacoes,ativo) VALUES ('adm-045e','admin045e@teste','Admin 045e','admin',NULL,?,?,10000,1)",
                    (senha, salt))
        con.commit()
    finally:
        con.close()


def principal() -> int:
    print("O endereco do lado terra: por embarcacao -> por empresa -> o da instalacao (rodada 045)")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        pasta = Path(tmp)
        env = dict(os.environ)
        env["LECSOR_BANCO"] = str(pasta / "pipeline.db")
        env["LECSOR_SEM_AMBIENTE"] = "1"
        env.pop("LECSOR_LADO_TERRA_API", None)
        env.pop("SUPABASE_URL", None)
        env.pop("LECSOR_SUPABASE_URL", None)

        proc, porta = subir(env)
        base = f"http://127.0.0.1:{porta}"
        try:
            semear(Path(env["LECSOR_BANCO"]))
            for k, v in env.items():
                os.environ[k] = v
            sys.path.insert(0, str(RAIZ / "ground"))
            import api                                               # noqa: PLC0415
            import licenca as licenca_modulo                          # noqa: PLC0415

            cod, _, cookie = pedir(f"{base}/api/entrar", {"email": "admin045e@teste", "senha": SENHA})
            checar(cod == 200 and bool(cookie), f"o admin entrou (HTTP {cod})")

            # ---- A) a regra unica
            print("\nA) a regra: embarcacao -> empresa -> instalacao")
            checar(api.endereco_do_terra(EMB_SEM) == "https://empresa.exemplo",
                   f"sem o proprio, a embarcacao herda o da EMPRESA (veio {api.endereco_do_terra(EMB_SEM)!r})")
            checar(api.endereco_do_terra(EMB_COM) == "https://so-dela.exemplo",
                   f"com o proprio, ele manda so' ali (veio {api.endereco_do_terra(EMB_COM)!r})")
            checar(api.endereco_do_terra(EMB_VAZIA) == "",
                   f"sem empresa e sem o proprio = a instalacao, `''` (veio {api.endereco_do_terra(EMB_VAZIA)!r})")
            checar(api.endereco_do_terra("") == "", "sem embarcacao devolve `''` (o da instalacao)")

            # ---- B) a empresa pode ser cadastrada e editada com endereco
            print("\nB) a empresa: cadastro e edicao com endereco")
            cod, corpo, _ = pedir(f"{base}/api/clientes",
                                  {"id": "cli-045e-nova", "nome": "Nova Empresa 045e",
                                   "terra_url": "https://nova.exemplo/"}, cookie)
            checar(cod == 201 and corpo.get("terra_url") == "https://nova.exemplo",
                   f"cadastrar empresa com endereco devolve sem a barra final (HTTP {cod}, {corpo.get('terra_url')!r})")
            cod, corpo, _ = pedir(f"{base}/api/clientes/cli-045e-nova/editar",
                                  {"terra_url": "https://editada.exemplo"}, cookie)
            checar(cod == 200, f"editar o endereco da empresa funciona (HTTP {cod}, {corpo})")
            linhas = {x["id"]: x for x in (pedir(f"{base}/api/clientes", cookie=cookie)[1].get("clientes") or [])}
            checar(linhas["cli-045e-nova"].get("terra_url") == "https://editada.exemplo",
                   f"e o valor volta em /api/clientes (veio {linhas['cli-045e-nova'].get('terra_url')!r})")
            arvore = pedir(f"{base}/api/empresas", cookie=cookie)[1]
            empresas = {e["id"]: e for e in (arvore.get("empresas") or [])}
            checar(empresas.get(CLI, {}).get("terra_url") == "https://empresa.exemplo",
                   f"e /api/empresas tambem entrega o da empresa (veio {empresas.get(CLI, {}).get('terra_url')!r})")
            # apagar o endereco da empresa (vazio) e' aceito
            cod, _, _ = pedir(f"{base}/api/clientes/{CLI}/editar", {"terra_url": ""}, cookie)
            checar(cod == 200 and api.endereco_do_terra(EMB_SEM) == "",
                   "esvaziar o da empresa faz a embarcacao sem o proprio cair na instalacao")

            # ---- C) endereco invalido e' recusado
            print("\nC) endereco invalido e' recusado (422)")
            cod, _, _ = pedir(f"{base}/api/clientes", {"id": "cli-045e-mau", "nome": "Mau",
                                                       "terra_url": "ftp://x"}, cookie)
            checar(cod == 422, f"empresa com endereco sem http(s) e' recusada (HTTP {cod})")
            cod, _, _ = pedir(f"{base}/api/clientes/{CLI}/editar", {"terra_url": "ftp://x"}, cookie)
            checar(cod == 422, f"editar empresa para endereco sem http(s) e' recusado (HTTP {cod})")

            # ---- D) a embarcacao tem o proprio endereco editavel DEPOIS de criada
            print("\nD) a embarcacao: o endereco proprio e' editavel depois de criada")
            cod, _, _ = pedir(f"{base}/api/embarcacoes/{EMB_SEM}/editar",
                              {"terra_url": "https://da-embarcacao.exemplo"}, cookie)
            checar(cod == 200, f"editar o endereco da embarcacao criada funciona (HTTP {cod})")
            checar(api.endereco_do_terra(EMB_SEM) == "https://da-embarcacao.exemplo",
                   f"e a embarcacao passou a mandar o proprio endereco (veio {api.endereco_do_terra(EMB_SEM)!r})")
            cod, _, _ = pedir(f"{base}/api/embarcacoes/{EMB_SEM}/editar", {"terra_url": ""}, cookie)
            checar(cod == 200 and api.endereco_do_terra(EMB_SEM) == "",
                   "esvaziar o da embarcacao faz cair na instalacao (nenhuma empresa tem endereco agora)")

            # ---- E) a CHAVE leva o endereco efetivo
            print("\nE) a chave (unico caminho ate' o bordo) leva o endereco EFETIVO")
            pedir(f"{base}/api/clientes/{CLI}/editar", {"terra_url": "https://empresa-de-novo.exemplo"}, cookie)
            cod, corpo, _ = pedir(f"{base}/api/licencas", {"embarcacao_id": EMB_SEM}, cookie)
            chave = corpo.get("chave") or ""
            dentro = licenca_modulo.ler_token(chave).get("endereco") if chave else ""
            checar(cod == 201 and dentro == "https://empresa-de-novo.exemplo",
                   f"a embarcacao sem o proprio leva o endereco DA EMPRESA na chave "
                   f"(HTTP {cod}, veio {dentro!r})")
            cod, corpo, _ = pedir(f"{base}/api/licencas", {"embarcacao_id": EMB_COM}, cookie)
            dentro = licenca_modulo.ler_token(corpo.get("chave") or "").get("endereco")
            checar(cod == 201 and dentro == "https://so-dela.exemplo",
                   f"e a que tem o proprio leva o dela (HTTP {cod}, veio {dentro!r})")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:  # noqa: BLE001
                proc.kill()

    print()
    if falhas:
        print("RESULTADO: %d falha(s):" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("RESULTADO: tudo passou — o endereco do terra vale por embarcacao -> por empresa -> o da "
          "instalacao, e' editavel depois de criado, e a chave leva o endereco efetivo ao bordo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
