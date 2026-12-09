# Instala o LADO TERRA do LECSOR Pipeline de Video nesta maquina (Windows).
#
# Quem executa isto e' o CLIENTE (ou o tecnico), como ADMINISTRADOR, no servidor/PC dele. O pacote ja'
# traz tudo: o servidor (ground/, admin/, app/, fronts/, db/...), o mediamtx (mediamtx.exe) e o proxy TLS.
# Nada abre janela: a API e o proxy sobem por pythonw.exe (sem console) e o mediamtx pelo proprio exe.
#
# Uso (PowerShell como Administrador):
#   powershell -ExecutionPolicy Bypass -File instalar-terra.ps1
#   powershell -ExecutionPolicy Bypass -File instalar-terra.ps1 -Endereco https://terra.cliente.com.br -Tls declarado
#   powershell -ExecutionPolicy Bypass -File instalar-terra.ps1 -Ensaio   # nao registra nada (so' escreve)
#
# Parametros (todos opcionais; o instalador PERGUNTA o que faltar):
#   -Endereco  endereco publico do lado terra, como o bordo e o cliente o alcancam
#   -Tls       declarado (o cliente tem proxy proprio) | embutido (geramos um auto-assinado)
#   -Porta     porta HTTP da API                          (padrao 8085)
#   -PortaTls  porta do HTTPS no modo embutido            (padrao 443)
#   -Destino   onde instalar                              (padrao C:\lecsor-terra)
#
# Espelha `servidor-linux/instalar-terra.sh`: mesmo contrato, mesma pasta `ambiente` (o endereco e o TLS
# moram FORA do codigo) e os MESMOS papeis, so' que por Tarefa Agendada no boot (o equivalente Windows do
# systemd) em vez de unidades.
[CmdletBinding()]
param(
  [string]$Endereco = $env:LECSOR_ENDERECO,
  [string]$Tls = $env:LECSOR_TLS,
  [int]$Porta = 8085,
  [int]$PortaTls = 443,
  [string]$Destino = $(if ($env:LECSOR_DESTINO) { $env:LECSOR_DESTINO } else { 'C:\lecsor-terra' }),
  [switch]$Ensaio
)

$ErrorActionPreference = 'Stop'
$Aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$Tarefas = @('LECSOR-Terra', 'LECSOR-Mediamtx')

function Dizer($m)  { Write-Host "[lecsor-terra] $m" -ForegroundColor Cyan }
function Morrer($m) { Write-Host "[lecsor-terra] ERRO: $m" -ForegroundColor Red; exit 1 }

if (-not (Test-Path (Join-Path $Aqui 'servidor\ground'))) {
  Morrer "pacote incompleto: falta $Aqui\servidor\ground (descompacte o .zip inteiro)."
}

if (-not $Endereco) { $Endereco = (Read-Host 'Endereco publico deste lado terra (ex.: https://terra.suaempresa.com.br)') }
$Endereco = ("$Endereco").Trim()
if (-not $Endereco) { Morrer "sem o endereco: e' ele que o bordo e o cliente usam para chegar aqui." }
if ($Endereco -notmatch '^https?://') { Morrer "o endereco tem de comecar com http:// ou https://" }

if (-not $Tls) { if ($Endereco -match '^https:') { $Tls = 'embutido' } else { $Tls = 'declarado' } }
if (@('declarado', 'embutido') -notcontains $Tls) { Morrer "o TLS tem de ser 'declarado' ou 'embutido'" }

Dizer "destino=$Destino  porta=$Porta  tls=$Tls  endereco=$Endereco"

# 1) os arquivos
Dizer "copiando o servidor para $Destino\app"
New-Item -ItemType Directory -Force -Path "$Destino\app", "$Destino\tls", "$Destino\unidades" | Out-Null
Copy-Item -Recurse -Force -Path "$Aqui\servidor\*" -Destination "$Destino\app\"

# 2) o `ambiente.json` (fora do codigo: atualizar o app NAO mexe nele). E' o que o lado terra le.
$ambiente = [ordered]@{
  LECSOR_TERRA_ENDERECO = $Endereco
  LECSOR_TERRA_TLS      = $Tls
  LECSOR_PORTA_API      = "$Porta"
}
# o ffmpeg/ffprobe do proprio pacote: o lado terra NUNCA usa o do cliente (ground/ferramentas.py le' estas)
$ffmpeg = Join-Path $Destino 'app\tools\ffmpeg\ffmpeg.exe'
if (Test-Path $ffmpeg) {
  $ambiente['LECSOR_FFMPEG']  = $ffmpeg
  $ambiente['LECSOR_FFPROBE'] = (Join-Path $Destino 'app\tools\ffmpeg\ffprobe.exe')
}
if ($env:LECSOR_TOKEN_INGESTAO) { $ambiente['LECSOR_TOKEN_INGESTAO'] = $env:LECSOR_TOKEN_INGESTAO }
$json = $ambiente | ConvertTo-Json
[System.IO.File]::WriteAllText("$Destino\app\ambiente.json", $json, (New-Object System.Text.UTF8Encoding($false)))

# 3) o python (sem janela: pythonw.exe)
$Py = Join-Path $Destino 'app\python\pythonw.exe'
if (-not (Test-Path $Py)) {
  $cmd = Get-Command pythonw.exe -ErrorAction SilentlyContinue
  if ($cmd) { $Py = $cmd.Source }
}
if (-not $Py -or -not (Test-Path $Py)) { Morrer "pythonw.exe nao encontrado (embuta o python no pacote ou ponha no PATH)." }

# 4) as tarefas (sempre renderizadas em $Destino\unidades; registradas no modo real)
$media = "$Destino\app\tools\mediamtx\mediamtx.exe"
$mapaBase = @{ '__DESTINO__' = $Destino; '__ENDERECO__' = $Endereco; '__PORTA__' = "$Porta"; '__PORTA_TLS__' = "$PortaTls" }
function Render($template, $destino, $extra) {
  $texto = Get-Content -Raw -LiteralPath (Join-Path $Aqui $template)
  $mapa = $mapaBase.Clone()
  foreach ($k in $extra.Keys) { $mapa[$k] = $extra[$k] }
  foreach ($k in $mapa.Keys) { $texto = $texto.Replace($k, [string]$mapa[$k]) }
  [System.IO.File]::WriteAllText($destino, $texto, (New-Object System.Text.UnicodeEncoding($false, $true)))
}

Dizer "montando as tarefas em $Destino\unidades"
Render 'lecsor-terra.xml' "$Destino\unidades\lecsor-terra.xml" @{
  '__COMANDO__' = $Py; '__ARGUMENTOS__' = "ground\api.py $Porta"; '__DIR__' = "$Destino\app"
}
Render 'lecsor-mediamtx.xml' "$Destino\unidades\lecsor-mediamtx.xml" @{
  '__COMANDO__' = $media; '__ARGUMENTOS__' = ''; '__DIR__' = "$Destino\app\tools\mediamtx"
}
if ($Tls -eq 'embutido') {
  $Tarefas += 'LECSOR-Terra-TLS'
  Render 'lecsor-terra-tls.xml' "$Destino\unidades\lecsor-terra-tls.xml" @{
    '__COMANDO__' = $Py; '__ARGUMENTOS__' = "servidor-windows\proxy-tls.py $PortaTls $Porta"; '__DIR__' = "$Destino\app"
  }
} else {
  Remove-Item -Force -ErrorAction SilentlyContinue "$Destino\unidades\lecsor-terra-tls.xml"
}

# 5) registrar e subir
if ($Ensaio) {
  Dizer "ENSAIO: nada foi registrado no sistema; as tarefas estao em $Destino\unidades"
} else {
  $admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
  if (-not $admin) { Morrer "rode como ADMINISTRADOR (precisa registrar as tarefas no boot)." }
  foreach ($t in $Tarefas) {
    Dizer "registrando a tarefa $t no boot"
    schtasks.exe /Create /TN $t /XML "$Destino\unidades\$($t.ToLower()).xml" /F | Out-Null
    schtasks.exe /Run /TN $t | Out-Null
  }
  Start-Sleep -Seconds 3
  try {
    $r = Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 "http://127.0.0.1:$Porta/api/saude"
    Dizer "OK: a API respondeu em http://127.0.0.1:$Porta/api/saude (HTTP $($r.StatusCode))"
  } catch {
    Dizer "ATENCAO: a API ainda nao respondeu - veja: schtasks /Query /TN LECSOR-Terra /V /FO LIST"
  }
}

$lista = ($Tarefas -join ', ')
Write-Host ''
Write-Host 'Lado terra instalado.'
Write-Host "  Codigo:    $Destino\app"
Write-Host "  Ambiente:  $Destino\app\ambiente.json   (endereco publico e TLS; fora do codigo)"
Write-Host "  Tarefas:   $lista   (no boot, sem janela)"
Write-Host "  Endereco:  $Endereco"
Write-Host ''
Write-Host 'Proximos passos'
Write-Host "  1. Aponte o DNS do endereco para este servidor e libere as portas:"
Write-Host "     $Porta/tcp (API), 8890/udp (SRT), 8889/tcp+udp e 8189/udp (WebRTC), 8888/tcp (HLS)."
Write-Host "  2. Atualizar o app depois: troque o codigo em $Destino\app e rode"
Write-Host "     schtasks /End /TN LECSOR-Terra ; schtasks /Run /TN LECSOR-Terra"
Write-Host "     (o $Destino\app\ambiente.json NAO se perde)."
Write-Host "  3. No app do admin (na tela da embarcacao) ponha ESTE endereco no 'Lado terra'; a chave"
Write-Host "     gerada leva o endereco para o PC de captura."
