#!/bin/bash

# 054 - confere DE FORA o que o servidor entrega.

base=http://187.127.60.250:8085

echo "app/      : $(curl -s -o /dev/null -w '%{http_code}' $base/app/)"

echo "app.js    : $(curl -s -o /dev/null -w '%{http_code}' $base/app/app.js)"

echo "vms.css   : $(curl -s -o /dev/null -w '%{http_code}' $base/fronts/vms.css)"

curl -s $base/app/app.js -o /tmp/v054.js || true

curl -s $base/app/ -o /tmp/v054.html || true

curl -s $base/fronts/vms.css -o /tmp/v054.css || true

echo "arvore no app.js  : $(grep -c 'desenharArvoreDeGravacoes' /tmp/v054.js) / $(grep -c 'trechos de embarcações diferentes' /tmp/v054.js)"

echo "arvore no html    : $(grep -c 'arvore-grav' /tmp/v054.html)"

echo "arvore no css     : $(grep -c 'arvore-embarcacao' /tmp/v054.css)"

echo "saude     : $(curl -s -o /dev/null -w '%{http_code}' $base/api/saude)"

