#!/usr/bin/env bash
# Baixa o PYTHON do Linux (portatil) para dentro do pacote do lado terra.
#
# Regra do dono (09/12/2026): "o instalador ja' deve ir com tudo que for necessario ... nao podemos depender
# do que o cliente tem ... ja' leva empacotado tudo que precisa". O lado terra do Windows ja' leva o
# `tools/python` (embeddable) desde a 030; o Linux nao levava NADA e exigia `python3 >= 3.10` do cliente.
#
# Uso (de dentro de desktop/):
#   bash baixar-python-linux.sh            # amd64
#   bash baixar-python-linux.sh arm64
#
# Sai em tools/python-linux/<arq>/python/ (o binario NAO entra no Git: tools/python-linux/ esta' no
# .gitignore). O psutil (o painel de saude mede CPU/memoria/rede com ele) entra JUNTO, pelo wheel do
# PyPI da arquitetura do alvo — sem depender de pip na maquina de build nem na do cliente.
set -euo pipefail

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
ARQ="${1:-amd64}"
PBS_TAG="${PBS_TAG:-20261208}"
PYVER="${PYVER:-3.12.16}"
PSUTIL_VERSAO="${PSUTIL_VERSAO:-}"

case "$ARQ" in
  amd64) TRIPLE="x86_64-unknown-linux-gnu";  ALVO="x86_64"  ;;
  arm64) TRIPLE="aarch64-unknown-linux-gnu"; ALVO="aarch64" ;;
  *) echo "uso: $0 [amd64|arm64]" >&2; exit 2 ;;
esac

DEST="$RAIZ/tools/python-linux/$ARQ"
NOME="cpython-${PYVER}+${PBS_TAG}-${TRIPLE}-install_only.tar.gz"
URL="https://github.com/astral-sh/python-build-standalone/releases/download/${PBS_TAG}/${NOME}"

if [ -x "$DEST/python/bin/python3" ] && [ -d "$DEST/python/lib" ] && [ -d "$DEST/python/lib/python3.12/site-packages/psutil" ] && [ "${LECSOR_PYTHON_FORCAR:-0}" != "1" ]; then
  echo "ja existe (com psutil): $DEST/python"
  exit 0
fi

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
# o curl NATIVO nao entende o caminho no estilo do bash do Windows (`/tmp/...`) — a licao da 030, medida no
# `construir-instalador-terra.sh` (o pacote de terra Linux nunca existia por isso). `cygpath` traduz.
WORK_NATIVO="$WORK"
if command -v cygpath >/dev/null 2>&1; then WORK_NATIVO="$(cygpath -w "$WORK")"; fi

echo "[python-linux] baixando o Python $PYVER ($ARQ)"
curl -fL --retry 3 -o "$WORK_NATIVO/python.tar.gz" "$URL" \
  || { echo "FALHA ao baixar $URL" >&2; exit 3; }

rm -rf "$DEST"; mkdir -p "$DEST"
# O `share/` (terminfo/man) e' so' para o REPL interativo: sao symlinksque o Windows nao cria e que nao
# servem para nada num servico. Fora dele, o pacote e' ficheiros normais.
tar -xzf "$WORK/python.tar.gz" -C "$DEST" \
  --exclude='python/share' 2>"$WORK/tar.err" || true
[ -s "$WORK/tar.err" ] && { echo "[python-linux] avisos do tar (esperado o share/):"; tail -3 "$WORK/tar.err"; }
[ -f "$DEST/python/bin/python3.12" ] || { echo "o pacote nao trouxe python/bin/python3.12" >&2; exit 3; }

# O `bin/python3` e o `bin/python` vem como LINK SIMBOLICO no pacote, e o Windows nao cria links. Aqui
# nascem como um lancador de 2 linhas, que chama o binario VERDADEIRO (`python3.12`) pelo caminho ao lado —
# o Python resolve o prefixo pelo binario real, entao funciona igual.
#
# NUNCA escrever por cima do `python3.12`: ele E' o binario. A 1a versao desta rodada incluia
# `python3.12` na lista e o substituiu por um lancador que chamava a si mesmo — exec recursivo infinito
# (a prova na VPS pendurou com load ~2 e o pacote saiu quebrado). Medido 09/12/2026.
for NOME_BIN in python3 python; do
  cat > "$DEST/python/bin/$NOME_BIN" <<'LANCADOR'
#!/bin/sh
# Lancador do python3.12 que esta' ao lado. Sem `dirname` de proposito: e' programa EXTERNO e depende do
# PATH — num servico (systemd) ou num PATH enxuto ele nao seria achado e o python do pacote nao subiria
# (medido 09/12/2026: "dirname: not found" / "exec: /python3.12: not found").
c="$0"
case "$c" in */*) d="${c%/*}";; *) d=".";; esac
exec "$d/python3.12" "$@"
LANCADOR
  chmod 755 "$DEST/python/bin/$NOME_BIN"
done
TAM_PY="$(stat -c%s "$DEST/python/bin/python3.12" 2>/dev/null || echo 0)"
[ "$TAM_PY" -gt 1000000 ] \
  || { echo "bin/python3.12 nao e' o binario real (tem $TAM_PY bytes) — o pacote saiu quebrado" >&2; exit 3; }
[ -x "$DEST/python/bin/python3" ] || { echo "nao consegui montar o lancador bin/python3" >&2; exit 3; }
# Os outros links que o Windows nao cria: o `libpython3.12.so` (o nome curto, so' para linkar) e o
# `python3.12-config`. Copia dos originais — 3 MB, e deixa a arvore igual a' do Linux.
[ -f "$DEST/python/lib/libpython3.12.so" ] || cp -f "$DEST/python/lib/libpython3.12.so.1.0" "$DEST/python/lib/libpython3.12.so" 2>/dev/null || true
[ -f "$DEST/python/bin/python3-config" ] || cp -f "$DEST/python/bin/python3.12-config" "$DEST/python/bin/python3-config" 2>/dev/null || true

# --- o psutil, pelo wheel do PyPI (a arq do ALVO; nada de pip) ---
SITE="$(ls -d "$DEST"/python/lib/python3.*/site-packages 2>/dev/null | head -1)"
[ -n "$SITE" ] || { echo "nao achei o site-packages do Python baixado" >&2; exit 3; }
echo "[python-linux] buscando o wheel do psutil ($ALVO) no PyPI"
PS_JSON="$WORK_NATIVO/psutil.json"
curl -fsS -o "$PS_JSON" https://pypi.org/pypi/psutil/json || { echo "FALHA ao consultar o PyPI" >&2; exit 3; }
# O JSON do PyPI traz o historico INTEIRO em `releases` — sem fixar a versao, o grep pegava wheel velho
# (5.9.4). A versao boa e' a do `info`, que vem primeiro.
if [ -z "$PSUTIL_VERSAO" ]; then
  PSUTIL_VERSAO="$(grep -o '"version": *"[^"]*"' "$PS_JSON" | head -1 | sed 's/.*: *"//; s/"$//')"
fi
[ -n "$PSUTIL_VERSAO" ] || { echo "nao achei a versao do psutil no PyPI" >&2; exit 3; }
echo "[python-linux] psutil $PSUTIL_VERSAO"
WHEEL="$(tr ',' '\n' < "$PS_JSON" | grep -o "https://files.pythonhosted.org/[^\"]*psutil-${PSUTIL_VERSAO}-[^\"]*cp36-abi3-manylinux[^\"]*_${ALVO}\.whl" | head -1)"
[ -n "$WHEEL" ] || { echo "FALHA: nao achei o wheel do psutil para $ALVO" >&2; exit 3; }
echo "[python-linux] psutil: $(basename "$WHEEL")"
curl -fL --retry 3 -o "$WORK_NATIVO/psutil.whl" "$WHEEL" || { echo "FALHA ao baixar o wheel" >&2; exit 3; }
unzip -q -o "$WORK/psutil.whl" -d "$SITE"
[ -d "$SITE/psutil" ] || { echo "o wheel nao trouxe o pacote psutil" >&2; exit 3; }

echo "[python-linux] pronto: $DEST/python (psutil em $SITE)"
echo "[python-linux] conteudo do site-packages:"
ls -1 "$SITE" | head -12
