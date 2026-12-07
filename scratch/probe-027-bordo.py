import sqlite3, json
DB = "/opt/pipeline/app/db/pipeline.db"
c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row

def q(sql, lim=25, rot=""):
    print("---- %s" % rot)
    try:
        for r in c.execute(sql):
            print(json.dumps(dict(r), ensure_ascii=False, default=str)[:500])
    except Exception as e:
        print("erro:", e)
    print()

# Quem responde como bordo para a bancada?
q("select maquina, versao_app, count(*) n, max(recebido_em) ultimo from saude_bordo "
  "where embarcacao_id='bancada' group by maquina, versao_app order by ultimo desc", rot="saude_bordo / bancada (por maquina)")

q("select embarcacao_id, maquina, versao_app, estado, max(recebido_em) ultimo from saude_bordo "
  "group by embarcacao_id, maquina, versao_app order by ultimo desc limit 15", rot="saude_bordo (todas as embarcacoes)")

q("select embarcacao_id, camera_id, estado, gravando, motivo, atualizado_em from estado_bordo "
  "where embarcacao_id='bancada' order by atualizado_em desc limit 15", rot="estado_bordo / bancada")

q("select id, camera_id, rotulo, fonte, estado, pid, srt_host, recebido_em, declarado_por from ingestoes "
  "order by recebido_em desc limit 12", rot="ingestoes (ultimas)")

q("select id, embarcacao_id, nome, cliente_id, estado from embarcacoes", rot="embarcacoes")

q("select maquina, versao_app, count(*) n from saude_bordo group by maquina, versao_app", rot="maquinas que ja reportaram")
