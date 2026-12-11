#!/usr/bin/env bash
# 054 (correcao 3) — sha256 local x servido + os marcadores da correcao 3 no que esta' no ar.
# ATENCAO (licao da corr-1): o app e' servido em /app/ (app.js) e o CSS em /fronts/. Monte a URL com
# o caminho relativo COMPLETO — /app.js e' 404 e comparar o corpo do 404 mente.
set -e
cd "$(dirname "$0")/../.."
echo "== sha256 local x servido"
for f in app/app.js; do
  L=$(sha256sum "$f" | cut -c1-16); S=$(curl -s "http://187.127.60.250:8085/$f" | sha256sum | cut -c1-16)
  if [ "$L" = "$S" ]; then R="IDENTICO"; else R="DIFERENTE"; fi
  echo "  $f  local=$L  servido=$S  $R"
done
echo "== marcadores da correcao 3 no app.js no ar"
printf "  teto por clique (LIMITE_DE_PEDIDOS_POR_CLIQUE): "; curl -s http://187.127.60.250:8085/app/app.js | grep -c "LIMITE_DE_PEDIDOS_POR_CLIQUE"
printf "  o aviso 'ficaram de fora'                     : "; curl -s http://187.127.60.250:8085/app/app.js | grep -c "ficaram de fora"
echo "== a VPS tem a regra de tipo DENTRO de pode_ver_camera"
ssh -i ~/.ssh/lecsor_vps root@187.127.60.250 'grep -c "pode_o_observador_ver" /opt/pipeline/app/ground/api.py; systemctl is-active pipeline-api'
