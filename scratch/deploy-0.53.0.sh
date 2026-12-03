#!/usr/bin/env bash
# deploy-0.53.0.sh — a rodada 0.53.0 (feature 020: A AGULHA NO TRECHO E O MARCADOR DO "AGORA" — a agulha vai
# para o trecho marcado, o player fica SO' no trecho (e o repete) e o marcador do "agora" anda no relogio).
#
# Roda NA VPS, sobre os arquivos ja' postos em /tmp/0530/. Backup por arquivo, copia com fim de linha LF,
# py_compile do que e' Python, chown 4096:4096 e restart do servico. A lista de arquivos E' ESCRITA A MAO:
# arquivo novo do repositorio tem de entrar aqui, senao o codigo publicado cai no fallback e devolve vazio
# sem erro nenhum. Esta rodada mexe SO' no front (`app/app.js`); o `ground/api.py` NAO mudou (mas o
# py_compile roda nele para o deploy provar que o lado terra segue saudavel).
set -uo pipefail

APP=/opt/pipeline/app
ORIG=/tmp/0530
BK="$APP/backup.antes-0530"

mkdir -p "$BK"

ARQUIVOS="VERSION app/app.js app/index.html fronts/vms.css"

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
printf '  o minuto do dia COM os segundos (1):                    '
grep -c "function minutosDoAgora" "$APP/app/app.js" || true
printf '  o tique do marcador do "agora" (1):                    '
grep -c "function tiqueDoAgora" "$APP/app/app.js" || true
printf '  o tique de 1 s ligado no boot (1):                     '
grep -c "setInterval(tiqueDoAgora, 1000)" "$APP/app/app.js" || true
printf '  o teto do trecho (1):                                  '
grep -c "function limitesDoTrecho" "$APP/app/app.js" || true
printf '  o proximo bloco preso ao trecho (1):                   '
grep -c "const lim = limitesDoTrecho(S.blocosDoDia);" "$APP/app/app.js" || true
printf '  o criterio floor(de)/ceil(ate) do trecho (1):          '
grep -c "const de = Math.floor(Number(sel.de));" "$APP/app/app.js" || true
printf '  o arraste abre o trecho no player (1):                 '
grep -c "S.cursor = S.selecao.de;" "$APP/app/app.js" || true
printf '  o D-1: no fim do trecho, REPETE (1):                   '
grep -c ": lista\[k\];" "$APP/app/app.js" || true
printf '  a agulha e o recorte da 019 seguem (1):                '
grep -c "Math.ceil(sel.ate) - Math.floor(sel.de)" "$APP/app/app.js" || true
printf '  o seek do `de` le o inicio do CATALOGO (1):           '
grep -c "doCatalogo" "$APP/app/app.js" || true
printf '  o ISO vazio nao vira meia-noite (1):                  '
grep -c "s.length < 16" "$APP/app/app.js" || true
printf '  o palco do player SEMPRE na tela de Gravacoes (1):     '
grep -c "#hd-trecho{flex:1 1 auto;min-height:150px" "$APP/fronts/vms.css" || true

echo "== fim do deploy-0.53.0 =="
