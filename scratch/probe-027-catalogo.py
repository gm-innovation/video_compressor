import sqlite3, json
DB = "/opt/pipeline/app/db/pipeline.db"
c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row

for t in ("hd_catalogo", "hd_pedidos", "trechos", "gravacoes"):
    try:
        cols = [x[1] for x in c.execute("PRAGMA table_info(%s)" % t)]
        n = c.execute("select count(*) from %s" % t).fetchone()[0]
        print("=" * 20, t, n, "linhas:", cols)
        for r in c.execute("select * from %s order by rowid desc limit 8" % t):
            print("   " + json.dumps(dict(r), ensure_ascii=False, default=str)[:420])
    except Exception as e:
        print(t, "erro:", e)
    print()
