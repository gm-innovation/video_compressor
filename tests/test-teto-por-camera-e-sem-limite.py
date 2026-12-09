#!/usr/bin/env python3
"""O TETO DE TRANSMISSAO E' POR CAMERA — E VAZIO = SEM LIMITE (rodada 042).

Pedido do dono (09/12/2026):

  *"se deixar o teto de transmissao vazio, a camera continua transmitindo enquanto a tela estiver
  aberta, pausa a transmissao nas outras regras, saindo da tela por mais de 60s desligando o
  computador..."* e *"isso precisa ser definido por camera, nao por embarcacao e nem por empresa"*.

O que esta prova mede, com o `ground/api.py` de verdade (servidor + banco novos) e com a funcao da tela
do cliente rodada no `node`:

  A) o teto e' POR CAMERA: publicar SEM `camera_id` e' recusado (422); com a camera vale; VAZIO (0) e'
     aceito e quer dizer SEM LIMITE;
  B) `teto_da_camera` le o `teto_s` daquela camera — e NAO herda nada da embarcacao nem da empresa;
  C) a sessao da camera SEM TETO nasce SEM LIMITE (`termina_em=''`, `segundos_max=0`), e a de OUTRA
     camera (com teto) mantem o prazo — o teto de uma nao afeta a outra;
  D) o teto do PRODUTO corta por cima de tudo, mesmo com a camera sem teto;
  E) `/continuar` num sem-limite NAO inventa prazo (nao ha prazo para renovar);
  F) o BORDO aplica o `teto_s` NA CAMERA (config_local) e diz "sem teto" quando o valor e' 0;
  G) a tela do cliente tem o ramo SEM LIMITE (sem cronometro e sem o aviso do ultimo minuto).

Uso: python tests/test-teto-por-camera-e-sem-limite.py
"""
import json
import os
import shutil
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
EMB = "emb-042"
CAM_A = "cam-042-a"      # com teto de 900 s
CAM_B = "cam-042-b"      # SEM teto (o dono deixou o campo vazio)
USUARIO = "u-042"
SENHA = "senha-de-teste-042"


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
        con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('cli-042','Empresa 042')")
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) "
                    "VALUES (?,'cli-042','Embarcacao 042','','em operacao')", (EMB,))
        for cam, rot in ((CAM_A, "Camera A (com teto)"), (CAM_B, "Camera B (sem teto)")):
            con.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,ativo,alvo,tipo) "
                        "VALUES (?,?,?,?,'1','','camera')",
                        (cam, EMB, rot, "fluxo-" + cam))
        con.execute("INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,"
                    "interacoes,ativo) VALUES (?,'cliente042@teste','Cliente 042','cliente','cli-042',"
                    "?,?,10000,1)", (USUARIO, senha, salt))
        # SO' a camera A tem teto publicado: 900 s. A camera B fica SEM TETO (nada publicado).
        con.execute("INSERT OR REPLACE INTO config_bordo (embarcacao_id,camera_id,chave,valor,versao,"
                    "origem,atualizado_em) VALUES (?,?,'teto_s','900',1,'admin@lecsor.com.br',"
                    "'2026-12-09T12:00:00')", (EMB, CAM_A))
        con.commit()
    finally:
        con.close()


def principal() -> int:
    print("O teto de transmissao e' POR CAMERA, e vazio = sem limite (rodada 042)")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        pasta = Path(tmp)
        env = dict(os.environ)
        env["LECSOR_BANCO"] = str(pasta / "pipeline.db")
        env["LECSOR_SEM_AMBIENTE"] = "1"
        env.pop("LECSOR_LADO_TERRA_API", None)      # esta instalacao SERVE as rotas de terra
        env.pop("SUPABASE_URL", None)
        env.pop("LECSOR_SUPABASE_URL", None)

        proc, porta = subir(env)
        base = f"http://127.0.0.1:{porta}"
        try:
            semear(Path(env["LECSOR_BANCO"]))
            for k, v in env.items():
                os.environ[k] = v
            sys.path.insert(0, str(RAIZ / "ground"))
            import api                                             # noqa: PLC0415

            # ---- A) o teto e' POR CAMERA (a borda recusa "sem camera" e aceita vazio = sem limite)
            print("\nA) o teto e' POR CAMERA (a borda recusa sem camera; vazio = sem limite)")
            r = api.publicar_config(EMB, "", "teto_s", "900")
            checar("erro" in r and "por camera" in str(r.get("erro")),
                   f"publicar teto SEM camera e' recusado (veio {r})")
            r = api.publicar_config(EMB, CAM_A, "teto_s", "900")
            checar(r.get("ok") is True and r.get("valor") == "900", f"teto de 900 s na camera A (veio {r})")
            r = api.publicar_config(EMB, CAM_B, "teto_s", "0")
            checar(r.get("ok") is True and r.get("valor") == "0",
                   f"teto VAZIO (0) na camera B e' aceito e vale SEM LIMITE (veio {r})")
            r = api.publicar_config(EMB, CAM_B, "teto_s", "10")
            checar("erro" in r, f"teto fora da faixa (10 s) continua recusado (veio {r})")

            # ---- B) a fonte unica e' a DA CAMERA — nada e' herdado da embarcacao/empresa
            print("\nB) `teto_da_camera` le a camera — nada e' herdado da embarcacao nem da empresa")
            checar(api.teto_da_camera(EMB, CAM_A) == 900, "a camera A tem teto de 900 s")
            checar(api.teto_da_camera(EMB, CAM_B) == 0, "a camera B (vazio publicado) e' SEM TETO (0)")
            checar(api.teto_da_camera(EMB, "cam-que-nao-existe") == 0, "camera nunca publicada = sem teto (0)")
            checar(api.duracao_da_transmissao(EMB, CAM_B, USUARIO, None) == (0, False),
                   "SEM TETO na camera = SEM LIMITE na sessao (0), nao os 900 da camera vizinha")
            checar(api.duracao_da_transmissao(EMB, CAM_A, USUARIO, None) == (900, False),
                   "a camera com teto mantem os 900 s")

            # ---- C) HTTP: a sessao da camera sem teto nasce SEM LIMITE; a outra mantem o prazo
            print("\nC) HTTP: a sessao sem teto nasce sem prazo; a da camera com teto mantem 900 s")
            cod, _, cookie = pedir(f"{base}/api/entrar", {"email": "cliente042@teste", "senha": SENHA})
            checar(cod == 200, f"o cliente entrou (HTTP {cod})")
            cod, r, _ = pedir(f"{base}/api/transmissao/iniciar", {"camera_id": CAM_B}, cookie)
            sem = (r or {}).get("transmissao") or {}
            checar(cod == 201 and sem.get("segundos_max") == 0,
                   f"a sessao da camera SEM TETO nasceu com segundos_max=0 (HTTP {cod}, {r})")
            checar(sem.get("termina_em") in ("", None),
                   f"e SEM `termina_em` — nao ha prazo para vencer (veio {sem.get('termina_em')!r})")
            checar(sem.get("segundos_restantes") == 0, "o cronometro dela nao corre (0 s restantes)")
            cod, r, _ = pedir(f"{base}/api/transmissao/iniciar", {"camera_id": CAM_A}, cookie)
            com = (r or {}).get("transmissao") or {}
            checar(cod == 201 and com.get("segundos_max") == 900 and (com.get("segundos_restantes") or 0) >= 880,
                   f"a sessao da camera COM TETO manteve 900 s (HTTP {cod}, {r})")
            # a sessao sem limite dela continua viva e sem prazo (uma nao mexe na outra)
            cod, t, _ = pedir(f"{base}/api/transmissao?embarcacao={EMB}", None, cookie)
            abertas = {x.get("camera_id"): x for x in (t or {}).get("abertas", [])}
            checar((abertas.get(CAM_B) or {}).get("termina_em") in ("", None),
                   "a sessao da camera B segue sem prazo com as duas no ar")

            # ---- D) o teto do PRODUTO corta por cima, mesmo com a camera sem teto
            print("\nD) o teto do PRODUTO corta por cima de tudo (inclusive da camera sem teto)")
            con = sqlite3.connect(env["LECSOR_BANCO"])
            try:
                con.execute("INSERT OR REPLACE INTO configs_do_produto (chave,valor,atualizado_em) "
                            "VALUES ('tempo_maximo_do_produto','300','2026-12-09T12:10:00')")
                con.commit()
            finally:
                con.close()
            checar(api.tempo_maximo_do_produto() == 300, "o teto do produto passou a 300 s (5 min)")
            checar(api.duracao_da_transmissao(EMB, CAM_B, USUARIO, None) == (300, False),
                   "a camera SEM TETO passa a valer o teto do produto (300 s)")
            checar(api.duracao_da_transmissao(EMB, CAM_A, USUARIO, None) == (300, True),
                   "e o teto do produto CORTA os 900 s da camera A")
            con = sqlite3.connect(env["LECSOR_BANCO"])
            try:
                con.execute("DELETE FROM configs_do_produto WHERE chave='tempo_maximo_do_produto'")
                con.commit()
            finally:
                con.close()

            # ---- E) `/continuar` num sem-limite nao inventa prazo
            print("\nE) `/continuar` num sem-limite NAO inventa prazo")
            cod, r, _ = pedir(f"{base}/api/transmissao/{sem.get('id')}/continuar", {}, cookie)
            novo = (r or {}).get("transmissao") or {}
            checar(cod == 200 and novo.get("termina_em") in ("", None),
                   f"continuar manteve a sessao SEM prazo (HTTP {cod}, veio {novo.get('termina_em')!r})")

            # ---- F) o BORDO aplica o teto NA CAMERA (config_local)
            print("\nF) o BORDO aplica o `teto_s` NA CAMERA (config_local) e diz sem teto quando e' 0")
            r = api.aplicar_config_local(CAM_B, "teto_s", "0")
            checar(r.get("ok") is True and r.get("camera_id") == CAM_B,
                   f"o bordo aplicou o teto vazio NA camera B (veio {r})")
            checar("sem teto" in str(r.get("motivo")), f"e diz sem teto, nao finge um prazo (veio {r.get('motivo')!r})")
            con = sqlite3.connect(env["LECSOR_BANCO"])
            try:
                linha = con.execute("SELECT camera_id,valor FROM config_local WHERE chave='teto_s' "
                                    "AND camera_id=?", (CAM_B,)).fetchone()
            finally:
                con.close()
            checar(linha == (CAM_B, "0"), f"o config_local guardou o teto NAQUELA camera (veio {linha})")
            r = api.aplicar_config_local("", "teto_s", "900")
            checar(r.get("ok") is False, f"sem camera, o bordo recusa (veio {r})")

            # ---- G) a tela do cliente tem o ramo SEM LIMITE (sem cronometro e sem aviso do ultimo minuto)
            print("\nG) a tela do cliente tem o ramo SEM LIMITE")
            node = shutil.which("node")
            checar(node is not None, "o `node` existe para conferir a tela do cliente")
            if node:
                fonte = (RAIZ / "app" / "app.js").read_text(encoding="utf-8")
                prog = ("const s = require('fs').readFileSync(process.argv[1],'utf8');\n"
                        "console.log(s.includes(\"temTeto ? '· ' + mmss\") ? 'contagem-ok' : 'contagem-falta');\n"
                        "console.log(s.includes('if (temTeto && restante <= avisoSeg)') ? 'aviso-ok' : 'aviso-falta');\n"
                        "console.log(s.includes(\"'· sem limite'\") ? 'texto-ok' : 'texto-falta');\n")
                rr = subprocess.run([node, "-e", prog, str(RAIZ / "app" / "app.js")],
                                    capture_output=True, text=True, timeout=30)
                saida = [x.strip() for x in (rr.stdout or "").splitlines() if x.strip()]
                checar(saida == ["contagem-ok", "aviso-ok", "texto-ok"],
                       f"a tela sem `termina_em` diz 'sem limite' e nao dispara o aviso (veio {saida})")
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
    print("RESULTADO: tudo passou — o teto e' POR CAMERA, vazio = sem limite (a transmissao segue "
          "enquanto a tela estiver aberta), o teto do produto corta por cima e o bordo aplica na camera.")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
