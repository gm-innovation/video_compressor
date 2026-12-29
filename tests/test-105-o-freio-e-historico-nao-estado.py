#!/usr/bin/env python3
"""074/F13 (prova) — o estado de FREIO e' HISTORICO, nao estado: limpa por MEDIDA de bloco novo REGULAR, o texto
declara "no ar" com a ULTIMA FALHA como historico, e o estado e' POR CAMERA e nomeado.

RESIDUO medido no aceite da 0.93.0 (Muse, 29/12/2026 10:40-10:42; foto do dono): a operacao PASSOU (2 de 2
gravando com Cam1 e Radar nomeados, 2 paths ready, 2 ffmpeg novos do app novo, zero orfao, blocos regulares das
duas a cada minuto — radar ~9,0 MB, Cam1 ~6,0 MB —, acervo preservado com 2.318 blocos, cards sem estouro) mas o
card do gravador e o `/api/bordo` seguiam dizendo **"gravador EM FREIO (tentativa 2, espera 5.0s) — erro de I/O na
gravacao (muxer)"** com as duas cameras gravando — o mesmo defeito de estado mentiroso das rodadas anteriores,
agora ao contrario (freio declarado como estado ATUAL quando e' HISTORICO).

CAUSA MEDIDA no codigo (0.93.0): `ground/gravacao_continua.py:2732-2733` so' escrevia `no ar` na SUBIDA e somente
se `falhas == 0`; `falhas` so' voltava a zero quando o processo MORRIA depois de viver >= `VIDA_MINIMA_DO_GRAVADOR_S`
(`:2712-2726`) — com o gravador VIVO e gravando, `falhas` nunca zerava e o freio da tentativa anterior (`:2718`)
ficava colado como estado atual. Faltava a MEDIDA de "estou gravando agora": o BLOCO NOVO REGULAR da camera.

Ordem do dono (29/12/2026), verbatim: *"O estado de freio limpa quando o gravador mede bloco novo regular da
câmera, e o texto passa a declarar 'no ar' com a hora da última falha como histórico, não como estado atual. Se
uma câmera está em freio e a outra gravando, o estado é por câmera e nomeado — nunca um freio global escondendo
quem grava."*

Tem de FALHAR na 0.93.0 (la' nao existe `blocos_regulares_desde` e o freio velho sai como estado atual).
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

RAIZ = pathlib.Path(__file__).resolve().parents[1]
G = RAIZ / "ground" / "gravacao_continua.py"
FONTE_G = G.read_text(encoding="utf-8")

falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


# A versao sob prova tem a MEDIDA? (na 0.93.0 nao tem — e' o vermelho)
TEM_MEDIDA = "def blocos_regulares_desde(" in FONTE_G and "def limpar_freio_por_bloco(" in FONTE_G
# A PROVA AFIRMA SEMPRE O COMPORTAMENTO CORRIGIDO: rodada na 0.93.0 (sem a medida) ela FALHA — e' o vermelho.
print(f"(vigia) a versao sob prova tem a medida do bloco regular? {TEM_MEDIDA} "
      f"({'corrigida: a prova tem de sair VERDE' if TEM_MEDIDA else '0.93.0: a prova TEM de sair VERMELHA'})")

base = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-f13-"))
HD = base / "hd"
for cam in ("cam1", "radar"):
    (HD / "blocos" / cam).mkdir(parents=True, exist_ok=True)
CFG = base / "config.json"
CFG.write_text(json.dumps({"disco": str(HD), "pasta": str(HD), "cota_gb": 50.0, "origem": "admin",
                           "cameras": ["cam1", "radar"]}), encoding="utf-8")

PROBE = r'''
import json, os, pathlib, sys, time
import gravacao_continua as g
cam = os.environ["PROBE_CAM"]
e = dict(g.estado_do_gravador(cam) or {})
f = g.caminho_do_estado_do_gravador(cam)
try:
    salvo = json.loads(f.read_text(encoding="utf-8") or "{}")
except Exception:
    salvo = {}
print("@@PROBE@@" + json.dumps({"camera": cam, "estado": e.get("estado"), "freio": bool(e.get("freio")),
                                "incerto": bool(e.get("incerto")), "texto": e.get("texto"),
                                "motivo": e.get("motivo"), "salvo_estado": salvo.get("estado"),
                                "ultima_falha": salvo.get("ultima_falha") or e.get("ultima_falha") or {},
                                "tem_medida": hasattr(g, "blocos_regulares_desde")}, ensure_ascii=False))
'''


SONDA_CAMINHOS = r'''
import json, os
import gravacao_continua as g
cam = os.environ["PROBE_CAM"]
print("@@CAM@@@" + json.dumps({"camera": cam, "pasta": str(g.pasta_dos_blocos(cam)),
                              "estado": str(g.caminho_do_estado_do_gravador(cam)),
                              "dir": str(g.diretorio())}))
'''

CAMINHOS: dict = {}


def caminhos(cam: str) -> dict:
    """Onde o CODIGO SOB PROVA le' os blocos e o estado desta camera (a pasta do radar e' PLANA — F12)."""
    if cam in CAMINHOS:
        return CAMINHOS[cam]
    env = dict(os.environ)
    env.update({"LECSOR_HD_DIR": str(HD), "LECSOR_HD_CONFIG": str(CFG), "LECSOR_HD_CAMERA": cam,
                "PROBE_CAM": cam, "PYTHONPATH": str(RAIZ / "ground"), "PYTHONIOENCODING": "utf-8"})
    r = subprocess.run([sys.executable, "-c", SONDA_CAMINHOS], capture_output=True, text=True, env=env, timeout=120)
    for linha in (r.stdout or "").splitlines():
        if linha.startswith("@@CAM@@@"):
            CAMINHOS[cam] = json.loads(linha[len("@@CAM@@@"):])
            return CAMINHOS[cam]
    raise AssertionError(f"a sonda de caminhos nao devolveu medida ({cam}): {(r.stderr or '')[-300:]}")


def medir(cam: str) -> dict:
    """Le' o estado REAL pelo codigo sob prova, em processo novo (sem cache de memoria)."""
    env = dict(os.environ)
    env.update({"LECSOR_HD_DIR": str(HD), "LECSOR_HD_CONFIG": str(CFG), "LECSOR_HD_CAMERA": cam,
                "PROBE_CAM": cam, "PYTHONPATH": str(RAIZ / "ground"), "PYTHONIOENCODING": "utf-8"})
    r = subprocess.run([sys.executable, "-c", PROBE], capture_output=True, text=True, env=env, timeout=120)
    for linha in (r.stdout or "").splitlines():
        if linha.startswith("@@PROBE@@"):
            return json.loads(linha[len("@@PROBE@@"):])
    raise AssertionError(f"a sonda nao devolveu medida ({cam}): {(r.stdout or '')[-300:]} {(r.stderr or '')[-300:]}")


def bloco(cam: str, quando_atras: float, mb: float, sufixo: str = "") -> pathlib.Path:
    """Escreve um bloco de verdade no acervo desta camera, com o nome do relogio e o tamanho do aceite."""
    t = time.time() - quando_atras
    nome = "bloco-" + time.strftime("%Y%m%d-%H%M%S", time.localtime(t)) + (sufixo or "") + ".ts"
    p = pathlib.Path(caminhos(cam)["pasta"]) / nome
    p.write_bytes(b"0" * int(mb * 1024 * 1024))
    os.utime(p, (t, t))
    return p


def freio(cam: str, segundos_atras: float = 600.0, tentativa: int = 2, espera: float = 5.0,
          motivo: str = "erro de I/O na gravacao (muxer)") -> pathlib.Path:
    """Deixa o ESTADO DO FREIO da subida (o estado velho do aceite) no arquivo DESTA camera."""
    quando = time.time() - segundos_atras
    # O ARQUIVO DO ESTADO e' POR CAMERA (074/F11.2) e a camera de sempre (radar) fica SEM sufixo — a prova
    # pergunta ao CODIGO SOB PROVA onde ele le' (`caminho_do_estado_do_gravador`), nunca supoe.
    f = pathlib.Path(caminhos(cam)["estado"])
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"estado": "freio", "tentativa": tentativa, "espera_s": espera, "motivo": motivo,
                             "quando": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(quando)),
                             "quando_s": quando, "camera": cam}), encoding="utf-8")
    return f


def limpar_estado(cam: str) -> None:
    f = pathlib.Path(caminhos(cam)["estado"])
    try:
        f.unlink()
    except OSError:
        pass


# ==================================================================================================================
# PARTE A — o vermelho do aceite: freio VELHO + bloco NOVO REGULAR => estado "no ar" com o historico (074/F13.1+2)
# ==================================================================================================================
print("(A) freio velho da subida + bloco NOVO regular da camera => o estado e' 'no ar' e a falha vira HISTORICO")
print(f"      pastas (medidas no codigo sob prova): cam1={caminhos('cam1')['pasta']} | "
      f"radar={caminhos('radar')['pasta']}")
for i in (12, 11, 10):                    # o acervo da camera: blocos regulares de 6,0 MB (o do aceite, Cam1)
    bloco("cam1", 60.0 * i, 6.0)          # — todos ANTERIORES ao freio (o freio corta a linha do tempo)
freio("cam1", segundos_atras=480.0)       # o freio da subida (tentativa 2, erro de I/O no muxer), 8 min atras
frame = bloco("cam1", 0.2, 6.0)           # A CAMERA GRAVANDO: bloco novo e regular
m = medir("cam1")
print(f"      medida: estado={m['estado']!r} freio={m['freio']} tem_medida={m['tem_medida']}")
print(f"      texto : {m['texto']}")
ok(m["tem_medida"], "a versao tem a MEDIDA do bloco novo regular (`blocos_regulares_desde`)")
ok(m["estado"] == "no ar" and not m["freio"],
   "com bloco NOVO REGULAR o freio LIMPA: o estado e' 'no ar' (nunca 'em freio' como estado ATUAL)")
ok(m["salvo_estado"] == "no ar",
   "o estado LIMPO fica gravado no arquivo da camera (o painel/API leem o mesmo que o gravador mediu)")
uf = m["ultima_falha"] or {}
ok(bool(uf.get("motivo")) and uf.get("motivo") == "erro de I/O na gravacao (muxer)"
   and int(uf.get("tentativa") or 0) == 2,
   "a ULTIMA FALHA fica guardada como HISTORICO (motivo + tentativa da falha, nao como estado de agora)")
ok("ultima falha" in str(m["texto"]).lower() and "no ar" in str(m["texto"]).lower(),
   "o TEXTO declara 'no ar' com a ultima falha como historico (dono: 'o texto passa a declarar no ar')")

# ==================================================================================================================
# PARTE B — os negativos: sem bloco novo o freio CONTINUA sendo estado; bloco IRREGULAR nao limpa
# ==================================================================================================================
print("(B) negativos: (B1) sem bloco novo o freio e' estado; (B2) bloco IRREGULAR nao limpa")
limpar_estado("radar")
(pathlib.Path(caminhos("radar")["pasta"])).exists() and [p.unlink() for p in (pathlib.Path(caminhos("radar")["pasta"])).glob("bloco-*")]
for i in (12, 11, 10):
    bloco("radar", 60.0 * i, 9.0)         # o acervo do radar (o do aceite: ~9,0 MB/min), anterior ao freio
freio("radar", segundos_atras=0.0)        # o freio e' de AGORA: nenhum bloco novo depois dele
m1 = medir("radar")
print(f"      medida (B1): estado={m1['estado']!r} freio={m1['freio']}")
ok(m1["estado"] == "freio" and m1["freio"],
   "B1: SEM bloco novo desde o freio, ele CONTINUA sendo estado (a limpeza e' por MEDIDA, nunca por tempo)")

freio("radar", segundos_atras=480.0)      # freio de novo (8 min atras) e um bloco novo...
bloco("radar", 0.2, 0.05)                 # ...mas MINGUADO/irregular (0,05 MB contra a mediana de 9,0 MB)
m2 = medir("radar")
print(f"      medida (B2): estado={m2['estado']!r} freio={m2['freio']}")
ok(m2["estado"] == "freio" and m2["freio"],
   "B2: bloco novo IRREGULAR nao limpa o freio (exige REGULARIDADE, nao a existencia de qualquer arquivo)")

# ==================================================================================================================
# PARTE C — estado POR CAMERA e nomeado: uma em freio real, a outra gravando (074/F13.3)
# ==================================================================================================================
print("(C) estado POR CAMERA e nomeado: uma camera em freio real e a outra GRAVANDO — nunca um freio global")
limpar_estado("cam1")
(pathlib.Path(caminhos("cam1")["pasta"])).exists() and [p.unlink() for p in (pathlib.Path(caminhos("cam1")["pasta"])).glob("bloco-*")]
for i in (12, 11, 10):
    bloco("cam1", 60.0 * i, 6.0)
freio("cam1", segundos_atras=0.0)         # Cam1: em freio DE VERDADE (nenhum bloco novo depois do freio)
limpar_estado("radar")
(pathlib.Path(caminhos("radar")["pasta"])).exists() and [p.unlink() for p in (pathlib.Path(caminhos("radar")["pasta"])).glob("bloco-*")]
for i in (12, 11, 10):
    bloco("radar", 60.0 * i, 9.0)
freio("radar", segundos_atras=480.0)
bloco("radar", 0.2, 9.0)                  # Radar: GRAVANDO (bloco novo REGULAR depois do freio)
c1 = medir("cam1")
c2 = medir("radar")
print(f"      cam1 : estado={c1['estado']!r} freio={c1['freio']} | radar: estado={c2['estado']!r} freio={c2['freio']}")
ok(c1["freio"], "Cam1 em freio REAL (sem bloco novo) aparece em freio (nomeada)")
ok(c2["estado"] == "no ar" and not c2["freio"],
   "Radar GRAVANDO aparece no ar enquanto a Cam1 esta' em freio — o estado e' POR CAMERA, nao global")

# o painel/API: o estado por camera e nomeado (arquivo:linha, nao a olho)
api = (RAIZ / "ground" / "api.py").read_text(encoding="utf-8")
i_b = api.find("def _gravador_do_bordo(")
trecho = api[i_b:i_b + 4200] if i_b > 0 else ""
ok('base["por_camera"] = por' in trecho and "cameras_de_gravacao()" in trecho,
   "o /api/bordo publica o estado POR CAMERA (`por_camera`, com os nomes do cadastro) — nunca um so')")
ok("e.get(\"camera\")" in trecho and "EM FREIO (tentativa" in trecho,
   "o texto do freio NOMEIA a camera em freio ('Cam1 EM FREIO ...') — o dono nao ve' um freio anonimo")
ok("nunca um freio global" in trecho, "a razao esta' declarada na fonte (a proxima fase nao esquece o porque')")

# ==================================================================================================================
# PARTE D — o gravador VIVO limpa por MEDIDA no proprio laco (nao depende de o processo morrer)
# ==================================================================================================================
print("(D) o laco do gravador re-mede e limpa o freio (o defeito era `falhas` nunca zerar com o gravador vivo)")
i_laco = FONTE_G.find("_limpou = limpar_freio_por_bloco().get(\"limpou\")")
ok(i_laco > 0, "o laco do `rodar()` limpa o freio pela MEDIDA do bloco (nao espera o processo morrer)")
ok(FONTE_G.count("limpar_freio_por_bloco(") >= 3,
   "a MEDIDA e' chamada no laco (por ciclo), na subida e na leitura — um unico caminho de limpeza")
ok("def _escrever_estado_do_gravador(" in FONTE_G,
   "a escrita do estado e' POR CAMERA (`_escrever_estado_do_gravador`) — ler a Cam1 nao escreve no radar")
i_est = FONTE_G.find("def estado_do_gravador(")
ok("limpar_freio_por_bloco(nome).get(\"limpou\")" in FONTE_G[i_est:i_est + 2600],
   "a LEITURA do estado (o que o painel/API chamam) tambem limpa por MEDIDA — o painel nunca serve freio velho")

# ==================================================================================================================
shutil.rmtree(base, ignore_errors=True)
print()
if falhas:
    print(f"PROVA: VERMELHA — {len(falhas)} falha(s): " + " | ".join(falhas[:8]))
    sys.exit(1)
print("PROVA: VERDE — o freio e' historico, limpa por MEDIDA de bloco novo regular, e o estado e' por camera")
