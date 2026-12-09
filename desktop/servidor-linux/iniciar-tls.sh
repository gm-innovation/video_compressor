#!/bin/sh
# HTTPS na frente da API (so' no modo TLS EMBUTIDO). Usa o python do proprio pacote.
# Renderizado pelo instalar-terra.sh (__DESTINO__/__PORTA__/__PORTA_TLS__ ja' trocados).
set -eu
# `dirname` e' programa externo: garante um PATH minimo antes de usar (o systemd nem sempre manda um).
PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:${PATH:-}"
BASE="$(cd "$(dirname "$0")" && pwd)"
APP="$BASE/app"

PY="$APP/python/bin/python3"
[ -x "$PY" ] || PY="$(command -v python3)"

if [ -f "$BASE/ambiente" ]; then
  set -a
  # shellcheck disable=SC1090
  . "$BASE/ambiente"
  set +a
fi

export LECSOR_TLS_DESTINO="127.0.0.1:${LECSOR_PORTA_API:-__PORTA__}"
export LECSOR_TLS_CERT="$BASE/tls/lecsor.crt"
export LECSOR_TLS_CHAVE="$BASE/tls/lecsor.key"
export LECSOR_TLS_PORTA="${LECSOR_TLS_PORTA:-__PORTA_TLS__}"

exec "$PY" "$APP/servidor-linux/proxy-tls.py"
