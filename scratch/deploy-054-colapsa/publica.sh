#!/usr/bin/env bash
# 054 (correcao do dono) — sobe os arquivos para a VPS /tmp/054
set -e
cd "$(dirname "$0")/../.."
ssh -i ~/.ssh/lecsor_vps root@187.127.60.250 'mkdir -p /tmp/054'
for f in app/app.js fronts/vms.css; do
  scp -q -i ~/.ssh/lecsor_vps "$f" "root@187.127.60.250:/tmp/054/$(basename $f)"
  echo "  subiu $f"
done
