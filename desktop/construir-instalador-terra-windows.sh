#!/usr/bin/env bash
# Monta o pacote do LADO TERRA para WINDOWS — o .zip que o cliente descompacta no servidor/PC dele
# e instala com o `instalar-terra.ps1`.
#
# Uso (de dentro de desktop/):
#   bash construir-instalador-terra-windows.sh
#
# O pacote sai em dist/terra-windows/lecsor-terra-<versao>-windows.zip e traz:
#   instalar-terra.ps1 + as tarefas agendadas (lecsor-terra.xml, lecsor-mediamtx.xml, lecsor-terra-tls.xml)
#   servidor/  -> o codigo inteiro (ground/, admin/, app/, db/...) + o python embutido + o mediamtx.exe
#
# Regra do dono (030/T010): o lado terra do Windows NAO abre janela. O python embutido vai junto
# (tools/python, o mesmo do instalador de bordo) e o mediamtx.exe tambem, para o cliente nao instalar nada.
set -euo pipefail
cd "$(dirname "$0")"
RAIZ="$(cd .. && pwd)"
VERSAO="$(cat "$RAIZ/VERSION")"
NOME="lecsor-terra-${VERSAO}-windows"
BASE="$RAIZ/dist/terra-windows"
SAIDA="$BASE/$NOME"

DIRS=(ground admin app fronts front entrada licenca portal db analytics board)

if [ ! -f "$RAIZ/tools/python/python.exe" ]; then
  echo "ERRO: falta tools/python/python.exe — rode antes: bash baixar-servidor.sh" >&2
  exit 3
fi
if [ ! -f "$RAIZ/tools/mediamtx/mediamtx.exe" ]; then
  echo "ERRO: falta tools/mediamtx/mediamtx.exe — rode antes: bash baixar-servidor.sh" >&2
  exit 3
fi

echo "[terra-win] montando $NOME (python embutido + mediamtx.exe)"
rm -rf "$SAIDA"; mkdir -p "$SAIDA/servidor"
for d in "${DIRS[@]}"; do
  [ -d "$RAIZ/$d" ] && cp -a "$RAIZ/$d" "$SAIDA/servidor/$d"
done
cp -a "$RAIZ/VERSION" "$SAIDA/servidor/VERSION"
[ -f "$RAIZ/AGENTS.md" ] && cp -a "$RAIZ/AGENTS.md" "$SAIDA/servidor/AGENTS.md"

# fora o que e' de RUNTIME: o banco local (leva credencial de usuario!), os clipes de medicao e o cache
for lixo in ground/envios ground/medicoes-hd; do rm -rf "$SAIDA/servidor/$lixo"; done
find "$SAIDA/servidor" -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
find "$SAIDA/servidor" -type f \( -name '*.db' -o -name '*.db-wal' -o -name '*.db-shm' \) -delete 2>/dev/null || true

# o python embutido (sem janela: pythonw.exe), o ffmpeg/ffprobe e o mediamtx.exe, dentro do pacote
# (a regra do dono, 09/12/2026: o instalador vai com TUDO; o lado terra nunca usa o ffmpeg do cliente)
cp -a "$RAIZ/tools/python"    "$SAIDA/servidor/python"
if [ ! -f "$RAIZ/tools/ffmpeg/ffmpeg.exe" ]; then
  echo "ERRO: falta tools/ffmpeg/ffmpeg.exe — rode antes: bash baixar-ffmpeg.sh" >&2; exit 3
fi
mkdir -p "$SAIDA/servidor/tools/ffmpeg"
cp -a "$RAIZ/tools/ffmpeg/ffmpeg.exe" "$RAIZ/tools/ffmpeg/ffprobe.exe" "$SAIDA/servidor/tools/ffmpeg/"
mkdir -p "$SAIDA/servidor/tools/mediamtx"
cp -a "$RAIZ/tools/mediamtx/mediamtx.exe" "$SAIDA/servidor/tools/mediamtx/mediamtx.exe"

# o instalador, as tarefas agendadas e o proxy TLS
cp -a servidor-windows/instalar-terra.ps1      "$SAIDA/instalar-terra.ps1"
cp -a servidor-windows/lecsor-terra.xml        "$SAIDA/lecsor-terra.xml"
cp -a servidor-windows/lecsor-mediamtx.xml     "$SAIDA/lecsor-mediamtx.xml"
cp -a servidor-windows/lecsor-terra-tls.xml    "$SAIDA/lecsor-terra-tls.xml"
mkdir -p "$SAIDA/servidor/servidor-windows"
cp -a servidor-windows/proxy-tls.py            "$SAIDA/servidor/servidor-windows/proxy-tls.py"

cat > "$SAIDA/LEIA-ME.md" <<FIM
# LECSOR Pipeline de Video — lado terra ($NOME)

Este pacote instala o LADO TERRA (a ponta que recebe o video do barco e serve as telas de admin e
cliente) numa maquina Windows. Traz o servidor, o python e o mediamtx embutidos: nao precisa instalar nada.

## Instalar
1. Descompacte o .zip inteiro numa pasta.
2. Abra o PowerShell **como Administrador** na pasta e rode:

       powershell -ExecutionPolicy Bypass -File instalar-terra.ps1

O instalador pergunta o **endereco publico** do lado terra (ex.: https://terra.suaempresa.com.br) e o
**modo de TLS** (declarado = voce tem proxy proprio; embutido = geramos um certificado auto-assinado).
Ele registra as tarefas agendadas no BOOT — sem janela nenhuma aparecendo.

Para so' conferir o que ele faria, sem registrar nada:

       powershell -ExecutionPolicy Bypass -File instalar-terra.ps1 -Ensaio

## Portas
- 8085/tcp (API), 8890/udp (SRT), 8889/tcp+udp e 8189/udp (WebRTC), 8888/tcp (HLS).

## Atualizar depois
Troque o codigo em C:\\lecsor-terra\\app e rode:

       schtasks /End /TN LECSOR-Terra ; schtasks /Run /TN LECSOR-Terra

O arquivo C:\\lecsor-terra\\app\\ambiente.json (endereco e TLS) NAO se perde numa atualizacao.
FIM

echo "[terra-win] empacotando"
rm -f "$BASE/$NOME.zip"
( cd "$BASE" && python -c "import shutil,sys; shutil.make_archive(sys.argv[1],'zip',root_dir='.',base_dir=sys.argv[1])" "$NOME" )
TAMANHO_MB=$(( $(stat -c%s "$BASE/$NOME.zip") / 1048576 ))
echo "[terra-win] tamanho: ${TAMANHO_MB} MB"
# build que nao mede e' build quebrado: o pacote tem de ficar na casa das centenas de MB, nao GB
[ "$TAMANHO_MB" -lt 400 ] || { echo "FALHA: o pacote saiu com ${TAMANHO_MB} MB — artefato de runtime vazou." >&2; exit 4; }
echo "[terra-win] pronto: $BASE/$NOME.zip"
echo "[terra-win] conteudo:"
( cd "$SAIDA" && ls -1 && echo "servidor/: $(ls servidor | tr '\n' ' ')" )
