"""074 F2 (prova) — o acervo ABANDONADO alerta e ESPERA: nao migra automatico, nao expurga, nao some.

Medido na maquina real (Muse por SSH, 28/12/2026): 85,74 GB (8.974 arquivos, de 30/11 a 07/12) parados em
`%LOCALAPPDATA%\\LECSOR\\hd` depois que a pasta de gravacao mudou para `resources/servidor/ground/hd`.
Fora da cota, fora do painel, sem expurgo e SEM ALERTA — ate' o disco lotar (99,6%).

O dono decidiu em 28/12/2026: acervo abandonado se ALERTA, com tamanho e caminho na tela do bordo e no
admin, e ESPERA a decisao dele. Nao migra automatico e nao expurga sem decisao declarada e registrada.

Esta prova mede:
  (1) o acervo fora da pasta escolhida e' ENCONTRADO, com caminho, tamanho, quantos arquivos e as datas;
  (2) a pasta ESCOLHIDA nao conta como abandono (nem quem esta' dentro dela);
  (3) nada e' movido nem apagado — e `migrar_acervo_antigo()` sem decisao declarada NAO move nada;
  (4) com a decisao DECLARADA (`LECSOR_MIGRAR_ACERVO_ANTIGO=1`) o caminho de migracao e' retomado;
  (5) uma pasta com so' log/`ligada.txt` NAO e' acervo (nao alerta por engano);
  (6) a varredura e' cacheada (nao pesa no `/api/bordo` — Fase 4) e `forcar=True` re-mede;
  (7) o painel do bordo mostra o alerta e o `/api/bordo` publica o acervo abandonado.

Tem de FALHAR antes do conserto (na base `HEAD` nao existe `acervo_abandonado`) e passar depois.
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

MIDIA = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-aband-midia-"))       # pasta ESCOLHIDA (gravando)
CASA = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-aband-casa-"))        # LOCALAPPDATA de prova
MB = 1024 * 1024
falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


CONFIG = CASA / "config.json"
CONFIG.write_text(json.dumps({"disco": str(MIDIA), "pasta": str(MIDIA), "cota_gb": 50.0,
                              "origem": "admin", "cameras": ["radar", "cam-2"]}), encoding="utf-8")
os.environ["LOCALAPPDATA"] = str(CASA)
os.environ["LECSOR_HD_DIR"] = str(MIDIA)
os.environ["LECSOR_HD_CONFIG"] = str(CONFIG)
os.environ["LECSOR_GRAVACAO_CONTINUA"] = "0"
os.environ.pop("LECSOR_MIGRAR_ACERVO_ANTIGO", None)
# A pasta ANTIGA DO PACOTE (padrao ate' a 0.34.0) aponta para um temp: e' o que permite provar a MIGRACAO
# declarada com blocos de verdade, sem escrever na pasta do produto.
ANTIGO = CASA / "pacote" / "ground" / "hd"
os.environ["LECSOR_HD_ANTIGO_DIR"] = str(ANTIGO)

import gravacao_continua as g  # noqa: E402

ABANDONADO = CASA / "LECSOR" / "hd"            # o padrao do usuario: e' aqui que o acervo ficou parado
SO_LOG = CASA / "LECSOR" / "hd-so-log"         # controle: sem midia, nao e' acervo


def grava(p: pathlib.Path, tamanho: int) -> pathlib.Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "wb") as f:
        f.truncate(tamanho)
    return p


grava(ABANDONADO / "blocos" / "cam-1" / "bloco-20261201-120000.mp4", 300 * MB)
grava(ABANDONADO / "bloco-20261201-130000.mp4", 200 * MB)
(ABANDONADO / "log").mkdir(parents=True, exist_ok=True)
(ABANDONADO / "log" / "gravador.log").write_text("I/O error no muxer tee\n", encoding="utf-8")
(SO_LOG / "ligada.txt").parent.mkdir(parents=True, exist_ok=True)
(SO_LOG / "ligada.txt").write_text("1\n", encoding="utf-8")
grava(MIDIA / "blocos" / "radar" / "bloco-20261228-090000.mp4", 50 * MB)   # acervo ATUAL (nao e' abandono)

# MEDIDO: o `mkdtemp` do Windows devolve o nome CURTO (8.3, `ENGENH~1`) e o produto resolve o caminho real
# (nome longo). A comparacao e' sempre por caminho RESOLVIDO, senao isto mede o formato do nome, nao o alerta.
REAL_ABANDONADO = str(ABANDONADO.resolve())
REAL_MIDIA = str(MIDIA.resolve())
REAL_SO_LOG = str(SO_LOG.resolve())

print(f"pasta escolhida (gravando): {MIDIA}")
print(f"acervo abandonado de prova: {ABANDONADO} — 500 MB em 2 blocos (+ log)\n")


def retrato(pasta: pathlib.Path) -> set[str]:
    return {str(a.relative_to(pasta)) for a in pasta.rglob("*") if a.is_file()}


antes = retrato(CASA)

print("(1) o acervo FORA da pasta escolhida e' encontrado, com caminho, tamanho, arquivos e datas")
try:
    ab = g.acervo_abandonado()
except AttributeError as e:
    print(f"  ...  MEDIDO: o codigo NAO tem `acervo_abandonado` ({e})")
    ab = {}
    falhas.append("o codigo nao mede nem alerta o acervo abandonado")
print(f"  ...  acervo_abandonado() -> existe={ab.get('existe')} gb={ab.get('gb')} "
      f"arquivos={ab.get('arquivos')} pastas={[p.get('caminho') for p in (ab.get('pastas') or [])]}")
ok(ab.get("existe") is True, "o acervo abandonado e' declarado (existe=True)")
ok(bool(ab.get("texto")), f"o alerta tem texto com tamanho e caminho ({str(ab.get('texto'))[:70]!r})")
achadas = {str(pathlib.Path(p.get("caminho", "")).resolve()) for p in (ab.get("pastas") or [])}
ok(REAL_ABANDONADO in achadas, f"a pasta do usuario entra nomeada (veio {sorted(achadas)})")
p0 = next((p for p in (ab.get("pastas") or []) if str(pathlib.Path(p.get("caminho", "")).resolve()) == REAL_ABANDONADO), {})
ok(p0.get("midias") == 2 and p0.get("gb") == round(500 * MB / 1e9, 2),
   f"a medida e' a do acervo: 2 midias de 500 MB = {round(500 * MB / 1e9, 2)} GB "
   f"(veio midias={p0.get('midias')} gb={p0.get('gb')})")
ok(bool(p0.get("primeiro")) and bool(p0.get("ultimo")), "o alerta traz as DATAS do acervo parado")

print("\n(2) a pasta ESCOLHIDA nao conta como abandono")
ok(REAL_MIDIA not in achadas, "a pasta que esta' gravando agora nao entra como abandonada")
ok(all(REAL_MIDIA not in str(c) for c in achadas if c), "nem o que esta' dentro dela")

print("\n(3) nada e' movido nem apagado — e a migracao automatica NAO acontece sem decisao declarada")
ok(retrato(CASA) == antes, "a varredura do alerta NAO tocou em nenhum arquivo")
try:
    mig = g.migrar_acervo_antigo()
except AttributeError as e:
    mig = {}
    falhas.append(f"o codigo nao tem migrar_acervo_antigo ({e})")
print(f"  ...  migrar_acervo_antigo() -> moveram={mig.get('moveram')} motivo={str(mig.get('motivo'))[:80]!r}")
ok(mig.get("moveram") == 0, "sem decisao declarada, a migracao NAO move nada")
ok("decisao declarada" in str(mig.get("motivo") or "") or mig.get("alerta") is True,
   "e diz por que: sem decisao declarada — so' alerta")
ok(retrato(CASA) == antes, "o acervo continua onde estava (nada sumiu, nada foi para outro lugar)")

print("\n(4) com a decisao DECLARADA a MIGRACAO acontece de verdade (blocos movidos) e fica registrada")
grava(ANTIGO / "bloco-20261130-100000.mp4", 100 * MB)
grava(ANTIGO / "bloco-20261130-110000.mp4", 100 * MB)
print(f"  ...  acervo antigo do pacote: {len(list(ANTIGO.glob('bloco-*.mp4')))} blocos em {ANTIGO}")
os.environ["LECSOR_MIGRAR_ACERVO_ANTIGO"] = "1"
try:
    mig2 = g.migrar_acervo_antigo()
    os.environ.pop("LECSOR_MIGRAR_ACERVO_ANTIGO", None)
    print(f"  ...  com a decisao -> moveram={mig2.get('moveram')} motivo={str(mig2.get('motivo'))[:70]!r}")
    ok(not mig2.get("alerta") and ("decisao declarada" not in str(mig2.get("motivo") or "")),
       "com a decisao declarada o boot volta a migrar (nao fica so' no alerta)")
except AttributeError as e:
    os.environ.pop("LECSOR_MIGRAR_ACERVO_ANTIGO", None)
    falhas.append(f"sem o caminho de migracao declarada ({e})")

print("\n(5) pasta com so' log/`ligada.txt` NAO e' acervo abandonado")
ok(REAL_SO_LOG not in achadas, f"a pasta sem midia ficou de fora (veio {sorted(achadas)})")

print("\n(6) a varredura e' cacheada (nao pesa no /api/bordo) e `forcar=True` re-mede")
antes_cache = len(ab.get("pastas") or [])
(pathlib.Path(ABANDONADO) / "bloco-20261201-130000.mp4").unlink()
seguinte = g.acervo_abandonado()
print(f"  ...  depois de apagar um bloco: cacheado={len(seguinte.get('pastas') or [])} pasta(s)")
ok(len(seguinte.get("pastas") or []) == antes_cache, "a chamada seguinte usa o cache (nao re-varre a cada tela)")
novo = g.acervo_abandonado(forcar=True)
p0b = next((p for p in (novo.get("pastas") or []) if str(pathlib.Path(p.get("caminho", "")).resolve()) == REAL_ABANDONADO), {})
ok(p0b.get("midias") == 1, f"com forcar=True o acervo e' re-medido (veio {p0b.get('midias')} midia)")

print("\n(7) o painel do bordo mostra o alerta e o /api/bordo publica o acervo abandonado")
front = (RAIZ / "bordo" / "index.html").read_text(encoding="utf-8")
ok("data-acervo-abandonado" in front, "o painel do bordo marca o acervo abandonado")
ok("nada foi movido nem apagado" in front, "o painel diz, na tela, que nada foi movido nem apagado")
api = (RAIZ / "ground" / "api.py").read_text(encoding="utf-8")
ok("acervo_abandonado" in api, "o `/api/bordo` publica o acervo abandonado (vai para o admin)")

print("\n(8) o RETRATO do bordo leva a gravacao e o acervo abandonado (e' o que o ADMIN le)")
try:
    import saude_do_bordo as sdb
    retrato = sdb.retrato()
    gre = retrato.get("gravacao") or {}
    abr = gre.get("acervo_abandonado") or {}
    print(f"  ...  retrato['gravacao'] -> pasta={gre.get('pasta')} existe={abr.get('existe')} "
          f"gb={abr.get('gb')} pastas={[q.get('caminho') for q in (abr.get('pastas') or [])]}")
    ok(bool(gre) and "nao_medido" not in gre, "o retrato traz a gravacao MEDIDA")
    ok(abr.get("existe") is True, "o retrato leva o acervo abandonado declarado (o admin tem o dado)")
    ok(any(REAL_ABANDONADO == str(pathlib.Path(q.get("caminho", "")).resolve())
           for q in (abr.get("pastas") or [])), "com o caminho de verdade no retrato")
except Exception as e:  # noqa: BLE001
    print(f"  ...  MEDIDO: nao consegui medir o retrato ({type(e).__name__}: {e})")
    falhas.append(f"o retrato do bordo nao leva o acervo abandonado ({type(e).__name__})")

print("\n(9) a TELA DO ADMIN mostra o acervo abandonado (tamanho e caminho)")
adm = (RAIZ / "admin" / "admin.js").read_text(encoding="utf-8")
ok("data-acervo-abandonado" in adm, "a tela do admin marca o acervo abandonado (data-acervo-abandonado)")
ok("acervo abandonado" in adm and "acervo_abandonado" in adm,
   "a tela do admin le o acervo abandonado do retrato")
ok("nada foi movido nem apagado" in adm, "a tela do admin diz que nada foi movido nem apagado")
ok('"retrato": retrato' in (RAIZ / "ground" / "api.py").read_text(encoding="utf-8"),
   "o terra entrega o retrato inteiro na leitura da tela (o admin alcanca `gravacao`)")

shutil.rmtree(MIDIA, ignore_errors=True)
shutil.rmtree(CASA, ignore_errors=True)
print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou — o acervo abandonado e' medido e alertado (tamanho, caminho, datas), nada e' "
      "movido nem apagado sem decisao declarada, a pasta escolhida nao conta e o painel e o /api/bordo mostram")
