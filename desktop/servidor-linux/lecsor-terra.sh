#!/bin/sh
# Liga/desliga/consulta o LADO TERRA do LECSOR Pipeline de Video SEM systemd.
#
# Para VPS, servidor e NAS que nao tem systemd: sobe o mediamtx, a API e (no modo TLS embutido) o HTTPS,
# cada um com o seu arquivo de pid e o seu log. Nao depende de nada instalado na maquina: o python e o
# ffmpeg vem no pacote.
#
# Uso (depois de instalar com o instalar-terra.sh):
#   sudo ./lecsor-terra.sh start | stop | restart | status | logs
set -eu
# `dirname` e' programa externo: garante um PATH minimo antes de usar (cron/rc.local costumam vir sem).
PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:${PATH:-}"

BASE="$(cd "$(dirname "$0")" && pwd)"
APP="$BASE/app"
RUN="$BASE/run"
LOG="$BASE/log"
mkdir -p "$RUN" "$LOG"

if [ ! -d "$APP/ground" ]; then
  echo "ERRO: nao achei o app em $APP — rode o instalar-terra.sh antes." >&2
  exit 1
fi

# o ambiente (endereco publico, TLS, porta) mora fora do codigo
if [ -f "$BASE/ambiente" ]; then
  set -a
  # shellcheck disable=SC1090
  . "$BASE/ambiente"
  set +a
fi
PORTA="${LECSOR_PORTA_API:-8085}"
TLS="${LECSOR_TERRA_TLS:-declarado}"

vivo() { [ -f "$RUN/$1.pid" ] && kill -0 "$(cat "$RUN/$1.pid")" 2>/dev/null; }

subir() {  # subir <nome> <comando...>
  nome="$1"; shift
  if vivo "$nome"; then echo "$nome: ja' rodando (pid $(cat "$RUN/$nome.pid"))"; return 0; fi
  nohup "$@" >> "$LOG/$nome.log" 2>&1 &
  echo $! > "$RUN/$nome.pid"
  sleep 1
  if vivo "$nome"; then echo "$nome: subiu (pid $(cat "$RUN/$nome.pid"))"; else echo "$nome: NAO subiu — veja $LOG/$nome.log"; fi
}

descer() {  # descer <nome>
  nome="$1"
  if [ ! -f "$RUN/$nome.pid" ]; then echo "$nome: nao estava rodando"; return 0; fi
  p="$(cat "$RUN/$nome.pid")"
  if kill -0 "$p" 2>/dev/null; then
    kill "$p" 2>/dev/null || true
    i=0
    while [ "$i" -lt 10 ] && kill -0 "$p" 2>/dev/null; do sleep 0.5; i=$((i+1)); done
    kill -9 "$p" 2>/dev/null || true
    echo "$nome: parado (pid $p)"
  else
    echo "$nome: nao estava rodando"
  fi
  rm -f "$RUN/$nome.pid"
}

TODOS="mediamtx api"
[ "$TLS" = "embutido" ] && TODOS="mediamtx api tls"

start() {
  subir mediamtx "$APP/tools/mediamtx/mediamtx" "$APP/ground/mediamtx.yml"
  subir api "$BASE/iniciar-api.sh"
  if [ "$TLS" = "embutido" ]; then
    [ -f "$BASE/iniciar-tls.sh" ] && subir tls "$BASE/iniciar-tls.sh" \
      || echo "tls: modo embutido, mas falta o $BASE/iniciar-tls.sh"
  fi
  echo
  status
}

stop() {
  # ordem inversa da subida (sem `tac`, que nem toda caixa tem)
  if [ "$TLS" = "embutido" ]; then descer tls; fi
  descer api
  descer mediamtx
}

status() {
  for nome in $TODOS; do
    if vivo "$nome"; then echo "$nome: RODANDO (pid $(cat "$RUN/$nome.pid"))"; else echo "$nome: parado"; fi
  done
  if command -v curl >/dev/null 2>&1; then
    if curl -fsS "http://127.0.0.1:$PORTA/api/saude" >/dev/null 2>&1; then
      echo "API: respondeu em http://127.0.0.1:$PORTA/api/saude"
    else
      echo "API: nao respondeu em http://127.0.0.1:$PORTA/api/saude (ainda subindo ou com erro)"
    fi
  fi
  echo "log: $LOG/"
}

case "${1:-status}" in
  start)   start ;;
  stop)    stop ;;
  restart) stop; echo; start ;;
  status)  status ;;
  logs)    tail -n 50 -f "$LOG"/*.log ;;
  *) echo "uso: $0 start | stop | restart | status | logs" >&2; exit 2 ;;
esac
