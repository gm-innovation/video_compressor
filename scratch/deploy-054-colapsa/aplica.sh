#!/usr/bin/env bash
# 054 (correcao do dono) — backup *.antes-054b, poe no lugar e reinicia o pipeline-api
set -e
ssh -i ~/.ssh/lecsor_vps root@187.127.60.250 'set -e
cd /opt/pipeline/app
mkdir -p /tmp/054/antes
for f in app/app.js fronts/vms.css; do
  cp -a "$f" "/tmp/054/antes/$(echo $f | tr / _).antes-054b"
done
cp -a /tmp/054/app.js   app/app.js
cp -a /tmp/054/vms.css  fronts/vms.css
systemctl restart pipeline-api
sleep 3
systemctl is-active pipeline-api'
