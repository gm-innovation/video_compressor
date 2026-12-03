#!/usr/bin/env bash
# deploy-0.52.0.sh — a rodada 0.52.0 (feature 019: A AGULHA E A SELECAO DA FITA — a agulha e o recorte caem
# onde o cliente clica, no segundo, e a fita nao anda mais quando o trecho abre).
#
# Roda NA VPS, sobre os arquivos ja' postos em /tmp/0520/. Backup por arquivo, copia com fim de linha LF,
# py_compile do que e' Python, chown 4096:4096 e restart do servico. A lista de arquivos E' ESCRITA A MAO:
# arquivo novo do repositorio tem de entrar aqui, senao o codigo publicado cai no fallback e devolve vazio
# sem erro nenhum. Esta rodada mexe SO' no front (`app/app.js`, `app/index.html`, `fronts/vms.css`); o
# `ground/api.py` NAO mudou (mas o py_compile roda nele para o deploy provar que o lado terra segue saudavel).
set -uo pipefail

APP=/opt/pipeline/app
ORIG=/tmp/0520
BK="$APP/backup.antes-0520"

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
printf '  o clique leva a agulha sem arredondar (1):              '
grep -c "S.cursor = a.base;" "$APP/app/app.js" || true
printf '  o limiar do arrasto em 4 px (1):                       '
grep -c "4 / r.width" "$APP/app/app.js" || true
printf '  a selecao sem Math.round (1):                          '
grep -c "S.selecao = { de: a.min, ate: a.max };" "$APP/app/app.js" || true
printf '  o minutoDoEvento ao SEGUNDO (1):                       '
grep -c "Math.round(m \* 60) / 60" "$APP/app/app.js" || true
printf '  o bloco MAIS PROXIMO do cursor (Math.round) (1):       '
grep -c "m === Math.round(c)" "$APP/app/app.js" || true
printf '  a selecao cobre a marcacao pelo bloco (1):             '
grep -c "Math.ceil(sel.ate) - Math.floor(sel.de)" "$APP/app/app.js" || true
printf '  o palco vazio (1):                                     '
grep -c "function montarVazio" "$APP/app/app.js" || true
printf '  o palco nao some na tela de Gravacoes (1):             '
grep -c "cxTrecho.classList.remove('oculto')" "$APP/app/app.js" || true
printf '  o CSS com o palco SEMPRE (1):                          '
grep -c '#hd-trecho{flex:1 1 auto;min-height:150px' "$APP/fronts/vms.css" || true
printf '  o HTML sem o oculto no palco (1):                      '
grep -c '<div class="palco-do-trecho" id="hd-trecho">' "$APP/app/index.html" || true

echo "== fim do deploy-0.52.0 =="
