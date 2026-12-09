#!/usr/bin/env bash
# Instala o LADO TERRA do LECSOR Pipeline de Video nesta maquina (Linux).
#
# Quem executa isto e' o CLIENTE (ou o tecnico), com sudo, no servidor/VPS/NAS dele. O pacote ja' traz
# TUDO: o servidor (ground/, admin/, app/, fronts/, db/...), o mediamtx, o **python** e o **ffmpeg/
# ffprobe** — nao depende do que a maquina do cliente tem (a regra do dono, 09/12/2026: "o instalador ja'
# deve ir com tudo que for necessario, da mesma forma que o app de captura ... ele ja' leva empacotado
# tudo que precisa"). Funciona com systemd (servico) ou SEM systemd (o ./lecsor-terra.sh).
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

# ---- o python VEM NO PACOTE: a maquina do cliente nao precisa ter nada instalado --------------------
PY_EMBUTIDO="$AQUI/servidor/python/bin/python3"
EMBUTIDO=1
if [ ! -x "$PY_EMBUTIDO" ]; then
  EMBUTIDO=0
  dizer "AVISO: este pacote nao trouxe o python embutido; usando o python3 do sistema."
  PY_EMBUTIDO="$(command -v python3 || true)"
fi
[ -n "$PY_EMBUTIDO" ] && [ -x "$PY_EMBUTIDO" ] \
  || morrer "sem python3: este pacote nao trouxe o embutido e a maquina nao tem um. Use o pacote oficial."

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

# systemd de verdade? (um NAS costuma nao ter; o instalador cai no ./lecsor-terra.sh sem drama)
TEM_SYSTEMD=0
if [ "$ENSAIO" = "0" ] && command -v systemctl >/dev/null 2>&1 && [ -d /run/systemd/system ]; then TEM_SYSTEMD=1; fi

dizer "destino=$DESTINO  porta=$PORTA  tls=$TLS  endereco=$ENDERECO  systemd=$TEM_SYSTEMD"
[ "$EMBUTIDO" = "1" ] && dizer "python embutido no pacote; ffmpeg embutido: $([ -x "$AQUI/servidor/tools/ffmpeg/ffmpeg" ] && echo sim || echo NAO)"

# 1) usuario de servico (sem login, dono dos dados) — so' no modo real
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
[ -d "$DESTINO/app/python/bin" ] && chmod +x "$DESTINO/app/python/bin/"* 2>/dev/null || true
[ -d "$DESTINO/app/tools/ffmpeg" ] && chmod +x "$DESTINO/app/tools/ffmpeg/"* 2>/dev/null || true

# 3) o python e o ffmpeg usados SAO os do pacote (nada de pip, nada de PATH do cliente)
PY_FINAL="$DESTINO/app/python/bin/python3"
if [ -x "$PY_FINAL" ]; then
  # o `cp -a` da descompactacao pode nao ter trazido o bit de execucao (o pacote e' montado no Windows,
  # que nao guarda esse bit em tudo) — o instalador poe, e CONFERE rodando o proprio binario:
  chmod 755 "$DESTINO/app/python/bin/"* 2>/dev/null || true
  chmod 755 "$DESTINO/app/tools/ffmpeg/"* 2>/dev/null || true
  VERSAO_PY="$("$PY_FINAL" -V 2>&1)" \
    || morrer "o python embutido nao rodou ($VERSAO_PY). Descompacte o pacote INTEIRO e rode de novo."
  dizer "python do pacote: $VERSAO_PY"
  if "$PY_FINAL" -c "import psutil" >/dev/null 2>&1; then
    dizer "psutil presente (o painel de saude mede CPU/memoria/rede)"
  else
    dizer "AVISO: o psutil nao veio no pacote; o painel de saude dira' 'nao medido'."
  fi
elif python3 -c "import psutil" >/dev/null 2>&1; then
  :  # pacote antigo, mas a maquina ja' tem o psutil
else
  # pacote antigo (sem o python embutido): mantem o comportamento anterior, tentando o psutil
  dizer "instalando psutil (o painel de saude mede CPU/memoria/rede com ele)"
  python3 -m pip install --quiet --break-system-packages psutil 2>/dev/null \
    || python3 -m pip install --quiet psutil 2>/dev/null \
    || dizer "AVISO: nao consegui instalar o psutil; o painel de saude dira' 'nao medido' ate' instalar."
fi

# 4) os lancadores (ficam FORA do app, como o ambiente: atualizar o app nao os perde)
trocar() { sed -e "s#__DESTINO__#$DESTINO#g" -e "s#__USUARIO__#$USUARIO#g" \
               -e "s#__PORTA__#$PORTA#g" -e "s#__PORTA_TLS__#$PORTA_TLS#g" "$1" > "$2"; }
trocar "$AQUI/iniciar-api.sh" "$DESTINO/iniciar-api.sh"
chmod 755 "$DESTINO/iniciar-api.sh"
if [ "$TLS" = "embutido" ]; then
  trocar "$AQUI/iniciar-tls.sh" "$DESTINO/iniciar-tls.sh"
  chmod 755 "$DESTINO/iniciar-tls.sh"
fi
if [ -f "$AQUI/lecsor-terra.sh" ]; then
  cp -a "$AQUI/lecsor-terra.sh" "$DESTINO/lecsor-terra.sh"; chmod 755 "$DESTINO/lecsor-terra.sh"
fi

# 5) o ambiente (fora do codigo; e' aqui que mora o endereco publico e o ffmpeg do pacote)
UMASK_ANTES=$(umask); umask 077
{
  echo "# Ambiente do LADO TERRA do LECSOR Pipeline de Video (gerado pelo instalador)."
  echo "# Fica fora do codigo de proposito: atualizar o app NAO mexe neste arquivo."
  echo "LECSOR_TERRA_ENDERECO=$ENDERECO"
  echo "LECSOR_TERRA_TLS=$TLS"
  echo "LECSOR_PORTA_API=$PORTA"
  # o ffmpeg/ffprobe do pacote: o lado terra NUNCA usa o do cliente (ground/ferramentas.py le' estas)
  if [ -x "$DESTINO/app/tools/ffmpeg/ffmpeg" ]; then
    echo "LECSOR_FFMPEG=$DESTINO/app/tools/ffmpeg/ffmpeg"
    echo "LECSOR_FFPROBE=$DESTINO/app/tools/ffmpeg/ffprobe"
  fi
  [ -n "${LECSOR_TOKEN_INGESTAO:-}" ] && echo "LECSOR_TOKEN_INGESTAO=$LECSOR_TOKEN_INGESTAO"
} > "$DESTINO/ambiente"
umask "$UMASK_ANTES"
chmod 640 "$DESTINO/ambiente" 2>/dev/null || true
[ "$ENSAIO" = "1" ] || chown "$USUARIO":"$USUARIO" "$DESTINO/ambiente" 2>/dev/null || true

# 6) o certificado, quando o TLS e' embutido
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

# 7) as unidades systemd (sempre renderizadas em $DESTINO/unidades; instaladas em /etc so' com systemd)
dizer "montando as unidades systemd em $DESTINO/unidades"
mkdir -p "$DESTINO/unidades"
trocar "$AQUI/lecsor-terra.service"     "$DESTINO/unidades/lecsor-terra.service"
trocar "$AQUI/lecsor-mediamtx.service"  "$DESTINO/unidades/lecsor-mediamtx.service"
if [ "$TLS" = "embutido" ]; then
  trocar "$AQUI/lecsor-terra-tls.service" "$DESTINO/unidades/lecsor-terra-tls.service"
else
  rm -f "$DESTINO/unidades/lecsor-terra-tls.service"
fi

if [ "$ENSAIO" = "0" ] && [ "$TEM_SYSTEMD" = "1" ]; then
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
elif [ "$ENSAIO" = "0" ]; then
  dizer "sem systemd: suba com  $DESTINO/lecsor-terra.sh start"
fi

if [ "$TEM_SYSTEMD" = "1" ]; then
  COMO_SOBE="systemctl start lecsor-mediamtx lecsor-terra$( [ "$TLS" = embutido ] && echo ' lecsor-terra-tls')"
  COMO_VER="journalctl -u lecsor-terra -n 50"
else
  COMO_SOBE="$DESTINO/lecsor-terra.sh start"
  COMO_VER="$DESTINO/lecsor-terra.sh status   (log: $DESTINO/log/)"
fi

cat <<FIM

Lado terra instalado.
  Codigo:      $DESTINO/app            (traz o python e o ffmpeg DENTRO)
  Ambiente:    $DESTINO/ambiente       (endereco publico, TLS e o ffmpeg do pacote)
  Servico:     $COMO_SOBE
  Endereco:    $ENDERECO

Proximos passos
  1. Aponte o DNS do endereco para este servidor e libere as portas:
     $PORTA/tcp (API), 8890/udp (SRT), 8889/tcp+udp e 8189/udp (WebRTC), 8888/tcp (HLS).
  2. Atualizar o app depois: troque o codigo em $DESTINO/app e reinicie
     ($COMO_SOBE)  — o $DESTINO/ambiente NAO se perde.
  3. No app do admin (na tela da embarcacao) ponha ESTE endereco no "Lado terra"; a chave gerada
     leva o endereco para o PC de captura.
  4. Ver o que esta' rodando:   $COMO_VER
FIM
