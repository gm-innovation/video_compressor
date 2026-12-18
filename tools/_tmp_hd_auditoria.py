import sqlite3

c = sqlite3.connect("file:db/pipeline.db?mode=ro", uri=True)
tabs = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
aud = [t for t in tabs if "audit" in t.lower() or "log" in t.lower()]
print("tabelas de auditoria/log:", aud)
for t in aud:
    cols = [r[1] for r in c.execute(f"PRAGMA table_info({t})")]
    print(f"\n== {t} :: {cols}")
    n = c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print("   linhas:", n)
    try:
        for r in c.execute(
            f"SELECT * FROM {t} WHERE CAST({'||'.join(cols)} AS TEXT) LIKE '%hd%' "
            f"OR CAST({'||'.join(cols)} AS TEXT) LIKE '%trecho%' ORDER BY rowid DESC LIMIT 14"
        ):
            d = dict(zip(cols, r))
            print("   ", {k: (str(v)[:60] if v is not None else None) for k, v in d.items()})
    except Exception as e:
        print("   erro:", e)

print("\n=== hd_pedidos: quantos por dia e por quem ===")
cols = [r[1] for r in c.execute("PRAGMA table_info(hd_pedidos)")]
for r in c.execute(
    "SELECT substr(criado_em,1,10) dia, usuario_email, COUNT(*) n FROM hd_pedidos "
    "GROUP BY dia, usuario_email ORDER BY dia DESC LIMIT 20"
):
    print("   ", dict(zip(["dia", "quem", "quantos"], r)))
print("\n=== hd_pedidos: quantos por embarcacao ===")
for r in c.execute("SELECT embarcacao_id, COUNT(*) FROM hd_pedidos GROUP BY 1 ORDER BY 2 DESC LIMIT 8"):
    print("   ", r)
