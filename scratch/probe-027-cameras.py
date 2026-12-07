import sqlite3, json, sys

c = sqlite3.connect("/opt/pipeline/app/db/pipeline.db")
c.row_factory = sqlite3.Row

tab = [r[0] for r in c.execute("select name from sqlite_master where type='table' order by name")]
print("TABELAS:", ", ".join(tab))
print()

for t in tab:
    if not any(k in t for k in ("camera", "config", "bordo", "maquina", "embarca", "ingest", "usuario", "cliente")):
        continue
    cols = [r[1] for r in c.execute("PRAGMA table_info(%s)" % t)]
    n = c.execute("select count(*) from %s" % t).fetchone()[0]
    print("== %s (%d linhas): %s" % (t, n, ", ".join(cols)))
print()

def rows(t, lim=40):
    print("---- %s ----" % t)
    try:
        cur = c.execute("select * from %s order by rowid desc limit %d" % (t, lim))
        for r in cur:
            d = dict(r)
            txt = json.dumps(d, ensure_ascii=False, default=str)
            print(txt[:600])
    except Exception as e:
        print("erro:", e)
    print()

for t in ("cameras", "config_bordo", "config_aplicada_bordo", "maquinas", "bordos"):
    if t in tab:
        rows(t)
