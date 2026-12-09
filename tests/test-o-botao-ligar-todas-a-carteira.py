#!/usr/bin/env python3
"""O BOTAO "LIGAR TODAS AS CAMERAS" COBRE A CARTEIRA INTEIRA DO CLIENTE (rodada 043).

Pedido do dono (09/12/2026):

  *"preciso de um botao no app do cliente 'Transmissoes ao vivo' para ligar todas as camaras de uma vez,
  para nao precisar ligar cada uma individualmente"*

e, corrigindo o escopo:

  *"tem um cliente que so' acessa as camaras de uma embarcacao, outro de varias embarcacoes de uma
  empresa, de todas as embarcacoes de uma empresa e de todas as embarcacoes de todas as empresas, nesse
  caso, apenas do radar de oleo e camera flir se tiver"*.

O que esta prova mede, com o `ground/api.py` de verdade (servidor + banco novos):

  A) a rota nova `GET /api/transmissao/minhas` existe e nao entrega nada a quem nao entrou (401);
  B) o CLIENTE abre TRES camaras de DUAS embarcacoes (a mesma chamada que o botao faz, uma por camera,
     em serie) e `minhas` devolve as TRES — a CARTEIRA INTEIRA, nao so' a embarcacao do seletor;
  C) `GET /api/cameras` SEM o parametro `embarcacao` devolve a carteira inteira (e' a lista do botao);
  D) o batimento de 60 s de cada sessao continua valendo (a sessao nao morre com a tela aberta);
  E) a sessao de OUTRO cliente nao entra no `minhas` de ninguem (sem vazamento; o "Desligar todas" so'
     encerra as SUAS);
  F) o observador (tipo 4) continua RECUSADO (403) — o botao e' do cliente;
  G) a TELA tem o botao e o codigo (`#btn-ligar-todas`/`#btn-desligar-todas` + `ligarTodasAsCameras`).

Uso: python tests/test-o-botao-ligar-todas-a-carteira.py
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
CLI = "cli-043"
EMB_A = "emb-043-a"
EMB_B = "emb-043-b"
CAM_A1 = "cam-043-a1"
CAM_A2 = "cam-043-a2"
CAM_B1 = "cam-043-b1"
CLIENTE = "cliente043@teste"       # "todas as embarcacoes da empresa" (sem vinculo)
OUTRO = "outro043@teste"           # outro cliente da MESMA empresa (dono das proprias sessoes)
OBS = "obs043@teste"               # observador (tipo 4) — so' leitura
SENHA = "senha-de-teste-043"


def checar(condicao: bool, texto: str) -> None:
    print(("  ok    — " if condicao else "  FALHA — ") + texto)
    if not condicao:
        falhas.append(texto)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(url: str, corpo=None, cookie: str = "", timeout: float = 15.0):
    cab = {"Content-Type": "application/json"}
    if cookie:
        cab["Cookie"] = "sessao=" + cookie
    dado = None if corpo is None else json.dumps(corpo).encode()
    try:
        req = urllib.request.Request(url, data=dado, headers=cab, method="GET" if dado is None else "POST")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            bruto = (r.headers.get("Set-Cookie", "") or "").split(";")[0].strip()
            sess = bruto.split("=", 1)[1] if "=" in bruto else ""
            return r.status, json.loads(r.read() or b"{}"), sess
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}"), ""
        except Exception:  # noqa: BLE001
            return e.code, {}, ""
    except Exception as e:  # noqa: BLE001
        return 0, {"erro": f"{type(e).__name__}: {e}"}, ""


def subir(env: dict):
    porta = porta_livre()
    log = (Path(env["LECSOR_BANCO"]).parent / f"api-{porta}.log").open("wb")
    proc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                            cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(80):
        if proc.poll() is not None:
            raise SystemExit("a API saiu: " + (Path(env["LECSOR_BANCO"]).parent
                                               / f"api-{porta}.log").read_text(errors="replace")[-800:])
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
        con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES (?,?)", (CLI, "Empresa 043"))
        for emb, nome in ((EMB_A, "Embarcacao A (043)"), (EMB_B, "Embarcacao B (043)")):
            con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) "
                        "VALUES (?,?,?,'','em operacao')", (emb, CLI, nome))
        for cam, emb, rot in ((CAM_A1, EMB_A, "Camera A1"), (CAM_A2, EMB_A, "Camera A2"),
                              (CAM_B1, EMB_B, "Camera B1")):
            con.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,ativo,alvo,tipo) "
                        "VALUES (?,?,?,?,'1','','camera')", (cam, emb, rot, "fluxo-" + cam))
        for uid, email, papel in (("u-043-a", CLIENTE, "cliente"), ("u-043-b", OUTRO, "cliente"),
                                  ("u-043-o", OBS, "observador")):
            salt = _secrets.token_hex(16)
            senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 10000).hex()
            con.execute("INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,"
                        "interacoes,ativo) VALUES (?,?,?,?,?,?,?,10000,1)",
                        (uid, email, uid, papel, CLI, senha, salt))
        con.commit()
    finally:
        con.close()


def principal() -> int:
    print("O botao 'Ligar todas' cobre a CARTEIRA INTEIRA do cliente (rodada 043)\n")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        pasta = Path(tmp)
        env = dict(os.environ)
        env["LECSOR_BANCO"] = str(pasta / "pipeline.db")
        env["LECSOR_SEM_AMBIENTE"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env.pop("LECSOR_LADO_TERRA_API", None)
        env.pop("SUPABASE_URL", None)
        env.pop("LECSOR_SUPABASE_URL", None)

        proc, porta = subir(env)
        base = f"http://127.0.0.1:{porta}"
        try:
            semear(Path(env["LECSOR_BANCO"]))

            # ---- A) a rota nova existe e nao entrega nada a quem nao entrou
            print("A) `GET /api/transmissao/minhas` existe e pede login")
            cod, r, _ = pedir(f"{base}/api/transmissao/minhas")
            checar(cod == 401, f"sem entrar, a rota nova responde 401 (veio {cod} {r})")

            # ---- B/C) o cliente entra; a carteira inteira aparece e `minhas` nasce vazio
            print("\nB) a carteira do cliente e o `minhas` (ainda sem sessao)")
            cod, _, ck = pedir(f"{base}/api/entrar", {"email": CLIENTE, "senha": SENHA})
            checar(cod == 200 and bool(ck), f"o cliente entrou (HTTP {cod})")
            cod, so_uma, _ = pedir(f"{base}/api/cameras?embarcacao={EMB_A}", None, ck)
            cod2, carteira, _ = pedir(f"{base}/api/cameras", None, ck)
            ids = {c.get("id") for c in (carteira or {}).get("cameras", [])}
            checar(cod2 == 200 and ids == {CAM_A1, CAM_A2, CAM_B1},
                   f"`GET /api/cameras` sem filtro devolve a CARTEIRA inteira (2 embarcacoes): {sorted(ids)}")
            checar(len((so_uma or {}).get("cameras", [])) == 2,
                   "com `?embarcacao=` a grade segue mostrando SO' aquela embarcacao (2 cameras)")
            cod, minhas, _ = pedir(f"{base}/api/transmissao/minhas", None, ck)
            checar(cod == 200 and minhas.get("minhas") == [],
                   f"`minhas` comeca vazio (veio {minhas})")

            # ---- D) o que o botao faz: uma camera por vez, em serie (a carteira inteira)
            print("\nC) o clique do botao: TRES cameras de DUAS embarcacoes, em serie")
            abertas = []
            for cam in (CAM_A1, CAM_A2, CAM_B1):
                cod, r, _ = pedir(f"{base}/api/transmissao/iniciar", {"camera_id": cam}, ck)
                if cod == 201:
                    abertas.append((r or {}).get("transmissao", {}).get("id"))
            checar(len(abertas) == 3, f"as 3 cameras abriram (via {len(abertas)} sessoes)")
            cod, minhas, _ = pedir(f"{base}/api/transmissao/minhas", None, ck)
            lista = (minhas or {}).get("minhas") or []
            checar(cod == 200 and len(lista) == 3 and {x.get("camera_id") for x in lista} == {CAM_A1, CAM_A2, CAM_B1},
                   f"`minhas` devolve a CARTEIRA INTEIRA (3), nao so' a embarcacao da grade: {len(lista)}")
            checar({x.get("embarcacao_id") for x in lista} == {EMB_A, EMB_B},
                   "e as sessoes atravessam as DUAS embarcacoes (e' o ponto do botao)")
            # a camera ja' aberta NAO vira segunda sessao
            cod, r, _ = pedir(f"{base}/api/transmissao/iniciar", {"camera_id": CAM_B1}, ck)
            cod, minhas, _ = pedir(f"{base}/api/transmissao/minhas", None, ck)
            checar(cod == 200 and len((minhas or {}).get("minhas") or []) == 3,
                   "repedir uma camera ja' aberta responde `ja_aberta` e NAO abre a segunda sessao")

            # ---- E) o batimento das TRES continua valendo
            print("\nD) o batimento de 60 s (o que sustenta as sessoes da carteira inteira)")
            cods = []
            for x in ((minhas or {}).get("minhas") or []):
                cods.append(pedir(f"{base}/api/transmissao/{x['id']}/batimento", {}, ck)[0])
            checar(cods == [200, 200, 200], f"as TRES sessoes batem ponto (veio {cods})")

            # ---- F) o `minhas` e' POR PESSOA (o de outro cliente nao entra)
            print("\nE) `minhas` e' por pessoa (nada de vazamento entre clientes)")
            cod, _, ck2 = pedir(f"{base}/api/entrar", {"email": OUTRO, "senha": SENHA})
            pedir(f"{base}/api/transmissao/iniciar", {"camera_id": CAM_A1}, ck2)
            cod, do2, _ = pedir(f"{base}/api/transmissao/minhas", None, ck2)
            checar(len((do2 or {}).get("minhas") or []) == 1,
                   f"o OUTRO cliente ve' so' a sessao DELE (veio {len((do2 or {}).get('minhas') or [])})")
            cod, meu, _ = pedir(f"{base}/api/transmissao/minhas", None, ck)
            checar(len((meu or {}).get("minhas") or []) == 3,
                   "e o cliente 043 segue com as 3 dele (a sessao do outro nao entra no meio)")

            # ---- G) o observador (tipo 4) e' de LEITURA
            print("\nF) o observador (tipo 4) continua RECUSADO")
            cod, _, ck3 = pedir(f"{base}/api/entrar", {"email": OBS, "senha": SENHA})
            checar(cod == 200, f"o observador entrou (HTTP {cod})")
            cod, r, _ = pedir(f"{base}/api/transmissao/iniciar", {"camera_id": CAM_A1}, ck3)
            checar(cod == 403 and "cliente" in str((r or {}).get("erro", "")),
                   f"o observador NAO inicia transmissao (403) — o botao nao e' dele (veio {cod})")
            cod, r, _ = pedir(f"{base}/api/transmissao/minhas", None, ck3)
            checar(cod == 200 and (r or {}).get("minhas") == [],
                   f"e o `minhas` dele vem vazio (veio {r})")

            # ---- H) a tela tem o botao e o codigo
            print("\nG) a tela `Transmissoes ao vivo` tem o botao e o codigo")
            html = (RAIZ / "app" / "index.html").read_text(encoding="utf-8", errors="replace")
            js = (RAIZ / "app" / "app.js").read_text(encoding="utf-8", errors="replace")
            checar('id="btn-ligar-todas"' in html and "Ligar todas" in html,
                   "o cabecalho (`#controles`) tem o botao 'Ligar todas'")
            checar('id="btn-desligar-todas"' in html, "e o 'Desligar todas'")
            checar("async function ligarTodasAsCameras" in js and "async function desligarTodasAsCameras" in js,
                   "e o codigo tem as duas acoes de grupo")
            checar("'/api/cameras'" in js and "/api/transmissao/minhas" in js,
                   "o botao usa `/api/cameras` (o escopo) e a tela bate ponto pelo `/api/transmissao/minhas`")
        finally:
            proc.terminate()

    print()
    if falhas:
        print(f"RESULTADO: {len(falhas)} FALHA(S)")
        for f in falhas:
            print("  - " + f)
        return 1
    print("RESULTADO: tudo passou — o botao cobre a CARTEIRA INTEIRA (2 embarcacoes), o batimento vale "
          "para todas, e o observador segue recusado.")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
