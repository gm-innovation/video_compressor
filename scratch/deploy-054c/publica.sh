#!/usr/bin/env bash
# 054 (correcao 2) — sobe app/app.js e ground/api.py para a VPS /tmp/054c
set -e
cd "$(dirname "$0")/../.."
ssh -i ~/.ssh/lecsor_vps root@187.127.60.250 'mkdir -p /tmp/054c/antes'
scp -q -i ~/.ssh/lecsor_vps app/app.js root@187.127.60.250:/tmp/054c/app.js
scp -q -i ~/.ssh/lecsor_vps ground/api.py root@187.127.60.250:/tmp/054c/api.py
echo "  subiu app/app.js e ground/api.py"
