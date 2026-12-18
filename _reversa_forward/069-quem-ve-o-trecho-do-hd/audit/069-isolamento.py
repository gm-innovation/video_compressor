#!/usr/bin/env python3
"""069 - T004: o isolamento do trecho, MEDIDO com o codigo de HOJE (prova vermelha).

Sobe a API de verdade (ground/api.py) em loopback, com banco temporario, e usa SESSOES de verdade
(mesma tecnica dos e2e do repositorio, ex.: tests/e2e-dois-clientes-um-sai.py).

Elenco: duas empresas (alfa/beta), DOIS clientes da MESMA empresa, um observador (com pedido proprio)
e um admin. Tres trechos de clientes + um do observador, todos `estado='enviado'` e com arquivo em terra.

Regra do dono (Q1, verbatim): cliente ve os pedidos da EMPRESA dele; operador/admin veem tudo;
observador so' os PROPRIOS pedidos e so' radar de oleo/FLIR; a regra vale em TODA rota do trecho.

    python 069-isolamento.py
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

RAIZ = pathlib.Path("C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video")
AGORA = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
evid: list[str] = []
falhas: list[str] = []
conflitos: list[str] = []


def ev(t: str) -> None:
    print(t)
    evid.append(t)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(metodo: str, url: str, cookie: str = ""):
    cab = {"Cookie": f"sessao={cookie}"} if cookie else {}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method=metodo, headers=cab), timeout=40) as f:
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


def sobe_api(banco: pathlib.Path, porta: int, extra: dict):
    env = dict(os.environ)
    env["LECSOR_BANCO"] = str(banco)
    env["PYTHONIOENCODING"] = "utf-8"
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_EMBARCACAO", "LECSOR_DESTINO_SRT",
              "LECSOR_CAPTURA_LOCAL", "LECSOR_TOKEN_INGESTAO", "LECSOR_HD_DIR"):
        env.pop(k, None)
    env.update(extra)
    log = (banco.parent / f"api-{porta}.log").open("wb")
    proc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                            cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(90):
        if proc.poll() is not None:
            raise RuntimeError("a API saiu (%s): %s" % (proc.returncode,
                               (banco.parent / f"api-{porta}.log").read_text(errors="replace")[-800:]))
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/saude", timeout=3):
                return proc
        except Exception:
            time.sleep(0.5)
    raise RuntimeError("a API nao subiu: " +
                       (banco.parent / f"api-{porta}.log").read_text(errors="replace")[-800:])


def executa(banco: pathlib.Path, sql: str, args=()) -> None:
    con = sqlite3.connect(str(banco))
    try:
        con.execute(sql, args)
        con.commit()
    finally:
        con.close()


def colunas(banco: pathlib.Path, tabela: str) -> list:
    con = sqlite3.connect(str(banco))
    try:
        return [r[1] for r in con.execute(f"PRAGMA table_info({tabela})")]
    finally:
        con.close()


def inserir(banco: pathlib.Path, tabela: str, **campos) -> None:
    """Insere SO' nas colunas que existem (le o PRAGMA, nunca inventa DDL)."""
    cols = colunas(banco, tabela)
    usar = {k: v for k, v in campos.items() if k in cols}
    executa(banco, f"INSERT OR REPLACE INTO {tabela} ({','.join(usar)}) "
                   f"VALUES ({','.join('?' * len(usar))})", tuple(usar.values()))


def sessao_de(banco: pathlib.Path, uid: str, email: str, papel: str, cliente_id):
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", b"senha-de-teste", bytes.fromhex(salt), 200_000).hex()
    inserir(banco, "usuarios", id=uid, email=email, nome=uid, papel=papel, cliente_id=cliente_id,
            senha_hash=senha, salt=salt, interacoes=200000, ativo=1)
    tok = "tok-" + uid
    inserir(banco, "sessoes", token=tok, usuario_id=uid, user_agent="sonda-069",
            expira_em=(dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)).isoformat(timespec="seconds"))
    return tok


def ids(corpo: dict) -> list:
    return [str(p.get("id")) for p in (corpo.get("pedidos") or [])]


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-069-"))
    terra_db = tmp / "terra.db"
    hd = tmp / "gr" / "hd"            # hd_dir() = LECSOR_GRAVACOES_DIR/"hd"
    (hd / "intervalos").mkdir(parents=True, exist_ok=True)
    porta = porta_livre()
    CHAVE = "a1b2c3d4e5f60718"
    procs = []
    try:
        procs.append(sobe_api(terra_db, porta, {"LECSOR_BIND": "127.0.0.1", "LECSOR_HD_DIR": str(tmp),
                                                "LECSOR_GRAVACOES_DIR": str(tmp / "gr")}))
        base = f"http://127.0.0.1:{porta}"

        for cid, nome in (("alfa", "Alfa Navegacao"), ("beta", "Beta Maritima")):
            inserir(terra_db, "clientes", id=cid, nome=nome)
        for eid, cid, nome in (("emb-alfa", "alfa", "Alfa 1"), ("emb-beta", "beta", "Beta 1")):
            inserir(terra_db, "embarcacoes", id=eid, cliente_id=cid, nome=nome)
        for cam, emb in (("cam-alfa", "emb-alfa"), ("cam-beta", "emb-beta")):
            inserir(terra_db, "cameras", id=cam, embarcacao_id=emb, rotulo="Radar de oleo", tipo="radar",
                    fluxo_id="", local=1, ativo="", ip="", porta="", protocolo="rtsp", canal="", alvo="300k")
        tok = {
            "cli-a1": sessao_de(terra_db, "cli-a1", "a1@alfa.test", "cliente", "alfa"),
            "cli-a2": sessao_de(terra_db, "cli-a2", "a2@alfa.test", "cliente", "alfa"),
            "cli-b": sessao_de(terra_db, "cli-b", "b1@beta.test", "cliente", "beta"),
            "obs": sessao_de(terra_db, "obs", "obs@demo.test", "observador", None),
            "adm": sessao_de(terra_db, "adm", "adm@lecsor.test", "admin", None),
        }
        comum = dict(estado="enviado", bytes=1048576, motivo="", criado_em=AGORA, pronto_em=AGORA,
                     batimento_em=AGORA)
        for pid, emb, cam, quem in (("p-a1", "emb-alfa", "cam-alfa", "a1@alfa.test"),
                                    ("p-a2", "emb-alfa", "cam-alfa", "a2@alfa.test"),
                                    ("p-b1", "emb-beta", "cam-beta", "b1@beta.test"),
                                    ("p-obs", "emb-alfa", "cam-alfa", "obs@demo.test")):
            inserir(terra_db, "hd_pedidos", id=pid, embarcacao_id=emb, camera_id=cam,
                    arquivo=f"{pid}-bloco.mp4", trecho=f"{pid}.mp4", usuario_email=quem, **comum)
            (hd / f"{pid}.mp4").write_bytes(b"\x00" * 4096)
        (hd / "intervalos" / f"{CHAVE}.mp4").write_bytes(b"\x00" * 4096)

        ev("")
        ev("=" * 112)
        ev("069 T004 -- isolamento do trecho, medido no codigo de HOJE (%s)" % AGORA)
        ev("=" * 112)
        ev("elenco: cli-a1 e cli-a2 = cliente da MESMA empresa (alfa) | cli-b = cliente de beta")
        ev("        obs = observador (dono de p-obs) | adm = admin")
        ev("        cameras cam-alfa/cam-beta = tipo 'radar' (o tipo que o observador enxerga)")
        ev("Q1 (dono, verbatim): cliente ve os pedidos da EMPRESA dele; operador/admin veem tudo; observador")
        ev("                      so' os PROPRIOS e so' radar de oleo/FLIR; vale em TODA rota do trecho.")
        ev("")
        ev("%-9s %-52s %-27s %s" % ("usuario", "rota", "medido", "o que o Q1 exige"))

        def linha(quem, rota, medido, esperado, ok, conflito=False):
            marca = "" if ok else ("   <<< CONFLITO DE REGRA" if conflito else "   <<< FALHA DO Q1")
            ev("%-9s %-52s %-27s %s%s" % (quem, rota, medido, esperado, marca))
            if not ok:
                (conflitos if conflito else falhas).append(f"{quem} {rota}: medido {medido}; Q1 pede {esperado}")

        # A) a LISTA -- cliente ve a empresa dele (permitido) e o observador so' os proprios
        st, c, _ = pedir("GET", base + "/api/hd/catalogo", tok["cli-a2"])
        linha("cli-a2", "GET /api/hd/catalogo (lista)", f"{st}, pedidos={ids(c)}",
              "pode conter p-a1 (mesma empresa)", True)
        st, c, _ = pedir("GET", base + "/api/hd/catalogo?camera_id=cam-alfa", tok["cli-a2"])
        linha("cli-a2", "GET /api/hd/catalogo?camera_id=cam-alfa", f"{st}, pedidos={ids(c)}",
              "pode conter p-a1 (mesma empresa)", True)
        st, c, _ = pedir("GET", base + "/api/hd/catalogo", tok["cli-b"])
        vistos = ids(c)
        linha("cli-b", "GET /api/hd/catalogo (lista)", f"{st}, pedidos={vistos}",
              "NAO conter p-a1/p-a2 (outra empresa)", not ({"p-a1", "p-a2", "p-obs"} & set(vistos)))
        st, c, _ = pedir("GET", base + "/api/hd/catalogo", tok["obs"])
        vistos = ids(c)
        linha("obs", "GET /api/hd/catalogo (lista)", f"{st}, pedidos={vistos}",
              "SO' os proprios", not ({"p-a1", "p-a2", "p-b1"} & set(vistos)))
        linha("obs", "GET /api/hd/catalogo (lista)", f"{st}, pedidos={vistos}",
              "conter p-obs (o proprio)", "p-obs" in vistos)

        # B) os ARQUIVOS (acesso direto)
        st, _, _ = pedir("GET", base + "/api/hd/baixar?id=p-a1", tok["cli-a2"])
        linha("cli-a2", "GET /api/hd/baixar?id=p-a1", str(st), "403 (pedido de outro usuario)", st == 403)
        st, _, _ = pedir("GET", base + "/api/hd/tocar?id=p-a1", tok["cli-a2"])
        linha("cli-a2", "GET /api/hd/tocar?id=p-a1", str(st), "403", st == 403)
        st, _, n = pedir("GET", base + "/api/hd/baixar?id=p-a1", tok["cli-a1"])
        linha("cli-a1", "GET /api/hd/baixar?id=p-a1 (o dono)", f"{st}, {n} B", "200", st == 200)
        st, _, n = pedir("GET", base + "/api/hd/baixar?id=p-a1", tok["adm"])
        linha("adm", "GET /api/hd/baixar?id=p-a1", f"{st}, {n} B", "200 (admin ve tudo)", st == 200)
        st, _, _ = pedir("GET", base + "/api/hd/baixar?id=p-a1", tok["cli-b"])
        linha("cli-b", "GET /api/hd/baixar?id=p-a1 (outra empresa)", str(st), "403", st == 403)
        st, _, _ = pedir("GET", base + "/api/hd/baixar?id=p-a1", tok["obs"])
        linha("obs", "GET /api/hd/baixar?id=p-a1 (de outro usuario)", str(st), "403", st == 403)
        st, _, n = pedir("GET", base + "/api/hd/baixar?id=p-obs", tok["obs"])
        linha("obs", "GET /api/hd/baixar?id=p-obs (o proprio)", f"{st}, {n} B", "200", st == 200)

        # C) o INTERVALO juntado (o arquivo que a tela do cliente baixa)
        st, _, _ = pedir("GET", base + f"/api/hd/intervalo?chave={CHAVE}&camera_id=cam-alfa", tok["obs"])
        linha("obs", "GET /api/hd/intervalo?chave=...&camera_id=cam-alfa", str(st),
              "403 (nao ha pedido dele neste intervalo)", st == 403)
        st, _, _ = pedir("GET", base + f"/api/hd/intervalo?chave={CHAVE}&camera_id=cam-beta", tok["cli-b"])
        linha("cli-b", "GET /api/hd/intervalo?...&camera_id=cam-beta", str(st), "403 (outra empresa)", st == 403)
        st, _, _ = pedir("GET", base + f"/api/hd/intervalo?chave={CHAVE}&camera_id=cam-alfa", tok["cli-a2"])
        linha("cli-a2", "GET /api/hd/intervalo?...&camera_id=cam-alfa", str(st),
              "hoje 200: mesma empresa (Q1 permite) x regra inline (so' o dono) -> DECIDIR", st == 403,
              conflito=True)

        ev("")
        ev("=" * 112)
        ev("VEREDITO: %d falha(s) do Q1 e %d conflito(s) de regra." % (len(falhas), len(conflitos)))
        for f in falhas:
            ev("   FALHA    - " + f)
        for c in conflitos:
            ev("   CONFLITO - " + c)
        ev("As falhas sao a PROVA VERMELHA da Fase 2 (T007 -> T005/T006).")
        ev("=" * 112)
        return 0
    finally:
        for p in procs:
            try:
                p.terminate()
                p.wait(timeout=10)
            except Exception:
                pass
        print("[log da API] %s" % (terra_db.parent / f"api-{porta}.log"))


if __name__ == "__main__":
    rc = main()
    saida = pathlib.Path(os.environ.get("TMPDIR") or tempfile.gettempdir()) / "069-isolamento.log"
    saida.write_text("\n".join(evid) + "\n", encoding="utf-8")
    print("evidencia:", saida)
    sys.exit(rc)
