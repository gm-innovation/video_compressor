#!/usr/bin/env python3
"""074 F10.2/F10.4 (prova) — o gravador NOVO encerra o ORFAO de outra versao antes de gravar (identidade provada).

MEDIDO na bancada (Muse, 28/12/2026 16:56): instalando por cima com o app aberto e gravando, os dois
`gravacao_continua.py` da 0.89.0 (13:56) ficaram VIVOS como orfaos, com o ffmpeg antigo do radar segurando o
dispositivo; este gravador novo entrou em FREIO (tentativa 93, espera 120 s, erro de I/O no muxer em 2 s).

O que esta prova mede (com processos de verdade, nao a olho):
  (1) ORFAO PROVADO e' encerrado: pid REGISTRADO no pidfile + hora de criacao CONFERINDO + linha de comando
      apontando para a pasta DESTA instalacao — e o encerramento e' DECLARADO (log + arquivo do painel);
  (2) NEGATIVO da hora: pidfile com hora que NAO confere (pid reciclado/registro velho) -> fica em DUVIDA e
      o processo segue VIVO (nada de matar o que nao se pode provar);
  (3) NEGATIVO da pasta: mesmo nome de script vindo de OUTRA pasta -> DUVIDA, processo VIVO;
  (4) NAO REGISTRADO: processo que cita a pasta mas nao tem pidfile nenhum -> nem olhado;
  (5) o `rodar()` faz a conferencia ANTES de escrever o proprio pid (senao o registro do orfao ja' teria sido
      sobrescrito) e, com processo preso, NAO abre o gravador novo: declara o freio NOMEADO e sai (codigo 3).

Tem de FALHAR antes do conserto (na 0.90.0 nao existe essa conferencia em `ground/gravacao_continua.py`).
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-f10-orfao-"))
CONFIG = LONGE / "config.json"
CONFIG.write_text(json.dumps({"disco": str(LONGE), "pasta": str(LONGE), "cota_gb": 50.0,
                              "origem": "admin", "cameras": ["radar"]}), encoding="utf-8")
os.environ["LECSOR_HD_DIR"] = str(LONGE)
os.environ["LECSOR_HD_CONFIG"] = str(CONFIG)
os.environ["LECSOR_GRAVACAO_CONTINUA"] = "0"

import gravacao_continua as g  # noqa: E402
import processos as pr         # noqa: E402

# 074/F12.2 (dono, 29/12/2026): o que separa o ORFAO da versao anterior do IRMAO da MESMA instalacao e' o SELO
# da subida — e o IRMAO nunca e' encerrado. A prova monta a linha do tempo: os processos dela sao da versao
# ANTERIOR (nascem antes do selo). Aqui a pasta do usuario e' a DA PROVA (nunca a instalacao real da maquina) e a
# folga do selo e' zero porque o selo e' escrito logo depois de cada processo nascer (sem esperar 5 s por prova).
USUARIO = LONGE / "usuario"
USUARIO.mkdir(parents=True, exist_ok=True)
g._pasta_do_usuario = lambda: USUARIO
g.FOLGA_DO_SELO_S = 0.0
VERSION = (RAIZ / "VERSION").read_text(encoding="utf-8").strip()


def subiu_agora() -> None:
    """A versao DESTA instalacao subiu NESTE instante: o que nasceu antes e' orfao; depois, IRMAO (F12.2)."""
    (USUARIO / "subida.json").write_text(json.dumps({"quando": time.time(), "versao": VERSION}), encoding="utf-8")

falhas: list[str] = []
a_mat = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def dorminhoco(pasta_do_script: pathlib.Path):
    """Um processo de verdade cuja LINHA DE COMANDO cita `pasta_do_script` (como o gravador do produto)."""
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(300)",
                          str(pasta_do_script / "gravacao_continua.py")])
    a_mat.append(p)
    time.sleep(1.2)          # o cmdline tem de estar legivel
    return p


def registra(pid: int, criado: float, nome: str = "gravador-radar.pid") -> pathlib.Path:
    arq = LONGE / nome
    arq.write_text(f"{pid}\n{criado}", encoding="utf-8")
    return arq


# Os ORFAOS de verdade citam a MESMA pasta desta instalacao (RAIZ) — e' o terceiro sinal.
FALSO_NA_PASTA = RAIZ / "ground"
OUTRA_PASTA = LONGE / "outra-instalacao" / "ground"
OUTRA_PASTA.mkdir(parents=True, exist_ok=True)

print("(1) orfao PROVADO (pid registrado + hora conferindo + pasta desta instalacao) e' encerrado e declarado")
p1 = dorminhoco(FALSO_NA_PASTA)
registra(p1.pid, pr.criado_em(p1.pid))
subiu_agora()                     # o selo desta versao nasce depois do orfao: ele e' da versao ANTERIOR
achado = g.orfaos_de_outra_versao()
ok(any(int(o["pid"]) == p1.pid for o in achado["orfaos"]), "os TRES sinais conferem: entrou em `orfaos`")
ok(all(o["sinais"]["pid_registrado"] and o["sinais"]["hora_confere"] and o["sinais"]["pasta_desta_instalacao"]
       for o in achado["orfaos"] if int(o["pid"]) == p1.pid), "os tres sinais vem declarados, um a um")
r1 = g.encerrar_orfaos_de_outra_versao()
ok(p1.poll() is not None, "o orfao provado foi ENCERRADO de verdade (o processo morreu)")
ok(p1.pid in [int(x) for x in r1["encerrados"]], "o resumo declara o pid encerrado")
ok((LONGE / "orfaos-da-atualizacao.json").exists(), "o painel tem de onde ler: `orfaos-da-atualizacao.json`")
ok(bool(g.orfaos_encerrados().get("texto")), "ha' uma FRASE declarada do que aconteceu (nao um numero solto)")
ok("encerrado" in (r1.get("texto") or ""), "a frase diz que encerrou (o dono exige a declaracao, nao o silencio)")

print("(2) NEGATIVO da hora: registro que NAO confere (pid reciclado/velho) -> DUVIDA e processo VIVO")
p2 = dorminhoco(FALSO_NA_PASTA)
registra(p2.pid, pr.criado_em(p2.pid) - 3600.0, nome="gravador-velho.pid")
subiu_agora()
achado2 = g.orfaos_de_outra_versao()
ok(any(int(d["pid"]) == p2.pid for d in achado2["duvidas"]), "o registro de hora errada cai em `duvidas`")
ok(not any(int(o["pid"]) == p2.pid for o in achado2["orfaos"]), "e NAO entra em `orfaos`")
g.encerrar_orfaos_de_outra_versao()
ok(p2.poll() is None, "processo VIVO: sem os tres sinais, NAO se toca (regra do dono)")

print("(3) NEGATIVO da pasta: mesmo nome de script vindo de OUTRA pasta -> DUVIDA e processo VIVO")
p3 = dorminhoco(OUTRA_PASTA)
registra(p3.pid, pr.criado_em(p3.pid), nome="gravador-outra.pid")
subiu_agora()
achado3 = g.orfaos_de_outra_versao()
ok(any(int(d["pid"]) == p3.pid for d in achado3["duvidas"]), "processo de OUTRA pasta cai em `duvidas`")
ok(all(not d["sinais"]["pasta_desta_instalacao"] for d in achado3["duvidas"] if int(d["pid"]) == p3.pid),
   "o sinal da pasta e' False para ele (a medida e' a linha de comando, nao o nome)")
g.encerrar_orfaos_de_outra_versao()
ok(p3.poll() is None, "processo de outra instalacao continua VIVO")

print("(4) NAO REGISTRADO: processo que cita a pasta mas nao tem pidfile -> nem olhado")
p4 = dorminhoco(FALSO_NA_PASTA)
for f in LONGE.glob("gravador*.pid"):
    f.unlink()
achado4 = g.orfaos_de_outra_versao()
todos = [int(x["pid"]) for x in achado4["orfaos"] + achado4["duvidas"]]
ok(p4.pid not in todos, "sem pidfile registrado, ele NAO entra em orfaos nem em duvidas")
g.encerrar_orfaos_de_outra_versao()
ok(p4.poll() is None, "e continua VIVO (pid sozinho nao e' identidade)")

print("(5) o `rodar()` confere ANTES de escrever o proprio pid e NAO grava sobre dispositivo preso (codigo 3)")
fonte = (RAIZ / "ground" / "gravacao_continua.py").read_text(encoding="utf-8")
i_conf = fonte.find("_orf = encerrar_orfaos_de_outra_versao()")
i_pid = fonte.find("_arquivo_do_pid().write_text(f\"{os.getpid()}")
ok(i_conf > 0 and i_pid > 0 and i_conf < i_pid,
   "a conferencia vem ANTES de escrever o nosso pid (senao o registro do orfao seria sobrescrito)")
trecho = fonte[i_conf:i_conf + 1400] if i_conf > 0 else ""
i_espera = fonte.find("def esperar_o_dispositivo_livre(")
espera = fonte[i_espera:i_espera + 3500] if i_espera > 0 else ""
ok("esperar_o_dispositivo_livre(" in trecho and "ORFAOS_REMEDICAO_S" in espera and "time.sleep(" in espera,
   "com processo preso: declara o estado INCERTO e RE-MEDE em ciclo curto (074/F12.3: o incerto nao e' terminal)")
ok("orfaos-em-duvida" in espera and "ALERTA NOMEADO" in espera,
   "o motivo nomeado (`orfaos-em-duvida`) e o alerta escalado vivem na re-medicao — nao um erro de I/O")
ok("return 3" not in trecho,
   "NEVER desiste: nao ha' mais `return 3` — a subida re-mede e sobe o gravador quando o dispositivo ficar livre")
ok("error" not in espera.lower().replace("errors", ""),
   "e a re-medicao NAO fala em 'erro de I/O' (era o freio silencioso do defeito)")

for p in a_mat:
    try:
        p.kill()
    except Exception:  # noqa: BLE001
        pass

print()
if falhas:
    print(f"PROVA: VERMELHA — {len(falhas)} falha(s): " + " | ".join(falhas[:6]))
    sys.exit(1)
print("PROVA: VERDE — o orfao de outra versao e' encerrado so' com os tres sinais, e o que nao se prova nao se toca")
