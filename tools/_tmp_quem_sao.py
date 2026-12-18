import sqlite3

c = sqlite3.connect("file:db/pipeline.db?mode=ro", uri=True)
tabs = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
print("tabelas:", tabs)
for t in [x for x in tabs if "usu" in x.lower() or "user" in x.lower() or "conta" in x.lower()]:
    cols = [r[1] for r in c.execute(f"PRAGMA table_info({t})")]
    print(f"\n== {t} :: {cols}")
    for r in c.execute(f"SELECT * FROM {t}"):
        d = dict(zip(cols, r))
        txt = str(d)
        if "lecsor.test" in txt or "demo.test" in txt:
            print("   ", {k: (str(v)[:70] if v is not None else None) for k, v in d.items()})
