# Fase 1 (bordo duplicado + a webcam no painel) — operacao no lado terra (VPS).
# 1) Republica as 3 chaves do HD para o PC de captura de verdade reaplicar e recontar
#    (a resposta dele foi sobrescrita pela do notebook antigo, que dizia "chave desconhecida").
# 2) Tira a webcam do notebook (ACER HD User Facing) da lista, DESATIVANDO (nao removendo).
# Tudo com trilha em auditoria_acesso.
import sqlite3, datetime

DB = "/opt/pipeline/app/db/pipeline.db"
EMB = "bancada"
CHAVES = ["hd_cota_gb", "hd_cameras", "hd_disco"]
MAQ = "DESKTOP-78DSH57"          # o PC de captura licenciado da embarcacao
WEBCAM = "cam-device-pnp-usb-vid-0408-pid-403d-mi-00-7-210"
ADMIN_ID, ADMIN_EMAIL = "admin-cef05a", "admin@lecsor.test"

agora = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row


def trilha(acao, alvo):
    c.execute("INSERT INTO auditoria_acesso (usuario_id,email,acao,alvo,ip) VALUES (?,?,?,?,?)",
              (ADMIN_ID, ADMIN_EMAIL, acao, alvo, "127.0.0.1"))


print("== antes ==")
for ch in CHAVES:
    r = c.execute("select valor,versao from config_bordo where embarcacao_id=? and camera_id='' and chave=?",
                  (EMB, ch)).fetchone()
    print("  ", ch, dict(r) if r else None)

for ch in CHAVES:
    r = c.execute("select valor,versao from config_bordo where embarcacao_id=? and camera_id='' and chave=?",
                  (EMB, ch)).fetchone()
    if not r:
        print("  SEM LINHA:", ch)
        continue
    v = int(r["versao"]) + 1
    c.execute("""UPDATE config_bordo SET versao=?, atualizado_em=?
                  WHERE embarcacao_id=? AND camera_id='' AND chave=?""", (v, agora, EMB, ch))
    trilha("config_publicada",
           "%s %s v%d (republicada na Fase 1 para o PC de captura %s reaplicar)" % (EMB, ch, v, MAQ))
    print("  bump", ch, "-> v", v)

cam = c.execute("select id,rotulo,ativo from cameras where id=?", (WEBCAM,)).fetchone()
print("== webcam ==", dict(cam) if cam else None)
if cam and int(cam["ativo"]) != 0:
    c.execute("UPDATE cameras SET ativo=0 WHERE id=?", (WEBCAM,))
    trilha("camera_desativada",
           "%s %s '%s' (webcam do notebook Engenharia01 - nao e camera do bordo; desativada, nao removida)"
           % (EMB, WEBCAM, cam["rotulo"]))
    print("  webcam desativada")

c.commit()

print("== depois ==")
for ch in CHAVES:
    r = c.execute("select valor,versao,atualizado_em from config_bordo where embarcacao_id=? and camera_id='' and chave=?",
                  (EMB, ch)).fetchone()
    print("  ", ch, dict(r) if r else None)
print("  webcam:", dict(c.execute("select id,rotulo,ativo from cameras where id=?", (WEBCAM,)).fetchone()))
print("  trilha (ultimas 5):")
for r in c.execute("select acao,alvo,em from auditoria_acesso order by id desc limit 5"):
    print("   ", dict(r))
c.close()
