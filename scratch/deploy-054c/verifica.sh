#!/usr/bin/env bash
# 054 (correcao 2) — sha256 local x servido + os marcadores no que esta' no ar
# ATENCAO: o app e' servido em /app/ (app.js) e o CSS em /fronts/.
set -e
cd "$(dirname "$0")/../.."
echo "== sha256 local x servido"
for f in app/app.js; do
  L=$(sha256sum "$f" | cut -c1-16); S=$(curl -s "http://187.127.60.250:8085/$f" | sha256sum | cut -c1-16)
  if [ "$L" = "$S" ]; then R="IDENTICO"; else R="DIFERENTE"; fi
  echo "  $f  local=$L  servido=$S  $R"
done
echo "== marcadores da correcao 2 no que esta' no ar"
printf "  grav-abas escondida fora de Gravacoes (app.js): "; curl -s http://187.127.60.250:8085/app/app.js | grep -c "grav-abas').classList.toggle"
printf "  segunda barreira do observador (app.js)      : "; curl -s http://187.127.60.250:8085/app/app.js | grep -c "radar', 'flir'"
echo "== a VPS tem a funcao nova"
ssh -i ~/.ssh/lecsor_vps root@187.127.60.250 'grep -c "def catalogo_do_observador" /opt/pipeline/app/ground/api.py; systemctl is-active pipeline-api'
