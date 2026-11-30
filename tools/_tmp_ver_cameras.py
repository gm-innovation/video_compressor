import pathlib, sqlite3, sys

d = pathlib.Path(sys.argv[1])
con = sqlite3.connect(str(d / "pipeline.db"))
con.row_factory = sqlite3.Row
print("cameras:")
for r in con.execute("SELECT id, embarcacao_id, rotulo, fluxo_id, ativo, alvo, tipo FROM cameras"):
    print("   ", dict(r))
print("embarcacoes:", [dict(x) for x in con.execute("SELECT id, cliente_id, nome FROM embarcacoes")])
print("config_bordo:", [dict(x) for x in con.execute("SELECT camera_id, chave, valor FROM config_bordo")])
