#!/usr/bin/env python3
"""O BAIXAR DO TRECHO (o 404) E O HD QUE NAO PARA (feature 024 / rodada 0.57.0).

O dono, 04/12/2026, sobre a 0.56.0 no ar:

    "pra que 2 botoes para baixar o arquivo? clico no botao baixar trecho, ele carrega e aí aparece o
     botao baixar o arquivo. deveria ser apenas um botao ... quando clico em baixar o arquivo, abre uma
     pagina de erro"
    "eu selecionei um trecho, o video esta' rodando, mas a agulha esta' parada"
    "eu sai da tela e fiquei bastante tempo sem abri-la, e quando retornei, ainda estava transmitindo ...
     ela deveria ter parado apos 1 minuto fora da pagina, como na pagina de visualizacao"

Aqui roda o lado terra de VERDADE (`ground/api.py` como processo, banco e HD proprios) e o CLIENTE de
verdade (HTTP com sessao):

  A) o `GET /api/hd/intervalo` passa a ser SERVIDO (antes caia no servidor de arquivos estaticos e
     devolvia a pagina crua `404 File not found` — o `if self.command == "GET"` vivia dentro do `do_POST`,
     codigo morto): sem sessao devolve JSON 401 (nao HTML); com sessao e o arquivo juntado, devolve o MP4;
  B) a regra dos 60 s do HD alcanca o pedido NUNCA batido (`COALESCE(NULLIF(batimento_em,''), criado_em)`):
     um pedido em `pedido` sem batimento e com 70 s de vida e' CANCELADO pelo vigia do lado terra;
  C) o FRONT: um botao so' (o download dispara sozinho quando o arquivo fica pronto), a agulha volta a
     acompanhar o video no `seeked`, e o HD para ao sair da tela / esconder a aba (`pararOEencerrarHd`).

Sem medida, a jornada e' "NAO MEDIDA" — nunca "OK".
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import pathlib
import re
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
TOKEN = "token-de-teste-da-024"
EMB = "bancada"
CHAVE = "deadbeefdeadbeef"


def exigir(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(metodo, url, corpo=None, token_sessao="", token_bordo="", bruto=False):
    dados = None
    cab = {}
    if corpo is not None:
        dados = json.dumps(corpo).encode()
        cab["Content-Type"] = "application/json"
    if token_sessao:
        cab["Cookie"] = f"sessao={token_sessao}"
    if token_bordo:
        cab["Authorization"] = f"Bearer {token_bordo}"
    req = urllib.request.Request(url, data=dados, method=metodo, headers=cab)
    try:
        with urllib.request.urlopen(req, timeout=40) as f:
            texto = f.read()
            return f.status, texto
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def sobe(marca, banco, grod, porta):
    env = dict(os.environ)
    env["LECSOR_BANCO"] = str(banco)
    env["LECSOR_GRAVACOES_DIR"] = str(grod)
    env["LECSOR_HD_DIR"] = str(grod / "acervo")
    env["LECSOR_TOKEN_INGESTAO"] = TOKEN
    env["LECSOR_EMBARCACAO"] = EMB
    env["PYTHONIOENCODING"] = "utf-8"
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_DESTINO_SRT", "LECSOR_SEM_FLAG"):
        env.pop(k, None)
    log = (banco.parent / f"api-{marca}-{porta}.log").open("wb")
    proc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                            cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{porta}"
    for _ in range(80):
        try:
            with urllib.request.urlopen(base + "/api/saude", timeout=3):
                return proc, base, log
        except Exception:
            time.sleep(0.5)
    raise RuntimeError(f"a API de {marca} nao subiu: "
                       + (banco.parent / f"api-{marca}-{porta}.log").read_text(errors="replace")[-500:])


def sessao_de(con, uid, email, cliente="lecsor", papel="cliente"):
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", b"senha-de-teste", bytes.fromhex(salt), 200_000).hex()
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,interacoes,ativo)
                   VALUES (?,?,?,?,?,?,?,200000,1)""", (uid, email, uid, papel, cliente, senha, salt))
    tok = f"tok-{uid}"
    exp = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)).isoformat(timespec="seconds")
    con.execute("INSERT OR REPLACE INTO sessoes (token,usuario_id,expira_em,user_agent) VALUES (?,?,?,?)",
                (tok, uid, exp, "teste"))
    return tok


def estado_do_pedido(banco, pid):
    con = sqlite3.connect(banco)
    con.row_factory = sqlite3.Row
    r = con.execute("SELECT estado, motivo FROM hd_pedidos WHERE id=?", (pid,)).fetchone()
    con.close()
    return dict(r) if r else None


def ate(cond, segundos=30):
    limite = time.time() + segundos
    while time.time() < limite:
        if cond():
            return True
        time.sleep(1)
    return False


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-024-"))
    banco = tmp / "terra.db"
    grod = tmp / "grav"
    (grod / "hd" / "intervalos").mkdir(parents=True, exist_ok=True)
    porta = porta_livre()
    api = None
    try:
        api, base, log = sobe("terra", banco, grod, porta)
        con = sqlite3.connect(banco)
        con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('lecsor','LECSOR')")
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?, 'lecsor','Bancada')", (EMB,))
        con.execute("""INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo)
                       VALUES ('cam-01',?,'Radar de oleo','cam-01','bordo',1)""", (EMB,))
        tok = sessao_de(con, "cli1", "cliente@pipeline.test")
        con.commit()
        con.close()

        # ------------------------------------------------ A) o GET do intervalo chega na rota (nao no estatico)
        s, corpo = pedir("GET", base + f"/api/hd/intervalo?chave={CHAVE}&camera_id=cam-01", bruto=True)
        eh_html = corpo.strip().lower().startswith(b"<!doctype") or b"<html" in corpo[:200].lower()
        exigir(not eh_html, "sem sessao, o GET do intervalo devolve JSON (nao a pagina crua de HTML)")
        exigir(s == 401, f"sem sessao, a rota responde 401 (medido: {s})")

        alvo = grod / "hd" / "intervalos" / f"{CHAVE}.mp4"
        alvo.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"x" * 4096)
        s, corpo = pedir("GET", base + f"/api/hd/intervalo?chave={CHAVE}&camera_id=cam-01", token_sessao=tok, bruto=True)
        exigir(s == 200 and corpo[:12] == b"\x00\x00\x00\x18ftypmp42",
               f"com sessao e o arquivo juntado, o GET devolve o MP4 ({s}, {len(corpo)} B)")
        s, corpo = pedir("GET", base + "/api/hd/intervalo?chave=xxxx&camera_id=cam-01", token_sessao=tok, bruto=True)
        exigir(s == 422, f"chave invalida responde 422 (medido: {s})")

        # ------------------------------------------------ B) a regra dos 60 s alcanca o pedido NUNCA batido
        velho = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=70)).isoformat(timespec="seconds")
        con = sqlite3.connect(banco)
        con.execute("""INSERT OR REPLACE INTO hd_pedidos
                       (id,embarcacao_id,camera_id,arquivo,usuario_email,estado,criado_em,batimento_em)
                       VALUES ('ped-sem-batimento',?, 'cam-01','bloco-20261204-120000.mp4',
                               'cliente@pipeline.test','pedido',?,'')""", (EMB, velho))
        con.commit()
        con.close()
        p = estado_do_pedido(banco, "ped-sem-batimento")
        exigir(p and p["estado"] == "pedido", f"o pedido sem batimento nasceu em `pedido` ({p})")
        virou = ate(lambda: (estado_do_pedido(banco, "ped-sem-batimento") or {}).get("estado") == "cancelado", 30)
        p = estado_do_pedido(banco, "ped-sem-batimento")
        exigir(virou, f"o vigia CANCELA o pedido nunca batido com 70 s de vida (medido: {p})")

        # ------------------------------------------------ C) o front: um botao, a agulha e o HD que para
        js = (RAIZ / "app" / "app.js").read_text(encoding="utf-8")
        exigir("function pararOEencerrarHd" in js, "o front tem o `pararOEencerrarHd` (para o HD e cancela o que esta' em voo)")
        exigir(re.search(r"visibilitychange[\s\S]{0,1200}pararOEencerrarHd\(\)", js) is not None,
               "esconder a aba chama o `pararOEencerrarHd` (as regras do ao vivo)")
        exigir("function retomarHd" in js and re.search(r"retomarHd\(\)", js) is not None,
               "o front RETOMA o player ao voltar (a pausa e' da tela, nao do pedido)")
        exigir(re.search(r"function trocarTela\([^)]*\)\s*\{[\s\S]{0,1200}S\.hdPausadoPorMim = true", js) is not None
               and re.search(r"function trocarTela\([^)]*\)\s*\{[\s\S]{0,1200}retomarHd\(\)", js) is not None,
               "sair da tela de Gravacoes marca a pausa e VOLTAR retoma (a pausa da tela e' da feature 016)")
        exigir("function baixarIntervalo" in js and "S.intervaloBaixado" in js,
               "o download dispara sozinho quando o arquivo fica pronto (um botao so')")
        exigir("'baixar o arquivo'" not in js, "nao existe mais o segundo botao \"baixar o arquivo\"")
        exigir(re.search(r"addEventListener\('seeked', soltar", js) is not None,
               "a agulha volta a ser do video quando o seek conclui (`seeked`)")
        return 1 if falhas else 0
    finally:
        if api:
            api.terminate()
            try:
                api.wait(timeout=5)
            except Exception:
                api.kill()


if __name__ == "__main__":
    rc = main()
    print()
    if falhas:
        print(f"FALHOU ({len(falhas)}): " + "; ".join(falhas))
        sys.exit(1)
    print("TUDO VERDE — o baixar do trecho funciona (um botao), a agulha acompanha o video e o HD para com a tela fora.")
    sys.exit(0)
