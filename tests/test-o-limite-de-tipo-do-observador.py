#!/usr/bin/env python3
"""O LIMITE DE TIPO DO OBSERVADOR EM *TODAS* AS ROTAS QUE PEGAM UMA CAMERA (rodada 054, correcao 3).

Dono (10/12/2026, com 3 prints):

> *"o observador só pode ver radar de óleo e câmera flir, mas está dando a opção de câmera normal também,
> só porque a cam1 está gravando também, mas essa gravação só quem tem acesso é o cliente, não observador"*

A correcao 2 fechou o CATALOGO (`/api/hd/catalogo`) e a tela. Esta varredura fecha a CLASSE: a regra de
tipo passou a morar em `pode_ver_camera`, o unico lugar por onde TODO mundo que pergunta *"esta camera e'
visivel para este usuario?"* passa — inclusive quem pega a camera PELO ID (o catalogo de uma camera, o
download do intervalo e o **PLAYER AO VIVO** `/whep/<camera>`), que antes ficavam por fora.

O que se prova, com o servidor de verdade (o cliente e o admin sao o CONTROLE — para eles nada muda):

  A. `GET  /api/cameras`                  — o observador nao ve a camera comum, ve radar e FLIR;
  B. `GET  /api/hd/catalogo?camera_id=`   — 403 na comum, 200 no radar;
  C. `GET  /api/hd/intervalo?camera_id=`  — 403 na comum, e no radar passa do filtro (409: nao esta' pronto);
  D. `ANY  /whep/<camera>` (o fluxo ao vivo) — 403 na comum (era o vazamento maior), no radar nao e' 403;
  E. `POST /api/transmissao/iniciar`      — 403 na comum, 201 no radar (a regra da 053, re-medida aqui);
  F. o CLIENTE e o ADMIN continuam vendo a camera comum (nao e' camera quebrada: e' papel).

    python tests/test-o-limite-de-tipo-do-observador.py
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
falhas: list[str] = []
ok_n = 0
TOKEN = "token-do-limite-de-tipo-054"
EMB = "emb-054c"
CLIENTE = "cliente@limite054.test"
OBSERVADOR = "observador@limite054.test"
ADMIN = "admin@limite054.test"
CHAVE = "0" * 16


def ok(nome: str, cond: bool, detalhe: str = "") -> None:
    global ok_n
    if cond:
        ok_n += 1
        print(f"  ok  {nome}" + (f"  [{detalhe}]" if detalhe else ""))
    else:
        falhas.append(nome + (f"  [{detalhe}]" if detalhe else ""))
        print(f"  FALHA  {nome}" + (f"  [{detalhe}]" if detalhe else ""))


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(metodo: str, url: str, corpo=None, cookie: str = "", token: str = ""):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    cab = {"Content-Type": "application/json"} if dados else {}
    if cookie:
        cab["Cookie"] = f"sessao={cookie}"
    if token:
        cab["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=dados, method=metodo, headers=cab)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            return e.code, {}
    except Exception as e:  # noqa: BLE001
        return 0, {"erro": f"{type(e).__name__}: {e}"}


def sobe_api(banco: pathlib.Path, porta: int) -> subprocess.Popen:
    env = dict(os.environ)
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_DESTINO_SRT", "LECSOR_LICENCA", "LECSOR_LADO_TERRA_API"):
        env.pop(k, None)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_SEM_AMBIENTE": "1", "LECSOR_TOKEN_INGESTAO": TOKEN,
                "LECSOR_HD_DIR": str(banco.parent / "hd"),
                # 069: o diretorio dos trechos e' `<LECSOR_GRAVACOES_DIR>/hd` (NAO o LECSOR_HD_DIR).
                # Sem esta linha o caso C olhava dentro do REPOSITORIO e o intervalo nao tinha dono.
                "LECSOR_GRAVACOES_DIR": str(banco.parent / "gravacoes"), "PYTHONIOENCODING": "utf-8"})
    log = (banco.parent / f"api-{porta}.log").open("wb")
    proc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                            cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(80):
        if proc.poll() is not None:
            raise RuntimeError("a API saiu: " + (banco.parent / f"api-{porta}.log").read_text(
                errors="replace")[-800:])
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/saude", timeout=3)
            return proc
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    raise RuntimeError("a API nao subiu")


def sessao_de(con, uid: str, email: str, papel: str, cliente_id=None) -> str:
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", b"senha-de-teste", bytes.fromhex(salt), 200_000).hex()
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,
                   interacoes,ativo) VALUES (?,?,?,?,?,?,?,200000,1)""",
                (uid, email, uid, papel, cliente_id, senha, salt))
    tok = "tok-" + uid
    exp = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=2)).isoformat(timespec="seconds")
    con.execute("INSERT OR REPLACE INTO sessoes (token,usuario_id,expira_em,user_agent) VALUES (?,?,?,?)",
                (tok, uid, exp, "teste"))
    con.commit()
    return tok


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-limite-054c-"))
    banco = tmp / "terra.db"
    porta = porta_livre()
    proc = sobe_api(banco, porta)
    base = f"http://127.0.0.1:{porta}"
    try:
        con = sqlite3.connect(str(banco))
        try:
            con.row_factory = sqlite3.Row
            con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('lecsor','LECSOR (teste)')")
            con.execute("""INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado)
                           VALUES (?,?,?,?,?)""", (EMB, "lecsor", "Bancada do limite", "", "em operacao"))
            for cid, rot, tipo in (("cam-radar", "Radar de óleo", "radar"),
                                   ("cam-flir", "Câmera FLIR", "flir"),
                                   ("cam-comum", "Câmera 1", "camera")):
                con.execute("""INSERT OR REPLACE INTO cameras
                               (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo,tipo)
                               VALUES (?,?,?,?,'',1,'','','dshow','',1500,?)""", (cid, EMB, rot, cid, tipo))
            con.commit()
            tok_obs = sessao_de(con, "obs", OBSERVADOR, "observador")
            tok_cli = sessao_de(con, "cli", CLIENTE, "cliente", "lecsor")
            tok_adm = sessao_de(con, "adm", ADMIN, "admin")
        finally:
            con.close()

        # 069 (dono, 18/12/2026): o ARQUIVO do intervalo so' sai para quem tem direito sobre TODOS os
        # pedidos que o formam (`pode_ver_trecho`) — a regra do caso C passou a incluir o dono, nao so'
        # o TIPO da camera. Aqui o intervalo e' DO OBSERVADOR (um pedido dele na cam-radar + a lista do
        # ffmpeg) e o `.mp4` NAO existe: ele passa do filtro e cai no "ainda nao esta' pronto" (409).
        intervalo = banco.parent / "gravacoes" / "hd" / "intervalos"
        intervalo.mkdir(parents=True, exist_ok=True)
        trecho_do_obs = "trecho-do-observador-069.mp4"
        (intervalo / f"{CHAVE}.txt").write_text(
            "file '%s'\n" % (RAIZ / "ground" / "gravacoes" / "hd" / trecho_do_obs).as_posix(),
            encoding="utf-8")
        agora = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        con = sqlite3.connect(str(banco))
        try:
            con.execute("""INSERT OR REPLACE INTO hd_pedidos
                           (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,trecho,bytes,motivo,
                            criado_em,pronto_em,batimento_em)
                           VALUES ('ped-do-obs',?,'cam-radar','bloco-do-obs.mp4',?,'enviado',?,4096,'',?,?,?)""",
                        (EMB, OBSERVADOR, trecho_do_obs, agora, agora, agora))
            con.commit()
        finally:
            con.close()

        # A. o que ELE LISTA
        cod, r = pedir("GET", base + "/api/cameras", cookie=tok_obs)
        ids = sorted(c["id"] for c in ((r.get("cameras") or []) if isinstance(r, dict) else []))
        ok("A. /api/cameras do observador nao tem a camera comum", cod == 200 and "cam-comum" not in ids,
           f"{cod} {ids}")
        ok("A. e tem o radar e a FLIR", "cam-radar" in ids and "cam-flir" in ids, str(ids))

        # B. o CATALOGO de UMA camera (camera_id no parametro)
        cod, r = pedir("GET", base + f"/api/hd/catalogo?camera_id=cam-comum", cookie=tok_obs)
        ok("B. /api/hd/catalogo?camera_id= da camera comum e' RECUSADO ao observador", cod == 403, f"{cod} {r}")
        cod, r = pedir("GET", base + f"/api/hd/catalogo?camera_id=cam-radar", cookie=tok_obs)
        ok("B. o do radar passa", cod == 200, f"{cod}")

        # C. o DOWNLOAD do intervalo (camera_id + chave)
        cod, r = pedir("GET", base + f"/api/hd/intervalo?camera_id=cam-comum&chave={CHAVE}", cookie=tok_obs)
        ok("C. /api/hd/intervalo da camera comum e' RECUSADO ao observador", cod == 403, f"{cod} {r}")
        cod, r = pedir("GET", base + f"/api/hd/intervalo?camera_id=cam-radar&chave={CHAVE}", cookie=tok_obs)
        ok("C. o do radar passa pelo filtro (409: o intervalo nao esta' pronto)", cod == 409, f"{cod} {r}")

        # D. O FLUXO AO VIVO (o vazamento maior: era o player da camera comum, ao vivo)
        cod, r = pedir("POST", base + "/whep/cam-comum", None, cookie=tok_obs)
        ok("D. o PLAYER AO VIVO /whep da camera comum e' RECUSADO ao observador", cod == 403, f"{cod} {r}")
        cod, r = pedir("POST", base + "/whep/cam-radar", None, cookie=tok_obs)
        ok("D. o do radar NAO e' recusado por permissao", cod != 403, f"{cod}")

        # E. o PEDIDO de transmissao (a regra da 053, re-medida aqui)
        cod, r = pedir("POST", base + "/api/transmissao/iniciar", {"camera_id": "cam-comum"}, cookie=tok_obs)
        ok("E. /api/transmissao/iniciar da camera comum e' RECUSADO ao observador", cod == 403, f"{cod} {r}")
        cod, r = pedir("POST", base + "/api/transmissao/iniciar", {"camera_id": "cam-radar"}, cookie=tok_obs)
        ok("E. o do radar e' ACEITO (201)", cod == 201, f"{cod} {r}")

        # F. O CONTROLE: para o cliente e o admin a camera comum continua visivel
        for nome, tok in (("cliente", tok_cli), ("admin", tok_adm)):
            cod, r = pedir("GET", base + f"/api/hd/catalogo?camera_id=cam-comum", cookie=tok)
            ok(f"F. o {nome} ve a camera comum (e' a camera, nao um defeito de cadastro)", cod == 200,
               f"{cod}")
            cod, r = pedir("POST", base + "/whep/cam-comum", None, cookie=tok)
            ok(f"F. e o player ao vivo dela nao e' recusado para o {nome}", cod != 403, f"{cod}")
        cod, r = pedir("GET", base + "/api/cameras", cookie=tok_cli)
        ids = sorted(c["id"] for c in ((r.get("cameras") or []) if isinstance(r, dict) else []))
        ok("F. e o cliente a LISTA (nao e' lista quebrada)", "cam-comum" in ids, str(ids))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:  # noqa: BLE001
            proc.kill()

    print()
    if falhas:
        print(f"{len(falhas)} FALHA(S) de {ok_n + len(falhas)} checagens:")
        for f in falhas:
            print("  -", f)
        return 1
    print(f"{ok_n} checagens ok — o limite de TIPO do observador vale em TODAS as rotas que pegam uma "
          f"camera pelo id (lista, catalogo, intervalo, PLAYER AO VIVO e pedido de transmissao), e o "
          f"cliente/admin continuam vendo a camera comum.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
