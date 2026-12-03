#!/usr/bin/env bash
# deploy-0.51.0.sh — a rodada 0.51.0 (feature 018: A BANDA E O "NINGUEM ACOMPANHANDO" NO HD — o batimento do
# trecho, a parada em 60 s, o parcial que sai e a banda MEDIDA na tela de Gravacoes).
#
# Roda NA VPS, sobre os arquivos ja' postos em /tmp/0510/. Backup por arquivo, copia com fim de linha LF,
# py_compile do que e' Python, chown 4096:4096 e restart do servico. A lista de arquivos E' ESCRITA A MAO:
# arquivo novo do repositorio tem de entrar aqui, senao o codigo publicado cai no fallback e devolve vazio
# sem erro nenhum. Esta rodada NAO tem arquivo novo do repositorio: mudou o lado terra (`ground/api.py`) e o
# front (`app/app.js`). `app/index.html` e `fronts/vms.css` seguem na lista para o deploy ser identico ao das
# rodadas anteriores (o conteudo deles nao mudou).
set -uo pipefail

APP=/opt/pipeline/app
ORIG=/tmp/0510
BK="$APP/backup.antes-0510"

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
printf '  a migracao do batimento do pedido (>=1):               '
grep -c "batimento_em" "$APP/ground/api.py" || true
printf '  o fechamento por ninguem acompanhando (1):             '
grep -c "def fechar_pedidos_do_hd_sem_batimento" "$APP/ground/api.py" || true
printf '  o parcial que sai no encerramento (1):                 '
grep -c "def _apagar_parcial_do_pedido" "$APP/ground/api.py" || true
printf '  a banda medida do trecho (1):                          '
grep -c "def _banda_do_pedido" "$APP/ground/api.py" || true
printf '  a banda publicada no catalogo (>=4):                   '
grep -c "kbps_agora" "$APP/ground/api.py" || true
printf '  a tela escreve a banda (1):                            '
grep -c "function textoDaBanda" "$APP/app/app.js" || true
printf '  a tela bate ponto no pedido do HD (>=1):               '
grep -c "hd/pedido/" "$APP/app/app.js" || true

echo "== fim do deploy-0.51.0 =="
