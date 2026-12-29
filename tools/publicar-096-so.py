#!/usr/bin/env python3
"""Publica SO' a 0.96.0 (o `tools/publicar-releases.py` varre 119 versoes; aqui e' so' a nova).

D15 (rodada 075): o token de ingestao segue a EMBARCACAO — e' a versao que o Servidor 2 instala por cima
para o aceite. Quem ESCREVE release e' o token do GIT (`gho_`, via `git credential fill`, exportado como
`GITHUB_TOKEN_FOR_RELEASES`); nenhum valor de credencial e' impresso.
"""
import importlib.util
import json
import pathlib
import sys
import time

RAIZ = pathlib.Path(r"C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video")
spec = importlib.util.spec_from_file_location("pr", RAIZ / "tools" / "publicar-releases.py")
m = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(m)
except SystemExit:
    pass

V = "0.96.0"
problema = m.nota_esta_legivel(V)
if problema:
    print("ABORTA: " + problema)
    sys.exit(2)

s, j = m.pedir(f"{m.API}/releases/tags/v{V}")
if s == 200:
    rid = j["id"]
    no_ar = {a["name"]: a for a in j["assets"]}
    print(f"[{V}] release ja' existia id={rid} com {len(no_ar)} asset(s): {sorted(no_ar)}")
else:
    s, j = m.pedir(f"{m.API}/releases", {"tag_name": f"v{V}", "name": f"v{V}", "body": m.NOTAS[V],
                                        "draft": False, "prerelease": False, "make_latest": "true"}, "POST")
    if s not in (200, 201):
        print(f"[{V}] FALHOU criar release: {s} {json.dumps(j)[:300]}")
        sys.exit(1)
    rid, no_ar = j["id"], {}
    print(f"[{V}] release criada id={rid}")

for arquivo in m.instaladores(V):
    if not arquivo.exists():
        print(f"[{V}] FALTA o instalador {arquivo}")
        continue
    velho = no_ar.get(arquivo.name) or {}
    if velho.get("size") == arquivo.stat().st_size:
        print(f"[{V}] {arquivo.name} ja' no ar com o MESMO tamanho ({arquivo.stat().st_size} B)")
        continue
    if velho:
        cod, _ = m.pedir(f"{m.API}/releases/assets/{velho.get('id')}", None, "DELETE")
        print(f"[{V}] {arquivo.name} TROCADO: no ar tinha {velho.get('size')} B (DELETE {cod})")
    t0 = time.time()
    r = m.subir_asset(rid, arquivo)
    print(f"[{V}] {arquivo.name} ({arquivo.stat().st_size // 1048576} MB) -> {r} em {time.time() - t0:.0f}s", flush=True)

print("== ESTADO FINAL (medido no GitHub) ==")
s, j = m.pedir(f"{m.API}/releases/tags/v{V}")
assets = j.get("assets", []) if isinstance(j, dict) else []
print(f"release v{V} id={j.get('id')} | {len(assets)} asset(s)")
import hashlib


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


falhas = []
for a in assets:
    local = next((x for x in m.instaladores(V) if x.name == a["name"]), None)
    local_hash = sha256(local) if local and local.exists() else "?"
    igual = bool(a.get("digest")) and a["digest"] == f"sha256:{local_hash}"
    print(f"  {a['name']}: size={a['size']} state={a['state']} digest_igual_local={igual}")
    if a["state"] != "uploaded" or not igual:
        falhas.append(a["name"])
print("PUBLICACAO " + ("rc=0 (4/4 uploaded, digest = hash local)" if len(assets) == 4 and not falhas
                       else f"PENDENTE: {falhas}"))
sys.exit(0 if len(assets) == 4 and not falhas else 1)
