# 074 F10.1 + F11.1 (dono, 28-29/12/2026) - O INSTALADOR ENCERRA A ARVORE DA VERSAO ANTERIOR, INCLUSIVE OS NETOS.
#
# MEDIDO na bancada em 29/12/2026 (Muse, 08:44): instalando a 0.91.0 POR CIMA com Cam1 e Radar gravando, o
# instalador encerrou app, mediamtx e os pythons da versao anterior, mas os DOIS ffmpeg gravadores (pids 40332
# e 38332, criados em 28/12 16:58, PAIS JA' MORTOS) continuaram VIVOS segurando os dispositivos e gerando
# blocos; o gravador novo entrou em FREIO por erro de I/O e o painel mostrou "1 gravando" com o radar gerando
# bloco por orfao. (Na F10.1, em 28/12 16:56, instalando por cima com o app gravando, os DOIS
# `gravacao_continua.py` da versao anterior sobreviveram: o electron-builder encerra o APP, nao os filhos que
# rodam script de dentro da pasta antiga.)
#
# CAUSA MEDIDA no proprio pacote (29/12/2026): o gravador sobe o ffmpeg PELO NOME (`ground/gravacao_continua.py`
# linha 2259, `comuns = ["ffmpeg", ...]`), entao a linha de comando do ffmpeg NAO carrega a pasta da
# instalacao; e a pasta de blocos sai ESCAPADA no argv (`C\:/Users/.../hd/blocos/cam1/bloco-%Y%m%d-%H%M%S.ts`),
# entao o casamento por caminho cru tambem nao pega. O `caminho_ffmpeg()` do pacote resolveu por PATH da
# maquina (medido): "executavel dentro da pasta" sozinho NAO basta.
#
# Regra do dono (F11.1): o casamento passa a ser por PASTA DA INSTALACAO na linha de comando, por EXECUTAVEL
# DENTRO DA PASTA, por PASTA DE BLOCOS DECLARADA (com o escape do ffmpeg desfeito) ou por PAI REGISTRADO
# (filho/neto de quem este script encerrou) - SEMPRE com o USUARIO da instalacao. Processo de outra instalacao
# ou de outro usuario NA MESMA maquina NAO se toca. Nunca "todo python", nunca "todo ffmpeg".
#
# ASCII PURO DE PROPOSITO: o Windows PowerShell 5.1 le .ps1 sem BOM como ANSI e um caractere acentuado dentro
# de uma STRING parte o parser (MEDIDO em 28/12/2026).
param(
  [Parameter(Mandatory = $true)][string]$Pasta,
  [string]$Usuario = "",
  [string]$Saida = "",
  [string]$Log = "",
  [string]$Blocos = ""
)
$ErrorActionPreference = "SilentlyContinue"

$pastaMin = $Pasta.TrimEnd("\")
if (-not $Blocos) { $Blocos = Join-Path $env:LOCALAPPDATA "LECSOR\hd" }
$blocosMin = $Blocos.TrimEnd("\")
if (-not $Usuario) {
  # O usuario da INSTALACAO: o dono da propria pasta (nao o usuario elevado que porventura rodou o instalador).
  try { $Usuario = ((Get-Acl $pastaMin).Owner -replace ".*\\", "") } catch { $Usuario = "" }
}
if (-not $Usuario) { $Usuario = $env:USERNAME }
if (-not $Saida) { $Saida = Join-Path $env:LOCALAPPDATA "LECSOR\arvore-encerrada.json" }
if (-not $Log) { $Log = Join-Path $env:LOCALAPPDATA "LECSOR\log-preservacao.txt" }

# O escape do ffmpeg desfaz o dois-pontos do drive e troca a barra: `C\:/Users/...` -> `C:\Users\...`.
# Sem isto a pasta de blocos declarada NUNCA casa (MEDIDO em 29/12/2026).
function Normalizar([string]$t) {
  if (-not $t) { return "" }
  $t = $t -replace "\\:", ":"
  $t = $t -replace "/", "\"
  return $t
}

# NUNCA casar a SI MESMO NEM A CADEIA QUE ME CHAMOU: a linha de comando desta chamada carrega a pasta
# (parametro -Pasta) e o INSTALADOR que me chamou carrega a pasta no /D=<alvo> da propria linha de comando.
# MEDIDO em 28/12/2026: sem a guarda o script encerrava a propria arvore e morria ANTES de gravar o json; com a
# guarda so' do proprio pid, ele encerrou o INSTALADOR e a instalacao abortou no customInit (rc=-1, acervo NAO
# preservado). Agora fica de fora a cadeia de pais (ate' 8 niveis).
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

$todos = @(Get-CimInstance Win32_Process)
$aEncerrar = @{}          # pid -> sinal
$foraDoUsuario = @()
$duvidas = @()
$erros = @()

# SEM MEDIDA NAO SE TOCA (dono: "processo de outra instalacao ou de outro usuario NAO se toca"): dono ILEGIVEL
# cai no lado de fora e fica declarado - o contrario (matar o que nao consegui medir) e' o risco exato que a
# regra proibe. O app, na subida, faz a segunda conferencia (F10.2/F11.2).
function DonoOk($proc) {
  $dono = ""
  try {
    $o = Invoke-CimMethod -InputObject $proc -MethodName GetOwner
    if ($o.ReturnValue -eq 0 -and $o.User) { $dono = [string]$o.User }
  } catch { $dono = "" }
  if (-not $dono) { return "ilegivel" }
  if ($Usuario -and ($dono -ne $Usuario)) { return "outro" }
  return "ok"
}

# (1) PRIMEIRA PASSADA: pasta na linha de comando, executavel na pasta ou pasta de blocos declarada.
foreach ($p in $todos) {
  $alvoPid = [int]$p.ProcessId
  if ($meusPids -contains $alvoPid) { continue }
  if ($p.CommandLine -and ($p.CommandLine -like ("*encerrar-arvore.ps1*"))) { continue }
  $cmd = [string]$p.CommandLine
  $exe = [string]$p.ExecutablePath
  $sinal = ""
  if ($cmd -and ($cmd -like ("*" + $pastaMin + "*"))) { $sinal = "pasta-na-linha-de-comando" }
  elseif ($exe -and ($exe -like ("*" + $pastaMin + "*"))) { $sinal = "executavel-na-pasta" }
  elseif ($cmd -and $blocosMin -and (((Normalizar $cmd) -like ("*" + $blocosMin + "*")))) { $sinal = "pasta-de-blocos-declarada" }
  if (-not $sinal) { continue }
  $d = DonoOk $p
  if ($d -eq "ok") { $aEncerrar[$alvoPid] = $sinal }
  elseif ($d -eq "ilegivel") { $foraDoUsuario += $alvoPid; $erros += ("{0}: dono ilegivel - NAO toquei" -f $alvoPid) }
  else { $foraDoUsuario += $alvoPid }
}

# (2) FILHOS E NETOS: quem e' filho de um processo que ESTE script vai encerrar morre junto, ate' 4 niveis.
# E' o sinal que pega o ffmpeg neto do gravador (o pai morre e o filho fica segurando o dispositivo).
$nivel = 0
do {
  $novos = @()
  foreach ($p in $todos) {
    $alvoPid = [int]$p.ProcessId
    if ($meusPids -contains $alvoPid) { continue }
    if ($aEncerrar.ContainsKey($alvoPid)) { continue }
    if ($foraDoUsuario -contains $alvoPid) { continue }
    if (-not $p.ParentProcessId) { continue }
    if (-not $aEncerrar.ContainsKey([int]$p.ParentProcessId)) { continue }
    $d = DonoOk $p
    if ($d -eq "ok") {
      $aEncerrar[$alvoPid] = "filho-de-processo-encerrado (" + $aEncerrar[[int]$p.ParentProcessId] + ")"
      $novos += $alvoPid
    } elseif ($d -eq "ilegivel") {
      $foraDoUsuario += $alvoPid
      $erros += ("{0}: dono ilegivel - NAO toquei (filho)" -f $alvoPid)
    } else {
      $foraDoUsuario += $alvoPid
    }
  }
  $nivel++
} while ($novos.Count -gt 0 -and $nivel -lt 4)

# (3) ENCERRA (o registro nomeia POR QUE cada um foi casado).
$casados = @()
$encerrados = @()
foreach ($pid_ in @($aEncerrar.Keys)) {
  $proc = $todos | Where-Object { [int]$_.ProcessId -eq [int]$pid_ } | Select-Object -First 1
  $casados += [pscustomobject]@{ pid = [int]$pid_; nome = [string]$proc.Name; sinal = [string]$aEncerrar[$pid_] }
}
foreach ($alvo in $casados) {
  try {
    Stop-Process -Id $alvo.pid -Force -ErrorAction Stop
    $encerrados += $alvo.pid
  } catch { $erros += ("{0}: {1}" -f $alvo.pid, $_.Exception.Message) }
}

# (4) CONFERENCIA: o que foi encerrado tem de estar fora (a prova nao e' o pedido, e' o estado).
$vivos = @()
$prazo = (Get-Date).AddSeconds(10)
do {
  $vivos = @()
  foreach ($pid_ in $encerrados) { if (Get-Process -Id $pid_ -ErrorAction SilentlyContinue) { $vivos += $pid_ } }
  if ($vivos.Count -eq 0) { break }
  Start-Sleep -Milliseconds 250
} while ((Get-Date) -lt $prazo)

# (5) O QUE AINDA SEGURA O DISPOSITIVO: ffmpeg/ffprobe citando a pasta de blocos declarada que NAO se pode
# provar serem desta instalacao ficam DECLARADOS como duvida (nunca encerrados as cegas). O dono exige a
# declaracao, nao o silencio: sem identidade provada, o app declara a duvida e marca a camera como INCERTA.
foreach ($p in (Get-CimInstance Win32_Process)) {
  $alvoPid = [int]$p.ProcessId
  if ($meusPids -contains $alvoPid) { continue }
  if ($encerrados -contains $alvoPid) { continue }
  $nome = [string]$p.Name
  if ($nome -notmatch "(?i)ffmpeg|ffprobe") { continue }
  $cmd = Normalizar ([string]$p.CommandLine)
  if (-not $cmd) { continue }
  if (-not ($cmd -like ("*" + $blocosMin + "*"))) { continue }
  $duvidas += [pscustomobject]@{ pid = $alvoPid; nome = $nome; motivo = "ffmpeg na pasta de blocos declarada sem pai registrado - nao encerrei" }
}

# (6) MERGE: o instalador chama este script DUAS vezes (a pasta do app e a subpasta do app) e a 2a chamada
# SOBRESCREVIA o registro da 1a (MEDIDO em 28/12/2026: o registro saia "0 casado(s)" com a arvore encerrada).
$anterior = $null
if (Test-Path $Saida) { try { $anterior = (Get-Content -Raw -Path $Saida) | ConvertFrom-Json } catch { $anterior = $null } }
$pastas = @()
if ($anterior -and $anterior.pastas) { $pastas += @($anterior.pastas) }
elseif ($anterior -and $anterior.pasta) { $pastas += [string]$anterior.pasta }
$pastas += $pastaMin
if ($anterior) {
  $casados = @($anterior.casados) + $casados
  $encerrados = @($anterior.encerrados) + $encerrados
  $vivos = @(@($anterior.ainda_vivos) + $vivos)
  $foraDoUsuario = @($anterior.fora_do_usuario) + $foraDoUsuario
  if ($anterior.erros) { $erros = @($anterior.erros) + $erros }
  if ($anterior.duvidas) { $duvidas = @($anterior.duvidas) + $duvidas }
}
$porSinal = @()
foreach ($s in @("pasta-na-linha-de-comando", "executavel-na-pasta", "pasta-de-blocos-declarada")) {
  $n = @($casados | Where-Object { $_.sinal -eq $s }).Count
  if ($n -gt 0) { $porSinal += ("{0} por {1}" -f $n, $s) }
}
$nFilhos = @($casados | Where-Object { $_.sinal -like "filho-de-processo-encerrado*" }).Count
if ($nFilhos -gt 0) { $porSinal += ("{0} por pai-registrado" -f $nFilhos) }
$ondePastas = "pasta " + ($pastas -join "; ")
if ($pastas.Count -gt 1) { $ondePastas = "pastas " + ($pastas -join "; ") }
$texto = ("arvore da versao anterior ({0}, usuario {1}): {2} processo(s) casado(s) [{3}], {4} encerrado(s), {5} ainda vivo(s), {6} de outro usuario (nao tocado), {7} em duvida" -f $ondePastas, $Usuario, $casados.Count, ($porSinal -join ", "), $encerrados.Count, $vivos.Count, $foraDoUsuario.Count, $duvidas.Count)
$registro = [ordered]@{
  quando          = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
  texto           = $texto
  pasta           = $pastaMin
  pastas          = $pastas
  blocos          = $blocosMin
  usuario         = $Usuario
  casados         = $casados
  encerrados      = $encerrados
  ainda_vivos     = $vivos
  fora_do_usuario = $foraDoUsuario
  duvidas         = $duvidas
  erros           = $erros
}
$dir = Split-Path -Parent $Saida
if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
$registro | ConvertTo-Json -Compress -Depth 6 | Out-File -Encoding utf8 $Saida
# A MESMA linha vai para o LOG da preservacao. Quem grava e' o PROPRIO script: MEDIDO em 28/12/2026 no pacote
# real, o `FileOpen/FileWrite` do NSIS para esta linha nao saiu (a linha ARVORE nao existia no log).
$linha = "ARVORE da versao anterior: $ondePastas, {0} encerrado(s), {1} de outro usuario (nao tocado), {2} em duvida - {3}" -f $encerrados.Count, $foraDoUsuario.Count, $duvidas.Count, $texto
try {
  $dirLog = Split-Path -Parent $Log
  if ($dirLog -and -not (Test-Path $dirLog)) { New-Item -ItemType Directory -Force -Path $dirLog | Out-Null }
  Add-Content -Path $Log -Value $linha -Encoding UTF8
} catch { }
$linha
