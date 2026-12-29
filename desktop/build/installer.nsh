; 074 F9 (dono, 28/12/2026) - O INSTALADOR PRESERVA O ACERVO ANTES DE INSTALAR.
;
; Ate' a 0.89.0 a preservacao/migracao acontecia na SUBIDA DO APP: tarde demais. O instalador substitui a pasta
; do aplicativo ANTES de qualquer codigo Python rodar, e o acervo que morava em
; `<app>\resources\servidor\ground\hd` ia junto. MEDIDO na bancada (Muse, 28/12/2026 13:55): 138 blocos /
; 1,01 GB em `resources/servidor/ground/hd` antes de instalar a 0.89.0; ZERO blocos depois, pasta nova vazia,
; `gravacao_total` zerado e o gravador da Cam1 em freio por erro de I/O.
;
; `customInit` roda no `.onInit` do instalador (electron-builder: installer.nsi, depois de `initMultiUser`), ou
; seja ANTES da secao de instalacao que reescreve `$INSTDIR`. Aqui o acervo e' MOVIDO para fora da pasta do app
; - `%LOCALAPPDATA%\LECSOR\hd` - e o marcador `preservado-na-atualizacao.txt` fica escrito ao lado, para o APP
; contar e declarar quantos blocos foram preservados. NUNCA apaga bloco, em nenhuma versao de origem.
;
; 28/12/2026 - ARMADILHA MEDIDA na prova real (por isso a contagem saiu daqui): `cmd /c dir /b /s /a-d ... |
; find /c /v ""` TRAVA. O `find.exe` desta maquina pendura esperando o fim da entrada (medido: `echo. |
; find /c /v ""` nao retorna em 20 s) e o instalador ficou PARADO dentro do `nsExec`, com o acervo intacto na
; origem. O instalador nao usa `find`/`dir`: ele MOVE com o robocopy do proprio Windows (que sabe mover arvore
; inteira) e QUEM CONTA o que chegou e' o APP, na subida, medindo a pasta de destino
; (`preservado_na_atualizacao()`, `ground/gravacao_continua.py`).
; ============================================================================================
; A passagem do DESINSTALADOR (`BUILD_UNINSTALLER`) nao insere o `customInit` - sem este guarda o
; `PreservarAcervo` ficaria sem referencia e o makensis para o build (`warning 6010` tratado como erro).
!ifndef BUILD_UNINSTALLER
Var /GLOBAL acervoPreservado

Function PreservarAcervo
  ; $R0 = pasta do aplicativo onde procurar `resources\servidor\ground\hd`
  StrCpy $R1 "$R0\resources\servidor\ground\hd"
  IfFileExists "$R1\*.*" 0 preservarFim
    StrCpy $R2 "$LOCALAPPDATA\LECSOR\hd"
    CreateDirectory "$LOCALAPPDATA\LECSOR"
    CreateDirectory "$R2"
    ; MOVE a arvore inteira para fora da pasta do app: `robocopy /E /MOVE` nao deixa bloco para tras e nao
    ; apaga nada que ja' exista no destino. O binario e' o do proprio Windows (`$SYSDIR\robocopy.exe`).
    nsExec::ExecToStack '"$SYSDIR\robocopy.exe" "$R1" "$R2" /E /MOVE /R:1 /W:1 /NFL /NDL /NJH /NJS /NP'
    Pop $R3
    IfFileExists "$R1\*.*" 0 preservarContou
      ; robocopy nao conseguiu (arquivo travado pelo app em execucao?): RENAME da sobra como reserva. O bloco
      ; travado JA' foi COPIADO para o destino antes de falhar a exclusao da origem (medido na bancada): o que
      ; sobra na origem e' a SEGUNDA copia, nunca a unica.
      Rename "$R1" "$R2-preservado-antes-de-instalar"
    preservarContou:
    ; O marcador registra o que o INSTALADOR sabe: de onde, para onde e com que codigo o robocopy saiu. QUEM
    ; CONTA os blocos preservados e' o app, na subida, medindo a pasta de destino.
    FileOpen $R5 "$R2\preservado-na-atualizacao.txt" w
    FileWrite $R5 "na_atualizacao=1$\r$\n"
    FileWrite $R5 "de=$R1$\r$\n"
    FileWrite $R5 "para=$R2$\r$\n"
    FileWrite $R5 "robocopy_rc=$R3$\r$\n"
    FileClose $R5
    FileOpen $R5 "$LOCALAPPDATA\LECSOR\log-preservacao.txt" a
    FileWrite $R5 "PRESERVADO na atualizacao: acervo movido de $R1 para $R2 (robocopy rc=$R3) - nada foi apagado$\r$\n"
    FileClose $R5
    StrCpy $acervoPreservado "1"
  preservarFim:
FunctionEnd

; ------------------------------------------------------------------------------------------------------------
; 074/F10.1 (dono, 28/12/2026) - ENCERRA A ARVORE DA VERSAO ANTERIOR ANTES DE SUBSTITUIR A PASTA.
;
; MEDIDO na bancada (Muse, 28/12 16:56): instalando POR CIMA com o app aberto e gravando, os DOIS
; `gravacao_continua.py` da 0.89.0 (de 13:56) sobreviveram como ORFAOS; o ffmpeg antigo do radar seguiu
; segurando o dispositivo e o gravador novo da 0.90.0 entrou em FREIO (tentativa 93, espera 120 s, erro de
; I/O no muxer morrendo em 2 s). O encerramento do electron-builder pega o APP e nao os filhos que rodam
; script de dentro da pasta antiga.
;
; O casamento e' pela PASTA DA INSTALACAO na linha de comando E pelo USUARIO da instalacao (o script deriva o
; usuario do dono da propria pasta): processo de outra instalacao ou de outro usuario NAO se toca. Nunca
; "todo python" nem "todo ffmpeg". A VERSAO anterior fica registrada ao lado do usuario para o app declarar
; DE QUE VERSAO eram os orfaos.
Function EncerrarArvoreDoApp
  ; $R0 = pasta da instalacao desta rodada
  Push $R3
  Push $R4
  Push $R5
  ClearErrors
  FileOpen $R4 "$R0\resources\servidor\VERSION" r
  IfErrors arvoreSemVersao
    FileRead $R4 $R5
    FileClose $R4
    CreateDirectory "$LOCALAPPDATA\LECSOR"
    FileOpen $R4 "$LOCALAPPDATA\LECSOR\versao-anterior.txt" w
    FileWrite $R4 "$R5$\r$\n"
    FileClose $R4
  arvoreSemVersao:
  InitPluginsDir
  File /oname=$PLUGINSDIR\encerrar-arvore.ps1 "${BUILD_RESOURCES_DIR}\encerrar-arvore.ps1"
  ; 074/F11.1 (dono, 29/12/2026): a chamada DECLARA a pasta de blocos desta instalacao. MEDIDO na bancada: o
  ; ffmpeg gravador e' subido PELO NOME e a linha de comando dele so' cita os blocos ESCAPADOS
  ; (`C\:/.../hd/blocos/...`), entao sem o `-Blocos` o neto orfao nao casava por nenhum dos sinais.
  nsExec::ExecToStack '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "$PLUGINSDIR\encerrar-arvore.ps1" -Pasta "$R0" -Blocos "$LOCALAPPDATA\LECSOR\hd" -Saida "$LOCALAPPDATA\LECSOR\arvore-encerrada.json" -Log "$LOCALAPPDATA\LECSOR\log-preservacao.txt"'
  Pop $R3
  Pop $R4
  ; O LOG da preservacao e' escrito pelo PROPRIO script (Add-Content). MEDIDO em 28/12/2026 no pacote real: o
  ; FileOpen/FileWrite do NSIS para esta linha nao saiu (a linha ARVORE nao existia no log do cliente).
  Pop $R5
  Pop $R4
  Pop $R3
FunctionEnd

!macro customInit
  StrCpy $acervoPreservado "0"
  ; 0) 074/F10.1 - a ARVORE da versao anterior morre ANTES de tudo: o app aberto nao pode deixar filho vivo
  ;    segurando o dispositivo (o gravador novo entraria em freio por I/O). Depois vem a preservacao do acervo.
  StrCpy $R0 "$INSTDIR"
  Call EncerrarArvoreDoApp
  !ifdef APP_FILENAME
    StrCpy $R0 "$INSTDIR\${APP_FILENAME}"
    Call EncerrarArvoreDoApp
  !endif
  ; 1) a pasta do aplicativo desta instalacao
  StrCpy $R0 "$INSTDIR"
  Call PreservarAcervo
  ; 2) o instalador assistido pode instalar em `$INSTDIR\${APP_FILENAME}` - procurar tambem ali
  !ifdef APP_FILENAME
    StrCpy $R0 "$INSTDIR\${APP_FILENAME}"
    Call PreservarAcervo
  !endif
!macroend
!endif
