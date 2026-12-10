#!/usr/bin/env python3
"""A GRADE DO CLIENTE E' A UNIAO DAS EMBARCACOES MARCADAS (rodada 045).

Pedido do dono (09/12/2026, verbatim):

  *"de acordo com os tipos de clientes, precisamos corrigir esse seletor de embarcacoes, se e' cliente
  que pode ver apenas uma embarcacao, nem precisa de seletor, se pode ver varias embarcacoes, precisa
  poder selecionar uma, mais de uma ou todas as embarcacoes..."*

O seletor da tela manda a escolha na query; quem soma e' o SERVIDOR. O que esta prova mede, com o
`ground/api.py` de verdade (servidor + banco novos):

  A) `embarcacoes_do_parametro`: sem o parametro (ou `*`) = TODAS as visiveis; `a,b,c` = o subconjunto;
     a lista tolera espaco e item vazio (`a,` -> `["a"]`);
  B) `/api/cameras?embarcacao=a` traz SO a embarcacao pedida; `a,b` traz a UNIAO; sem parametro (ou `*`)
     traz tudo o que o usuario pode ver — o comportamento de sempre;
  C) a PERMISSAO continua valendo dentro da uniao: um cliente com vinculo so' na embarcacao A pede
     `a,b` e recebe SO a de A (a de B nao vaza);
  D) `/api/transmissao?embarcacao=a,b` soma as sessoes das duas e devolve `embarcacoes:[a,b]`; sem o
     parametro segue 422 (a regra de sempre) e `*` cobre tudo o que o usuario ve;
  E) a transmissao de uma embarcacao que o cliente NAO pode ver devolve 403 (nao ha como furar o escopo
     pela lista).

Uso: python tests/test-a-uniao-das-embarcacoes-na-grade.py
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
CLI = "cli-045"
EMB_A = "emb-045-a"
EMB_B = "emb-045-b"
EMB_X = "emb-045-x"       # de OUTRA empresa: o cliente nao pode ver
SENHA = "senha-de-teste-045"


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
        con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,'Empresa 045')", (CLI,))
        con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('cli-045-outra','Outra Empresa')")
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) "
                    "VALUES (?,?,'Embarcacao A 045','','em operacao')", (EMB_A, CLI))
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) "
                    "VALUES (?,?,'Embarcacao B 045','','em operacao')", (EMB_B, CLI))
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) "
                    "VALUES (?,?,'Embarcacao de Outra','','em operacao')", (EMB_X, "cli-045-outra"))
        for cam, emb in (("cam-045-a1", EMB_A), ("cam-045-a2", EMB_A), ("cam-045-b1", EMB_B), ("cam-045-x1", EMB_X)):
            con.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,ativo,alvo,tipo) "
                        "VALUES (?,?,?,?,'1','','camera')", (cam, emb, cam, "fluxo-" + cam))
        con.execute("INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,"
                    "interacoes,ativo) VALUES ('u-045','cliente045@teste','Cliente 045','cliente',?,?,?,10000,1)",
                    (CLI, senha, salt))
        con.execute("INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,"
                    "interacoes,ativo) VALUES ('u-045b','cliente045b@teste','Cliente 045 (so A)','cliente',?,?,?,10000,1)",
                    (CLI, senha, salt))
        # o usuario B so' tem vinculo com a embarcacao A
        con.execute("INSERT OR REPLACE INTO usuario_embarcacoes (usuario_id,embarcacao_id) VALUES ('u-045b',?)", (EMB_A,))
        # uma sessao de transmissao ABERTA em cada embarcacao da empresa
        for i, emb in enumerate((EMB_A, EMB_B), start=1):
            con.execute("INSERT OR REPLACE INTO transmissoes (id,seq,embarcacao_id,camera_id,fluxo_id,usuario_email,"
                        "segundos_max,criada_em,batimento_em,termina_em,estado,gravando) "
                        "VALUES (?,?,?,'',?,'cliente045@teste',0,'2026-12-09T12:00:0'+?,'2026-12-09T12:00:00','','no_ar',0)",
                        (f"t-045-{i}", i, emb, f"fluxo-{emb}", str(i)))
        con.commit()
    finally:
        con.close()


def principal() -> int:
    print("A grade do cliente e' a UNIAO das embarcacoes marcadas (rodada 045)")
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

            # ---- A) a leitura do parametro
            print("\nA) `embarcacoes_do_parametro`")
            checar(api.embarcacoes_do_parametro({}) is None,
                   "sem o parametro = TODAS (None)")
            checar(api.embarcacoes_do_parametro({"embarcacao": ["*"]}) is None,
                   "com `*` = TODAS (None)")
            checar(api.embarcacoes_do_parametro({"embarcacao": ["a,b,c"]}) == ["a", "b", "c"],
                   "a,b,c vira a lista")
            checar(api.embarcacoes_do_parametro({"embarcacao": ["a, b"]}) == ["a", "b"],
                   "tolera espaco depois da virgula")
            checar(api.embarcacoes_do_parametro({"embarcacao": ["a,"]}) == ["a"],
                   "item vazio no fim nao vira embarcacao")

            cod, _, cookie = pedir(f"{base}/api/entrar", {"email": "cliente045@teste", "senha": SENHA})
            checar(cod == 200 and bool(cookie), f"o cliente da empresa entrou (HTTP {cod})")
            cod, _, cookie_b = pedir(f"{base}/api/entrar", {"email": "cliente045b@teste", "senha": SENHA})
            checar(cod == 200 and bool(cookie_b), f"o cliente so-da-A entrou (HTTP {cod})")

            def ids_de(cookies: str, query: str = "") -> list:
                _, corpo, _ = pedir(f"{base}/api/cameras{query}", cookie=cookies)
                return sorted(x["id"] for x in (corpo.get("cameras") or []))

            # ---- B) a uniao na grade
            print("\nB) `/api/cameras` devolve a UNIAO do que foi pedido")
            checar(ids_de(cookie, f"?embarcacao={EMB_A}") == ["cam-045-a1", "cam-045-a2"],
                   "com uma embarcacao, so' as cameras dela")
            checar(ids_de(cookie, f"?embarcacao={EMB_A},{EMB_B}")
                   == ["cam-045-a1", "cam-045-a2", "cam-045-b1"],
                   "com duas, a UNIAO das cameras das duas")
            checar(ids_de(cookie, "") == ["cam-045-a1", "cam-045-a2", "cam-045-b1"],
                   "sem o parametro, todas as visiveis (o de sempre)")
            checar(ids_de(cookie, "?embarcacao=*") == ["cam-045-a1", "cam-045-a2", "cam-045-b1"],
                   "com `*`, todas as visiveis")

            # ---- C) a permissao continua dentro da uniao
            print("\nC) a permissao continua valendo dentro da uniao")
            checar(ids_de(cookie_b, f"?embarcacao={EMB_A},{EMB_B}") == ["cam-045-a1", "cam-045-a2"],
                   "quem so' ve A pede a,b e recebe SO a de A (a de B nao vaza)")
            checar(ids_de(cookie_b, f"?embarcacao={EMB_B}") == [],
                   "quem so' ve A pedindo so' B recebe vazio")

            # ---- D) a transmissao tambem e' a uniao
            print("\nD) `/api/transmissao` soma as sessoes das embarcacoes marcadas")
            cod, corpo, _ = pedir(f"{base}/api/transmissao?embarcacao={EMB_A},{EMB_B}", cookie=cookie)
            checar(cod == 200 and sorted(corpo.get("embarcacoes") or []) == sorted([EMB_A, EMB_B]),
                   f"abertas das duas: `embarcacoes` = as duas (HTTP {cod}, veio {corpo.get('embarcacoes')})")
            checar(len(corpo.get("abertas") or []) == 2,
                   f"as 2 sessoes no ar entram na resposta (veio {len(corpo.get('abertas') or [])})")
            cod, _, _ = pedir(f"{base}/api/transmissao", cookie=cookie)
            checar(cod == 422, f"sem o parametro continua 422 (veio {cod})")
            cod, corpo, _ = pedir(f"{base}/api/transmissao?embarcacao=*", cookie=cookie)
            checar(cod == 200 and sorted(corpo.get("embarcacoes") or []) == sorted([EMB_A, EMB_B]),
                   f"com `*` cobre as duas visiveis (HTTP {cod})")
            cod, corpo, _ = pedir(f"{base}/api/transmissao?embarcacao={EMB_A}", cookie=cookie)
            checar(cod == 200 and len(corpo.get("abertas") or []) == 1,
                   f"com uma so', so' a sessao dela (HTTP {cod})")

            # ---- E) nao ha como furar o escopo pela lista
            print("\nE) furar o escopo pela lista devolve 403")
            cod, _, _ = pedir(f"{base}/api/transmissao?embarcacao={EMB_X}", cookie=cookie)
            checar(cod == 403, f"transmissao de embarcacao de outra empresa e' recusada (veio {cod})")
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
    print("RESULTADO: tudo passou — a grade e a transmissao do cliente sao a UNIAO das embarcacoes "
          "marcadas, e a permissao continua dentro da uniao.")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
