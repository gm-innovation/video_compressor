"""073 D14 (+ D13 F2–F5) — a SAUDE do bordo tem de nascer, sair e ser contada pela tela.

Foto do dono (23/12/2026, tela do bordo): OPERANDO, "Sem medidas de saude ainda", "agente de ordens no ar ·
ultimo sinal ha REMENDO 1798054491 s", token presente, card "Bordo -> terra (retrato)" verde — com a entrega
de saude NUNCA nascendo.

O que esta prova mede (nada a olho):

  (1) bordo com o lado terra RECUSANDO a flag e as ordens (mas aceitando a saude): a medida tem de nascer,
      ser guardada no anel local, ser ENTREGUE e o resultado da entrega ser gravado — era isso que nao
      acontecia (o envio estava dentro do ramo da flag/ordens e a conexao recusada derrubava a rodada);
  (2) a conexao recusada nao derruba a rodada;
  (3) a tela do bordo (`/api/bordo`) traz `estado`/`resumo` da saude medida e o resultado da ENTREGA (nunca
      "ok" so' porque o token existe), e o carimbo usa IDADE em segundos (nunca epoch);
  (4) TERRA (instalacao MIGRADA — banco sem as colunas/tabelas novas, migrado no boot) recebe a entrega do
      bordo e a tela mostra BORDO CONECTADO com ultimo sinal;
  (5) D13-F2: a EMPRESA aparece (do cadastro desta instalacao ou da licenca) — nunca "nao medida" por 401;
  (6) D13-F3: o anel de saude DESTA instalacao e' escrito no papel terra (disco/CPU medidos);
  (7) D13-F4: todo carimbo sai no FUSO DESTA MAQUINA (nao em UTC);
  (8) D13-F5: sem entrega nenhuma, a tela diz POR QUE ("nunca visto" deixa de ser o mesmo texto para causas
      diferentes).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RAIZ = pathlib.Path(__file__).resolve().parents[1]
PAC = pathlib.Path(os.environ["LECSOR_PROVA_PAC"]) if os.environ.get("LECSOR_PROVA_PAC") else None
FONTE = PAC or (RAIZ / "ground")
CASA = PAC.parent.parent if PAC else RAIZ
sys.path.insert(0, str(FONTE))
print(f"codigo sob prova: {'PACOTE ' + str(PAC) if PAC else 'arvore de trabalho'}")

LONGE = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-d14-"))
TOKEN = "tok-de-prova-d14-1234567890"
EMB = "bancada-testes-2"
EMB_NOME = "Notebook"
CHAVE = "AZVC-44ZE-RCMX-7UBN"
falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def porta_livre() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def pedir(base: str, rota: str, dados: dict | None = None, token: str = "",
          timeout: float = 8.0) -> tuple[int, str]:
    corpo = json.dumps(dados).encode() if dados is not None else None
    req = urllib.request.Request(base + rota, data=corpo, method="POST" if corpo else "GET")
    if corpo:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return 0, f"{type(e).__name__}: {e}"


def json_de(texto: str) -> dict:
    try:
        return json.loads(texto or "{}")
    except json.JSONDecodeError:
        return {}


# =====================================================================================
# (1)-(3) O BORDO: lado terra que RECUSA a flag e as ordens, mas ACEITA a saude
# =====================================================================================
class Falso(BaseHTTPRequestHandler):
    """Lado terra de prova: flag 500, ordens 500, `/api/saude-do-bordo` 200 (e guarda o corpo)."""

    entregas: list = []

    def log_message(self, *a):  # silencio no log da prova
        return

    def _json(self, status: int, corpo: dict) -> None:
        bruto = json.dumps(corpo, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(bruto)))
        self.end_headers()
        self.wfile.write(bruto)

    def do_GET(self):  # noqa: N802
        if self.path.startswith("/api/estado-desejado") or self.path.startswith("/api/ordens"):
            return self._json(500, {"erro": "lado terra ocupado (prova D14): recusa flag e ordens"})
        return self._json(404, {"erro": "rota inexistente nesta prova"})

    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        bruto = self.rfile.read(n) if n else b"{}"
        if self.path == "/api/saude-do-bordo":
            corpo = json_de(bruto.decode("utf-8", "replace"))
            Falso.entregas.append(corpo)
            return self._json(200, {"ok": True, "embarcacao_id": corpo.get("embarcacao_id"),
                                    "embarcacao_uid": corpo.get("embarcacao_id"),
                                    "equipamento_uid": corpo.get("equipamento_uid"),
                                    "recebido_em": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        return self._json(404, {"erro": "rota inexistente nesta prova"})


P_FAKE = porta_livre()
FAKE = f"http://127.0.0.1:{P_FAKE}"
srv = ThreadingHTTPServer(("127.0.0.1", P_FAKE), Falso)
threading.Thread(target=srv.serve_forever, daemon=True).start()
print(f"lado terra de prova (recusa flag/ordens) em {FAKE}")

LIC_BORDO = LONGE / "licenca-bordo.json"
LIC_BORDO.write_text(json.dumps({
    "chave": CHAVE, "licenca_id": "lic-bordo", "embarcacao_id": EMB, "cliente_nome": "Empresa",
    "status": "ativa", "maquina": "Engenharia01", "terra_id": "servidor-2",
    "diretorio": FAKE, "endereco": FAKE, "terra_cache_endereco": FAKE,
}, ensure_ascii=False, indent=2), encoding="utf-8")
ANEL_BORDO = LONGE / "anel-do-bordo.jsonl"
VIVO = LONGE / "estado-bordo" / "agente-vivo.json"
ENTREGA = LONGE / "estado-bordo" / "entrega-saude.json"
env_bordo = dict(os.environ, LECSOR_LICENCA=str(LIC_BORDO), LECSOR_LADO_TERRA_API=FAKE,
                 LECSOR_TOKEN_INGESTAO=TOKEN, LECSOR_ESTADO=str(LONGE / "estado-bordo"),
                 LECSOR_SAUDE_HISTORICO=str(ANEL_BORDO), LECSOR_AGENTE_ESTADO=str(VIVO),
                 LECSOR_ENTREGA_SAUDE_ESTADO=str(ENTREGA), LECSOR_PAPEL="bordo",
                 LECSOR_PORTA_LOCAL="9", LECSOR_PORTA_API="9", PYTHONUNBUFFERED="1")

print("\n(1) o agente entrega a saude mesmo com o lado terra recusando flag e ordens")
r = subprocess.run([sys.executable, str(FONTE / "agente_de_ordens.py"), "--uma-vez"],
                   env=env_bordo, capture_output=True, text=True, timeout=180)
print("  ...  " + " | ".join((r.stdout or r.stderr).strip().splitlines()[-3:])[:300])
ok(r.returncode == 0, f"a rodada do agente terminou sem estourar (rc={r.returncode})")
ok(len(Falso.entregas) == 1, f"a saude FOI ENTREGUE com a flag/ordens recusadas (entregas={len(Falso.entregas)})")
ent = Falso.entregas[0] if Falso.entregas else {}
ret = ent.get("retrato") or {}
ok(ret.get("cpu_pct") is not None, f"o retrato entregue MEDE a CPU (veio {ret.get('cpu_pct')!r})")
ok(ret.get("memoria_pct") is not None, f"e a memoria (veio {ret.get('memoria_pct')!r})")
ok(len(ret.get("discos") or []) >= 1, f"e o disco (veio {len(ret.get('discos') or [])} volume(s))")
ok(bool(ent.get("equipamento_uid")), f"a entrega leva a identidade do equipamento (veio {ent.get('equipamento_uid')!r})")
ok(ANEL_BORDO.exists() and ANEL_BORDO.read_text(encoding="utf-8").strip() != "",
   "o ponto da rodada ficou no ANEL local do bordo")
j_ent = json_de(ENTREGA.read_text(encoding="utf-8")) if ENTREGA.exists() else {}
ok(j_ent.get("ok") is True, f"o resultado da entrega foi gravado como ACEITO (veio {j_ent})")
ok(bool(j_ent.get("em")), f"com a hora da entrega (veio {j_ent.get('em')!r})")

print("\n(3) a tela do bordo conta a medida e a ENTREGA (nao o token) e o carimbo usa IDADE")
P_BORDO = porta_livre()
BASE_BORDO = f"http://127.0.0.1:{P_BORDO}"
env_ui = dict(env_bordo, LECSOR_BANCO=str(LONGE / "bordo.db"), LECSOR_PORTA_API=str(P_BORDO),
              LECSOR_BIND="127.0.0.1", LECSOR_SEM_AMBIENTE="1",
              LECSOR_AMBIENTE_ARQUIVO=str(LONGE / "ambiente-bordo.json"))
log_bordo = open(LONGE / "bordo-api.log", "wb")
pb = subprocess.Popen([sys.executable, str(FONTE / "api.py"), str(P_BORDO)], cwd=str(CASA),
                      env=env_ui, stdout=log_bordo, stderr=subprocess.STDOUT)
try:
    for _ in range(80):
        if pedir(BASE_BORDO, "/api/saude")[0] == 200:
            break
        time.sleep(0.5)
    d_bordo = json_de(pedir(BASE_BORDO, "/api/bordo")[1])
    s_bordo = d_bordo.get("saude") or {}
    resumo = s_bordo.get("resumo") or {}
    ag = d_bordo.get("agente") or {}
    entrega_ui = d_bordo.get("entrega_saude") or {}
    print(f"  ...  /api/bordo: estado={s_bordo.get('estado')!r} resumo={resumo} "
          f"agente=({ag.get('no_ar')}, em_idade_s={ag.get('em_idade_s')!r}) entrega={entrega_ui}")
    ok(bool(s_bordo.get("estado")), f"a tela do bordo recebe o ESTADO da saude medida (veio {s_bordo.get('estado')!r})")
    ok(resumo.get("medido") is True, f"e o resumo diz que a medida foi feita (veio {resumo})")
    ok(entrega_ui.get("medido") is True and entrega_ui.get("ok") is True,
       f"o card de conexao mede a ENTREGA (veio {entrega_ui})")
    ok(isinstance(ag.get("em_idade_s"), (int, float)) and 0 <= float(ag.get("em_idade_s")) < 300,
       f"o carimbo do agente vem como IDADE em segundos (veio {ag.get('em_idade_s')!r})")
    fonte_ui = (FONTE / ".." / "bordo" / "index.html")
    if not fonte_ui.exists():
        fonte_ui = RAIZ / "bordo" / "index.html"
    texto_ui = fonte_ui.read_text(encoding="utf-8", errors="replace")
    ok("idadeTexto(ag.em_idade_s" in texto_ui and "segundos(ag.em_em_segundos)" not in texto_ui,
       "a tela usa a IDADE (nao subtrai de Date.now(): era o '1798054491 s')")
finally:
    pb.terminate()
    try:
        pb.wait(timeout=15)
    except Exception:  # noqa: BLE001
        pass
    log_bordo.close()

# =====================================================================================
# (4)-(7) O TERRA: instalacao MIGRADA (banco antigo migrado no boot) recebe a entrega
# =====================================================================================
print("\n(4) instalacao MIGRADA: o banco nasce sem as colunas/tabelas novas e o boot migra")
P_T = porta_livre()
BASE_T = f"http://127.0.0.1:{P_T}"
BANCO = str(LONGE / "terra.db")
LIC_TERRA = LONGE / "licenca-terra.json"
LIC_TERRA.write_text(json.dumps({
    "chave": CHAVE, "licenca_id": "lic-terra", "embarcacao_id": EMB, "embarcacao_nome": EMB_NOME,
    "cliente_nome": "Empresa", "cliente_id": "emp", "status": "ativa", "maquina": "DESKTOP-83326N1",
    "terra_id": "servidor-2", "diretorio": BASE_T, "endereco": BASE_T, "terra_cache_endereco": BASE_T,
    "ativada_em": "2026-12-20T12:00:00+00:00",
}, ensure_ascii=False, indent=2), encoding="utf-8")
ANEL_T = LONGE / "anel-do-terra.jsonl"
env_terra = dict(os.environ, LECSOR_BANCO=BANCO, LECSOR_BIND="127.0.0.1", LECSOR_PORTA_API=str(P_T),
                 LECSOR_PAPEL="terra", LECSOR_LICENCA=str(LIC_TERRA), LECSOR_TOKEN_INGESTAO=TOKEN,
                 LECSOR_SEM_AMBIENTE="1", LECSOR_AMBIENTE_ARQUIVO=str(LONGE / "ambiente-terra.json"),
                 LECSOR_ESTADO=str(LONGE / "estado-terra"), LECSOR_SAUDE_HISTORICO=str(ANEL_T),
                 LECSOR_ENTREGA_SAUDE_ESTADO=str(ENTREGA), LECSOR_PORTA_LOCAL=str(P_T),
                 PYTHONUNBUFFERED="1")
log_terra = open(LONGE / "terra.log", "wb")


def sobe_terra() -> subprocess.Popen:
    p = subprocess.Popen([sys.executable, str(FONTE / "api.py"), str(P_T)], cwd=str(CASA),
                         env=env_terra, stdout=log_terra, stderr=subprocess.STDOUT)
    for _ in range(80):
        if pedir(BASE_T, "/api/saude")[0] == 200:
            return p
        time.sleep(0.5)
    return p


pt = sobe_terra()
try:
    if pedir(BASE_T, "/api/saude")[0] != 200:
        print("RESULTADO: 1 falha(s) — VERMELHO\n  - o terra nao subiu")
        sys.exit(1)
    # ... e o banco e' ENVELHECIDO: fora as colunas/tabelas que a D12/D14 trouxeram.
    pt.terminate()
    pt.wait(timeout=20)
    with sqlite3.connect(BANCO) as c:
        cols = [r[1] for r in c.execute("PRAGMA table_info(embarcacoes)")]
        tem_eq = bool(c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='equipamentos'")
                      .fetchone())
        for idx in [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='index' "
                                            "AND tbl_name='embarcacoes'")]:
            if idx.startswith("idx_embarcacoes") and "uid" in idx:
                c.execute(f'DROP INDEX IF EXISTS "{idx}"')
        if "uid" in cols:
            c.execute("ALTER TABLE embarcacoes DROP COLUMN uid")
        if tem_eq:
            c.execute("DROP TABLE equipamentos")
        c.commit()
        cols_depois = [r[1] for r in c.execute("PRAGMA table_info(embarcacoes)")]
        eq_depois = bool(c.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                                   "AND name='equipamentos'").fetchone())
    print(f"  ...  banco envelhecido: uid={'uid' in cols_depois} equipamentos={eq_depois}")
    ok("uid" not in cols_depois and not eq_depois, "o banco de prova estava mesmo SEM as colunas/tabelas novas")
    pt = sobe_terra()
    with sqlite3.connect(BANCO) as c:
        cols_mig = [r[1] for r in c.execute("PRAGMA table_info(embarcacoes)")]
        eq_mig = bool(c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='equipamentos'")
                      .fetchone())
    print(f"  ...  depois do boot: uid={'uid' in cols_mig} equipamentos={eq_mig}")
    ok("uid" in cols_mig, "o boot MIGROU o banco (a coluna de identidade estavel voltou)")
    ok(eq_mig, "e a tabela de equipamentos voltou")

    print("\n  ...  o BORDO entrega no TERRA migrado (o mesmo retrato medido na rodada do agente)")
    st_d, c_d = pedir(BASE_T, "/api/saude-do-bordo",
                      {"embarcacao_id": EMB, "equipamento_uid": ent.get("equipamento_uid") or "eq-1",
                       "equipamento": "Engenharia01", "app": "bordo", "retrato": ret}, token=TOKEN)
    print(f"  ...  entrega: [{st_d}] {c_d[:120]}")
    ok(st_d == 200, f"a entrega foi aceita pelo terra migrado ([{st_d}])")

    d: dict = {}
    for _ in range(20):
        d = json_de(pedir(BASE_T, "/terra/dados")[1])
        bordo = d.get("bordo") or {}
        if bordo.get("estado") == "conectado":
            break
        time.sleep(0.5)
    id_ = d.get("identidade") or {}
    bordo = d.get("bordo") or {}
    print(f"  ...  front: estado={bordo.get('estado')!r} ultimo={bordo.get('ultimo_sinal_texto')!r} "
          f"empresa={id_.get('empresa')!r} ({id_.get('empresa_onde')!r}/{id_.get('empresa_falta')!r}) "
          f"saude={d.get('saude')}")
    ok(bordo.get("estado") == "conectado", f"o front do terra diz BORDO CONECTADO (veio {bordo.get('estado')!r})")
    ok(bool(bordo.get("ultimo_sinal_texto")), f"e mostra o ULTIMO SINAL (veio {bordo.get('ultimo_sinal_texto')!r})")
    ok(not (bordo.get("causa") or ""), f"sem causa de falta (veio {bordo.get('causa')!r})")

    print("\n(5) D13-F2: a EMPRESA sai do cadastro desta instalacao ou da LICENCA (nunca 'nao medida' por 401)")
    ok(id_.get("empresa") == "Empresa",
       f"a empresa aparece (veio {id_.get('empresa')!r} de {id_.get('empresa_onde')!r})")
    ok(id_.get("empresa_onde") in ("cadastro", "licença", "licenca"),
       f"e a tela diz de ONDE veio (veio {id_.get('empresa_onde')!r})")
    ok(not (id_.get("empresa_falta") or ""), "sem motivo de falta quando o dado existe")

    print("\n(6) D13-F3: o anel da saude DESTA instalacao e' escrito no papel terra (disco medido)")
    serie = json_de(pedir(BASE_T, "/api/bordo/serie?pontos=5")[1])
    pontos = len(serie.get("pontos") or [])
    print(f"  ...  /api/bordo/serie: {pontos} ponto(s) (origem {serie.get('origem')!r})")
    ok(pontos >= 1, f"o anel local desta instalacao tem ponto medido (veio {pontos})")

    print("\n(7) D13-F4: o carimbo sai no FUSO DESTA MAQUINA (nao em UTC)")
    em = str((json_de(pedir(BASE_T, '/api/saude-do-bordo?embarcacao_id=' + EMB)[1]).get("atual") or {})
             .get("recebido_em") or "")
    esperado = ""
    if em:
        q = dt.datetime.fromisoformat(em.replace("Z", "+00:00"))
        esperado = (q.astimezone() if q.tzinfo else q).strftime("%d/%m %H:%M")
    print(f"  ...  recebido_em={em!r} -> esperado no fuso local {esperado!r}; a tela escreveu "
          f"{bordo.get('ultimo_sinal_texto')!r} (UTC seria {em[11:16]!r})")
    ok(bool(esperado) and bordo.get("ultimo_sinal_texto") == esperado,
       "o carimbo da tela esta no fuso DESTA maquina")

    print("\n(8) D13-F5: sem entrega nenhuma, a tela NOMEIA a causa")
    import front_do_terra

    def buscar_seco(rota: str) -> dict:
        if rota.startswith("/api/licenca"):
            return {"embarcacao_id": EMB, "embarcacao_nome": EMB_NOME, "chave_ultimos4": "7UBN"}
        return {}

    seco = front_do_terra.montar_dados(buscar_seco)
    causa = str((seco.get("bordo") or {}).get("causa") or "")
    print(f"  ...  sem nenhuma medida: estado={(seco.get('bordo') or {}).get('estado')!r} causa={causa!r}")
    ok((seco.get("bordo") or {}).get("estado") == "nunca_visto", "sem entrega o estado e' nunca_visto")
    ok(EMB in causa and bool(causa),
       f"e a causa NOMEIA a embarcacao sem entrega (veio {causa!r})")
finally:
    for p in (pt,):
        try:
            p.terminate()
            p.wait(timeout=15)
        except Exception:  # noqa: BLE001
            pass
    log_terra.close()
    srv.shutdown()

print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou — a medida nasce e sai mesmo com o lado terra recusando flag/ordens, a tela do "
      "bordo conta o que mediu e a entrega que houve, o carimbo esta em segundos, o terra migrado recebe e "
      "mostra BORDO CONECTADO, a empresa e o anel do terra aparecem e o carimbo sai no fuso da maquina")
