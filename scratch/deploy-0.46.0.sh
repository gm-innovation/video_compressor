#!/usr/bin/env bash
# deploy-0.46.0.sh — a rodada 0.46.0 (feature 013: a tela de Gravacoes IGUAL ao mockup congelado).
#
# Roda NA VPS, sobre os arquivos ja' postos em /tmp/0460/. Backup por arquivo, copia com fim de linha LF,
# py_compile do que e' Python, chown 4096:4096 e restart do servico. A lista de arquivos E' ESCRITA A MAO:
# arquivo novo do repositorio tem de entrar aqui, senao o codigo publicado cai no fallback e devolve vazio
# sem erro nenhum. Esta rodada NAO tem arquivo novo do repositorio: mudou o front do terra (app/ e fronts/).
# `ground/api.py` segue na lista para o deploy ser identico ao da 0.45.0 (o conteudo dele nao mudou).
set -uo pipefail

APP=/opt/pipeline/app
ORIG=/tmp/0460
BK="$APP/backup.antes-0460"

mkdir -p "$BK"

ARQUIVOS="VERSION app/app.js app/index.html fronts/vms.css ground/api.py"

echo "== backup + copia =="
for f in $ARQUIVOS; do
  if [ -f "$APP/$f" ]; then
    mkdir -p "$BK/$(dirname "$f")"
    cp -p "$APP/$f" "$BK/$f"
    echo "  backup  $f  ($(wc -c < "$APP/$f") bytes)"
  else
    echo "  backup  $f  (NAO EXISTIA — arquivo novo da rodada)"
  fi
  mkdir -p "$APP/$(dirname "$f")"
  tr -d '\r' < "$ORIG/$f" > "$APP/$f"
  chown 4096:4096 "$APP/$f"
  echo "  copiado $f  ($(wc -c < "$APP/$f") bytes)"
done

echo "== py_compile =="
python3 -m py_compile "$APP/ground/api.py" \
  && echo "  py_compile OK" || echo "  py_compile FALHOU"

echo "== restart =="
systemctl restart pipeline-api.service
sleep 4
echo "  is-active: $(systemctl is-active pipeline-api.service)"

echo "== VERSION publicada =="
cat "$APP/VERSION"

echo "== http (na fonte, nao no relatorio do script) =="
for u in /api/saude /api/bordo /bordo; do
  printf '  %s -> ' "$u"
  curl -s -o /dev/null -w '%{http_code}\n' "http://127.0.0.1:8085$u" || true
done

echo "== os marcadores da rodada no codigo publicado (esperado entre parenteses) =="
printf '  a aba "Linha do tempo" no index.html (1):        '
grep -c 'data-aba="linha"' "$APP/app/index.html" || true
printf '  a nota do prazo no index.html (1):               '
grep -c 'prazo-abas' "$APP/app/index.html" || true
printf '  o cartao das listas no app.js (2):               '
grep -c 'cartao-gravacao' "$APP/app/app.js" || true
printf '  a tabela das listas no app.js (2):               '
grep -c 'tab-gravacao' "$APP/app/app.js" || true
printf '  a barra de reproducao propria no app.js (1):     '
grep -c "classList.add('barra-trecho')\|barra.className = 'barra-trecho'" "$APP/app/app.js" || true
printf '  o botao de baixar do cabecalho no app.js (1):    '
grep -c "baixar o trecho" "$APP/app/app.js" || true
printf '  o prazo de guarda valido no app.js (2):          '
grep -c 'prazoDeGuarda' "$APP/app/app.js" || true
printf '  o css do cartao no vms.css (1):                  '
grep -c '^.cartao-gravacao' "$APP/fronts/vms.css" || true
printf '  o css da barra no vms.css (1):                   '
grep -c '^.barra-trecho' "$APP/fronts/vms.css" || true

echo "== fim do deploy-0.46.0 =="
