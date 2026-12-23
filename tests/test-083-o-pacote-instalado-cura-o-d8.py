"""Prova NA MAQUINA INSTALADA (073 D8): o pacote real do terra, ja' ativado com endereco fantasma.

Roda exatamente o `.exe` do pacote (`desktop/dist/terra/win-unpacked/LECSOR-Terra.exe`) contra um
LADO TERRA local (diretorio de verdade), com a licenca que a maquina do dono tinha: endereco gravado
`http://10.10.100.63:8085` (porta onde nada escuta) e SEM token de ingestao.

Mede a saude do terra pelo proprio app: `sou_o_lado_terra`, `papel`, `de_pe`, `faltando`, e se o
endereco guardado deixou de ser o fantasma. Devolve codigo 1 se nao fechar.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

RAIZ = pathlib.Path("C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video")
# Por padrao, o pacote RECEM-CONSTRUIDO (dist/terra/win-unpacked). Para provar no APP INSTALADO
# (NSIS), aponte LECSOR_PROVA_EXE/LECSOR_PROVA_PAC para %LOCALAPPDATA%\Programs\LECSOR-Terra\...
EXE = pathlib.Path(os.environ.get("LECSOR_PROVA_EXE")
                   or RAIZ / "desktop" / "dist" / "terra" / "win-unpacked" / "LECSOR-Terra.exe")
PAC = pathlib.Path(os.environ.get("LECSOR_PROVA_PAC")
                   or RAIZ / "desktop" / "dist" / "terra" / "win-unpacked" / "resources" / "servidor" / "ground")
sys.path.insert(0, str(RAIZ / "ground"))
LONGE = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-instalada-082-"))
USR = LONGE / "userdata"
USR.mkdir(parents=True, exist_ok=True)
BANCO_D = str(LONGE / "central.db")
LIC = str(USR / "licenca.json")
AMB = str(USR / "ambiente.json")
CHAVE = "AZVC-44ZE-RCMX-7UBN"
FANTASMA = "http://10.10.100.63:8085"
falhas: list[str] = []

s = socket.socket()
s.bind(("127.0.0.1", 0))
PORTA_D = s.getsockname()[1]
s.close()
BASE_D = f"http://127.0.0.1:{PORTA_D}"
BASE_APP = "http://127.0.0.1:8765"


def porta_ocupada(porta: int) -> tuple[bool, str]:
    """A bancada esta' LIMPA? Um processo preso na porta faz a prova medir o processo ANTIGO (medido em
    23/12/2026: `sou_o_lado_terra=False` + 401 porque o app do teste nao conseguia abrir o :8765)."""
    s = socket.socket()
    try:
        s.settimeout(1.0)
        if s.connect_ex(("127.0.0.1", porta)) == 0:
            return True, "alguem JA' escuta em 127.0.0.1:%d" % porta
    finally:
        s.close()
    return False, ""


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def pedir(url: str, dados: dict | None = None, timeout: float = 5.0) -> tuple[int, str]:
    corpo = json.dumps(dados).encode() if dados is not None else None
    req = urllib.request.Request(url, data=corpo, method="POST" if corpo else "GET")
    if corpo:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return 0, f"{type(e).__name__}: {e}"


def anuncio(base: str) -> dict:
    try:
        return json.loads(pedir(base + "/api/saude")[1]).get("anuncio") or {}
    except Exception:  # noqa: BLE001
        return {}


def porta_de(endereco: str) -> int:
    bruto = (endereco or "").strip().rstrip("/")
    for p in ("http://", "https://"):
        if bruto.startswith(p):
            bruto = bruto[len(p):]
    try:
        return int(bruto.rpartition(":")[2]) if ":" in bruto else 80
    except ValueError:
        return 0


log_c = open(LONGE / "central.log", "wb")
log_a = open(LONGE / "app.log", "wb")


if not EXE.exists():
    print(f"SEM PACOTE INSTALADO ({EXE}) — construa desktop/ antes; prova pulada")
    raise SystemExit(0)

print("(0) o PACOTE instalado carrega o codigo corrigido (md5 do codigo empacotado x repo)")
import hashlib as _hl


def md5(p: pathlib.Path) -> str:
    return _hl.md5(p.read_bytes()).hexdigest() if p.exists() else "(ausente)"


# O md5 so' compara o pacote com o REPOSITORIO DA MESMA VERSAO. Quando a arvore de trabalho ja' esta' a
# frente (codigo novo ainda sem build), a comparacao nao diz nada: marca PULADO em vez de falha — o que
# nao pode e' dar VERDE comparando versoes diferentes.
VER_REPO = (RAIZ / "VERSION").read_text(encoding="utf-8").strip()
VER_PAC = ""
try:
    for cand in PAC.rglob("VERSION"):
        VER_PAC = cand.read_text(encoding="utf-8").strip()
        break
    if not VER_PAC:
        VER_PAC = (PAC.parent / "VERSION").read_text(encoding="utf-8").strip()
except OSError:
    VER_PAC = ""
print(f"versao do pacote: {VER_PAC!r} | versao do repositorio: {VER_REPO!r}")
try:
    sujo = subprocess.run(["git", "-C", str(RAIZ), "status", "--porcelain", "ground"],
                          capture_output=True, text=True, timeout=20).stdout.strip()
except Exception:  # noqa: BLE001
    sujo = ""
if VER_PAC and VER_PAC != VER_REPO:
    print(f"  PULADO o md5: o pacote e' o {VER_PAC} e o repositorio ja' esta' no {VER_REPO} "
          f"(codigo novo ainda sem build) — refaca o build e rode de novo")
elif sujo:
    print("  PULADO o md5: a arvore de trabalho tem codigo NAO construido neste pacote "
          "(git status em ground/):")
    for l in sujo.splitlines()[:6]:
        print("    " + l)
    print("    — refaca o build e rode de novo para comparar de verdade")
else:
    for nome in ("api.py", "repasse.py", "licenca.py"):
        ok(md5(PAC / nome) == md5(RAIZ / "ground" / nome) and md5(PAC / nome) != "(ausente)",
           f"{nome} empacotado == repo ({md5(PAC / nome)[:12]})")

pc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(PORTA_D)], cwd=str(RAIZ),
                      env=dict(os.environ, LECSOR_BANCO=BANCO_D, LECSOR_BIND="127.0.0.1",
                               LECSOR_PORTA_API=str(PORTA_D), LECSOR_SEM_AMBIENTE="1",
                               LECSOR_AMBIENTE_ARQUIVO=str(LONGE / "amb-d.json"),
                               PYTHONUNBUFFERED="1"),
                      stdout=log_c, stderr=subprocess.STDOUT)
pa = None
try:
    for _ in range(40):
        if pedir(BASE_D + "/api/saude", timeout=3)[0] == 200:
            break
        time.sleep(0.5)
    c = sqlite3.connect(BANCO_D)
    c.row_factory = sqlite3.Row
    c.execute("INSERT OR REPLACE INTO clientes (id,nome,ativo) VALUES ('emp','Empresa Exemplo',1)")
    c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) "
              "VALUES ('emb-notebook','emp','Notebook','ativa')")
    import terras
    import licenca as licenca_modulo
    tid = terras.criar(c, "Terra do Notebook", "fisico", terra_id="servidor-2")["terra"]["id"]
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id='emb-notebook'", (tid,))
    ch = licenca_modulo.normalizar(CHAVE)
    c.execute("INSERT OR REPLACE INTO licencas (id,chave,embarcacao_id,status,chave_hash,chave_ultimos4,"
              "validade_tipo,maquinas_max) VALUES ('lic-notebook',?,?,'ativa',?,?,'indeterminada',1)",
              (ch, "emb-notebook", hashlib.sha256(ch.encode()).hexdigest(), ch[-4:]))
    c.commit()
    c.close()
    print(f"lado terra central em {BASE_D}; licenca ativa sem token")

    # O ESTADO DA MAQUINA DO DONO: licenca ativada com o endereco FANTASMA (8085) e sem token.
    pathlib.Path(LIC).write_text(json.dumps({
        "chave": ch, "licenca_id": "lic-notebook", "embarcacao_id": "emb-notebook",
        "embarcacao_nome": "Notebook", "cliente_id": "emp", "cliente_nome": "Empresa Exemplo",
        "validade_tipo": "indeterminada", "validade_em": "", "status": "ativa", "motivo": "",
        "maquina": socket.gethostname(), "terra_id": tid, "diretorio": BASE_D,
        "endereco": FANTASMA, "ativada_em": "2026-12-22T12:00:00+00:00",
        "conferida_em": "2026-12-22T12:00:00+00:00", "origem": "terra"}, ensure_ascii=False, indent=2),
        encoding="utf-8")

    env_app = dict(os.environ, LECSOR_PAPEL="terra", LECSOR_LICENCA=LIC, LECSOR_LADO_TERRA_API=BASE_D,
                   LECSOR_AMBIENTE_ARQUIVO=AMB, LECSOR_BANCO=str(USR / "pipeline.db"),
                   LECSOR_SEM_AMBIENTE="1", ELECTRON_ENABLE_LOGGING="1")
    for k in ("LECSOR_TOKEN_INGESTAO", "LECSOR_ENDERECO_PUBLICO", "LECSOR_PORTA_API", "LECSOR_BIND"):
        env_app.pop(k, None)
    ocupada, motivo = porta_ocupada(8765)
    if ocupada:
        print(f"RESULTADO: 1 falha(s) — VERMELHO\n  - bancada suja: {motivo} — encerre o processo preso "
              f"na porta e rode de novo (a prova mediria o processo antigo)")
        sys.exit(1)
    print(f"abrindo o APP INSTALADO (LECSOR-Terra.exe do pacote {(RAIZ / 'VERSION').read_text(encoding='utf-8').strip()}) ...")
    pa = subprocess.Popen([str(EXE), f"--user-data-dir={USR}"], env=env_app,
                          stdout=log_a, stderr=subprocess.STDOUT)

    an = {}
    pronto = False
    for _ in range(80):
        st, _ = pedir(BASE_APP + "/api/saude", timeout=3)
        if st == 200:
            pronto = True
            an = anuncio(BASE_APP)
            guardado = ""
            try:
                guardado = str(json.loads(pathlib.Path(LIC).read_text(encoding="utf-8")).get("endereco") or "")
            except Exception:  # noqa: BLE001
                pass
            if an.get("de_pe") and an.get("sou_o_lado_terra") and porta_de(guardado) == 8765:
                break
        time.sleep(1.0)
    ok(pronto, "o app instalado subiu e responde em 127.0.0.1:8765")
    print("\n(1) a instalacao se declara LADO TERRA")
    ok(bool(an.get("sou_o_lado_terra")), f"sou_o_lado_terra={an.get('sou_o_lado_terra')!r}")
    ok("lado terra" in str(an.get("papel") or ""), f"papel={an.get('papel')!r}")
    print("\n(2) o anuncio esta' DE PE no endereco onde escuta")
    ok(bool(an.get("de_pe")) and not (an.get("faltando") or []),
       f"de_pe={an.get('de_pe')!r} faltando={an.get('faltando')!r} token={an.get('token')!r}")
    guardado = ""
    try:
        guardado = str(json.loads(pathlib.Path(LIC).read_text(encoding="utf-8")).get("endereco") or "")
    except Exception:  # noqa: BLE001
        pass
    print(f"  ...  endereco guardado: {guardado!r} (antes {FANTASMA!r})")
    ok(guardado != FANTASMA and porta_de(guardado) == 8765,
       "o endereco guardado deixou de ser o 8085 fantasma e aponta a porta do app (8765)")
    print("\n(3) o token de ingestao foi provisionado no ambiente da instalacao")
    token = ""
    try:
        token = str(json.loads(pathlib.Path(AMB).read_text(encoding="utf-8"))
                    .get("LECSOR_TOKEN_INGESTAO") or "").strip()
    except Exception:  # noqa: BLE001
        pass
    ok(len(token) > 20, f"token guardado ({len(token)} caracteres)")
    print("\n(4) a entrega do bordo e' atendida por ESTE app")
    st, _ = pedir(BASE_APP + "/api/saude-do-bordo",
                  {"embarcacao_id": "emb-notebook",
                   "retrato": {"maquina": socket.gethostname(), "versao_app": "0.86.0", "cpu_pct": 9.0}},
                  timeout=8)
    ok(st in (200, 401), f"a rota de entrega existe e responde (HTTP {st})")
    if token:
        req = urllib.request.Request(BASE_APP + "/api/saude-do-bordo",
                                     data=json.dumps({"embarcacao_id": "emb-notebook",
                                                      "retrato": {"maquina": socket.gethostname(),
                                                                  "versao_app": "0.86.0"}}).encode(),
                                     headers={"Content-Type": "application/json",
                                              "Authorization": "Bearer " + token}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                st = r.status
        except Exception as e:  # noqa: BLE001
            st = getattr(e, "code", 0)
        ok(st == 200, f"o bordo entrega COM o token no endereco anunciado (HTTP {st})")
finally:
    for p in (pa, pc):
        if p is not None:
            p.terminate()

print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou")
