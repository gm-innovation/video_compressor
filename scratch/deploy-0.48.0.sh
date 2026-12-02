#!/usr/bin/env bash
# deploy-0.48.0.sh — a rodada 0.48.0 (feature 015: a fita marcando SO' o que o cliente arrasta, as abas
# funcionando com o player aberto e o cabecalho do player como o print — a correcao do defeito que o dono
# reportou na 0.47.0).
#
# Roda NA VPS, sobre os arquivos ja' postos em /tmp/0480/. Backup por arquivo, copia com fim de linha LF,
# py_compile do que e' Python, chown 4096:4096 e restart do servico. A lista de arquivos E' ESCRITA A MAO:
# arquivo novo do repositorio tem de entrar aqui, senao o codigo publicado cai no fallback e devolve vazio
# sem erro nenhum. Esta rodada NAO tem arquivo novo do repositorio: mudou o front do terra (app/ e fronts/).
# `ground/api.py` segue na lista para o deploy ser identico ao das rodadas anteriores (o conteudo dele nao
# mudou).
set -uo pipefail

APP=/opt/pipeline/app
ORIG=/tmp/0480
BK="$APP/backup.antes-0480"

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
printf '  o guarda do nulo na janela da fita (1):                '
grep -c 'S.janelaIni !== null' "$APP/app/app.js" || true
printf '  a janela congelada pela FITA DESENHADA (1):            '
grep -c 'Number.isFinite(Number(S.fitaIni)) ? Number(S.fitaIni)' "$APP/app/app.js" || true
printf '  a faixa RECORTADA na janela (1):                       '
grep -c 'Math.max(0, pos(f.iniMin))' "$APP/app/app.js" || true
printf '  o cancelamento do gesto igual ao soltar (1):           '
grep -c "addEventListener('pointercancel', soltar)" "$APP/app/app.js" || true
printf '  o pedido do trecho MARCADO (1):                        '
grep -c 'if (marcado && !pMarcado) pedirSeFalta' "$APP/app/app.js" || true
printf '  a aba que fecha o trecho ao sair da linha (1):         '
grep -c "if (aba !== 'linha' && S.tocando) S.tocando = null;" "$APP/app/app.js" || true
printf '  o trecho abrindo na aba da fita (1):                   '
grep -c "S.abaGravacoes = 'linha';" "$APP/app/app.js" || true
printf '  o campo de data preenchido (1):                        '
grep -c 'if (campoData && !campoData.value) campoData.value = dia;' "$APP/app/app.js" || true
printf '  a nota curta do print (1):                             '
grep -c "o HD do barco tem" "$APP/app/app.js" || true
printf '  o grupo da direita no index.html (1):                  '
grep -c 'cabecalho-dir' "$APP/app/index.html" || true
printf '  a linha de legenda da fita FORA do index.html (0):     '
grep -c 'ldd-legenda' "$APP/app/index.html" || true
printf '  o grupo da direita no vms.css (1):                     '
grep -c 'cabecalho-dir' "$APP/fronts/vms.css" || true

echo "== fim do deploy-0.48.0 =="
