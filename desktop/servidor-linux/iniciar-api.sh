#!/bin/sh
# Sobe a API do LADO TERRA com o que veio DENTRO do pacote: o python e o ffmpeg/ffprobe embutidos.
# Nao depende do python3 nem do ffmpeg da maquina do cliente (a regra do dono, 09/12/2026).
#
# Renderizado pelo instalar-terra.sh (__DESTINO__/__PORTA__ ja' trocados). Fica FORA do app, junto do
# `ambiente`, para sobreviver a uma atualizacao do codigo.
set -eu
# `dirname` e' programa externo: garante um PATH minimo antes de usar (o systemd nem sempre manda um).
PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:${PATH:-}"
BASE="$(cd "$(dirname "$0")" && pwd)"
APP="$BASE/app"

PY="$APP/python/bin/python3"
[ -x "$PY" ] || PY="$(command -v python3)"

# o ffmpeg do pacote manda (o `ground/ferramentas.py` le' estas duas variaveis primeiro)
if [ -x "$APP/tools/ffmpeg/ffmpeg" ]; then
  export LECSOR_FFMPEG="$APP/tools/ffmpeg/ffmpeg"
  export LECSOR_FFPROBE="$APP/tools/ffmpeg/ffprobe"
fi
# o PATH tambem aponta para eles, para qualquer chamada fora do ground/ (ps do sistema, scripts)
PATH="$APP/python/bin:$APP/tools/ffmpeg:$PATH"
export PATH

# o ambiente real (endereco publico, token, porta) — o systemd tambem le' este arquivo
if [ -f "$BASE/ambiente" ]; then
  set -a
  # shellcheck disable=SC1090
  . "$BASE/ambiente"
  set +a
fi

export LECSOR_SRT_HOST="${LECSOR_SRT_HOST:-127.0.0.1}"
export LECSOR_SRT_PORT="${LECSOR_SRT_PORT:-8890}"
export LECSOR_BIND="${LECSOR_BIND:-0.0.0.0}"

exec "$PY" "$APP/ground/api.py" "${LECSOR_PORTA_API:-__PORTA__}"
