#!/usr/bin/env python3
"""029 — a sonda dos duplicados do painel do HD (a regua do ANTES).

Roda a API de verdade + navegador de verdade e CONTA cada fato repetido no painel do HD do admin.
Cenario A: 'bancada' (7 cameras, cota 50 GB do admin, retrato fresco). Cenario B: 'vazia' (0 cameras, sem retrato).
Plano: .hermes/plans/2026-12-07-o-painel-sem-elementos-duplicados.md (Fase 1).
"""
from __future__ import annotations

import datetime as dt, hashlib, json, os, pathlib, socket, sqlite3, subprocess, sys, tempfile, time
import urllib.error, urllib.request

RAIZ = pathlib.Path(__file__).resolve().parents[1]
# a sonda mora em `_reversa_forward/029-.../` (2 niveis abaixo da raiz) e tem copia em `scratch/` (1)
if not (RAIZ / "ground" / "api.py").exists():
    RAIZ = RAIZ.parent
TOKEN, EMB, EMB_VAZIA, SENHA = "token-de-ingestao-do-teste", "bancada", "vazia", "senha-do-admin-de-teste"
# a versao do proprio repo: o retrato do bordo tem de casar com ela, senao a tela acusa "desatualizado"
VER_APP = (RAIZ / "VERSION").read_text(encoding="utf-8").strip() if (RAIZ / "VERSION").exists() else "0.0.0"
DISCO = r"C:\Users\EngenhariaGoogleMari\AppData\Local\Programs\LECSOR\resources\servidor\ground\gravacoes\hd"
CAMS = [("cam-device-1", "USB Video (1)", "camera"), ("cam-device-2", "Radar de Óleo", "radar"),
        ("cam-device-3", "USB Video (2)", "camera"), ("cam-device-4", "AFN-USB", "camera"),
        ("cam-device-5", "gravador-cam-radar-de-teste", "radar"), ("cam-device-6", "vivo-flag-1901", "camera"),
        ("cam-device-7", "ACER HD User Facing", "camera")]
# A REGUA: um fato por linha, com a contagem-alvo. Cada fato tem UM lugar na tela.
FATOS_A = [("cota de gravacao (campo da escolha)", 1),
           ("a palavra cota no cartao", 1),
           ("a palavra teto no cartao", 1),
           ("o VALOR no aviso do teto (publicado N)", 0),
           ("cota no META do cartao (saiu)", 0),
           ("id CRU na linha de publicacao", 0),
           ("disco livre (medido)", 1),
           ("versao do app do bordo", 1)]
FATOS_B = [("sem retorno (estado do bordo)", 1),
           ("sem cameras (mensagem)", 1)]
# informativo (fora da regua): o `fluxo <id>` de cada cartao de camera e' identidade tecnica do mediamtx
EXTRA = ["id CRU em qualquer lugar (informativo)"]

CONTAR = r"""(emb) => {
  /* o cartao da embarcacao ESCOLHIDA: a tela lista TODAS as embarcacoes da empresa, entao a contagem
     tem de ser POR CARTAO (o `querySelector` sem escopo devolvia sempre o primeiro). */
  const cx = document.querySelector('.cartao-embarcacao[data-emb="' + emb + '"]');
  const txt = (cx ? cx.innerText : '').replace(/\u00a0/g, ' ');
  const conta = (re) => (txt.match(new RegExp(re, 'g')) || []).length;
  const em = (sel, re) => { const e = cx ? cx.querySelector(sel) : null;
    return e ? ((e.innerText || '').match(new RegExp(re, 'g')) || []).length : 0; };
  return {
    _cartao_de: cx ? cx.dataset.emb : null,
    _linhas_de_camera: cx ? cx.querySelectorAll('.hd-cam').length : -1,
    _onde: 'cota[meta=' + em('.hd-meta', '\\bcota\\b') + ' campo=' + em('.hd-campo', '\\bcota\\b')
         + ' saude=' + em('.saude-emb', '\\bcota\\b') + '] semRetorno[cab=' + em('h2', 'sem retorno')
         + ' saude=' + em('.saude-emb', 'sem retorno') + '] semCameras[lista=' + em('.cartes-cameras', 'Nenhuma câmera')
         + ']',
    'cota de gravacao (campo da escolha)': em('.hd-campo', 'cota de gravação'),
    'a palavra cota no cartao': conta('[Cc]ota'),
    'a palavra teto no cartao': conta('[Tt]eto'),
    'o VALOR no aviso do teto (publicado N)': conta('publicado: '),
    'cota no META do cartao (saiu)': em('.hd-meta', '\\bcota\\b'),
    'disco livre (medido)': em('.saude-emb', 'livres'),
    'id CRU na linha de publicacao': em('.hd-pub', 'cam-device'),
    'versao do app do bordo': conta('app do PC de captura v'),
    'sem retorno (estado do bordo)': conta('sem retorno'),
    'sem cameras (mensagem)': conta('Nenhuma câmera'),
    'id CRU em qualquer lugar (informativo)': conta('cam-device') };
}"""

def porta_livre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


def pedir(metodo, url, corpo=None, cookie="", token=""):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    cab = {"Content-Type": "application/json"} if dados else {}
    if cookie: cab["Cookie"] = f"sessao={cookie}"
    if token: cab["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=dados, method=metodo, headers=cab)
    try:
        with urllib.request.urlopen(req, timeout=60) as f:
            b = f.read(); return f.status, (json.loads(b) if b else {})
    except urllib.error.HTTPError as e:
        b = e.read()
        try: return e.code, json.loads(b or b"{}")
        except Exception: return e.code, {}


def sobe_api(banco, porta, env_extra):
    env = dict(os.environ); env["LECSOR_BANCO"] = str(banco); env["PYTHONIOENCODING"] = "utf-8"
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_DESTINO_SRT", "LECSOR_LADO_TERRA_API", "LECSOR_EMBARCACAO"):
        env.pop(k, None)
    env.update(env_extra)
    log = (banco.parent / f"api-{porta}.log").open("wb")
    proc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                            cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(80):
        if proc.poll() is not None:
            raise RuntimeError("a API saiu: " + (banco.parent / f"api-{porta}.log").read_text(errors="replace")[-700:])
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/saude", timeout=3):
                return proc
        except Exception:
            time.sleep(0.5)
    raise RuntimeError("a API nao subiu")


def sessao_de(con, uid, email, papel):
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", SENHA.encode(), bytes.fromhex(salt), 200_000).hex()
    con.execute("""INSERT OR REPLACE INTO usuarios (id,email,nome,papel,cliente_id,senha_hash,salt,interacoes,ativo)
                   VALUES (?,?,?,?,?,?,?,200000,1)""", (uid, email, uid, papel, None, senha, salt))
    exp = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)).isoformat(timespec="seconds")
    con.execute("INSERT OR REPLACE INTO sessoes (token,usuario_id,expira_em,user_agent) VALUES (?,?,?,?)",
                ("tok-" + uid, uid, exp, "teste"))
    con.commit(); return "tok-" + uid


def executa(banco, sql, args=()):
    con = sqlite3.connect(str(banco))
    try: con.execute(sql, args); con.commit()
    finally: con.close()


def _chromium():
    base = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    a = sorted(base.glob("chromium-*/chrome-win64/chrome.exe"), reverse=True)
    return str(a[0]) if a else None


def abrir(pag, emb):
    pag.click('button.item[data-tela="empresas"]')
    pag.wait_for_selector(".cartao-empresa", timeout=20000)
    for i in range(pag.locator(".cartao-empresa").count()):
        pag.locator(".cartao-empresa").nth(i).locator("text=Abrir").first.click()
        try:
            pag.wait_for_selector('.cartao-embarcacao[data-emb="%s"]' % emb, timeout=8000); return True
        except Exception:
            pag.click('button.item[data-tela="empresas"]')
            pag.wait_for_selector(".cartao-empresa", timeout=10000)
    return False


def main():
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-029-"))
    p_terra = porta_livre(); terra_db = tmp / "terra.db"; procs = []; contagens = {}
    try:
        base = f"http://127.0.0.1:{p_terra}"
        procs.append(sobe_api(terra_db, p_terra, {"LECSOR_LADO_TERRA_API": base,
                                                  "LECSOR_BIND": "127.0.0.1", "LECSOR_TOKEN_INGESTAO": TOKEN}))
        executa(terra_db, "INSERT OR REPLACE INTO clientes (id,nome) VALUES ('lecsor','LECSOR')")
        for e, n in ((EMB, "Bancada de testes"), (EMB_VAZIA, "Embarcacao vazia")):
            executa(terra_db, "INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES (?,'lecsor',?)", (e, n))
        for cid, rot, tipo in CAMS:
            executa(terra_db, """INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo,tipo)
                                 VALUES (?,?,?,?, '',1,?)""", (cid, EMB, rot, cid, tipo))
        con = sqlite3.connect(str(terra_db)); admin = sessao_de(con, "adm-hd", "admin@lecsor.test", "admin"); con.close()
        retrato = {"maquina": "pc-de-teste", "versao_app": VER_APP,
                   "discos": [{"nome": "hd do radar", "caminho": DISCO, "usado_pct": 72.3, "livre_gb": 141.7,
                               "total_gb": 510.9, "gravando": False, "cota_gb": 50, "origem_da_escolha": "admin"}],
                   "ffmpeg": {"presente": True}, "agente": {"laco_vivo": True, "idade_s": 3},
                   "mediamtx": {"ativo": True, "caminhos": 1},
                   "banco": {"ok": True, "erros_24h": 0, "pedidos_pendentes": 0}}
        st, _ = pedir("POST", base + "/api/saude-do-bordo", {"embarcacao_id": EMB, "retrato": retrato}, token=TOKEN)
        print(f"  bordo reporta o retrato: HTTP {st}")
        st, corpo = pedir("POST", base + "/api/hd/escolher", {"embarcacao_id": EMB, "cota_gb": 50, "disco": DISCO,
                          "cameras": ["cam-device-1", "cam-device-2"]}, cookie=admin)
        print(f"  escolha publicada: HTTP {st} -> {str(corpo)[:70]}")
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            nav = p.chromium.launch(executable_path=_chromium())
            pag = nav.new_page(viewport={"width": 1440, "height": 900})
            pag.goto(base + "/admin"); pag.fill("#email", "admin@lecsor.test"); pag.fill("#senha", SENHA)
            pag.click("form#form-entrar button[type=submit]")
            pag.wait_for_selector("#sistema:not(.oculto)", timeout=20000)
            for emb in (EMB, EMB_VAZIA):
                print(f"  '{emb}' abriu: {abrir(pag, emb)}")
                pag.wait_for_selector(".hd-painel", timeout=20000)
                contagens[emb] = pag.evaluate(CONTAR, emb)
                print(f"     cartao={contagens[emb].get('_cartao_de')} linhas_de_camera={contagens[emb].get('_linhas_de_camera')}")
                if os.environ.get("SONDA_DUMP"):
                    print("   TEXTO:", pag.evaluate(
                        "() => document.querySelector('.cartao-embarcacao').innerText.replace(/\\s+/g,' ')"))
            nav.close()
    finally:
        for pr in procs:
            try: pr.terminate()
            except Exception: pass

    print("\n== REGUA DO PAINEL DO HD (029) ==")
    acima = []
    for emb, fatos in ((EMB, FATOS_A), (EMB_VAZIA, FATOS_B)):
        c = contagens.get(emb) or {}
        print(f"\n-- '{emb}' " + "-" * 58)
        print(f"{'fato':<40} {'n':>3} {'meta':>5}  veredito")
        for nome, meta in fatos:
            n = c.get(nome, 0); ok = (n == meta)
            print(f"{nome:<40} {n:>3} {meta:>5}  {'OK' if ok else 'ACIMA'}")
            if not ok: acima.append(f"[{emb}] {nome}: {n} (meta {meta})")
    c = contagens.get(EMB) or {}
    print("\n-- informativo (fora da regua) " + "-" * 38)
    for nome in EXTRA:
        print(f"{nome:<40} {c.get(nome, 0):>3}")
    print("\n" + "-" * 90)
    if acima:
        print(f"REGUA — {len(acima)} fato(s) FORA DA META (o defeito esta VIVO):")
        for f in acima: print("  - " + f)
        return 1
    print("REGUA — cada fato 1x (0x o id cru na publicacao): TUDO DENTRO DA META")
    return 0


if __name__ == "__main__":
    sys.exit(main())
