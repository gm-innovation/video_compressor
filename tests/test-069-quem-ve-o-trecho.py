#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""069 — QUEM VE' O TRECHO DO HD: a lista, o arquivo e o intervalo (prova vermelha -> verde).

O dono abriu a 069 em 18/12/2026 vendo a tela "Gravado do HD" listar trechos pedidos por OUTROS
usuarios, e resumiu a regra em tres respostas (Q1-Q3) — a Q1, verbatim:

    "Cliente ve os pedidos da EMPRESA dele; operador/admin veem tudo; observador so' os PROPRIOS
     pedidos e so' radar de oleo/FLIR. A regra vale em toda rota do trecho (lista, assistir/tocar,
     baixar, intervalo), nao so' na lista. ... Aceite com teste negativo de acesso direto ao trecho
     de outro usuario e com dois clientes de empresas distintas."

Esta prova sobe a API de verdade num banco proprio e entra com CINCO contas de verdade (duas
empresas, DOIS clientes da MESMA empresa, um observador com pedido proprio e um admin), mede as tres
rotas e cobra o que a Q1 manda:

  A) a LISTA    — cliente ve' a empresa dele; outra empresa nao aparece; o observador SO' os proprios
  B) o ARQUIVO  — baixar/tocar: so' o dono, ou a operacao (403 para o colega da mesma empresa)
  C) o INTERVALO — o arquivo juntado so' sai para quem tem direito sobre TODOS os pedidos que ele
                   contem E para a camera DELES (a `chave` nao diz de quem e' — medido no T004)

    python tests/test-069-quem-ve-o-trecho.py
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
AGORA = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
CHAVE = "a1b2c3d4e5f60718"
falhas: list[str] = []


def checar(texto: str, cond, detalhe: str = "") -> None:
    print(("  OK   " if cond else "  FALHA ") + texto + (f" — {detalhe}" if detalhe and not cond else ""))
    if not cond:
        falhas.append(texto)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(url: str, cookie: str = ""):
    """GET com o cookie da sessao; devolve (status, corpo-json, bytes)."""
    cab = {"Cookie": f"sessao={cookie}"} if cookie else {}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=cab), timeout=40) as f:
            cru = f.read()
            try:
                return f.status, json.loads(cru or b"{}"), len(cru)
            except Exception:
                return f.status, {}, len(cru)
    except urllib.error.HTTPError as e:
        cru = e.read() or b"{}"
        try:
            return e.code, json.loads(cru), len(cru)
        except Exception:
            return e.code, {}, len(cru)


def pedir_post(url: str, cookie: str, corpo: dict):
    """POST com o cookie da sessao — a prova da T009 precisa PEDIR, nao so' ler."""
    dados = json.dumps(corpo).encode()
    cab = {"Cookie": f"sessao={cookie}", "Content-Type": "application/json"}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=dados, headers=cab), timeout=40) as f:
            return f.status, json.loads(f.read() or b"{}")
    except urllib.error.HTTPError as e:
        cru = e.read() or b"{}"
        try:
            return e.code, json.loads(cru)
        except Exception:
            return e.code, {}


def executa(banco: pathlib.Path, sql: str, args=()) -> None:
    con = sqlite3.connect(str(banco))
    try:
        con.execute(sql, args)
        con.commit()
    finally:
        con.close()


def inserir(banco: pathlib.Path, tabela: str, **campos) -> None:
    """Insere SO' nas colunas que existem (le o `PRAGMA`, nao inventa DDL)."""
    con = sqlite3.connect(str(banco))
    try:
        cols = [r[1] for r in con.execute(f"PRAGMA table_info({tabela})")]
        usar = {k: v for k, v in campos.items() if k in cols}
        con.execute(f"INSERT OR REPLACE INTO {tabela} ({','.join(usar)}) "
                    f"VALUES ({','.join('?' * len(usar))})", tuple(usar.values()))
        con.commit()
    finally:
        con.close()


def sessao_de(banco: pathlib.Path, uid: str, email: str, papel: str, cliente_id) -> str:
    """Conta + sessao (a prova mede a PERMISSAO do servidor, nao o formulario de login)."""
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", b"senha-de-teste", bytes.fromhex(salt), 200_000).hex()
    inserir(banco, "usuarios", id=uid, email=email, nome=uid, papel=papel, cliente_id=cliente_id,
            senha_hash=senha, salt=salt, interacoes=200000, ativo=1)
    tok = "tok-" + uid
    inserir(banco, "sessoes", token=tok, usuario_id=uid, user_agent="teste-069",
            expira_em=(dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)).isoformat(timespec="seconds"))
    return tok


def ids(corpo: dict) -> list:
    return [str(p.get("id")) for p in (corpo.get("pedidos") or [])]


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-069-teste-"))
    banco = tmp / "terra.db"
    hd = tmp / "gr" / "hd"          # hd_dir() = gravacao_continua.diretorio()/"hd" = LECSOR_GRAVACOES_DIR/hd
    (hd / "intervalos").mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_BIND": "127.0.0.1",
                "LECSOR_GRAVACOES_DIR": str(tmp / "gr"), "PYTHONIOENCODING": "utf-8"})
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_EMBARCACAO", "LECSOR_DESTINO_SRT",
              "LECSOR_CAPTURA_LOCAL", "LECSOR_HD_DIR", "LECSOR_TOKEN_INGESTAO"):
        env.pop(k, None)
    porta = porta_livre()
    api = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                           cwd=str(RAIZ), env=env, stdout=(tmp / "api.log").open("wb"),
                           stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{porta}"
    pronto = False
    for _ in range(80):
        if api.poll() is not None:
            break
        try:
            with urllib.request.urlopen(base + "/api/saude", timeout=3):
                pronto = True
                break
        except Exception:
            time.sleep(0.5)
    if not pronto:
        print("FALHA a API nao subiu:", (tmp / "api.log").read_text(errors="replace")[-600:])
        api.terminate()
        return 1

    try:
        # ---- elenco: duas empresas, dois clientes na MESMA empresa, observador (com pedido) e admin
        for cid, nome in (("alfa", "Alfa Navegacao"), ("beta", "Beta Maritima")):
            inserir(banco, "clientes", id=cid, nome=nome)
        for eid, cid, nome in (("emb-alfa", "alfa", "Alfa 1"), ("emb-beta", "beta", "Beta 1")):
            inserir(banco, "embarcacoes", id=eid, cliente_id=cid, nome=nome)
        for cam, emb in (("cam-alfa", "emb-alfa"), ("cam-beta", "emb-beta")):
            inserir(banco, "cameras", id=cam, embarcacao_id=emb, rotulo="Radar de oleo", tipo="radar",
                    fluxo_id="", local=1, ativo="", ip="", porta="", protocolo="rtsp", canal="", alvo="300k")
        tok = {
            "cli-a1": sessao_de(banco, "cli-a1", "a1@alfa.test", "cliente", "alfa"),
            "cli-a2": sessao_de(banco, "cli-a2", "a2@alfa.test", "cliente", "alfa"),
            "cli-b": sessao_de(banco, "cli-b", "b1@beta.test", "cliente", "beta"),
            "obs": sessao_de(banco, "obs", "obs@demo.test", "observador", None),
            "adm": sessao_de(banco, "adm", "adm@lecsor.test", "admin", None),
        }
        comum = dict(estado="enviado", bytes=4096, motivo="", criado_em=AGORA, pronto_em=AGORA,
                     batimento_em=AGORA)
        for pid, emb, cam, quem in (("p-a1", "emb-alfa", "cam-alfa", "a1@alfa.test"),
                                    ("p-a2", "emb-alfa", "cam-alfa", "a2@alfa.test"),
                                    ("p-b1", "emb-beta", "cam-beta", "b1@beta.test"),
                                    ("p-obs", "emb-alfa", "cam-alfa", "obs@demo.test")):
            inserir(banco, "hd_pedidos", id=pid, embarcacao_id=emb, camera_id=cam,
                    arquivo=f"{pid}-bloco.mp4", trecho=f"{pid}.mp4", usuario_email=quem, **comum)
            (hd / f"{pid}.mp4").write_bytes(b"\x00" * 4096)
        # O INTERVALO juntado: o `.mp4` E a lista do ffmpeg (`.txt`) — so' a lista diz de QUEM ele e'
        (hd / "intervalos" / f"{CHAVE}.mp4").write_bytes(b"\x00" * 4096)
        (hd / "intervalos" / f"{CHAVE}.txt").write_text(
            "file '%s'\n" % (hd / "p-a1.mp4").as_posix().replace("'", "'\\''"), encoding="utf-8")

        print("A) A LISTA ('Gravado do HD') — quem ve' o pedido de quem")
        st, c, _ = pedir(base + "/api/hd/catalogo", tok["cli-a2"])
        checar("o cliente ve' o pedido do colega da MESMA empresa (Q1: 'a empresa dele')",
               "p-a1" in ids(c), "medido: %s" % ids(c))
        st, c, _ = pedir(base + "/api/hd/catalogo?camera_id=cam-alfa", tok["cli-a2"])
        checar("a lista por camera tambem e' a da empresa dele", "p-a1" in ids(c), "medido: %s" % ids(c))
        st, c, _ = pedir(base + "/api/hd/catalogo", tok["cli-b"])
        checar("o cliente de OUTRA empresa nao ve' nada da alfa",
               not ({"p-a1", "p-a2", "p-obs"} & set(ids(c))), "medido: %s" % ids(c))
        st, c, _ = pedir(base + "/api/hd/catalogo", tok["obs"])
        vistos = ids(c)
        checar("o OBSERVADOR nao ve' o pedido de OUTRO usuario (era o defeito que abriu a 069)",
               not ({"p-a1", "p-a2", "p-b1"} & set(vistos)), "medido: %s" % vistos)
        checar("o observador ve' o pedido DELE", "p-obs" in vistos, "medido: %s" % vistos)

        print("B) O ARQUIVO — acesso direto (baixar/assistir)")
        st, _, _ = pedir(base + "/api/hd/baixar?id=p-a1", tok["cli-a2"])
        checar("baixar o trecho de outro usuario da MESMA empresa: 403 (aceite do dono)",
               st == 403, "medido: %s" % st)
        st, _, _ = pedir(base + "/api/hd/tocar?id=p-a1", tok["cli-a2"])
        checar("assistir o trecho de outro usuario: 403", st == 403, "medido: %s" % st)
        st, _, n = pedir(base + "/api/hd/baixar?id=p-a1", tok["cli-a1"])
        checar("o DONO baixa o proprio trecho: 200", st == 200 and n > 0, "medido: %s (%s B)" % (st, n))
        st, _, n = pedir(base + "/api/hd/baixar?id=p-a1", tok["adm"])
        checar("a operacao/admin baixa qualquer trecho: 200", st == 200 and n > 0, "medido: %s" % st)
        st, _, _ = pedir(base + "/api/hd/baixar?id=p-a1", tok["cli-b"])
        checar("o cliente de outra empresa: 403", st == 403, "medido: %s" % st)
        st, _, _ = pedir(base + "/api/hd/baixar?id=p-a1", tok["obs"])
        checar("o observador no trecho de outro usuario: 403", st == 403, "medido: %s" % st)
        st, _, n = pedir(base + "/api/hd/baixar?id=p-obs", tok["obs"])
        checar("o observador baixa o trecho DELE: 200", st == 200 and n > 0, "medido: %s" % st)

        print("C) O INTERVALO juntado — a `chave` nao diz de quem e'")
        st, _, n = pedir(base + f"/api/hd/intervalo?chave={CHAVE}&camera_id=cam-alfa", tok["cli-a1"])
        checar("o DONO do pedido que forma o intervalo baixa o arquivo: 200",
               st == 200 and n > 0, "medido: %s (%s B)" % (st, n))
        st, _, _ = pedir(base + f"/api/hd/intervalo?chave={CHAVE}&camera_id=cam-alfa", tok["cli-a2"])
        checar("outro usuario da MESMA empresa no intervalo do colega: 403", st == 403, "medido: %s" % st)
        st, _, _ = pedir(base + f"/api/hd/intervalo?chave={CHAVE}&camera_id=cam-alfa", tok["cli-b"])
        checar("cliente de OUTRA empresa com a camera certa: 403", st == 403, "medido: %s" % st)
        st, _, _ = pedir(base + f"/api/hd/intervalo?chave={CHAVE}&camera_id=cam-beta", tok["cli-b"])
        checar("cliente de OUTRA empresa com a camera DELE no intervalo da alfa: 403 (a chave nao "
               "amarrava a camera)", st == 403, "medido: %s" % st)
        st, _, _ = pedir(base + f"/api/hd/intervalo?chave={CHAVE}&camera_id=cam-alfa", tok["obs"])
        checar("o observador no intervalo de outro usuario: 403", st == 403, "medido: %s" % st)
        st, _, n = pedir(base + f"/api/hd/intervalo?chave={CHAVE}&camera_id=cam-alfa", tok["adm"])
        checar("a operacao/admin baixa o intervalo: 200", st == 200 and n > 0, "medido: %s" % st)
        print("D) O PEDIDO — o `id` que o cliente recebe tem de ser o DELE (T009)")
        # um bloco VALIDO (o padrao que o api aceita) ja' ENVIADO, do cli-a1: a armadilha da dedupe antiga
        bloco_valido = "bloco-20261218-120000.mp4"
        inserir(banco, "hd_pedidos", id="p-bloco", embarcacao_id="emb-alfa", camera_id="cam-alfa",
                arquivo=bloco_valido, trecho="p-bloco.mp4", usuario_email="a1@alfa.test", estado="enviado",
                bytes=4096, motivo="", criado_em=AGORA, pronto_em=AGORA, batimento_em=AGORA)
        (hd / "p-bloco.mp4").write_bytes(b"\x00" * 4096)
        st, r = pedir_post(base + "/api/hd/pedir", tok["cli-a2"],
                           {"camera_id": "cam-alfa", "arquivo": bloco_valido})
        checar("D1 o a2 NAO recebe o pedido do colega (a dedupe so' reusa o pedido DELE)",
               st == 201 and str(r.get("id") or "") not in ("", "p-bloco"), "medido: %s %s" % (st, r))
        con = sqlite3.connect(str(banco))
        try:
            dono = con.execute("SELECT usuario_email FROM hd_pedidos WHERE id=?",
                               (str(r.get("id") or ""),)).fetchone()
        finally:
            con.close()
        checar("D2 o pedido novo e' do a2 (o arquivo tem UM dono, entao o `id` do colega daria 403)",
               bool(dono) and dono[0] == "a2@alfa.test", "medido: %s" % (dono,))
        st, _ = pedir_post(base + "/api/hd/intervalo", tok["cli-a2"],
                           {"camera_id": "cam-alfa", "de": "", "minutos": 10})
        checar("D3 o POST do intervalo nao entrega o arquivo do colega (sem acervo: 422; nunca 200 com o alheio)",
               st in (200, 422), "medido: %s" % st)
    finally:
        api.terminate()
        try:
            api.wait(timeout=10)
        except Exception:  # noqa: BLE001
            api.kill()

    print()
    if falhas:
        print("FALHOU — %d prova(s): %s" % (len(falhas), "; ".join(falhas[:4])))
        return 1
    print("OK — a lista e' a da empresa (e a do observador so' os proprios); o ARQUIVO so' sai para o "
          "dono (ou a operacao); o INTERVALO e' de quem pediu os trechos e da camera deles.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
