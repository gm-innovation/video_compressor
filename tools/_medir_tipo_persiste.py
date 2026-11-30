"""MEDICAO da queixa do dono (26/11/2026): "aplico novo tipo a camera, mas nao esta persistindo".

Sobe a bancada numa porta propria, faz login de admin, aplica tipo=radar numa camera pelo mesmo
endpoint que o botao "aplicar tipo" usa (`POST /api/cameras/<id>/editar`) e le DE VOLTA pelos dois
caminhos que a tela usa: `/api/empresas` (a arvore da tela "Empresas e configuracao") e `/api/cameras`.
No fim confere no BANCO (sqlite) e devolve o tipo original.

Nao inventa nada: se o tipo voltar diferente do que o banco tem, a leitura e' a culpada.
"""
import http.cookiejar
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANCO = os.path.join(RAIZ, "db", "pipeline.db")
PORTA = 8771
BASE = "http://127.0.0.1:%d" % PORTA
ADMIN = ("admin@lecsor.test", "bancada-2026")

cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))


def pedir(rota, corpo=None, metodo=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(BASE + rota, data=dados,
                                 headers={"Content-Type": "application/json"},
                                 method=metodo or ("POST" if dados is not None else "GET"))
    try:
        with op.open(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")


def tipos_da_arvore():
    _, j = pedir("/api/empresas")
    achados = []
    for e in (j.get("empresas") or []):
        for emb in (e.get("embarcacoes") or []):
            for c in (emb.get("cameras") or []):
                achados.append((e.get("id"), emb.get("id"), c.get("id"), c.get("rotulo"), c.get("tipo")))
    return achados


def tipos_de_cameras():
    _, j = pedir("/api/cameras")
    return [(c.get("id"), c.get("rotulo"), c.get("tipo")) for c in (j.get("cameras") or [])]


def tipos_no_banco():
    con = sqlite3.connect(BANCO)
    try:
        return con.execute("SELECT id, rotulo, tipo, tipo_definido_pelo_admin, ativo FROM cameras ORDER BY id").fetchall()
    finally:
        con.close()


def principal():
    print("== bancada: %s ==" % BASE)
    st, corpo = pedir("/api/entrar", {"email": ADMIN[0], "senha": ADMIN[1]})
    print("login %s -> %s %s" % (ADMIN[0], st, json.dumps(corpo, ensure_ascii=False)[:160]))
    if st != 200:
        return 2
    antes = tipos_no_banco()
    print("no BANCO antes (id, rotulo, tipo, definido_pelo_admin, ativo):")
    for l in antes:
        print("   ", l)
    print("na ARVORE /api/empresas antes:", tipos_da_arvore())
    print("no /api/cameras antes:      ", tipos_de_cameras())

    alvo = next((l for l in antes if l[3] == 1), None) or (antes[0] if antes else None)
    if not alvo:
        print("SEM CAMERA para medir")
        return 1
    cid, rotulo, tipo_atual = alvo[0], alvo[1], alvo[2]
    novo = "camera" if (tipo_atual or "") == "radar" else "radar"
    print("\n== aplicando tipo=%s na camera %s (%s) ==" % (novo, cid, rotulo))
    st, corpo = pedir("/api/cameras/%s/editar" % cid, {"tipo": novo})
    print("POST /api/cameras/%s/editar -> %s %s" % (cid, st, json.dumps(corpo, ensure_ascii=False)[:200]))

    print("\n== o que o BANCO diz depois ==")
    for l in tipos_no_banco():
        if l[0] == cid:
            print("   ", l)
    na_arvore = [x for x in tipos_da_arvore() if x[2] == cid]
    no_endpoint = [x for x in tipos_de_cameras() if x[0] == cid]
    print("== o que a TELA le (/api/empresas) depois:", na_arvore)
    print("== o que /api/cameras depois:            ", no_endpoint)

    veredito_arvore = bool(na_arvore) and na_arvore[0][4] == novo
    print("\n>>> /api/empresas (a tela) mostra o tipo novo? %s" % ("SIM" if veredito_arvore else "NAO"))
    print(">>> /api/cameras mostra o tipo novo?          %s"
          % ("SIM" if (no_endpoint and no_endpoint[0][2] == novo) else "NAO"))

    print("\n== restaurando tipo=%r na camera %s ==" % (tipo_atual, cid))
    st, corpo = pedir("/api/cameras/%s/editar" % cid, {"tipo": tipo_atual or "camera"})
    print("restaurado -> %s %s" % (st, json.dumps(corpo, ensure_ascii=False)[:120]))
    con = sqlite3.connect(BANCO)
    try:
        con.execute("UPDATE cameras SET tipo=?, tipo_definido_pelo_admin=?  WHERE id=?",
                    (tipo_atual, alvo[3], cid))
        con.commit()
    finally:
        con.close()
    print("no BANCO depois de restaurar:", [l for l in tipos_no_banco() if l[0] == cid])
    return 0


if __name__ == "__main__":
    sys.exit(principal())
