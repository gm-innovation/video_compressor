"""074 F9 (prova) — O INSTALADOR preserva o acervo ANTES de substituir a pasta do aplicativo.

Ordem do dono (28/12/2026, verbatim): *"O INSTALADOR preserva o acervo: antes de substituir a pasta do app,
se existir resources/servidor/ground/hd com blocos, ele move/preserva esse acervo para fora da pasta do app
(%LOCALAPPDATA%/LECSOR/hd ...) e só então instala. Nunca apagar bloco em atualização, em nenhuma versão de
origem. O app, na subida, encontra o acervo preservado, aponta a escolha para ele e declara no painel/log
quantos blocos foram preservados na atualização."*

Por que a Fase 8 nao bastou (medido pelo Muse na bancada, 28/12/2026 13:55): a migracao do `test-097` roda
na SUBIDA DO APP, mas o instalador substitui a pasta do aplicativo ANTES de o app subir. Quando o app novo
acorda nao ha' mais nada para migrar: 138 blocos / 1,01 GB medidos ANTES, ZERO depois, `gravacao_total`
zerado e o gravador da Cam1 em freio por erro de I/O. Esta prova mede a camada CERTA — a do instalador e a
da subida do app.

Provas (por `arquivo:linha`, e com pastas/arquivos de verdade):
  (1) o instalador preserva ANTES de instalar — `customInit` roda no `.onInit` (`installer.nsi:72-73`),
      antes da secao de instalacao (`installer.nsi:87`) que reescreve `$INSTDIR`;
  (2) o `installer.nsh` MOVE o acervo para fora do aplicativo, com reserva por `Rename`, marcador de
      contagem e NENHUMA remocao de bloco;
  (3) a ESCOLHA mora fora do pacote (morava dentro, e a atualizacao a levava junto);
  (4) o app, na subida, LE' o marcador, conta os blocos preservados e DECLARA;
  (5) a escolha do app passa a APONTAR para o acervo preservado — e `diretorio()` nunca aponta para dentro
      da instalacao (RN-19: era o freio por erro de I/O);
  (6) sem marcador, nada e' declarado e nada e' mexido (nao inventa preservacao).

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

CASA = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-f9-casa-"))
PACOTE = CASA / "Programs" / "LECSOR"                  # a pasta do APLICATIVO (o que o instalador substitui)
DENTRO = PACOTE / "resources" / "servidor" / "ground" / "hd"   # o acervo que morava DENTRO do app
PRESERVADO = CASA / "Local" / "LECSOR" / "hd"          # %LOCALAPPDATA%\LECSOR\hd — para onde o instalador move
MB = 1024 * 1024
falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def ler(p: pathlib.Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def linha_de(texto: str, trecho: str) -> int:
    for i, l in enumerate(texto.splitlines(), 1):
        if trecho in l:
            return i
    return -1


os.environ["LOCALAPPDATA"] = str(CASA / "Local")
os.environ.pop("LECSOR_HD_CONFIG", None)      # a escolha tem de nascer FORA do pacote por padrao
os.environ.pop("LECSOR_HD_DIR", None)
os.environ.pop("LECSOR_MIGRAR_ACERVO_ANTIGO", None)
os.environ["LECSOR_GRAVACAO_CONTINUA"] = "0"
sys.path.insert(0, str(RAIZ / "ground"))

# ---------------------------------------------------------------- (1) o instalador age ANTES de instalar
print("(1) o instalador preserva ANTES de substituir a pasta do aplicativo")
NSH = RAIZ / "desktop" / "build" / "installer.nsh"
PKG = json.loads(ler(RAIZ / "desktop" / "package.json") or "{}")
NSI = RAIZ / "desktop" / "node_modules" / "app-builder-lib" / "templates" / "nsis" / "installer.nsi"
t_nsi, t_nsh = ler(NSI), ler(NSH)
ok(NSH.exists(), f"`desktop/build/installer.nsh` existe ({NSH})")
ok(str(((PKG.get("build") or {}).get("nsis") or {}).get("include") or "") == "installer.nsh",
   "`desktop/package.json` declara `nsis.include = installer.nsh` (o electron-builder compila o nsh)")
ok("!macro customInit" in t_nsh, "o nsh define `customInit` (o unico ponto de entrada do electron-builder)")
i_init, i_sec = linha_de(t_nsi, "!insertmacro customInit"), linha_de(t_nsi, 'Section "install"')
print(f"  ...  installer.nsi: customInit na linha {i_init}, secao de instalacao na linha {i_sec}")
ok(0 < i_init < i_sec, f"`customInit` ({i_init}) roda ANTES da secao de instalacao ({i_sec}) — a prova da "
   f"camada certa (na Fase 8 a migracao rodava na subida do app, depois)")

# ---------------------------------------------------------------- (2) o que o nsh faz
print("(2) o nsh MOVE para fora do aplicativo, com reserva, marcador e sem apagar bloco")
for trecho, rotulo in (
    ("robocopy", "usa robocopy (copia E remove da origem: move, nao copia orfa)"),
    ("/E /MOVE", "`/E /MOVE`: move a arvore inteira, sem deixar bloco para tras"),
    ("$LOCALAPPDATA\\LECSOR\\hd", "destino FORA da pasta do aplicativo (`%LOCALAPPDATA%\\LECSOR\\hd`)"),
    ("Rename \"$R1\"", "reserva por `Rename` (mesmo volume) se o robocopy nao conseguir"),
    ("preservado-na-atualizacao.txt", "escreve o marcador da preservacao ao lado do acervo"),
    ("robocopy.exe", "o robocopy e' o do proprio Windows (`$SYSDIR\\robocopy.exe`), nao um `cmd /c robocopy`"),
    ("robocopy_rc=$R3", "o marcador registra com que codigo o robocopy saiu"),
    ("log-preservacao.txt", "registra a preservacao no log do usuario"),
):
    ok(trecho in t_nsh, rotulo)
ok("RMDir" not in t_nsh and "Delete " not in t_nsh and "DEL " not in t_nsh.upper().replace("DELETE ", ""),
   "o nsh NAO tem nenhuma remocao (`RMDir`/`Delete`) — nunca apaga bloco, em nenhuma versao de origem")
# 28/12/2026: `cmd /c ... | find /c /v ""` TRAVOU o instalador na prova real (o find.exe pendura) — a regra
# fica provada aqui: nada de `find` nem de `dir` contando arquivo dentro do instalador.
codigo_nsh = "\n".join(l for l in t_nsh.splitlines() if not l.strip().startswith(";"))   # so' o CODIGO
ok("find /c" not in codigo_nsh and "dir /b" not in codigo_nsh,
   "o CODIGO do nsh NAO conta arquivo com `dir`/`find` (foi isso que travou o instalador na prova real de 28/12)")
i_conf = next((i for i, l in enumerate(codigo_nsh.splitlines(), 1) if "IfFileExists" in l and "$R1" in l), -1)
i_rob = next((i for i, l in enumerate(codigo_nsh.splitlines(), 1) if "robocopy.exe\"" in l), -1)
i_ren = next((i for i, l in enumerate(codigo_nsh.splitlines(), 1) if 'Rename "$R1"' in l), -1)
ok(0 < i_conf < i_rob, f"so' entra na preservacao se EXISTIR acervo com arquivo (`IfFileExists` linha {i_conf}, "
   f"robocopy linha {i_rob}) — sem acervo, o instalador segue igual")

# ---------------------------------------------------------------- (3) a escolha mora fora do pacote
print("(3) a ESCOLHA mora fora da pasta do aplicativo")
import gravacao_continua as g  # noqa: E402

g.RAIZ = PACOTE   # o "aplicativo instalado" da prova — nada aqui toca a pasta do produto de verdade
print(f"  ...  CONFIG_DO_HD = {g.CONFIG_DO_HD}")
ok(not g._dentro_da_instalacao(g.CONFIG_DO_HD),
   "`CONFIG_DO_HD` (onde a escolha e' gravada) NAO esta dentro da instalacao — a atualizacao nao a leva junto")
ok(not g._dentro_da_instalacao(g._pasta_do_acervo()),
   f"`_pasta_do_acervo()` tambem nasce fora ({g._pasta_do_acervo()})")

# ---------------------------------------------------------------- o que o INSTALADOR faz com o acervo
# Reproduz, em disco, exatamente o que o nsh faz: move `<app>/resources/servidor/ground/hd` para
# `%LOCALAPPDATA%\LECSOR\hd` e escreve o marcador. Nada de simulacao de outra camada.
DENTRO.mkdir(parents=True, exist_ok=True)
(DENTRO / "cam1").mkdir(exist_ok=True)
blocos = {"bloco-20261228-1300.mp4": 2 * MB, "bloco-20261228-1310.mp4": 3 * MB,
          "cam1/bloco-20261228-1320.mp4": 1 * MB, "indice.json": 64}
for rel, tam in blocos.items():
    p = DENTRO / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"\0" * tam)
# a escolha ANTIGA, gravada DENTRO do pacote (como ate' a 0.89.0) e apontando para dentro do aplicativo:
(DENTRO / "config.json").write_text(json.dumps({"disco": "C:\\", "pasta": str(DENTRO), "cota_gb": 50}),
                                    encoding="utf-8")
antes = [p for p in DENTRO.rglob("*") if p.is_file()]
esperados = {p.relative_to(DENTRO): p.stat().st_size for p in antes}   # o que tem de chegar inteiro
print(f"  ...  antes de instalar: {len(antes)} arquivo(s) em {DENTRO} ({sum(p.stat().st_size for p in antes)} bytes)")

PRESERVADO.mkdir(parents=True, exist_ok=True)
shutil.copytree(DENTRO, PRESERVADO, dirs_exist_ok=True)
shutil.rmtree(DENTRO, ignore_errors=True)            # o instalador substitui a pasta do app
depois = [p for p in PRESERVADO.rglob("*") if p.is_file()]
(PRESERVADO / "preservado-na-atualizacao.txt").write_text(
    "na_atualizacao=1\r\nde=%s\r\npara=%s\r\narquivos_antes=%d\r\narquivos_depois=%d\r\n"
    % (DENTRO, PRESERVADO, len(antes), len(depois)), encoding="utf-8")

# ---------------------------------------------------------------- (4) o app le', conta e declara
print("(4) o app LE' o marcador, conta os blocos preservados e DECLARA")
pres = g.preservado_na_atualizacao()
print(f"  ...  preservado_na_atualizacao() -> existe={pres.get('existe')} blocos={pres.get('blocos')} "
      f"arquivos={pres.get('arquivos')} bytes={pres.get('bytes')}")
ok(pres.get("existe") is True, "encontra o marcador da preservacao")
ok(pres.get("blocos") == 3, f"conta os 3 BLOCOS preservados (contou {pres.get('blocos')})")
ok(pres.get("arquivos") == len(esperados),
   f"conta os {len(esperados)} arquivos preservados (contou {pres.get('arquivos')})")
ok(pres.get("bytes") == sum(esperados.values()),
   f"declara os bytes preservados ({pres.get('bytes')} == {sum(esperados.values())}) — MESMOS nomes e tamanhos")
ok(str(pres.get("para")) == str(PRESERVADO), "declara o destino (a pasta preservada)")
ok("PRESERVADO" in str(pres.get("texto") or "").upper() and "bloco" in str(pres.get("texto") or ""),
   f"tem texto pronto para a tela/log: {str(pres.get('texto'))[:90]!r}")

# ---------------------------------------------------------------- (5) a escolha passa a apontar p/ o preservado
print("(5) a subida aponta a ESCOLHA para o acervo preservado — e nunca para dentro da instalacao")
r = g.assumir_acervo_preservado()
esc = g.escolha()
print(f"  ...  assumir_acervo_preservado() -> escolha_apontada={r.get('escolha_apontada')} "
      f"origem={esc.get('origem')} pasta={esc.get('pasta')}")
ok(str(esc.get("pasta")) == str(PRESERVADO), "a escolha aponta para o acervo PRESERVADO")
ok(str(esc.get("origem")) == "preservado-na-atualizacao", "a escolha declara a origem (preservado-na-atualizacao)")
ok(float(esc.get("cota_gb") or 0) == 50.0, "a cota da escolha antiga e' PRESERVADA (nao se perde na atualizacao)")
ok(str(g.diretorio()) == str(PRESERVADO), f"`diretorio()` (onde o gravador grava) e' o preservado: {g.diretorio()}")
ok(not g._dentro_da_instalacao(g.diretorio()),
   "`diretorio()` NUNCA devolve caminho dentro da instalacao (RN-19: era o freio por erro de I/O)")
# e se a escolha VIGENTE apontar para dentro do app (escolha velha resgatada do acervo), o guarda tem de agir:
g.CONFIG_DO_HD.write_text(json.dumps({"disco": "C:\\", "pasta": str(DENTRO / "outra"), "cota_gb": 50}),
                          encoding="utf-8")
ok(not g._dentro_da_instalacao(g.diretorio()) and pathlib.Path(g.diretorio()) == PRESERVADO,
   f"escolha apontando para DENTRO do app e' trocada pelo preservado: {g.diretorio()}")

# ---------------------------------------------------------------- (6) sem marcador, nada e' inventado
print("(6) sem marcador de preservacao, nada e' declarado e nada e' mexido")
(PRESERVADO / "preservado-na-atualizacao.txt").unlink()
shutil.rmtree(PRESERVADO, ignore_errors=True)
g.CONFIG_DO_HD.write_text(json.dumps({"disco": "C:\\", "pasta": str(CASA / "gravacoes"), "cota_gb": 40}),
                          encoding="utf-8")
pres2 = g.preservado_na_atualizacao()
g.assumir_acervo_preservado()
esc2 = g.escolha()
ok(pres2.get("existe") is False, "sem marcador: `existe=False` (nao inventa preservacao)")
ok(str(esc2.get("pasta")) == str(CASA / "gravacoes") and str(esc2.get("origem")) == "admin",
   f"sem marcador: a escolha do admin fica INTACTA ({esc2.get('pasta')} / origem={esc2.get('origem')})")
ok(pathlib.Path(g.diretorio()) == CASA / "gravacoes", "sem marcador: o gravador segue na pasta escolhida")

# ---------------------------------------------------------------- (7) a declaracao chega na TELA e no /api/bordo
print("(7) a declaracao sai no /api/bordo e no painel do bordo")
t_api = ler(RAIZ / "ground" / "api.py")
t_bordo = ler(RAIZ / "bordo" / "index.html")
i_tot, i_pres = linha_de(t_api, 'tot["acervo_abandonado"]'), linha_de(t_api, 'tot["acervo_preservado"]')
ok(i_pres > 0, f"`/api/bordo` publica `acervo_preservado` (ground/api.py:{i_pres})")
ok(0 < i_tot < i_pres, f"sai junto do total gravado (acervo_abandonado:{i_tot} < acervo_preservado:{i_pres})")
i_linha = linha_de(t_bordo, "data-acervo-preservado")
print(f"  ...  bordo/index.html: data-acervo-preservado na linha {i_linha}")
ok(i_linha > 0, f"o painel do bordo tem a linha `data-acervo-preservado` (bordo/index.html:{i_linha})")
ok("acervo preservado na atualiza" in t_bordo and "nada foi apagado" in t_bordo,
   "a linha diz o que foi preservado E quantos blocos (nao e' texto solto: e' linha do painel)")
ok("acervoPreservado.existe" in t_bordo and "acervoPreservado.blocos" in t_bordo,
   "so' aparece quando o marcador existe, com o numero MEDIDO de blocos")

# ---------------------------------------- (8) o que o `robocopy /MOVE` esconde (medido de verdade)
print("(8) o `robocopy /MOVE` de verdade: codigo de saida, colisao de nome e arquivo travado")
if os.name == "nt":
    import subprocess as sp
    SRC8 = CASA / "rc" / "app" / "resources" / "servidor" / "ground" / "hd"
    DST8 = CASA / "rc" / "hd"
    SRC8.mkdir(parents=True, exist_ok=True)
    DST8.mkdir(parents=True, exist_ok=True)

    def _rdir(base):
        return {p.relative_to(base).as_posix(): p.stat().st_size for p in base.rglob("*") if p.is_file()}

    def _mover(src, dst):
        p = sp.run('cmd /c robocopy "%s" "%s" /E /MOVE /R:1 /W:1 /NFL /NDL /NJH /NJS /NP' % (src, dst),
                   shell=True, capture_output=True)
        return p.returncode

    (SRC8 / "cam1").mkdir(exist_ok=True)
    (SRC8 / "cam1" / "bloco-20261228-0100.mp4").write_bytes(b"A" * 2 * MB)
    (SRC8 / "cam1" / "bloco-20261228-0110.mp4").write_bytes(b"B" * 3 * MB)
    (DST8 / "cam1").mkdir(exist_ok=True)
    (DST8 / "cam1" / "bloco-20261228-0100.mp4").write_bytes(b"X" * 9 * MB)   # colisao de nome
    antes8 = _rdir(SRC8)
    trava = open(SRC8 / "cam1" / "bloco-20261228-0110.mp4", "rb")            # o "app aberto" segura o bloco
    rc8 = _mover(SRC8, DST8)
    trava.close()
    print(f"  ...  robocopy /MOVE -> exit={rc8} | destino={_rdir(DST8)}")
    ok(rc8 == 1, f"codigo de saida do SUCESSO e' 1 (nao 0): medido {rc8} — por isso o nsh NAO usa o codigo "
       f"como prova, e sim a contagem no destino")
    ok(_rdir(DST8).get("cam1/bloco-20261228-0100.mp4") == 2 * MB,
       "colisao de nome: o bloco da ORIGEM vence (o do destino tinha 9 MB e ficou 2 MB = o da origem)")
    ok(_rdir(DST8).get("cam1/bloco-20261228-0110.mp4") == 3 * MB,
       "arquivo travado pelo app: o bloco chega INTEIRO no destino (3 MB) mesmo sem poder sair da origem")
    ok(all(_rdir(DST8).get(k) == v for k, v in antes8.items()),
       f"depois do move, TODOS os {len(antes8)} blocos estao no destino com o MESMO nome e tamanho")
else:
    print("  ...  (so' no Windows: robocopy)")

shutil.rmtree(CASA, ignore_errors=True)
print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou — o instalador preserva o acervo antes de substituir a pasta do app, o app "
      "encontra/declara os blocos preservados, a escolha aponta para eles e nada aponta para dentro da "
      "instalacao")
