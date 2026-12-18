import sqlite3
import glob

for p in sorted(glob.glob("db/*.db") + glob.glob("ground/*.db") + glob.glob("*.db")):
    try:
        c = sqlite3.connect("file:" + p + "?mode=ro", uri=True)
        tabs = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    except Exception as e:
        print("==", p, "erro", e)
        continue
    print("==", p, "| tabelas:", len(tabs), "| hd_pedidos:", "hd_pedidos" in tabs)
    if "hd_pedidos" not in tabs:
        continue
    cols = [r[1] for r in c.execute("PRAGMA table_info(hd_pedidos)")]
    print("   colunas:", cols)
    n = c.execute("SELECT COUNT(*) FROM hd_pedidos").fetchone()[0]
    print("   total de pedidos:", n)
    print("   -- ultimos 12 --")
    for r in c.execute("SELECT * FROM hd_pedidos ORDER BY rowid DESC LIMIT 12"):
        d = dict(zip(cols, r))
        d = {k: (str(v)[:40] if v is not None else None) for k, v in d.items()}
        print("   ", d)
