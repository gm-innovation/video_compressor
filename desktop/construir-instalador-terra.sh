#!/usr/bin/env bash
# Monta o pacote do LADO TERRA para Linux — o .tar.gz que o cliente instala no servidor/VPS/NAS dele.
#
# Uso (de dentro de desktop/):
#   bash construir-instalador-terra.sh            # amd64 (padrao)
#   bash construir-instalador-terra.sh arm64
#
# O pacote sai em dist/terra-linux-<arq>/lecsor-terra-<versao>-linux-<arq>.tar.gz e traz:
#   instalar-terra.sh + as unidades systemd (na raiz)
#   servidor/  -> o codigo inteiro (ground/, admin/, app/, fronts/, db/...) e o mediamtx do sistema
#
# Regra do dono (030/T005): o mediamtx vai EMBUTIDO no pacote, pelo binario do sistema certo — fora do
# Docker. Este script BAIXA o binario; ele nao entra no repositorio.
set -euo pipefail
cd "$(dirname "$0")"
RAIZ="$(cd .. && pwd)"
ARQ="${1:-amd64}"
case "$ARQ" in amd64|arm64) ;; *) echo "uso: $0 [amd64|arm64]" >&2; exit 2;; esac
MMTX="${MEDIAMTX_VERSAO:-v1.21.3}"
VERSAO="$(cat "$RAIZ/VERSION")"
NOME="lecsor-terra-${VERSAO}-linux-${ARQ}"
BASE="$RAIZ/dist/terra-linux-$ARQ"
SAIDA="$BASE/$NOME"

# os diretorios de runtime que o lado terra precisa (o resto nao vai: testes, reversa, dist, scratch)
DIRS=(ground admin app fronts front entrada licenca portal db analytics board)

echo "[terra] montando $NOME (python3 do sistema; mediamtx embutido)"
rm -rf "$SAIDA"; mkdir -p "$SAIDA/servidor/tools/mediamtx"
for d in "${DIRS[@]}"; do
  [ -d "$RAIZ/$d" ] && cp -a "$RAIZ/$d" "$SAIDA/servidor/$d"
done
cp -a "$RAIZ/VERSION" "$SAIDA/servidor/VERSION"
[ -f "$RAIZ/AGENTS.md" ] && cp -a "$RAIZ/AGENTS.md" "$SAIDA/servidor/AGENTS.md"

# fora o que e' de RUNTIME: o banco local (leva credencial de usuario!), os clipes de medicao e o cache
for lixo in ground/envios ground/medicoes-hd; do rm -rf "$SAIDA/servidor/$lixo"; done
find "$SAIDA/servidor" -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
find "$SAIDA/servidor" -type f \( -name '*.db' -o -name '*.db-wal' -o -name '*.db-shm' \) -delete 2>/dev/null || true

# o mediamtx do sistema certo, dentro do pacote
TMP="$(mktemp -d)"
# O CURL E' NATIVO e nao entende o caminho no estilo do bash do Windows (`/tmp/...`): MEDIDO em
# 08/12/2026 — a build do Linux morria em "Failed to open the file /tmp/tmp.XXXX/..." (o pacote de terra
# Linux nunca existia por isso). `cygpath -w` traduz quando ele existe (git-bash/MSYS); no Linux, fica.
TMP_NATIVO="$TMP"
if command -v cygpath >/dev/null 2>&1; then TMP_NATIVO="$(cygpath -w "$TMP")"; fi
URL="https://github.com/bluenviron/mediamtx/releases/download/$MMTX/mediamtx_${MMTX}_linux_${ARQ}.tar.gz"
echo "[terra] baixando o mediamtx $MMTX ($ARQ)"
curl -fL "$URL" -o "$TMP_NATIVO/mediamtx.tgz" || { echo "FALHA ao baixar o mediamtx ($URL)" >&2; exit 3; }
tar -xzf "$TMP/mediamtx.tgz" -C "$TMP"
[ -s "$TMP/mediamtx" ] || { echo "o pacote do mediamtx nao trouxe o binario" >&2; exit 3; }
cp -a "$TMP/mediamtx" "$SAIDA/servidor/tools/mediamtx/mediamtx"
chmod +x "$SAIDA/servidor/tools/mediamtx/mediamtx"
rm -rf "$TMP"

# o instalador e as unidades (na raiz do pacote) + o proxy TLS (dentro do servidor)
cp -a servidor-linux/instalar-terra.sh       "$SAIDA/instalar-terra.sh"
cp -a servidor-linux/lecsor-terra.service    "$SAIDA/lecsor-terra.service"
cp -a servidor-linux/lecsor-mediamtx.service "$SAIDA/lecsor-mediamtx.service"
cp -a servidor-linux/lecsor-terra-tls.service "$SAIDA/lecsor-terra-tls.service"
mkdir -p "$SAIDA/servidor/servidor-linux"
cp -a servidor-linux/proxy-tls.py "$SAIDA/servidor/servidor-linux/proxy-tls.py"
chmod +x "$SAIDA/instalar-terra.sh"

cat > "$SAIDA/LEIA-ME.md" <<FIM
# LECSOR Pipeline de Video — lado terra ($NOME)

Este pacote instala o LADO TERRA (a ponta que recebe o video do barco e serve as telas de admin e
cliente) numa maquina Linux com systemd. Traz o servidor e o mediamtx embutidos.

## Instalar
    tar -xzf $NOME.tar.gz
    cd $NOME
    sudo bash instalar-terra.sh

O instalador pergunta o **endereco publico** do lado terra (ex.: https://terra.suaempresa.com.br) e o
**modo de TLS** (declarado = voce tem proxy proprio; embutido = geramos um certificado auto-assinado).

## Requisitos
- Linux com systemd, python3 >= 3.10 e curl. O instalador tenta instalar o psutil.
- Portas: 8085/tcp (API), 8890/udp (SRT), 8889/tcp+udp e 8189/udp (WebRTC), 8888/tcp (HLS).

## Atualizar depois
Troque o codigo em /opt/lecsor-terra/app e rode:

    sudo systemctl restart lecsor-terra lecsor-mediamtx

O arquivo /opt/lecsor-terra/ambiente (endereco e TLS) NAO se perde numa atualizacao.
FIM

echo "[terra] empacotando"
( cd "$BASE" && tar -czf "$NOME.tar.gz" "$NOME" )
TAMANHO_MB=$(( $(stat -c%s "$BASE/$NOME.tar.gz") / 1048576 ))
echo "[terra] tamanho: ${TAMANHO_MB} MB"
# build que nao mede e' build quebrado: o pacote tem de ficar na casa das centenas de MB, nao GB
[ "$TAMANHO_MB" -lt 400 ] || { echo "FALHA: o pacote saiu com ${TAMANHO_MB} MB — artefato de runtime vazou." >&2; exit 4; }
echo "[terra] pronto: $BASE/$NOME.tar.gz"
echo "[terra] conteudo:"
( cd "$SAIDA" && ls -1 && echo "servidor/: $(ls servidor | tr '\n' ' ')" )
