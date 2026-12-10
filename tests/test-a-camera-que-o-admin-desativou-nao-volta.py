#!/usr/bin/env python3
"""A CAMERA QUE O ADMIN MARCOU "NAO TRANSMITE" NAO VOLTA (rodada 046).

Pedido do dono (10/12/2026, verbatim):

  *"na area do admin eu devo poder marcar a camera se transmite ou nao"* — e, depois de desativar e ver
  voltar: *"fiz a selecao de uma embarcacao e apareceu novamente a AFN-USB na tela de transmissoes ao vivo"*.

CAUSA RAIZ (medida na VPS, 10/12/2026): o `_anuncio_bordo` grava `ativo=excluded.ativo`, entao o anuncio do
bordo (que roda a cada ciclo) reescrevia o `ativo` e a camera que o admin desativou VOLTAVA — desativada
12:35:21, reanunciada 12:38:41, e a linha da camera voltava a `ativo=1`.

O que esta prova mede, com o `ground/api.py` de verdade (servidor + banco novos):

  A) o admin marca "nao transmite" (ativo=0) -> a camera sai da lista do cliente E a coluna fica gravada;
  B) o bordo REANUNCIA a camera (ativo=1) -> a decisao do admin VENCE (segue ativo=0, fora da tela);
  C) CONTROLE: a camera que o admin NAO marcou continua acompanhando o anuncio do bordo (o bordo segue
     propondo — a correcao nao deixa o anuncio inerte);
  D) a migracao da coluna existe (instalacao que ATUALIZA ganha a coluna sozinha).

Uso: python tests/test-a-camera-que-o-admin-desativou-nao-volta.py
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
CLI = "cli-046"
EMB = "emb-046"
TOKEN = "tok-de-teste-046"
SENHA = "senha-de-teste-046"


def checar(condicao: bool, texto: str) -> None:
    print(("  ok    — " if condicao else "  FALHA — ") + texto)
    if not condicao:
        falhas.append(texto)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(url: str, corpo=None, cookie: str = "", token: str = "", timeout: float = 10.0):
    cab = {"Content-Type": "application/json"}
    if cookie:
        cab["Cookie"] = cookie
    if token:
        cab["Authorization"] = "Bearer " + token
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
        con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,'Empresa 046')", (CLI,))
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) "
                    "VALUES (?,?,'Embarcacao 046','','em operacao')", (EMB, CLI))
        for cam in ("cam-046-afn", "cam-046-boa"):
            con.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,ativo,alvo,tipo) "
                        "VALUES (?,?,?,?,'1','','camera')", (cam, EMB, cam, "fluxo-" + cam))
        con.execute("INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,"
                    "interacoes,ativo) VALUES ('u-046a','admin046@teste','Admin 046','admin',NULL,?,?,10000,1)",
                    (senha, salt))
        con.execute("INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,"
                    "interacoes,ativo) VALUES ('u-046c','cliente046@teste','Cliente 046','cliente',?,?,?,10000,1)",
                    (CLI, senha, salt))
        con.commit()
    finally:
        con.close()


def ler(banco: Path, cam: str) -> dict:
    con = sqlite3.connect(str(banco))
    con.row_factory = sqlite3.Row
    try:
        try:
            r = con.execute("SELECT ativo, ativo_definido_pelo_admin FROM cameras WHERE id=?", (cam,)).fetchone()
        except sqlite3.OperationalError:
            # codigo ANTIGO (sem a migracao): a coluna nao existe — devolve so' o `ativo`, e as provas da
            # marca falham limpas (e' o vermelho esperado antes da correcao).
            r = con.execute("SELECT ativo FROM cameras WHERE id=?", (cam,)).fetchone()
        return dict(r) if r else {}
    finally:
        con.close()


def principal() -> int:
    print('A camera que o admin marcou "nao transmite" nao volta (rodada 046)')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        banco = Path(tmp) / "pipeline.db"
        env = dict(os.environ)
        env["LECSOR_BANCO"] = str(banco)
        env["LECSOR_SEM_AMBIENTE"] = "1"
        env["LECSOR_TOKEN_INGESTAO"] = TOKEN
        env.pop("LECSOR_LADO_TERRA_API", None)
        env.pop("SUPABASE_URL", None)
        env.pop("LECSOR_SUPABASE_URL", None)

        proc, porta = subir(env)
        base = f"http://127.0.0.1:{porta}"
        try:
            semear(banco)

            cod, _, cookie_adm = pedir(f"{base}/api/entrar", {"email": "admin046@teste", "senha": SENHA})
            checar(cod == 200 and bool(cookie_adm), f"o admin entrou (HTTP {cod})")
            cod, _, cookie_cli = pedir(f"{base}/api/entrar", {"email": "cliente046@teste", "senha": SENHA})
            checar(cod == 200 and bool(cookie_cli), f"o cliente entrou (HTTP {cod})")

            def ve_o_cliente(usuario: str) -> bool:
                _, corpo, _ = pedir(f"{base}/api/cameras", cookie=cookie_cli)
                return usuario in [x["id"] for x in (corpo.get("cameras") or [])]

            checar(ve_o_cliente("cam-046-afn"), "antes: o cliente ve a camera")
            checar(ler(banco, "cam-046-afn").get("ativo_definido_pelo_admin") == 0,
                   "antes: ninguem decidiu (ativo_definido_pelo_admin=0)")

            # ---- A) o admin marca "nao transmite"
            print('\nA) o admin marca "nao transmite"')
            cod, _, _ = pedir(f"{base}/api/cameras/cam-046-afn/ativo", {"ativo": False}, cookie=cookie_adm)
            checar(cod == 200, f"a rota aceitou a marca (HTTP {cod})")
            est = ler(banco, "cam-046-afn")
            checar(est.get("ativo") == 0, f"a camera ficou ativo=0 (veio {est.get('ativo')})")
            checar(est.get("ativo_definido_pelo_admin") == 1,
                   f"e a marca 'o admin decidiu' ficou gravada (veio {est.get('ativo_definido_pelo_admin')})")
            checar(not ve_o_cliente("cam-046-afn"), "a camera saiu da lista do cliente")

            # ---- B) o bordo REANUNCIA a camera
            print("\nB) o bordo reanuncia a camera — a decisao do admin vence")
            cod, corpo, _ = pedir(f"{base}/api/cameras/anuncio",
                                  {"id": "cam-046-afn", "fluxo_id": "fluxo-cam-046-afn",
                                   "rotulo": "AFN-USB", "embarcacao_id": EMB, "ativo": 1}, token=TOKEN)
            checar(cod == 201, f"o anuncio do bordo foi aceito (HTTP {cod})")
            est = ler(banco, "cam-046-afn")
            checar(est.get("ativo") == 0,
                   f"o anuncio NAO trouxe a camera de volta (ativo segue {est.get('ativo')})")
            checar(not ve_o_cliente("cam-046-afn"),
                   "e o cliente continua sem ver a camera depois do anuncio")
            checar(bool(corpo) and corpo.get("ativo") is False,
                   f"a resposta do anuncio ja' devolve o ativo EFETIVO (veio {corpo.get('ativo')})")

            # ---- C) controle: a camera que o admin NAO marcou segue o anuncio do bordo
            print("\nC) controle: o bordo segue propondo na camera que o admin nao decidiu")
            cod, _, _ = pedir(f"{base}/api/cameras/anuncio",
                              {"id": "cam-046-boa", "fluxo_id": "fluxo-cam-046-boa",
                               "rotulo": "Cam boa", "embarcacao_id": EMB, "ativo": 0}, token=TOKEN)
            checar(cod == 201 and ler(banco, "cam-046-boa").get("ativo") == 0,
                   "sem a marca do admin, o anuncio do bordo ainda manda (ativo=0 aplicado)")
            cod, _, _ = pedir(f"{base}/api/cameras/anuncio",
                              {"id": "cam-046-boa", "fluxo_id": "fluxo-cam-046-boa",
                               "rotulo": "Cam boa", "embarcacao_id": EMB, "ativo": 1}, token=TOKEN)
            checar(cod == 201 and ler(banco, "cam-046-boa").get("ativo") == 1,
                   "e volta a 1 pelo anuncio (o controle prova que a correcao nao deixou o anuncio inerte)")

            # ---- D) a coluna da migracao existe
            print("\nD) a coluna da migracao")
            con = sqlite3.connect(str(banco))
            colunas = {r[1] for r in con.execute("PRAGMA table_info(cameras)")}
            con.close()
            checar("ativo_definido_pelo_admin" in colunas, "a coluna `ativo_definido_pelo_admin` existe")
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
    print("RESULTADO: tudo passou — a marca do admin ('nao transmite') vence o anuncio do bordo; "
          "sem a marca, o bordo segue propondo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
