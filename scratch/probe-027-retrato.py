import sqlite3, json
DB = "/opt/pipeline/app/db/pipeline.db"
c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row

# ultimo retrato de cada maquina na bancada
print("===== ultimo retrato por maquina (bancada) =====")
for r in c.execute("select maquina, versao_app, recebido_em, retrato from saude_bordo "
                   "where embarcacao_id='bancada' and recebido_em > '2026-12-07T15:00:00' "
                   "order by recebido_em desc limit 6"):
    d = json.loads(r["retrato"]) if r["retrato"] else {}
    print("\n--- %s | versao=%r | %s" % (r["maquina"], r["versao_app"], r["recebido_em"]))
    for k in ("maquina", "embarcacao", "versao_app", "estado", "hd_dir", "hd_disco", "hd"):
        if k in d:
            print("   %s = %s" % (k, json.dumps(d[k], ensure_ascii=False)[:300]))
    cams = d.get("cameras") or d.get("camera") or []
    if isinstance(cams, list):
        print("   cameras (%d): %s" % (len(cams), json.dumps([ (x.get('rotulo') or x.get('nome'), x.get('dispositivo') or x.get('id')) for x in cams if isinstance(x, dict)], ensure_ascii=False)[:600]))
    top = [k for k in d.keys()]
    print("   chaves: %s" % ", ".join(top[:40]))

print("\n===== tabelas de anuncio/inventario =====")
for t in ("anuncios_recebidos", "inventario_cameras"):
    try:
        cols = [x[1] for x in c.execute("PRAGMA table_info(%s)" % t)]
        print("\n-- %s: %s" % (t, cols))
        for r in c.execute("select * from %s order by rowid desc limit 12" % t):
            print(json.dumps(dict(r), ensure_ascii=False, default=str)[:400])
    except Exception as e:
        print(t, "erro:", e)
