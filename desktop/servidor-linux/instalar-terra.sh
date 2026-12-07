#!/usr/bin/env bash
# Instala o LADO TERRA do LECSOR Pipeline de Video nesta maquina (Linux com systemd).
#
# Quem executa isto e' o CLIENTE (ou o tecnico), com sudo, no servidor/VPS/NAS dele. O pacote ja' traz
# tudo: o servidor (ground/, admin/, app/, fronts/, db/...), o mediamtx e as unidades systemd.
#
# Uso:
#   sudo bash instalar-terra.sh
#   sudo LECSOR_ENDERECO=https://terra.cliente.com.br LECSOR_TLS=declarado bash instalar-terra.sh
#   sudo bash instalar-terra.sh --ensaio          # nao cria usuario nem sobe servico (so' escreve)
#
# Variaveis (todas opcionais; o instalador PERGUNTA o que faltar num terminal):
#   LECSOR_ENDERECO  endereco publico do lado terra, como o bordo e o cliente o alcancam
#   LECSOR_TLS       declarado (o cliente tem proxy proprio) | embutido (geramos um auto-assinado)
#   LECSOR_PORTA     porta HTTP da API                            (padrao 8085)
#   LECSOR_PORTA_TLS porta do HTTPS no modo embutido              (padrao 443)
#   LECSOR_DESTINO   onde instalar                                (padrao /opt/lecsor-terra)
#   LECSOR_USUARIO   usuario de servico                           (padrao lecsor)
set -euo pipefail

AQUI="$(cd "$(dirname "$0")" && pwd)"
DESTINO="${LECSOR_DESTINO:-/opt/lecsor-terra}"
USUARIO="${LECSOR_USUARIO:-lecsor}"
PORTA="${LECSOR_PORTA:-8085}"
PORTA_TLS="${LECSOR_PORTA_TLS:-443}"
TLS="${LECSOR_TLS:-}"
ENDERECO="${LECSOR_ENDERECO:-}"
ENSAIO=0
[ "${1:-}" = "--ensaio" ] && ENSAIO=1

dizer() { printf '\033[1m[lecsor-terra]\033[0m %s\n' "$*"; }
morrer() { printf '\033[31m[lecsor-terra] ERRO:\033[0m %s\n' "$*" >&2; exit 1; }

[ "$ENSAIO" = "1" ] || [ "$(id -u)" = "0" ] || morrer "rode com sudo (precisa criar usuario e servico)."
[ -d "$AQUI/servidor/ground" ] || morrer "pacote incompleto: falta $AQUI/servidor/ground (descompacte o .tar.gz inteiro)."
command -v python3 >/dev/null || morrer "python3 nao encontrado (instale o python3, >= 3.10)."

if [ -z "$ENDERECO" ] && [ -t 0 ]; then
  printf 'Endereco publico deste lado terra (ex.: https://terra.suaempresa.com.br): '
  read -r ENDERECO
fi
[ -n "$ENDERECO" ] || morrer "sem LECSOR_ENDERECO: e' ele que o bordo e o cliente usam para chegar aqui."
case "$ENDERECO" in http://*|https://*) ;; *) morrer "LECSOR_ENDERECO tem de comecar com http:// ou https://";; esac

if [ -z "$TLS" ]; then
  if [ "$(printf '%s' "$ENDERECO" | cut -c1-6)" = "https:" ]; then TLS="embutido"; else TLS="declarado"; fi
fi
case "$TLS" in declarado|embutido) ;; *) morrer "LECSOR_TLS tem de ser 'declarado' ou 'embutido'";; esac

dizer "destino=$DESTINO  porta=$PORTA  tls=$TLS  endereco=$ENDERECO"

# 1) usuario de servico (sem login, dono dos dados)
if [ "$ENSAIO" = "0" ] && ! id -u "$USUARIO" >/dev/null 2>&1; then
  dizer "criando o usuario de servico '$USUARIO'"
  useradd --system --no-create-home --shell /usr/sbin/nologin "$USUARIO" 2>/dev/null \
    || useradd --system --no-create-home --shell /sbin/nologin "$USUARIO"
fi

# 2) os arquivos
dizer "copiando o servidor para $DESTINO/app"
mkdir -p "$DESTINO/app" "$DESTINO/tls"
[ "$ENSAIO" = "0" ] && mkdir -p /var/log
cp -a "$AQUI/servidor/." "$DESTINO/app/"
chmod +x "$DESTINO/app/tools/mediamtx/mediamtx" 2>/dev/null || true

# 3) o python precisa do psutil (CPU/memoria/rede do retrato de saude)
if ! python3 -c "import psutil" >/dev/null 2>&1; then
  dizer "instalando psutil (o painel de saude mede CPU/memoria/rede com ele)"
  python3 -m pip install --quiet --break-system-packages psutil 2>/dev/null \
    || python3 -m pip install --quiet psutil 2>/dev/null \
    || dizer "AVISO: nao consegui instalar o psutil; o painel de saude dirá 'nao medido' ate' instalar."
fi

# 4) o ambiente (fora do codigo; e' aqui que mora o endereco publico)
UMASK_ANTES=$(umask); umask 077
{
  echo "# Ambiente do LADO TERRA do LECSOR Pipeline de Video (gerado pelo instalador)."
  echo "# Fica fora do codigo de proposito: atualizar o app NAO mexe neste arquivo."
  echo "LECSOR_TERRA_ENDERECO=$ENDERECO"
  echo "LECSOR_TERRA_TLS=$TLS"
  echo "LECSOR_PORTA_API=$PORTA"
  [ -n "${LECSOR_TOKEN_INGESTAO:-}" ] && echo "LECSOR_TOKEN_INGESTAO=$LECSOR_TOKEN_INGESTAO"
} > "$DESTINO/ambiente"
umask "$UMASK_ANTES"
chmod 640 "$DESTINO/ambiente" 2>/dev/null || true
[ "$ENSAIO" = "1" ] || chown "$USUARIO":"$USUARIO" "$DESTINO/ambiente" 2>/dev/null || true

# 5) o certificado, quando o TLS e' embutido
if [ "$TLS" = "embutido" ] && [ ! -s "$DESTINO/tls/lecsor.crt" ]; then
  if command -v openssl >/dev/null; then
    dizer "gerando certificado auto-assinado (o navegador do cliente vai avisar da primeira vez)"
    HOST="$(printf '%s' "$ENDERECO" | sed -E 's#https?://##; s#/.*$##; s#:.*$##')"
    openssl req -x509 -newkey rsa:2048 -nodes -days 825 \
      -keyout "$DESTINO/tls/lecsor.key" -out "$DESTINO/tls/lecsor.crt" \
      -subj "/CN=$HOST" -addext "subjectAltName=DNS:$HOST" >/dev/null 2>&1 \
      || dizer "AVISO: openssl nao gerou o certificado; ponha um em $DESTINO/tls/lecsor.crt"
    chmod 600 "$DESTINO/tls/lecsor.key" 2>/dev/null || true
  else
    dizer "AVISO: TLS embutido pedido mas sem openssl — ponha cert/chave em $DESTINO/tls/"
  fi
fi

# 6) as unidades systemd (sempre renderizadas em $DESTINO/unidades; instaladas em /etc no modo real)
dizer "montando as unidades systemd em $DESTINO/unidades"
mkdir -p "$DESTINO/unidades"
trocar() { sed -e "s#__DESTINO__#$DESTINO#g" -e "s#__USUARIO__#$USUARIO#g" \
               -e "s#__PORTA__#$PORTA#g" -e "s#__PORTA_TLS__#$PORTA_TLS#g" "$1" > "$2"; }
trocar "$AQUI/lecsor-terra.service"     "$DESTINO/unidades/lecsor-terra.service"
trocar "$AQUI/lecsor-mediamtx.service"  "$DESTINO/unidades/lecsor-mediamtx.service"
if [ "$TLS" = "embutido" ]; then
  trocar "$AQUI/lecsor-terra-tls.service" "$DESTINO/unidades/lecsor-terra-tls.service"
else
  rm -f "$DESTINO/unidades/lecsor-terra-tls.service"
fi

if [ "$ENSAIO" = "0" ]; then
  cp -a "$DESTINO/unidades/." /etc/systemd/system/
  dizer "subindo os servicos (lecsor-mediamtx, lecsor-terra$( [ "$TLS" = embutido ] && echo ', lecsor-terra-tls'))"
  systemctl daemon-reload
  systemctl enable --now lecsor-mediamtx.service >/dev/null 2>&1 || dizer "AVISO: lecsor-mediamtx nao subiu (veja: journalctl -u lecsor-mediamtx)"
  systemctl enable --now lecsor-terra.service  >/dev/null 2>&1 || true
  [ "$TLS" = "embutido" ] && systemctl enable --now lecsor-terra-tls.service >/dev/null 2>&1 || true
  sleep 2
  if curl -fsS "http://127.0.0.1:$PORTA/api/saude" >/dev/null 2>&1; then
    dizer "OK: a API respondeu em http://127.0.0.1:$PORTA/api/saude"
  else
    dizer "ATENCAO: a API ainda nao respondeu — veja: journalctl -u lecsor-terra -n 50"
  fi
fi

cat <<FIM

Lado terra instalado.
  Codigo:      $DESTINO/app
  Ambiente:    $DESTINO/ambiente   (endereco publico e TLS)
  Servicos:    lecsor-mediamtx, lecsor-terra$( [ "$TLS" = embutido ] && echo ', lecsor-terra-tls')
  Endereco:    $ENDERECO

Proximos passos
  1. Aponte o DNS do endereco para este servidor e libere as portas:
     $PORTA/tcp (API), 8890/udp (SRT), 8889/tcp+udp e 8189/udp (WebRTC), 8888/tcp (HLS).
  2. Atualizar o app depois: troque o codigo em $DESTINO/app e rode
     systemctl restart lecsor-terra lecsor-mediamtx   (o $DESTINO/ambiente NAO se perde).
  3. No app do admin (na tela da embarcacao) ponha ESTE endereco no "Lado terra"; a chave gerada
     leva o endereco para o PC de captura.
FIM
