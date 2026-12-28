"""074 F8 (prova) — a INSTALACAO nao pode apagar gravacao, e a migracao nao pode perder bloco.

Medido no aceite da 0.88.0 (Muse, 28/12/2026 12:41): a pasta escolhida ficou DENTRO da pasta do aplicativo
(`resources/servidor/ground/hd`) e o instalador substituiu a pasta inteira — os ~19 GB de blocos de 26 a
28/12 sumiram, o acervo recomecou do zero as 12:41 ("75,2 MB desde 28/12 12:41:46"). Em cliente real isso e'
perda de gravacao em TODA atualizacao.

Esta prova mede, por `arquivo:linha` e com pastas de verdade:
  (1) escolha SEM disco NAO cai dentro da pasta do aplicativo (hoje cai: `gravacao_continua.py:636`);
  (2) escolha de pasta DENTRO do aplicativo/disco do app e' RECUSADA com motivo nomeado;
  (3) o PACOTE nao leva o acervo para dentro de si (`desktop/package.json`, `extraResources`);
  (4) a MIGRACAO declarada move TUDO o que o acervo antigo tem (subpastas por camera, indices), sem perder um
      arquivo — hoje `migrar_acervo_antigo()` so' move `bloco-*.mp4` do nivel de cima (`:766-786`).

Tem de FALHAR antes do conserto e passar depois.
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

CASA = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-f8-casa-"))
PACOTE = CASA / "programas" / "LECSOR"          # a "pasta do aplicativo" da prova (resources/servidor)
ANTIGO = PACOTE / "ground" / "hd"               # o acervo que HOJE mora dentro do pacote (padrao ate' 0.34.0)
NOVO = CASA / "gravacoes"                       # a pasta escolhida
MB = 1024 * 1024
falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


PACOTE.mkdir(parents=True, exist_ok=True)
CONFIG = CASA / "config.json"
os.environ["LOCALAPPDATA"] = str(CASA)
os.environ["LECSOR_HD_CONFIG"] = str(CONFIG)
os.environ["LECSOR_HD_ANTIGO_DIR"] = str(ANTIGO)
os.environ["LECSOR_GRAVACAO_CONTINUA"] = "0"
os.environ.pop("LECSOR_HD_DIR", None)
os.environ.pop("LECSOR_MIGRAR_ACERVO_ANTIGO", None)

import gravacao_continua as g  # noqa: E402

g.RAIZ = PACOTE     # o "aplicativo instalado" da prova — nada aqui toca a pasta do produto de verdade

print("(1) escolha SEM disco NAO cai dentro da pasta do aplicativo")
r1 = g.definir_escolha("", 50)
p1 = pathlib.Path(str(r1.get("pasta") or ""))
print(f"  ...  definir_escolha('', 50) -> ok={r1.get('ok')} pasta={p1}")
ok(bool(r1.get("ok")), f"a escolha sem disco e' aceita (motivo={str(r1.get('motivo'))[:70]!r})")
try:
    p1.resolve().relative_to(PACOTE.resolve())
    dentro = True
except ValueError:
    dentro = False
ok(not dentro, "a pasta da escolha NAO esta' dentro da pasta do aplicativo")
ok(g.acervo_fora_do_aplicativo() is True, "`acervo_fora_do_aplicativo()` confirma: a atualizacao nao apaga o acervo")

print("\n(2) escolha DENTRO do aplicativo e' recusada com motivo NOMEADO")
r2 = g.definir_escolha(str(PACOTE), 50)
print(f"  ...  definir_escolha(disco=o proprio aplicativo) -> ok={r2.get('ok')} motivo={str(r2.get('motivo'))[:110]!r}")
ok(r2.get("ok") is False, "escolher o disco/pasta onde o aplicativo esta' instalado e' RECUSADO")
motivo2 = str(r2.get("motivo") or "").lower()
ok(("aplicativo" in motivo2 or "instalacao" in motivo2 or "instalado" in motivo2),
   f"o motivo NOMEIA o problema (veio {str(r2.get('motivo'))[:90]!r})")

print("\n(3) o PACOTE nao leva o acervo para dentro de si (desktop/package.json)")
pac = json.loads((RAIZ / "desktop" / "package.json").read_text(encoding="utf-8"))
extras = ((pac.get("build") or {}).get("extraResources") or [])
ground = [e for e in extras if str(e.get("to") or "").replace("\\", "/").rstrip("/") == "servidor/ground"]
ok(bool(ground), "existe o extraResources de `../ground` -> `servidor/ground`")
filtro = []
for e in ground:
    filtro += [str(f) for f in (e.get("filter") or [])]
print(f"  ...  filtro do extraResources: {filtro}")
ok(any(f.replace("\\", "/").strip().lstrip("!").rstrip("/").split("/")[0] == "hd" for f in filtro if f.strip()),
   "o filtro EXCLUI a pasta `hd` (o acervo nao vai para dentro do pacote)")

print("\n(4) a migracao DECLARADA move TUDO — subpastas por camera e indices inclusive — sem perder arquivo")
def grava(p: pathlib.Path, tamanho: int) -> pathlib.Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "wb") as f:
        f.write(b"\0" * tamanho)
    return p

grava(ANTIGO / "bloco-20261226-100000.mp4", 60 * MB)
grava(ANTIGO / "bloco-20261227-100000.mp4", 60 * MB)
grava(ANTIGO / "blocos" / "cam-345f" / "bloco-20261228-090000.mp4", 5 * MB)   # subpasta por camera
grava(ANTIGO / "indice.json", 1024)
antes = sorted(str(p.relative_to(ANTIGO)) for p in ANTIGO.rglob("*") if p.is_file())
print(f"  ...  acervo antigo (dentro do pacote): {len(antes)} arquivo(s) -> {antes}")
os.environ["LECSOR_HD_DIR"] = str(NOVO)
os.environ["LECSOR_MIGRAR_ACERVO_ANTIGO"] = "1"
mig = g.migrar_acervo_antigo()
os.environ.pop("LECSOR_MIGRAR_ACERVO_ANTIGO", None)
# o proprio log da gravacao nasce no destino: a comparacao e' do ACERVO, nao do log
depois = sorted(str(p.relative_to(NOVO)) for p in NOVO.rglob("*")
                if p.is_file() and not str(p.relative_to(NOVO)).startswith("log")) if NOVO.exists() else []
restou = sorted(str(p.relative_to(ANTIGO)) for p in ANTIGO.rglob("*") if p.is_file())
print(f"  ...  migrar_acervo_antigo() -> moveram={mig.get('moveram')} motivo={str(mig.get('motivo'))[:70]!r}")
print(f"  ...  no destino: {depois}")
ok(antes == depois, f"os MESMOS arquivos chegaram no destino ({len(antes)} antes, {len(depois)} depois)")
ok(not restou, f"nao sobrou arquivo no acervo antigo (restou {restou})")
ok(int(mig.get("moveram") or 0) == len(antes), f"a contagem declarada bate ({mig.get('moveram')} de {len(antes)})")
ok(sorted(p.name for p in NOVO.rglob("*.mp4")) == sorted(["bloco-20261226-100000.mp4", "bloco-20261227-100000.mp4",
                                                          "bloco-20261228-090000.mp4"]),
   "os blocos (inclusive o da subpasta por camera) estao no destino")
ok((NOVO / "indice.json").exists(), "o indice do acervo tambem foi (nao se perde o que nao e' bloco)")
ok(pathlib.Path(str(mig.get("destino") or "")) == NOVO or mig.get("destino") in (None, ""),
   "a migracao declara o destino")

shutil.rmtree(CASA, ignore_errors=True)
print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou — o acervo nasce fora do aplicativo, escolher a pasta do app e' recusado com motivo "
      "nomeado, o pacote nao leva o acervo e a migracao declarada move tudo sem perder arquivo")
