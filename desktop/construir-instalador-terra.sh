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

echo "[terra] montando $NOME (python + ffmpeg + mediamtx EMBUTIDOS: o cliente nao instala nada)"
rm -rf "$SAIDA"; mkdir -p "$SAIDA/servidor/tools/mediamtx"
for d in "${DIRS[@]}"; do
  [ -d "$RAIZ/$d" ] && cp -a "$RAIZ/$d" "$SAIDA/servidor/$d"
done
cp -a "$RAIZ/VERSION" "$SAIDA/servidor/VERSION"
[ -f "$RAIZ/AGENTS.md" ] && cp -a "$RAIZ/AGENTS.md" "$SAIDA/servidor/AGENTS.md"

# fora o que e' de RUNTIME (dono, 22/12/2026): o pacote da 0.76.0 saiu com 8,2 MB de `mediamtx.log`
# e clipes REAIS de `ground/gravacoes/hd` — dado de operacao do cliente dentro de um pacote que se
# distribui. A limpeza agora e' por LISTA e por PADRAO, e o portao no fim mede o pacote EMPACOTADO:
for lixo in ground/envios ground/medicoes-hd ground/gravacoes ground/hd ground/ordens \
            ground/relatorio-cenario2 ground/.repasse analytics/midia analytics/saida \
            board/.cache; do rm -rf "$SAIDA/servidor/$lixo"; done

# ESTADO DE EXECUCAO nao viaja no pacote (dono, 23/12/2026, rodada D12): `ground/status.json` (resto de
# execucao) e `ground/equipamento.json` (o uid DESTE computador — identidade de quem instalou, nao do
# cliente) sairam dentro de todos os pacotes ate' a 0.87.1. O app cria o que precisar no primeiro uso.
rm -f "$SAIDA/servidor/ground/status.json" "$SAIDA/servidor/ground/equipamento.json" \
      "$SAIDA/servidor/ground/ambiente.json" "$SAIDA/servidor/ground/licenca.json" 2>/dev/null || true
find "$SAIDA/servidor" -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
find "$SAIDA/servidor" -type f \( -name '*.db' -o -name '*.db-wal' -o -name '*.db-shm' \
     -o -name '*.log' -o -name 'log-*.txt' -o -name '*.mp4' -o -name '*.mkv' -o -name '*.ts' \
     -o -name '.env.local' \) -delete 2>/dev/null || true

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

# --- o PYTHON e o FFMPEG/FFPROBE vao DENTRO do pacote -----------------------------------------------
# Regra do dono (09/12/2026): "o instalador ja' deve ir com tudo que for necessario ... nao podemos
# depender do que o cliente tem". Antes disto o lado terra do Linux exigia `python3 >= 3.10` do cliente e
# usava o ffmpeg do PATH dele. Build que nao MEDE e' build quebrado: sem os dois, este script PARA.
PY_ORIGEM="$RAIZ/tools/python-linux/$ARQ/python"
FF_ORIGEM="$RAIZ/tools/ffmpeg-linux/$ARQ"
# A checagem e' por ARQUIVO (nao por bit de execucao): no Windows o `-x` do MSYS mente para binario que
# veio de fora (o ffmpeg descompactado saiu 644 — medido 09/12/2026). Quem poe o bit de execucao e' o
# INSTALADOR, no Linux, depois de descompactar (`instalar-terra.sh`, secao 2).
[ -f "$PY_ORIGEM/bin/python3" ] \
  || { echo "FALTA o python do Linux ($ARQ) — rode antes:  bash baixar-python-linux.sh $ARQ" >&2; exit 3; }
[ -d "$PY_ORIGEM/lib/python3.12/site-packages/psutil" ] \
  || { echo "o python do Linux ($ARQ) veio sem o psutil — rode:  bash baixar-python-linux.sh $ARQ" >&2; exit 3; }
echo "[terra] embutindo o python ($ARQ)"
mkdir -p "$SAIDA/servidor/python"
cp -a "$PY_ORIGEM/." "$SAIDA/servidor/python/"
chmod 755 "$SAIDA/servidor/python/bin/"* 2>/dev/null || true
[ -f "$FF_ORIGEM/ffmpeg" ] && [ -f "$FF_ORIGEM/ffprobe" ] \
  || { echo "FALTA o ffmpeg/ffprobe do Linux ($ARQ) — rode antes:  bash baixar-ffmpeg-linux.sh $ARQ" >&2; exit 3; }
echo "[terra] embutindo o ffmpeg/ffprobe ($ARQ)"
mkdir -p "$SAIDA/servidor/tools/ffmpeg"
cp -a "$FF_ORIGEM/ffmpeg" "$FF_ORIGEM/ffprobe" "$SAIDA/servidor/tools/ffmpeg/"
chmod 755 "$SAIDA/servidor/tools/ffmpeg/"* 2>/dev/null || true

# o instalador e as unidades (na raiz do pacote) + o proxy TLS (dentro do servidor)
cp -a servidor-linux/instalar-terra.sh       "$SAIDA/instalar-terra.sh"
cp -a servidor-linux/lecsor-terra.service    "$SAIDA/lecsor-terra.service"
cp -a servidor-linux/lecsor-mediamtx.service "$SAIDA/lecsor-mediamtx.service"
cp -a servidor-linux/lecsor-terra-tls.service "$SAIDA/lecsor-terra-tls.service"
cp -a servidor-linux/iniciar-api.sh          "$SAIDA/iniciar-api.sh"
cp -a servidor-linux/iniciar-tls.sh          "$SAIDA/iniciar-tls.sh"
cp -a servidor-linux/lecsor-terra.sh         "$SAIDA/lecsor-terra.sh"
mkdir -p "$SAIDA/servidor/servidor-linux"
cp -a servidor-linux/proxy-tls.py "$SAIDA/servidor/servidor-linux/proxy-tls.py"
chmod +x "$SAIDA/instalar-terra.sh" "$SAIDA/iniciar-api.sh" "$SAIDA/iniciar-tls.sh" "$SAIDA/lecsor-terra.sh"

cat > "$SAIDA/LEIA-ME.md" <<FIM
# LECSOR Pipeline de Video — lado terra ($NOME)

Este pacote instala o LADO TERRA (a ponta que recebe o video do barco e serve as telas de admin e
cliente) numa maquina Linux. Traz TUDO embutido: o servidor, o mediamtx, o **Python** e o **ffmpeg/
ffprobe**. A maquina do cliente nao precisa ter nada instalado.

## Instalar
    tar -xzf $NOME.tar.gz
    cd $NOME
    sudo bash instalar-terra.sh

O instalador pergunta o **endereco publico** do lado terra (ex.: https://terra.suaempresa.com.br) e o
**modo de TLS** (declarado = voce tem proxy proprio; embutido = geramos um certificado auto-assinado).

## Requisitos
- Linux (x86_64 ou arm64), qualquer distro. **Nao precisa de Python nem de ffmpeg instalados** — os dois
  vao DENTRO do pacote (por isso ele e' grande).
- Com systemd, o instalador registra os servicos. **Sem systemd** (NAS) ele avisa e voce sobe com
  `sudo /opt/lecsor-terra/lecsor-terra.sh start`.
- Portas: 8085/tcp (API), 8890/udp (SRT), 8889/tcp+udp e 8189/udp (WebRTC), 8888/tcp (HLS).

## Atualizar depois
Troque o codigo em /opt/lecsor-terra/app e reinicie:

    sudo systemctl restart lecsor-terra lecsor-mediamtx     # com systemd
    sudo /opt/lecsor-terra/lecsor-terra.sh restart          # sem systemd

O arquivo /opt/lecsor-terra/ambiente (endereco e TLS) NAO se perde numa atualizacao.
FIM

echo "[terra] empacotando"
( cd "$BASE" && tar -czf "$NOME.tar.gz" "$NOME" )
# PORTAO DA LIMPEZA (dono, 22/12/2026): mede o pacote EMPACOTADO, nao a pasta de staging — e' o
# arquivo publicado que chega na casa do cliente. Log, banco, clipe ou segredo de ambiente = build PARA.
# O `python3` desta maquina e' o atalho da Microsoft Store: existe no PATH e NAO roda (medido 22/12/2026,
# o portao matava o build com rc=49) — por isso o teste aqui e' EXECUTAR, nao `command -v`.
PY=""; for c in python python3 py; do if "$c" -c "import sys" >/dev/null 2>&1; then PY="$c"; break; fi; done
[ -n "$PY" ] || { echo "FALHA: nenhum python funcional para medir a limpeza do pacote" >&2; exit 4; }
# O python NATIVO nao entende o caminho do bash do Windows (`/c/...`): medido 22/12/2026
# (FileNotFoundError no portao). `cygpath -w` traduz quando existe (git-bash/MSYS); no Linux, fica.
ARQ="$BASE/$NOME.tar.gz"
if command -v cygpath >/dev/null 2>&1; then ARQ="$(cygpath -w "$ARQ")"; fi
"$PY" - "$ARQ" <<'PY'
import sys, tarfile
with tarfile.open(sys.argv[1]) as t:
    nomes = t.getnames()
ext = (".log", ".db", ".db-wal", ".db-shm", ".mp4", ".mkv", ".ts", ".env.local")
dirs = ("/gravacoes/", "/envios/", "/ground/hd/", "/medicoes-hd/", "/ground/ordens/", "/relatorio-cenario2/")
proibidos = [n for n in nomes if n.endswith(ext) or any(d in n for d in dirs)]
print(f"[terra] limpeza: {len(nomes)} arquivos no pacote; proibidos: {len(proibidos)}")
for n in proibidos[:10]:
    print("   VAZOU:", n)
sys.exit(1 if proibidos else 0)
PY
TAMANHO_MB=$(( $(stat -c%s "$BASE/$NOME.tar.gz") / 1048576 ))
echo "[terra] tamanho: ${TAMANHO_MB} MB"
# build que nao mede e' build quebrado: o pacote tem de ficar na casa das centenas de MB, nao GB
[ "$TAMANHO_MB" -lt 400 ] || { echo "FALHA: o pacote saiu com ${TAMANHO_MB} MB — artefato de runtime vazou." >&2; exit 4; }
echo "[terra] pronto: $BASE/$NOME.tar.gz"
echo "[terra] conteudo:"
( cd "$SAIDA" && ls -1 && echo "servidor/: $(ls servidor | tr '\n' ' ')" )
