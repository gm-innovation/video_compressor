# 074 F10.1 (dono, 28/12/2026) - O INSTALADOR ENCERRA A ARVORE DA VERSAO ANTERIOR ANTES DE SUBSTITUIR A PASTA.
#
# MEDIDO na bancada em 28/12/2026 (Muse, 16:56): instalando a 0.90.0 POR CIMA com o app aberto e gravando, os
# DOIS `gravacao_continua.py` da 0.89.0 (de 13:56) sobreviveram como orfaos; o ffmpeg antigo do radar seguiu
# segurando o dispositivo e o gravador novo entrou em FREIO (tentativa 93, espera 120 s). O instalador do
# electron-builder encerra o APP (LECSOR.exe) e nao os filhos que rodam script de dentro da pasta antiga.
#
# Regra do dono: o casamento e' pela PASTA DA INSTALACAO na linha de comando E pelo USUARIO da instalacao.
# Processo de outra instalacao ou de outro usuario na MESMA maquina NAO se toca. Nunca "todo python", nunca
# "todo ffmpeg".
# ASCII PURO DE PROPOSITO: o Windows PowerShell 5.1 le .ps1 sem BOM como ANSI e um caractere
# acentuado dentro de uma STRING parte o parser (MEDIDO em 28/12/2026: 'dono ilegivel - NAO toquei'
# virou erro de sintaxe e o instalador nao encerrou nada). Nada de acento aqui, nem em comentario.
param(
  [Parameter(Mandatory = $true)][string]$Pasta,
  [string]$Usuario = "",
  [string]$Saida = ""
)
$ErrorActionPreference = "SilentlyContinue"

$pastaMin = $Pasta.TrimEnd("\")
if (-not $Usuario) {
  # O usuario da INSTALACAO: o dono da propria pasta (nao o usuario elevado que porventura rodou o instalador).
  try { $Usuario = ((Get-Acl $pastaMin).Owner -replace ".*\\", "") } catch { $Usuario = "" }
}
if (-not $Usuario) { $Usuario = $env:USERNAME }
if (-not $Saida) { $Saida = Join-Path $env:LOCALAPPDATA "LECSOR\arvore-encerrada.json" }

$casados = @(); $encerrados = @(); $foraDoUsuario = @(); $erros = @()
# NUNCA casar a SI MESMO NEM A CADEIA QUE ME CHAMOU: a linha de comando desta chamada TAMBEM carrega a pasta
# (parametro -Pasta) e o INSTALADOR que me chamou carrega a pasta no /D=<alvo> da propria linha de comando.
# MEDIDO em 28/12/2026 na primeira execucao: sem a guarda o script encerrava a propria arvore e morria ANTES de
# gravar o json (stdout vazio, sem arquivo). MEDIDO de novo no mesmo dia, com a guarda so do proprio pid: o
# script encerrou o INSTALADOR (a linha de comando dele tinha /D=<alvo>) e a instalacao abortou no customInit
# (rc=-1, acervo NAO preservado). Agora fica de fora a cadeia de pais (ate' 8 niveis). Nao uso o caminho da
# imagem: no cliente o orfao E' um python.exe e o caminho da imagem e' compartilhado (mataria de mais).
$meuPid = $PID
$meusPids = @()
$atual = $meuPid
for ($i = 0; $i -lt 8; $i++) {
  $meusPids += [int]$atual
  $p = Get-CimInstance Win32_Process -Filter ("ProcessId=" + [int]$atual) | Select-Object -First 1
  if (-not $p) { break }
  if (-not $p.ParentProcessId -or [int]$p.ParentProcessId -eq 0) { break }
  $atual = [int]$p.ParentProcessId
}
$cands = Get-CimInstance Win32_Process | Where-Object {
  $_.CommandLine -and ($_.CommandLine -like ("*" + $pastaMin + "*")) -and
  ($meusPids -notcontains [int]$_.ProcessId) -and
  ($_.CommandLine -notlike "*encerrar-arvore.ps1*")
}
foreach ($m in $cands) {
  $dono = ""
  try {
    $o = Invoke-CimMethod -InputObject $m -MethodName GetOwner
    if ($o.ReturnValue -eq 0 -and $o.User) { $dono = [string]$o.User }
  } catch { }
  # SEM MEDIDA NAO SE TOCA (dono: "processo de outra instalacao ou de outro usuario NAO se toca"): dono
  # ILEGIVEL cai no lado de fora e fica declarado - o contrario (matar o que nao consegui medir) e' o risco
  # exato que a regra proibe. O app, na subida, faz a segunda conferencia (F10.2).
  if (-not $dono) {
    $foraDoUsuario += [int]$m.ProcessId
    $erros += ("{0}: dono ilegivel - NAO toquei" -f [int]$m.ProcessId)
    continue
  }
  if ($Usuario -and ($dono -ne $Usuario)) { $foraDoUsuario += [int]$m.ProcessId; continue }
  $casados += [pscustomobject]@{ pid = [int]$m.ProcessId; nome = [string]$m.Name }
}
foreach ($alvo in $casados) {
  try {
    Stop-Process -Id $alvo.pid -Force -ErrorAction Stop
    $encerrados += $alvo.pid
  } catch { $erros += ("{0}: {1}" -f $alvo.pid, $_.Exception.Message) }
}
# Espera curta e CONFERENCIA: o que foi encerrado tem de estar fora (a prova nao e' o pedido, e' o estado).
$prazo = (Get-Date).AddSeconds(10)
do {
  $vivos = @()
  foreach ($pid_ in $encerrados) { if (Get-Process -Id $pid_ -ErrorAction SilentlyContinue) { $vivos += $pid_ } }
  if ($vivos.Count -eq 0) { break }
  Start-Sleep -Milliseconds 250
} while ((Get-Date) -lt $prazo)

# A FRASE que o app declara na tela e no log (F10.2): o dono quer "quantos orfaos e de que versao eram" -
# o script mede o que ENCERROU; a versao quem acrescenta e' o app (o instalador registra a versao anterior).
# UMA string so': com a concatenacao, o `-f` do PowerShell formata apenas o SEGUNDO pedaco e o texto sai com
# `{0}`/`{1}`/`{2}` literais na tela do cliente (MEDIDO em 28/12/2026 no registro do script).
$texto = ("arvore da versao anterior (pasta {0}, usuario {1}): {2} processo(s) casado(s), {3} encerrado(s), {4} ainda vivo(s), {5} de outro usuario (nao tocado)" -f $pastaMin, $Usuario, $casados.Count, $encerrados.Count, $vivos.Count, $foraDoUsuario.Count)
$registro = [ordered]@{
  quando          = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
  texto           = $texto
  pasta           = $pastaMin
  usuario         = $Usuario
  casados         = $casados
  encerrados      = $encerrados
  ainda_vivos     = $vivos
  fora_do_usuario = $foraDoUsuario
  erros           = $erros
}
$dir = Split-Path -Parent $Saida
if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
$registro | ConvertTo-Json -Compress -Depth 5 | Out-File -Encoding utf8 $Saida
# a mesma linha vai para o stdout (o instalador grava no log da preservacao)
"ARVORE: casados={0} encerrados={1} ainda_vivos={2} fora_do_usuario={3} usuario={4}" -f `
  ($casados.Count), ($encerrados.Count), ($vivos.Count), ($foraDoUsuario.Count), $Usuario
