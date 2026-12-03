#!/usr/bin/env bash
# deploy-0.54.0.sh — a rodada 0.54.0 (feature 021: A AGULHA FICA ONDE O DONO CLICA). O clique na fita poe a
# agulha no ponto apontado e ela FICA (o `agulhaDoVideo` nao a puxa de volta para o bloco do <video> enquanto
# a agulha for do usuario); depois do arraste, a agulha fica DENTRO do trecho.
#
# Roda NA VPS, sobre os arquivos ja' postos em /tmp/0540/. Backup por arquivo, copia com fim de linha LF,
# py_compile do que e' Python, chown 4096:4096 e restart do servico. A lista de arquivos E' ESCRITA A MAO:
# arquivo novo do repositorio tem de entrar aqui, senao o codigo publicado cai no fallback e devolve vazio
# sem erro nenhum. Esta rodada mexe SO' no front (`app/app.js`); o `ground/api.py` NAO mudou (mas o
# py_compile roda nele para o deploy provar que o lado terra segue saudavel).
set -uo pipefail

APP=/opt/pipeline/app
ORIG=/tmp/0540
BK="$APP/backup.antes-0540"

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
printf '  a agulha vira do usuario no pointerdown (1):           '
grep -c "S.agulhaDoUsuario = true;" "$APP/app/app.js" || true
printf '  o video NAO puxa a agulha do usuario (1):              '
grep -c "if (S.agulhaDoUsuario) return;" "$APP/app/app.js" || true
printf '  o bloco novo devolve a agulha ao video (1):            '
grep -c "if (tocar) S.agulhaDoUsuario = false;" "$APP/app/app.js" || true
printf '  (020) o seek do `de` le o inicio do CATALOGO (1):     '
grep -c "doCatalogo" "$APP/app/app.js" || true
printf '  (020) o ISO vazio nao vira meia-noite (1):            '
grep -c "s.length < 16" "$APP/app/app.js" || true
printf '  (020) o minuto do dia COM os segundos (1):            '
grep -c "function minutosDoAgora" "$APP/app/app.js" || true
printf '  (019) a agulha e o recorte da fita seguem (1):        '
grep -c "Math.ceil(sel.ate) - Math.floor(sel.de)" "$APP/app/app.js" || true

echo "== fim do deploy-0.54.0 =="