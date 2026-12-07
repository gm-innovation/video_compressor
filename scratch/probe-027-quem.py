import sqlite3, json
DB = "/opt/pipeline/app/db/pipeline.db"
c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row

print("===== anuncios por IP + fluxo_id =====")
for r in c.execute("select ip, fluxo_id, count(*) n, min(em) primeiro, max(em) ultimo from anuncios_recebidos "
                   "group by ip, fluxo_id order by ultimo desc limit 25"):
    print(json.dumps(dict(r), ensure_ascii=False, default=str))

print("\n===== o que cada maquina da bancada enxerga (ultimo retrato de cada) =====")
vistos = set()
for r in c.execute("select maquina, versao_app, recebido_em, retrato from saude_bordo "
                   "where embarcacao_id='bancada' order by recebido_em desc limit 400"):
    chave = (r["maquina"], r["versao_app"])
    if chave in vistos:
        continue
    vistos.add(chave)
    d = json.loads(r["retrato"]) if r["retrato"] else {}
    print("\n=== %s (app %r) %s" % (r["maquina"], r["versao_app"], r["recebido_em"]))
    for k in ("dispositivos_video", "varredura", "discos", "agente", "mediamtx", "banco", "nao_medido"):
        if k in d:
            print("  %s: %s" % (k, json.dumps(d[k], ensure_ascii=False)[:700]))
    if len(vistos) >= 6:
        break
