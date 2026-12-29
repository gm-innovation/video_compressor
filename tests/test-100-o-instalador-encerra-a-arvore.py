#!/usr/bin/env python3
"""074 F10.1/F10.4 (prova) — o INSTALADOR encerra a arvore da versao anterior antes de substituir a pasta.

MEDIDO na bancada (Muse, 28/12/2026 16:56): instalando a 0.90.0 POR CIMA com o app aberto e gravando, os
DOIS `gravacao_continua.py` da 0.89.0 (de 13:56) sobreviveram como ORFAOS; o ffmpeg antigo do radar seguiu
segurando o dispositivo e o gravador NOVO entrou em FREIO (tentativa 93, espera 120 s, erro de I/O no muxer
morrendo em 2 s). O instalador do electron-builder encerra o `LECSOR.exe` e nao os filhos que rodam script de
dentro da pasta antiga.

O que esta prova mede:
  (1) VERMELHO na 0.90.0 — o `installer.nsh` daquela versao NAO tem o encerramento da arvore e a 0.90.0 nao
      leva `desktop/build/encerrar-arvore.ps1` nenhum (a versao reprovada, medida pelo proprio git);
  (2) VERDE na corrigida — o `customInit` encerra a arvore ANTES de preservar/substituir, e o faz para as
      DUAS pastas que o instalador pode usar ($INSTDIR e $INSTDIR\\${APP_FILENAME});
  (3) o casamento e' pela PASTA DA INSTALACAO na linha de comando E pelo USUARIO da instalacao — nunca
      "todo python" nem "todo ffmpeg" (lido do codigo, nao a olho);
  (4) o caso NEGATIVO, rodando de verdade: processo da pasta ALVO morre; processo de OUTRA pasta, com o
      mesmo nome de script, NAO e' tocado.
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
NSH = RAIZ / "desktop" / "build" / "installer.nsh"
PS1 = RAIZ / "desktop" / "build" / "encerrar-arvore.ps1"
REFS_090 = ("v0.90.0", "bbfbeb4")     # a release reprovada no aceite de 28/12/2026

falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def git_show(rev: str, caminho: str) -> str:
    r = subprocess.run(["git", "-C", str(RAIZ), "show", f"{rev}:{caminho}"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout if r.returncode == 0 else ""


print("(1) PROVA VERMELHA — na 0.90.0 (a versao reprovada no aceite) a arvore NAO era encerrada")
nsh_090 = ""
for rev in REFS_090:
    nsh_090 = git_show(rev, "desktop/build/installer.nsh")
    if nsh_090:
        print(f"      (fonte da 0.90.0 lida do git em {rev})")
        break
ok(bool(nsh_090), "a fonte do instalador da 0.90.0 pode ser lida do git (para medir o vermelho)")
ok("EncerrarArvoreDoApp" not in nsh_090, "VERMELHO: o installer.nsh da 0.90.0 NAO encerra a arvore da versao anterior")
ps1_090 = ""
for rev in REFS_090:
    ps1_090 = git_show(rev, "desktop/build/encerrar-arvore.ps1")
    if ps1_090:
        break
ok(not ps1_090, "VERMELHO: a 0.90.0 nao levava o `encerrar-arvore.ps1` (nao havia o que encerrasse a arvore)")

print("(2)+(3) VERDE na corrigida — o customInit encerra a arvore ANTES de preservar, e o casamento e' pasta+usuario")
nsh = NSH.read_text(encoding="utf-8")
ps1 = PS1.read_text(encoding="utf-8")
ok(PS1.is_file(), "o `desktop/build/encerrar-arvore.ps1` existe (F10.1)")
ok("Function EncerrarArvoreDoApp" in nsh, "o `installer.nsh` define `EncerrarArvoreDoApp`")
i_custom = nsh.find("!macro customInit")
i_enerr = nsh.find("Call EncerrarArvoreDoApp")
i_pres = nsh.find("Call PreservarAcervo")
ok(i_custom >= 0 and i_enerr > i_custom, "o `customInit` chama `EncerrarArvoreDoApp`")
ok(0 < i_enerr < i_pres, "a arvore morre ANTES de preservar/substituir a pasta (ordem no customInit)")
ok(nsh.count("Call EncerrarArvoreDoApp") == 2, "cobre as DUAS pastas que o instalador pode usar ($INSTDIR e $INSTDIR\\${APP_FILENAME})")
ok("BUILD_RESOURCES_DIR" in nsh and "encerrar-arvore.ps1" in nsh, "o ps1 vai empacotado (BUILD_RESOURCES_DIR) e e' chamado pelo nsExec")
ok("-Log" in nsh and "log-preservacao.txt" in nsh, "o instalador passa o LOG da preservacao para o script")
ok("Add-Content" in ps1, "quem grava a linha ARVORE no log e' o PROPRIO script (MEDIDO: o FileOpen do NSIS nao saiu)")
ok("$anterior" in ps1 and "Get-Content -Raw" in ps1,
   "duas chamadas do instalador nao se sobrescrevem: o registro SOMA (a 2a zerava o json da 1a)")
ok("Versao da versao anterior" not in nsh and "versao-anterior.txt" in nsh,
   "o instalador registra a VERSAO anterior ao lado do usuario (para o app declarar de que versao eram)")
# o casamento: pasta na linha de comando + usuario da instalacao — e NADA de varrer todo python/ffmpeg
ok("CommandLine -like" in ps1 and "pastaMin" in ps1, "casa pela PASTA na linha de comando")
ok("GetOwner" in ps1 and "foraDoUsuario" in ps1, "casa pelo USUARIO da instalacao (dono da pasta) e separa o que e' de outro")
ok("dono ilegivel" in ps1.lower() or "dono ilegivel" in ps1, "dono ILEGIVEL nao se toca (declara e segue)")
ok(("Get-Process -Name" not in ps1) and ("-Name python" not in ps1) and ("-Name ffmpeg" not in ps1),
   "NAO existe 'todo python'/'todo ffmpeg': o casamento e' por pasta+usuario (regra do dono)")
ok(("$meusPids -contains $alvoPid" in ps1) and ("ParentProcessId" in ps1) and ("$meuPid = $PID" in ps1)
   and ("$i -lt 8" in ps1),
   "o script nao encerra a SI MESMO nem a CADEIA que o chamou (a linha de comando do instalador tambem cita a pasta: /D=<alvo>)")
ok(("pasta-de-blocos-declarada" in ps1) and ("Normalizar" in ps1) and ("filho-de-processo-encerrado" in ps1),
   "074/F11.1: o casamento alcanca os NETOS (pai registrado) e a pasta de blocos DECLARADA, com o escape do ffmpeg desfeito")
ok("encerrar-arvore.ps1" in ps1, "nem um processo que esteja rodando este proprio script e' casado")

print("(4) caso NEGATIVO rodando de verdade: mata a pasta ALVO e NAO toca a de OUTRA pasta")
base = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-f10-arvore-"))
alvo = base / "instalacao-alvo"
outra = base / "outra-instalacao"
script = pathlib.Path("resources/servidor/ground/gravacao_continua.py")
(alvo / script.parent).mkdir(parents=True, exist_ok=True)
(outra / script.parent).mkdir(parents=True, exist_ok=True)
(alvo / script).write_text("import time\ntime.sleep(300)\n", encoding="utf-8")
(outra / script).write_text("import time\ntime.sleep(300)\n", encoding="utf-8")
saida = base / "arvore.json"
p_alvo = subprocess.Popen([sys.executable, str(alvo / script)])
p_outra = subprocess.Popen([sys.executable, str(outra / script)])
time.sleep(1.5)
r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                    str(PS1), "-Pasta", str(alvo), "-Saida", str(saida)],
                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
time.sleep(1.0)
morreu_alvo = p_alvo.poll() is not None
vive_outra = p_outra.poll() is None
print("      stdout do ps1:", (r.stdout or "").strip()[:160] or "(vazio)")
ok(morreu_alvo, "o processo da pasta ALVO foi encerrado (pasta+usuario conferem)")
ok(vive_outra, "o processo de OUTRA pasta, com o mesmo nome de script, NAO foi tocado (caso negativo)")
if saida.exists():
    d = json.loads(saida.read_text(encoding="utf-8-sig"))
    print("      registro:", {k: d.get(k) for k in ("encerrados", "ainda_vivos", "fora_do_usuario", "texto")})
    ok(int(p_alvo.pid) in [int(x) for x in (d.get("encerrados") or [])], "o registro declara o pid encerrado")
    txt = str(d.get("texto") or "")
    ok(bool(txt), "o registro carrega a FRASE que o app declara na tela/log")
    ok("{0}" not in txt and "{3}" not in txt, "a FRASE sai FORMATADA (nada de `{0}`/`{1}` literal na tela)")
    ok("instalacao-alvo" in txt and "1 encerrado" in txt, "a FRASE nomeia a pasta e o que foi encerrado")
else:
    ok(False, "o ps1 gravou o registro `arvore-encerrada.json` (sem ele o app nao declara nada)")
try:
    p_alvo.kill()
except Exception:  # noqa: BLE001
    pass
try:
    p_outra.kill()
except Exception:  # noqa: BLE001
    pass

print("(4b) caso NEGATIVO com ANCESTRAL: o processo que CHAMOU o ps1 cita a pasta (como o instalador com /D) e NAO pode morrer")
# MEDIDO em 28/12/2026 no pacote real: com a guarda so do proprio pid, o script encerrou o INSTALADOR (linha de
# comando com /D=<alvo>) e a instalacao abortou no customInit (rc=-1, acervo nao preservado).
alvo2 = base / "instalacao-alvo2"
(alvo2 / script.parent).mkdir(parents=True, exist_ok=True)
(alvo2 / script).write_text("import time\ntime.sleep(300)\n", encoding="utf-8")
saida2 = base / "arvore2.json"
p_orfao2 = subprocess.Popen([sys.executable, str(alvo2 / script)])
# o pai SO' dorme depois que o ps1 termina: assim "morreu" nao se confunde com "terminou o trabalho"
pai = subprocess.Popen([sys.executable, "-c",
    "import subprocess,sys,time;subprocess.run(['powershell','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',sys.argv[1],'-Pasta',sys.argv[2],'-Saida',sys.argv[3]]);time.sleep(60)",
    str(PS1), str(alvo2), str(saida2), str(alvo2)])   # o ultimo argumento so' existe para citar a pasta na linha de comando
for _ in range(120):
    if saida2.exists():
        break
    time.sleep(0.5)
time.sleep(1.0)
morreu_orfao2 = p_orfao2.poll() is not None
vive_pai = pai.poll() is None
print(f"      (para o diagnostico: rc do pai={pai.poll()}, o json saiu={saida2.exists()})")
ok(morreu_orfao2, "o orfao da pasta alvo foi encerrado mesmo tendo um ancestral na mesma pasta")
ok(vive_pai, "o processo que CHAMOU o ps1 (o ancestral, como o instalador com /D=<alvo>) NAO foi encerrado")
if saida2.exists():
    d2 = json.loads(saida2.read_text(encoding="utf-8-sig"))
    ok(int(pai.pid) not in [int(x) for x in (d2.get("encerrados") or [])], "o ancestral nao aparece como encerrado no registro")
try:
    p_orfao2.kill()
except Exception:  # noqa: BLE001
    pass
try:
    pai.kill()
except Exception:  # noqa: BLE001
    pass

print()
if falhas:
    print(f"PROVA: VERMELHA — {len(falhas)} falha(s): " + " | ".join(falhas[:6]))
    sys.exit(1)
print("PROVA: VERDE — o instalador encerra a arvore da versao anterior (pasta+usuario) e nao toca outra instalacao")
os.environ.setdefault("LECSOR_PROVA_OK", "1")
