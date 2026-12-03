#!/usr/bin/env python3
"""A BANDA E O "NINGUEM ACOMPANHANDO" DO HD (feature 018 / rodada 0.51.0).

O dono, 03/12/2026, sobre a 0.50.0 no ar:

    "quando estou vendo as gravacoes do HD nao estou tendo a medicao da banda utilizada e tambem nao
     esta' seguindo as regras de parar a transmissao quando nao tiver ninguem acompanhando, da mesma
     forma que as cameras ao vivo"

Aqui roda o lado terra de VERDADE (ground/api.py como processo, banco e HD proprios) e o CLIENTE de
verdade (HTTP com sessao), medindo o que a tela ve e o que o BORDO recebe:

  1) o pedido do trecho NASCE com o batimento do cliente (`batimento_em` = `criado_em`);
  2) o "estou aqui" da tela de Gravacoes RENOVA o batimento (`POST /api/hd/pedido/<id>/batimento`);
  3) o pedido com batimento VELHO e' CANCELADO pelo vigia do lado terra (a regra do ao vivo);
  4) e o CANCELADO sai da FLAG que o bordo consulta — e' assim que o bordo para de enviar sozinho;
  5) a BANDA medida aparece no catalogo (`kbps_medio` = bytes x 8 / segundos; `bytes_chegados`);
  6) o AO VIVO nao mudou: a transmissao sem batimento continua sendo encerrada pela mesma janela.

Sem medida, a jornada e' "NAO MEDIDA" — nunca "OK". Toda checagem imprime o estado lido.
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
TOKEN = "token-de-teste-da-018"
EMB = "bancada"
BLOCO = "bloco-20261203-120000.mp4"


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
            return f.status, (texto if bruto else json.loads(texto or b"{}"))
    except urllib.error.HTTPError as e:
        texto = e.read()
        return e.code, (texto if bruto else json.loads(texto or b"{}"))


def sobe(marca: str, banco: pathlib.Path, grod: pathlib.Path, porta: int):
    env = dict(os.environ)
    env["LECSOR_BANCO"] = str(banco)
    env["LECSOR_GRAVACOES_DIR"] = str(grod)          # e' dai' que sai `hd_dir()` = <gravacoes>/hd
    env["LECSOR_HD_DIR"] = str(grod / "acervo")      # o acervo do bordo, fora do repositorio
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


def linha(banco, sql, args=()):
    con = sqlite3.connect(banco)
    con.row_factory = sqlite3.Row
    r = con.execute(sql, args).fetchone()
    con.close()
    return dict(r) if r else None


def executar(banco, sql, args=()):
    con = sqlite3.connect(banco)
    con.execute(sql, args)
    con.commit()
    con.close()


def tem_coluna(banco, tabela, coluna) -> bool:
    con = sqlite3.connect(banco)
    cols = {r[1] for r in con.execute(f"PRAGMA table_info({tabela})")}
    con.close()
    return coluna in cols


def batimento(banco, pid) -> str:
    """O batimento do pedido — vazio no codigo ANTIGO (a coluna ainda nao existe: e' isso que se mede)."""
    if not tem_coluna(banco, "hd_pedidos", "batimento_em"):
        return ""
    return (linha(banco, "SELECT batimento_em FROM hd_pedidos WHERE id=?", (pid,)) or {}).get("batimento_em") or ""


def envelhecer_batimento(banco, pid, segundos) -> bool:
    if not tem_coluna(banco, "hd_pedidos", "batimento_em"):
        return False
    quando = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=segundos)).isoformat(timespec="seconds")
    executar(banco, "UPDATE hd_pedidos SET batimento_em=? WHERE id=?", (quando, pid))
    return True


def pedido_do_catalogo(base, tok, cam_id, pid):
    s, j = pedir("GET", base + f"/api/hd/catalogo?camera_id={cam_id}", token_sessao=tok)
    if s != 200:
        return None
    return next((p for p in (j.get("pedidos") or []) if p.get("id") == pid), None)


def ate(cond, segundos=25):
    """Espera a condicao virar verdadeira (o vigia do lado terra roda a cada 5 s)."""
    limite = time.time() + segundos
    while time.time() < limite:
        if cond():
            return True
        time.sleep(1)
    return False


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-018-"))
    banco = tmp / "terra.db"
    grod = tmp / "grav"
    (grod / "hd").mkdir(parents=True, exist_ok=True)
    porta = porta_livre()
    api = log = None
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

        # ---------------------------------------------------------------- 1) o pedido NASCE com batimento
        s, j = pedir("POST", base + "/api/hd/pedir", {"camera_id": "cam-01", "arquivo": BLOCO}, token_sessao=tok)
        pid = j.get("id", "")
        exigir(s == 201 and bool(pid), f"o cliente pediu o trecho do HD ({s} {j.get('erro')})")
        p = linha(banco, "SELECT estado, criado_em FROM hd_pedidos WHERE id=?", (pid,))
        b = batimento(banco, pid)
        exigir(p and p["estado"] == "pedido", f"o pedido ficou em `pedido` ({p})")
        exigir(bool(b) and b == (p or {}).get("criado_em"),
               f"o pedido NASCE com o batimento do cliente (batimento={b!r})")

        # o bordo JA' e' mandado buscar este trecho (a flag e' o canal do bordo)
        s, flag = pedir("GET", base + f"/api/estado-desejado?embarcacao_id={EMB}", token_bordo=TOKEN)
        ids = [x.get("id") for x in (flag.get("pedidos") or [])]
        exigir(s == 200 and pid in ids, f"a flag do bordo leva o pedido enquanto ninguem cancelou ({ids})")

        # ---------------------------------------------------------------- 2) o "estou aqui" RENOVA
        envelhecer_batimento(banco, pid, 40)
        antes = batimento(banco, pid)
        s, j = pedir("POST", base + f"/api/hd/pedido/{pid}/batimento", {}, token_sessao=tok)
        depois = batimento(banco, pid)
        exigir(s == 200 and j.get("ok"), f"a tela de Gravacoes bate ponto no pedido ({s} {j})")
        exigir(bool(depois) and depois > antes, f"o batimento avancou ({antes} -> {depois})")

        # ninguem mais que o dono bate ponto nesse pedido
        con = sqlite3.connect(banco)
        s2 = sessao_de(con, "cli2", "outro@pipeline.test")
        con.commit()
        con.close()
        s, j = pedir("POST", base + f"/api/hd/pedido/{pid}/batimento", {}, token_sessao=s2)
        exigir(s == 403, f"pedido de outro cliente nao aceita o batimento de quem nao e' dono ({s})")

        # ---------------------------------------------------------------- 3) batimento velho -> CANCELADO
        parcial_do_pid = grod / "hd" / f"{pid}-{BLOCO}"
        parcial_do_pid.write_bytes(b"\x00" * 200_000)   # ja' tinha chegado um pedaco a terra
        envelhecer_batimento(banco, pid, 180)
        # A leitura da tela de Gravacoes ja' fecha o pedido sem batimento (o "chegando..." nao fica de pe
        # sem ninguem olhando) — e o vigia do lado terra faz o mesmo sozinho, na janela dele.
        p = pedido_do_catalogo(base, tok, "cam-01", pid)
        exigir(p and p.get("estado") == "cancelado",
               f"sem ninguem acompanhando, o pedido e' CANCELADO (lido em {p.get('estado') if p else None})")
        p = linha(banco, "SELECT estado, motivo FROM hd_pedidos WHERE id=?", (pid,))
        exigir(p and p["estado"] == "cancelado", f"o banco confirma o cancelamento ({p['estado'] if p else None})")
        exigir(p and "Gravacoes" in (p["motivo"] or ""),
               f"o motivo diz que o cliente saiu da tela de Gravacoes ({p['motivo'] if p else None})")
        exigir(not parcial_do_pid.exists(),
               "o parcial que ja' tinha chegado a terra SAI no encerramento (regra do dono, D-1)")

        # ---------------------------------------------------------------- 4) o CANCELADO sai da flag
        s, flag = pedir("GET", base + f"/api/estado-desejado?embarcacao_id={EMB}", token_bordo=TOKEN)
        ids = [x.get("id") for x in (flag.get("pedidos") or [])]
        exigir(pid not in ids, f"o bordo NAO e' mais mandado buscar o trecho cancelado ({ids})")

        # ---------------------------------------------------------------- 5) a BANDA medida do trecho
        # um pedido vivo, com o parcial em terra tocando: a banda sai dos BYTES QUE CHEGARAM.
        s, j = pedir("POST", base + "/api/hd/pedir", {"camera_id": "cam-01", "arquivo": "bloco-20261203-130000.mp4"},
                     token_sessao=tok)
        pid2 = j.get("id", "")
        exigir(s == 201 and bool(pid2), f"o cliente pediu um segundo trecho ({s} {j.get('erro')})")
        segundos = 30
        executar(banco, "UPDATE hd_pedidos SET criado_em=? WHERE id=?",
                 ((dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=segundos)).isoformat(timespec="seconds"),
                  pid2))
        parcial = grod / "hd" / f"{pid2}-bloco-20261203-130000.mp4"
        parcial.write_bytes(b"\x00" * 1_500_000)     # 1,5 MB recebidos em 30 s
        p = pedido_do_catalogo(base, tok, "cam-01", pid2)
        esperado = round(1_500_000 * 8 / segundos / 1000)
        exigir(p and p.get("bytes_chegados") == 1_500_000,
               f"o catalogo diz quantos bytes do trecho ja' estao em terra ({p.get('bytes_chegados') if p else None})")
        exigir(p and p.get("kbps_medio") == esperado,
               f"a BANDA medida bate com a conta (bytes x 8 / segundos): {p.get('kbps_medio') if p else None} "
               f"kbps (esperado {esperado})")
        exigir(p and "kbps_agora" in p, "o catalogo leva o kbps da janela (a tela mostra o numero subindo)")

        # ---------------------------------------------------------------- 6) o AO VIVO nao mudou
        s, j = pedir("POST", base + "/api/transmissao/iniciar", {"camera_id": "cam-01", "segundos_max": 900},
                     token_sessao=tok)
        tid = (j.get("transmissao") or {}).get("id", "")
        exigir(s == 201 and bool(tid), f"o cliente abriu a transmissao ao vivo ({s} {j.get('erro')})")
        con = sqlite3.connect(banco)
        con.execute("UPDATE transmissoes SET batimento_em=? WHERE id=?",
                    ((dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=180)).isoformat(timespec="seconds"), tid))
        con.commit()
        con.close()
        encerrou = ate(lambda: bool(linha(banco,
                       "SELECT 1 FROM transmissoes WHERE id=? AND estado NOT IN ('no_ar','pedida')", (tid,))))
        t = linha(banco, "SELECT estado, motivo FROM transmissoes WHERE id=?", (tid,))
        exigir(encerrou, f"o AO VIVO sem batimento continua sendo encerrado pela mesma janela ({t['estado'] if t else None})")
        exigir(t and "tela ao vivo" in (t["motivo"] or ""),
               f"o motivo do ao vivo continua o dele ({t['motivo'] if t else None})")
    finally:
        if api:
            try:
                api.terminate()
                api.wait(timeout=15)
            except Exception:
                api.kill()
        if log:
            log.close()

    print()
    if falhas:
        print(f"FALHAS ({len(falhas)}):")
        for f in falhas:
            print(" -", f)
        return 1
    print("TUDO VERDE — o trecho do HD tem banda medida e a regra do \"ninguem acompanhando\" igual a do ao vivo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
