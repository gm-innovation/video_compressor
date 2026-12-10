#!/bin/bash
# 054 - backup, copia, confere marcadores e reinicia o servico (a rodada mexe na tela E no servidor).
set -e
ssh -i ~/.ssh/lecsor_vps -o StrictHostKeyChecking=no root@187.127.60.250 '
set -e
cd /opt/pipeline/app
cp -a app/app.js app/app.js.antes-054
cp -a app/index.html app/index.html.antes-054
cp -a fronts/vms.css fronts/vms.css.antes-054
cp -a ground/api.py ground/api.py.antes-054
install -m 644 /tmp/app.js.054 app/app.js
install -m 644 /tmp/index.html.054 app/index.html
install -m 644 /tmp/vms.css.054 fronts/vms.css
install -m 644 /tmp/api.py.054 ground/api.py
echo "marcadores no app.js:"
grep -c "desenharArvoreDeGravacoes" app/app.js
grep -c "arvore-embarcacao" app/app.js
grep -c "trechos de embarcações diferentes" app/app.js
echo "marcadores no index.html:"
grep -c "arvore-grav" app/index.html
echo "marcadores no vms.css:"
grep -c "arvore-embarcacao" fronts/vms.css
echo "marcadores no api.py:"
grep -c "embarcacao_pedida" ground/api.py
grep -c "empresa_nome" ground/api.py
echo "sha256:"
sha256sum app/app.js app/index.html fronts/vms.css ground/api.py
node --check app/app.js && echo JSOK
python3 -m py_compile ground/api.py && echo PYOK
systemctl restart pipeline-api
sleep 3
systemctl is-active pipeline-api
'
