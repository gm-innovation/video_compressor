#!/usr/bin/env bash
# Baixa o FFMPEG e o FFPROBE estaticos do Linux para dentro do pacote do lado terra.
#
# Regra do dono (09/12/2026): o instalador vai com tudo, nao depende do que o cliente tem. O lado terra do
# Linux chamava o ffmpeg do PATH do cliente (`ground/ferramentas.py:34-41` cai no PATH quando nao ha
# LECSOR_FFMPEG/LECSOR_FFPROBE) — e o `api.py:2516` (juntar o intervalo) e o `ingestao.py:15/97` sao
# ESSENCIAIS. Aqui os dois entram estaticos (nada de libc do cliente).
#
# Uso (de dentro de desktop/):
#   bash baixar-ffmpeg-linux.sh            # amd64
#   bash baixar-ffmpeg-linux.sh arm64
#
# Sai em tools/ffmpeg-linux/<arq>/{ffmpeg,ffprobe} (nao entra no Git).
set -euo pipefail

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
ARQ="${1:-amd64}"

case "$ARQ" in
  amd64) ALVO_URL="amd64" ;;
  arm64) ALVO_URL="arm64" ;;
  *) echo "uso: $0 [amd64|arm64]" >&2; exit 2 ;;
esac

DEST="$RAIZ/tools/ffmpeg-linux/$ARQ"
URL="https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-${ALVO_URL}-static.tar.xz"

if [ -x "$DEST/ffmpeg" ] && [ -x "$DEST/ffprobe" ] && [ "${LECSOR_FFMPEG_FORCAR:-0}" != "1" ]; then
  echo "ja existe: $DEST/{ffmpeg,ffprobe}"
  exit 0
fi

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
WORK_NATIVO="$WORK"
if command -v cygpath >/dev/null 2>&1; then WORK_NATIVO="$(cygpath -w "$WORK")"; fi

echo "[ffmpeg-linux] baixando o ffmpeg estatico ($ARQ)"
curl -fL --retry 3 -o "$WORK_NATIVO/ffmpeg.tar.xz" "$URL" \
  || { echo "FALHA ao baixar $URL" >&2; exit 3; }

mkdir -p "$WORK/extraido"
# O `tar -xJf` do MSYS chama o `xz` ACHADO NO PATH: num shell com PATH enxuto ele morre com "xz: Cannot
# exec" (medido 09/12/2026, num trabalho de fundo). Tres caminhos, na ordem: o tar direto, o xz explicito
# (inclusive nos caminhos fixos do MSYS) e, por ultimo, o lzma do python do host.
XZ="$(command -v xz 2>/dev/null || true)"
if [ -z "$XZ" ] && [ -x /mingw64/bin/xz ]; then XZ=/mingw64/bin/xz; fi
if [ -z "$XZ" ] && [ -x /usr/bin/xz ]; then XZ=/usr/bin/xz; fi
if tar -xJf "$WORK/ffmpeg.tar.xz" -C "$WORK/extraido" 2>/dev/null; then
  :
elif [ -n "$XZ" ] && "$XZ" -dc "$WORK/ffmpeg.tar.xz" > "$WORK/ffmpeg.tar" 2>/dev/null \
     && tar -xf "$WORK/ffmpeg.tar" -C "$WORK/extraido"; then
  :
else
  PY_HOST="$(command -v python 2>/dev/null || command -v python3 2>/dev/null || true)"
  [ -n "$PY_HOST" ] || { echo "FALHA: sem tar/xz e sem python para descomprimir o .tar.xz" >&2; exit 3; }
  echo "[ffmpeg-linux] o tar nao deu conta; descomprimindo com o python do host"
  "$PY_HOST" -c "import lzma,sys,shutil; shutil.copyfileobj(lzma.open(sys.argv[1],'rb'), open(sys.argv[2],'wb'))" \
    "$WORK_NATIVO/ffmpeg.tar.xz" "$WORK_NATIVO/ffmpeg.tar"
  tar -xf "$WORK/ffmpeg.tar" -C "$WORK/extraido"
fi

FF="$(find "$WORK/extraido" -type f -name ffmpeg | head -1)"
FP="$(find "$WORK/extraido" -type f -name ffprobe | head -1)"
[ -n "$FF" ] && [ -n "$FP" ] || { echo "o pacote nao trouxe ffmpeg/ffprobe" >&2; exit 3; }

rm -rf "$DEST"; mkdir -p "$DEST"
cp "$FF" "$DEST/ffmpeg"
cp "$FP" "$DEST/ffprobe"
chmod 755 "$DEST/ffmpeg" "$DEST/ffprobe"

echo "[ffmpeg-linux] pronto: $DEST"
ls -la "$DEST"
