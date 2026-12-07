import sqlite3, json
DB = "/opt/pipeline/app/db/pipeline.db"
c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row

tab = [r[0] for r in c.execute("select name from sqlite_master where type='table' order by name")]
for t in tab:
    if "licen" in t or "maquina" in t or t in ("bordos", "maquinas", "dispositivos"):
        cols = [x[1] for x in c.execute("PRAGMA table_info(%s)" % t)]
        n = c.execute("select count(*) from %s" % t).fetchone()[0]
        print("== %s (%d): %s" % (t, n, cols))
        for r in c.execute("select * from %s order by rowid desc limit 6" % t):
            print("   " + json.dumps(dict(r), ensure_ascii=False, default=str)[:500])
        print()

print("TODAS as tabelas:", ", ".join(tab))
