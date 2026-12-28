; 074 F9 (dono, 28/12/2026) — O INSTALADOR PRESERVA O ACERVO ANTES DE INSTALAR.
;
; Ate' a 0.89.0 a preservacao/migracao acontecia na SUBIDA DO APP: tarde demais. O instalador substitui a pasta
; do aplicativo ANTES de qualquer codigo Python rodar, e o acervo que morava em
; `<app>\resources\servidor\ground\hd` ia junto. MEDIDO na bancada (Muse, 28/12/2026 13:55): 138 blocos /
; 1,01 GB em `resources/servidor/ground/hd` antes de instalar a 0.89.0; ZERO blocos depois, pasta nova vazia,
; `gravacao_total` zerado e o gravador da Cam1 em freio por erro de I/O.
;
; `customInit` roda no `.onInit` do instalador (electron-builder: installer.nsi, depois de `initMultiUser`), ou
; seja ANTES da secao de instalacao que reescreve `$INSTDIR`. Aqui o acervo e' MOVIDO para fora da pasta do app
; — `%LOCALAPPDATA%\LECSOR\hd` — e o marcador `preservado-na-atualizacao.txt` fica escrito ao lado, para o APP
; contar e declarar quantos blocos foram preservados. NUNCA apaga bloco, em nenhuma versao de origem.
;
; 28/12/2026 — ARMADILHA MEDIDA na prova real (por isso a contagem saiu daqui): `cmd /c dir /b /s /a-d ... |
; find /c /v ""` TRAVA. O `find.exe` desta maquina pendura esperando o fim da entrada (medido: `echo. |
; find /c /v ""` nao retorna em 20 s) e o instalador ficou PARADO dentro do `nsExec`, com o acervo intacto na
; origem. O instalador nao usa `find`/`dir`: ele MOVE com o robocopy do proprio Windows (que sabe mover arvore
; inteira) e QUEM CONTA o que chegou e' o APP, na subida, medindo a pasta de destino
; (`preservado_na_atualizacao()`, `ground/gravacao_continua.py`).
; ============================================================================================
; A passagem do DESINSTALADOR (`BUILD_UNINSTALLER`) nao insere o `customInit` — sem este guarda o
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
    FileWrite $R5 "PRESERVADO na atualizacao: acervo movido de $R1 para $R2 (robocopy rc=$R3) — nada foi apagado$\r$\n"
    FileClose $R5
    StrCpy $acervoPreservado "1"
  preservarFim:
FunctionEnd

!macro customInit
  StrCpy $acervoPreservado "0"
  ; 1) a pasta do aplicativo desta instalacao
  StrCpy $R0 "$INSTDIR"
  Call PreservarAcervo
  ; 2) o instalador assistido pode instalar em `$INSTDIR\${APP_FILENAME}` — procurar tambem ali
  !ifdef APP_FILENAME
    StrCpy $R0 "$INSTDIR\${APP_FILENAME}"
    Call PreservarAcervo
  !endif
!macroend
!endif
