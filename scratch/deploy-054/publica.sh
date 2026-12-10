#!/bin/bash
# 054 - sobe a TELA DO OBSERVADOR (app/app.js + app/index.html + fronts/vms.css) e o SERVIDOR
# (ground/api.py) para /tmp na VPS.
set -e
cd "C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video"
scp -i ~/.ssh/lecsor_vps -o StrictHostKeyChecking=no app/app.js root@187.127.60.250:/tmp/app.js.054
scp -i ~/.ssh/lecsor_vps -o StrictHostKeyChecking=no app/index.html root@187.127.60.250:/tmp/index.html.054
scp -i ~/.ssh/lecsor_vps -o StrictHostKeyChecking=no fronts/vms.css root@187.127.60.250:/tmp/vms.css.054
scp -i ~/.ssh/lecsor_vps -o StrictHostKeyChecking=no ground/api.py root@187.127.60.250:/tmp/api.py.054
echo "publicado em /tmp/*.054"
