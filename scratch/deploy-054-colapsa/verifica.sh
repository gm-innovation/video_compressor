#!/usr/bin/env bash
# 054 (correcao do dono) - confere os marcadores servidos e o sha256
# ATENCAO aos caminhos SERVIDOS: o app vive em /app/ (o app.js e' /app/app.js) e o CSS em /fronts/.
set -e
cd "$(dirname "$0")/../.."
echo "== sha256 local x servido"
for f in app/app.js fronts/vms.css; do
  L=$(sha256sum "$f" | cut -c1-16)
  S=$(curl -s "http://187.127.60.250:8085/$f" | sha256sum | cut -c1-16)
  if [ "$L" = "$S" ]; then R="IDENTICO"; else R="DIFERENTE"; fi
  echo "  $f  local=$L  servido=$S  $R"
done
echo "== marcadores do COLAPSO no que esta' no ar"
printf "  empresasAbertas em /app/app.js    : "; curl -s http://187.127.60.250:8085/app/app.js | grep -c 'empresasAbertas'
printf "  arvore-seta em /fronts/vms.css    : "; curl -s http://187.127.60.250:8085/fronts/vms.css | grep -c 'arvore-seta'
printf "  arvore-empresa em /fronts/vms.css : "; curl -s http://187.127.60.250:8085/fronts/vms.css | grep -c 'arvore-empresa'
printf "  arvore-grav em /app/index.html    : "; curl -s http://187.127.60.250:8085/app/index.html | grep -c 'arvore-grav'
echo "== servico"
ssh -i ~/.ssh/lecsor_vps root@187.127.60.250 'systemctl is-active pipeline-api'
