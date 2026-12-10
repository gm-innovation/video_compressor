#!/usr/bin/env bash
# 054 (correcao do dono) — confere os marcadores servidos e o sha256
set -e
cd "$(dirname "$0")/../.."
echo "== sha256 local x servido"
for f in app/app.js fronts/vms.css; do
  L=$(sha256sum "$f" | cut -c1-16)
  S=$(curl -s "http://187.127.60.250:8085/$(echo $f | sed 's|^fronts/||')" | sha256sum | cut -c1-16)
  echo "  $f  local=$L  servido=$S"
done
echo "== marcadores do COLAPSO no app.js servido"
curl -s http://187.127.60.250:8085/app.js | grep -c 'empresasAbertas'
curl -s http://187.127.60.250:8085/vms.css | grep -c 'arvore-seta'
