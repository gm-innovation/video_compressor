#!/usr/bin/env python3
"""O USO DA GRAVACAO EM GB E O TETO DO ADMIN NO CRONOMETRO DO CLIENTE (rodada 041).

Dois pedidos do dono (09/12/2026):

  1. *"na minha area administrativa 'Empresas e configuracao', preciso saber quanto esta sendo utilizado
     pela gravacao, nao apenas em porcentagem, mas tambem em GB"* — o selo dizia o `% usado` do DISCO
     INTEIRO (66,2% do C:); a gravacao tem medida propria (os `bytes` da pasta) e uma cota escolhida;
  2. *"nao tem tempo do proprio cliente, quem define o tempo e' o admin, e eu selecionei 15 minutos e na
     transmissao o cronometro inicia em 30 minutos"* — o `POST /api/transmissao/iniciar` lia o cadastro
     orfao do cliente (`configs_do_cliente.tempo_maximo_s` = 1800 s) e o `teto_s` de 900 s publicado para
     a EMBARCACAO nao era lido em lugar nenhum: a sessao nascia com 30 min.

O que esta prova mede, com o `ground/api.py` de verdade (servidor + banco novos, o mesmo harness dos
outros testes) e com a funcao do `admin/admin.js` rodada no `node`:

  A) a fonte unica: `teto_da_camera` le o `teto_s` publicado para AQUELA camera;
  B) o ADMIN MANDA: o teto de 900 s vence o cadastro do cliente (1800 s), mesmo com o cliente pedindo
     1800 no corpo do pedido;
  C) sem teto publicado para a camera, a sessao fica SEM LIMITE (rodada 042);
  D) a saude do bordo passa o `bytes` da gravacao (o insumo do GB);
  E) a tela do admin escreve a gravacao em GB e a fracao da cota (a funcao de verdade, no node);
  F) HTTP: a sessao que o cliente abre termina em 900 s e o cronometro da tela dele abre em 15:00.

Uso: python tests/test-o-uso-da-gravacao-e-o-teto-do-cliente.py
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
CAM = "cam-radar-041"
EMB = "emb-041"
USUARIO = "u-041"
SENHA = "senha-de-teste-041"
# o retrato do bordo medido na VPS (09/12/2026): gravacao 11,6 GiB, cota 50 GB, disco C: 66,2% usado
RETRATO = {"discos": [{"nome": "hd do radar", "caminho": "C:/", "total_gb": 254.0, "livre_gb": 85.9,
                       "usado_pct": 66.2, "bytes": 12456811677, "blocos": 33, "cota_gb": 50,
                       "origem_da_escolha": "admin", "gravando": False}],
           "ffmpeg": {"presente": True, "versao": "6.1"}, "dispositivos_video": {"total": 4},
           "varredura": {"ok": True, "total": 4}}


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
            # so' o par `sessao=TOKEN` volta como Cookie (HttpOnly/SameSite/Path sao do browser)
            bruto = (r.headers.get("Set-Cookie", "") or "").split(";")[0].strip()
            return r.status, json.loads(r.read() or b"{}"), bruto
    except urllib.error.HTTPError as e:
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
    raise SystemExit("o servidor do bordo nao subiu para o teste")


def semear(banco: Path) -> None:
    import hashlib
    import secrets as _secrets
    con = sqlite3.connect(str(banco))
    try:
        salt = _secrets.token_hex(16)
        senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 10000).hex()
        con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('cli-041','Empresa 041')")
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) "
                    "VALUES (?,'cli-041','Embarcacao 041','','em operacao')", (EMB,))
        con.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,ativo,alvo,tipo) "
                    "VALUES (?,'emb-041','Radar de oleo','fluxo-041','1','','radar')", (CAM,))
        con.execute("INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,"
                    "interacoes,ativo) VALUES (?,'cliente041@teste','Cliente 041','cliente','cli-041',"
                    "?,?,10000,1)", (USUARIO, senha, salt))
        # O TETO DO ADMIN: 900 s (15 min) publicados para ESTA CAMERA (rodada 042) — a fonte unica.
        con.execute("INSERT OR REPLACE INTO config_bordo (embarcacao_id,camera_id,chave,valor,versao,"
                    "origem,atualizado_em) VALUES (?,?,'teto_s','900',1,'admin@lecsor.com.br',"
                    "'2026-12-09T12:00:00')", (EMB, CAM))
        # O CADASTRO ORFAO DO CLIENTE: 1800 s (30 min) — o que o defeito lia.
        con.execute("INSERT OR REPLACE INTO configs_do_cliente (usuario_id,tempo_maximo_s,atualizado_em) "
                    "VALUES (?,1800,'2026-12-01T10:00:00')", (USUARIO,))
        con.execute("INSERT OR REPLACE INTO saude_bordo (embarcacao_id,recebido_em,maquina,versao_app,"
                    "estado,retrato) VALUES (?,'2026-12-09T12:00:00','pc-041','0.66.0','ok',?)",
                    (EMB, json.dumps(RETRATO)))
        con.commit()
    finally:
        con.close()


def funcao_do_js(fonte: str, nome: str) -> str:
    """Corta a funcao `nome` do admin.js contando as chaves (o arquivo nao tem chave solta no meio)."""
    i = fonte.index("function " + nome + "(")
    j = fonte.index("{", i)
    nivel = 0
    for k in range(j, len(fonte)):
        if fonte[k] == "{":
            nivel += 1
        elif fonte[k] == "}":
            nivel -= 1
            if nivel == 0:
                return fonte[i:k + 1]
    raise SystemExit("nao achei o fim da funcao " + nome)


def principal() -> int:
    print("O uso da gravacao em GB e o teto do admin no cronometro do cliente (rodada 041)")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        pasta = Path(tmp)
        env = dict(os.environ)
        env["LECSOR_BANCO"] = str(pasta / "pipeline.db")
        env["LECSOR_SEM_AMBIENTE"] = "1"
        # SEM lado terra: esta instalacao SERVE as rotas de terra (senao `/api/transmissao` seria
        # encaminhada e a prova mediria o encaminhador, nao o tempo da sessao)
        env.pop("LECSOR_LADO_TERRA_API", None)
        env.pop("SUPABASE_URL", None)                            # o login cai no hash local
        env.pop("LECSOR_SUPABASE_URL", None)

        proc, porta = subir(env)          # o servidor cria o ESQUEMA do banco novo
        base = f"http://127.0.0.1:{porta}"
        try:
            semear(Path(env["LECSOR_BANCO"]))

            # ---- A) a fonte unica le o `teto_s` publicado para AQUELA camera
            for k, v in env.items():
                os.environ[k] = v
            sys.path.insert(0, str(RAIZ / "ground"))
            import api                                             # noqa: PLC0415
            print("\nA) `teto_da_camera` le o `teto_s` publicado para aquela camera")
            checar(api.teto_da_camera(EMB, CAM) == 900, "o teto DESTA camera e' 900 s (o que o admin escolheu)")
            checar(api.teto_da_camera(EMB, "cam-que-nao-existe") == 0,
                   "outra camera (nunca publicada) fica SEM TETO (0) — nada e' herdado da embarcacao")
            checar(api.teto_da_camera("emb-que-nao-existe", CAM) == 0, "sem publicacao, o teto e' 0 (nada inventado)")

            # ---- B) o ADMIN manda: o teto vence o cadastro do cliente
            print("\nB) o teto do ADMIN vence o cadastro do cliente (900 x 1800)")
            checar(api.duracao_da_transmissao(EMB, CAM, USUARIO, None) == (900, False),
                   "sem pedido no corpo, a sessao dura 900 s (o admin), nao os 1800 do cadastro")
            checar(api.duracao_da_transmissao(EMB, CAM, USUARIO, 1800) == (900, True),
                   "mesmo o cliente pedindo 1800, a sessao dura 900 s")
            checar(api.duracao_da_transmissao(EMB, CAM, USUARIO, 300) == (900, False),
                   "pedido MENOR que o teto tambem sobe para o teto do admin (quem define e' ele)")

            # ---- C) sem teto publicado para a camera, a sessao fica SEM LIMITE (rodada 042)
            print("\nC) sem teto publicado para a camera, a sessao fica SEM LIMITE (rodada 042)")
            con = sqlite3.connect(env["LECSOR_BANCO"])
            try:
                con.execute("DELETE FROM config_bordo WHERE embarcacao_id=? AND chave='teto_s'", (EMB,))
                con.commit()
            finally:
                con.close()
            checar(api.duracao_da_transmissao(EMB, CAM, USUARIO, 1800) == (0, False),
                   "sem teto publicado, a sessao e' ILIMITADA (0 = sem limite, nao o pedido do cliente)")
            checar(api.duracao_da_transmissao(EMB, CAM, USUARIO, 700) == (None, False),
                   "pedido fora da lista do produto e' recusado (None = a borda responde 422)")
            con = sqlite3.connect(env["LECSOR_BANCO"])
            try:
                con.execute("INSERT OR REPLACE INTO config_bordo (embarcacao_id,camera_id,chave,valor,"
                            "versao,origem,atualizado_em) VALUES (?,?,'teto_s','900',2,'admin',"
                            "'2026-12-09T12:05:00')", (EMB, CAM))
                con.commit()
            finally:
                con.close()

            # ---- D) a saude do bordo entrega o `bytes` da gravacao (o insumo do GB)
            print("\nD) a saude do bordo leva o `bytes` da gravacao (o insumo do GB)")
            s = api._saude_resumida(EMB)
            checar(s.get("hd_radar_bytes") == 12456811677, "o `bytes` da PASTA da gravacao chega a tela")
            checar(s.get("hd_escolha_cota_gb") == 50, "a cota escolhida (50 GB) chega a tela")

            # ---- E) a tela do admin escreve a gravacao em GB (a funcao de verdade, no node)
            print("\nE) a tela do admin escreve a gravacao em GB e a fracao da cota")
            node = shutil.which("node")
            checar(node is not None, "o `node` existe para rodar a funcao do admin.js")
            if node:
                fonte = (RAIZ / "admin" / "admin.js").read_text(encoding="utf-8")
                prog = (funcao_do_js(fonte, "textoDaGravacao") + "\n"
                        + funcao_do_js(fonte, "tomDaGravacao") + "\n"
                        + "console.log(textoDaGravacao(" + json.dumps({"hd_radar_bytes": 12456811677,
                                                                       "hd_escolha_cota_gb": 50}) + "));\n"
                        + "console.log(tomDaGravacao(" + json.dumps({"hd_radar_bytes": 12456811677,
                                                                     "hd_escolha_cota_gb": 50}) + "));\n"
                        + "console.log(textoDaGravacao({}));\n")
                r = subprocess.run([node, "-e", prog], capture_output=True, text=True, timeout=30)
                saida = [x.strip() for x in (r.stdout or "").splitlines() if x.strip()]
                checar(saida[:1] == ["gravação 11,6 GB de 50 GB (23%)"],
                       f"o selo diz o GB e a fracao: {saida[:1]} (antes era so' o % do disco inteiro)")
                checar(saida[1:2] == ["neutro"], "com 23% da cota, o tom e' neutro")
                checar(saida[2:3] == ["gravação sem medida"], "sem retrato, diz que nao mediu (nao inventa)")

            # ---- F) HTTP: a sessao nascida em 900 s e o cronometro do cliente em 15:00
            print("\nF) HTTP: a sessao do cliente nasce com 900 s (o cronometro abre em 15:00)")
            cod, corpo, cookie = pedir(f"{base}/api/entrar", {"email": "cliente041@teste", "senha": SENHA})
            checar(cod == 200, f"o cliente entrou (HTTP {cod})")
            cod, t, _ = pedir(f"{base}/api/transmissao?embarcacao={EMB}", None, cookie)
            checar(cod == 200 and t.get("tempo_maximo_s") == 0,
                   f"a tela do cliente recebe tempo_maximo_s=0/sem limite, o teto e' por camera "
                   f"(HTTP {cod}, veio {t.get('tempo_maximo_s')})")
            cod, r, _ = pedir(f"{base}/api/transmissao/iniciar",
                              {"camera_id": CAM, "segundos_max": 1800}, cookie)
            sessao = (r or {}).get("transmissao") or {}
            checar(cod == 201 and sessao.get("segundos_max") == 900,
                   f"a sessao nasceu com segundos_max=900 (o teto DESTA camera, HTTP {cod}, "
                   f"veio {sessao.get('segundos_max')}, {r})")
            resta = sessao.get("segundos_restantes")
            checar(isinstance(resta, int) and 880 <= resta <= 900,
                   f"o cronometro abre em ~15:00 ({resta} s restantes)")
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
    print("RESULTADO: tudo passou — o admin ve a gravacao em GB e a fracao da cota, e o tempo da "
          "transmissao e' o `teto_s` publicado para a embarcacao (15 min), nao o cadastro do cliente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
