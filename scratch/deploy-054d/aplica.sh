#!/usr/bin/env bash
# 054 (correcao 3) — backup *.antes-054d, poe no lugar e reinicia o pipeline-api
set -e
ssh -i ~/.ssh/lecsor_vps root@187.127.60.250 'set -e
cd /opt/pipeline/app
cp -a app/app.js      /tmp/054d/antes/app_app.js.antes-054d
cp -a ground/api.py   /tmp/054d/antes/ground_api.py.antes-054d
cp -a /tmp/054d/app.js   app/app.js
cp -a /tmp/054d/api.py   ground/api.py
cd /opt/pipeline/app && python3 -m py_compile ground/api.py && echo "  py_compile OK"
systemctl restart pipeline-api
sleep 4
systemctl is-active pipeline-api'
