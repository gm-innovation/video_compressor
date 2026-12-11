#!/usr/bin/env python3
"""Sonda: quanto tempo o /api/transmissao/iniciar leva, 12 vezes seguidas? (medir antes de opinar)"""
import hashlib, json, os, pathlib, socket, sqlite3, subprocess, sys, tempfile, time, urllib.request

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SENHA = "senha-do-freio-054"; OBS = "observador@freio054.test"; TOKEN = "token-do-freio-054"
N = 14

def porta():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]

def usuario(con, uid, email, papel):
    salt = os.urandom(16).hex()
    h = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,interacoes,ativo)"
                " VALUES (?,?,?,?,NULL,?,?,200000,1)", (uid, email, email, papel, h, salt))

tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-tempo-"))
banco = tmp / "pipeline.db"; p = porta(); base = f"http://127.0.0.1:{p}"
env = dict(os.environ)
for k in ("LECSOR_SUPABASE_URL","LECSOR_SUPABASE_ANON_KEY","LECSOR_SUPABASE_SERVICE_KEY","LECSOR_DESTINO_SRT","LECSOR_LICENCA"):
    env.pop(k, None)
env.update({"LECSOR_BANCO": str(banco), "LECSOR_SEM_AMBIENTE": "1", "LECSOR_TOKEN_INGESTAO": TOKEN, "PYTHONIOENCODING": "utf-8"})
log = (tmp / "api.log").open("wb")
api = subprocess.Popen([sys.executable, str(RAIZ/"ground"/"api.py"), str(p)], cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
try:
    for _ in range(80):
        try:
            urllib.request.urlopen(base+"/api/saude", timeout=3); break
        except Exception:
            time.sleep(0.5)
    con = sqlite3.connect(str(banco))
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('arm','Armador')")
    con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES ('emb-freio','arm','PSV Freio')")
    for i in range(N):
        cid = f"cam-freio-{i:02d}"
        con.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo,tipo)"
                    " VALUES (?,?,?,?,'',1,'','','dshow','',1500,'radar')", (cid,"emb-freio",f"Radar {i:02d}",cid))
    usuario(con,"obs-freio",OBS,"observador"); con.commit(); con.close()

    # login (cookie de sessao)
    import http.cookiejar
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    body = json.dumps({"email": OBS, "senha": SENHA}).encode()
    r = op.open(urllib.request.Request(base+"/api/entrar", data=body, headers={"Content-Type":"application/json"}))
    print("entrar:", r.status)
    ids = []
    t_all = time.time()
    for i in range(12):
        t0 = time.time()
        b = json.dumps({"camera_id": f"cam-freio-{i:02d}"}).encode()
        r = op.open(urllib.request.Request(base+"/api/transmissao/iniciar", data=b, headers={"Content-Type":"application/json"}))
        dt = time.time() - t0
        print(f"  POST {i+1:2d}  {dt*1000:7.0f} ms  -> {r.status}")
    print(f"TOTAL 12 POSTs: {time.time()-t_all:.1f}s")
    # estado do banco
    con = sqlite3.connect(str(banco))
    print("banco:", con.execute("SELECT estado, COUNT(*) FROM transmissoes GROUP BY estado").fetchall())
    con.close()
finally:
    api.terminate()
    try: api.wait(timeout=10)
    except Exception: api.kill()
    log.close()
