"""074 F5, segunda metade (prova) — a grade so' PEDE camera que existe e esta' publicada, e
"conectando" so' conta com VIVO MEDIDO no mediamtx.

Decisao do dono (28/12/2026): *"a grade do terra le as publicadas da varredura do bordo e so' pede camera
que existe e esta' publicada"* e *"conectando so' conta sessao com vivo medido no mediamtx"*. O caso real:
as 09:47 de 28/12 o RADAR nao ligou porque "ligar a camera estourou timeout na API local" — o terra pedia ao
bordo uma camera que o bordo NAO tem (a grade pedia cam-01/cam-02 e o bordo publica ...37f/...253/f69).

O que esta prova mede, contra a ROTA DE VERDADE (`POST /api/transmissao/iniciar`, servidor de pe' com
banco de prova):

  (1) o bordo publica os IDS das cameras dele no retrato (`banco.camera_ids`);
  (2) com a camera FORA do que o bordo publica, o terra responde 409 com a divergencia NOMEADA e NAO cria
      sessao nenhuma (nada saiu para o bordo — era isso que estourava timeout);
  (3) com a camera publicada, o pedido SEGUE (a recusa nao pode virar bloqueio de camera boa);
  (4) sem retrato nenhum nao ha' base: o pedido segue (nao se inventa divergencia);
  (5) a janela do ao vivo so' escreve "conectando…" com a medida do mediamtx (`ligar(true)`), e sem a
      medida ela diz que nao ha' vivo medido ainda.

Tem de FALHAR antes do conserto (na base `HEAD` nao existe `camera_ids` no retrato, nem a recusa na rota).
"""
from __future__ import annotations

import datetime as dt
import hashlib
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
GROUND = RAIZ / "ground"
sys.path.insert(0, str(GROUND))

falhas: list[str] = []
TOKEN = "token-da-prova-da-divergencia"


def exigir(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(metodo, url, corpo=None, cookie=""):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    cab = {"Content-Type": "application/json"} if dados else {}
    if cookie:
        cab["Cookie"] = f"sessao={cookie}"
    req = urllib.request.Request(url, data=dados, method=metodo, headers=cab)
    try:
        with urllib.request.urlopen(req, timeout=60) as f:
            b = f.read()
            try:
                return f.status, json.loads(b or b"{}")
            except Exception:  # noqa: BLE001
                return f.status, {}
    except urllib.error.HTTPError as e:
        b = e.read()
        try:
            return e.code, json.loads(b or b"{}")
        except Exception:  # noqa: BLE001
            return e.code, {}


def executa(banco, sql, args=()):
    con = sqlite3.connect(str(banco))
    try:
        con.execute(sql, args)
        con.commit()
    finally:
        con.close()


def sessao_de(con, uid, email, papel="admin", cliente_id="lecsor"):
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", b"senha-de-teste", bytes.fromhex(salt), 200_000).hex()
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,interacoes,ativo)
                   VALUES (?,?,?,?,?,?,?,200000,1)""", (uid, email, uid, papel, cliente_id, senha, salt))
    tok = "tok-" + uid
    exp = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)).isoformat(timespec="seconds")
    con.execute("INSERT OR REPLACE INTO sessoes (token,usuario_id,expira_em,user_agent) VALUES (?,?,?,?)",
                (tok, uid, exp, "teste"))
    con.commit()
    return tok


def sobe_api(banco: pathlib.Path, porta: int):
    env = dict(os.environ)
    env["LECSOR_BANCO"] = str(banco)
    env["LECSOR_TOKEN_INGESTAO"] = TOKEN
    env["PYTHONIOENCODING"] = "utf-8"
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_EMBARCACAO"):
        env.pop(k, None)
    log = (banco.parent / f"api-div-{porta}.log").open("wb")
    proc = subprocess.Popen([sys.executable, str(GROUND / "api.py"), str(porta)],
                            cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(80):
        if proc.poll() is not None:
            raise RuntimeError("a API saiu: " + (banco.parent / f"api-div-{porta}.log").read_text(
                errors="replace")[-900:])
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/saude", timeout=3):
                return proc
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    raise RuntimeError("a API nao subiu")


def poe_retrato(banco, emb, ids_do_bordo, publicadas=None, maquina="DESKTOP-78DSH57"):
    """Grava o retrato do bordo como ele sobe de verdade: `banco.camera_ids` = o que a maquina tem."""
    retrato = {"maquina": maquina, "versao_app": "0.87.3",
               "banco": {"ok": True, "cameras": len(ids_do_bordo), "camera_ids": list(ids_do_bordo)},
               "varredura": {"ok": True, "vistos": len(ids_do_bordo),
                             "publicadas": list(publicadas if publicadas is not None else ids_do_bordo)},
               "individual": [{"camera_id": i, "estado": "no_ar"} for i in ids_do_bordo]}
    executa(banco, """INSERT INTO saude_bordo (embarcacao_id,recebido_em,maquina,versao_app,estado,retrato)
                      VALUES (?,?,?,?,?,?)""",
            (emb, dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), maquina, "0.87.3", "ok",
             json.dumps(retrato)))


def sessoes_da_camera(banco, cam_id) -> int:
    con = sqlite3.connect(str(banco))
    try:
        return int(con.execute("SELECT count(*) FROM transmissoes WHERE camera_id=?", (cam_id,)).fetchone()[0])
    except Exception:  # noqa: BLE001
        return -1
    finally:
        con.close()


def main() -> int:
    print("== 1. o bordo publica os IDS das cameras dele no retrato (a base da decisao)")
    sys.path.insert(0, str(GROUND))
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-f5b-"))
    os.environ["LECSOR_BANCO"] = str(tmp / "bordo.db")
    os.environ["LECSOR_HD_DIR"] = str(tmp)
    import saude_do_bordo as sb
    con = sqlite3.connect(str(tmp / "bordo.db"))
    con.execute("CREATE TABLE cameras (id TEXT, ativo INTEGER)")
    con.execute("CREATE TABLE ingestoes (id INTEGER, camera_id TEXT, rotulo TEXT, estado TEXT, "
                "bitrate_saida_kbps INTEGER, fps REAL, pid INTEGER, codec TEXT, erro TEXT, atualizado_em TEXT)")
    con.execute("CREATE TABLE hd_pedidos (estado TEXT)")
    con.execute("INSERT INTO cameras VALUES ('bordo-37f', 1)")
    con.execute("INSERT INTO cameras VALUES ('bordo-desativada', 0)")
    con.commit(); con.close()
    resumo = sb._banco_resumo()
    print(f"     banco.camera_ids = {resumo.get('camera_ids')}")
    exigir(resumo.get("camera_ids") == ["bordo-37f"],
           f"o retrato leva os ids das cameras ATIVAS desta maquina ({resumo.get('camera_ids')})")

    print()
    print("== 2. a camera que o bordo NAO publica: recusa NOMEADA e nada sai para o bordo")
    executa(tmp / "bordo.db", "INSERT INTO cameras VALUES ('bordo-253', 1)")
    banco = tmp / "pipeline.db"
    porta = porta_livre()
    proc = None
    try:
        proc = sobe_api(banco, porta)
        base = f"http://127.0.0.1:{porta}"
        executa(banco, "INSERT OR REPLACE INTO clientes (id,nome) VALUES ('lecsor','LECSOR')")
        executa(banco, "INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES ('bancada','lecsor','Bancada')")
        for cid in ("cam-01", "bordo-37f"):
            executa(banco, """INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,ativo)
                              VALUES (?,?,?,?,1)""", (cid, "bancada", cid, "vivo-" + cid))
        con = sqlite3.connect(str(banco)); con.row_factory = sqlite3.Row
        tok = sessao_de(con, "adm-div", "admin@lecsor.test")
        con.close()
        poe_retrato(banco, "bancada", ["bordo-37f", "bordo-253"])

        st, corpo = pedir("POST", base + "/api/transmissao/iniciar", {"camera_id": "cam-01"}, cookie=tok)
        erro = str(corpo.get("erro") or "")
        print(f"     POST cam-01 (o bordo nao tem) -> HTTP {st} :: {erro[:150]}")
        exigir(st == 409, f"o terra RECUSA pedir camera que o bordo nao publica (HTTP {st})")
        exigir(corpo.get("divergencia_de_id") is True, "a recusa se declara como divergencia de ID")
        exigir("cam-01" in erro and "bordo-37f" in erro,
               "a recusa e' NOMEADA: diz a camera pedida E o que o bordo publica")
        exigir(sessoes_da_camera(banco, "cam-01") == 0,
               "NENHUMA sessao nasceu (nada foi pedido ao bordo — era isso que estourava timeout)")

        print()
        print("== 3. a camera PUBLICADA segue normalmente (a recusa nao bloqueia camera boa)")
        st2, corpo2 = pedir("POST", base + "/api/transmissao/iniciar", {"camera_id": "bordo-37f"}, cookie=tok)
        print(f"     POST bordo-37f (publicada) -> HTTP {st2} :: {str(corpo2)[:120]}")
        exigir(st2 != 409, f"a camera que o bordo publica NAO e' recusada (HTTP {st2})")

        print()
        print("== 4. sem retrato nenhum nao ha' base: o pedido segue (nao se inventa divergencia)")
        executa(banco, "DELETE FROM saude_bordo WHERE embarcacao_id='bancada'")
        st3, corpo3 = pedir("POST", base + "/api/transmissao/iniciar", {"camera_id": "cam-01"}, cookie=tok)
        print(f"     POST cam-01 (sem retrato) -> HTTP {st3} :: {str(corpo3)[:110]}")
        exigir(st3 != 409, f"sem medida do bordo o terra NAO inventa divergencia (HTTP {st3})")
    finally:
        if proc:
            try:
                proc.terminate()
            except Exception:  # noqa: BLE001
                pass

    print()
    print("== 5. a janela do ao vivo so' escreve 'conectando…' com VIVO MEDIDO no mediamtx")
    front = (RAIZ / "admin" / "admin.js").read_text(encoding="utf-8")
    trecho = front[front.find("const ligar = (medido)"):]
    trecho = trecho[:trecho.find("function cartaoDaCamera")]
    exigir("const ligar = (medido)" in front, "o `ligar` da janela recebe a MEDIDA (`medido`)")
    exigir("if (c.no_ar) ligar(true);" in trecho,
           "com a medida do mediamtx (`c.no_ar`) a janela mostra 'conectando…'")
    exigir("sem vivo medido no mediamtx ainda" in trecho,
           "sem a medida a janela DIZ que nao ha' vivo medido (nao finge sessao)")
    exigir(trecho.count("ligar(true)") >= 2 and "ligar()" not in trecho.replace("ligar(true)", ""),
           "todos os caminhos que mostram 'conectando…' passam a medida (nenhum `ligar()` sem medicao)")

    import shutil as _sh
    _sh.rmtree(tmp, ignore_errors=True)
    print()
    if falhas:
        print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
        for f in falhas:
            print("  -", f)
        return 1
    print("RESULTADO: tudo passou — a grade so' pede o que o bordo publica, a recusa e' nomeada e sem sessao, "
          "e 'conectando…' so' aparece com vivo medido no mediamtx")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
