; ============================================================================================
; 074 F9 (dono, 28/12/2026) — O INSTALADOR PRESERVA O ACERVO ANTES DE INSTALAR.
;
; Ate' a 0.89.0 a preservacao/migracao acontecia na SUBIDA DO APP: tarde demais. O instalador substitui a
; pasta do aplicativo ANTES de qualquer codigo Python rodar, e o acervo que morava em
; `<app>\resources\servidor\ground\hd` ia junto. MEDIDO na bancada (Muse, 28/12/2026 13:55): 138 blocos /
; 1,01 GB em `resources/servidor/ground/hd` antes de instalar a 0.89.0; ZERO blocos depois, pasta nova
; vazia, `gravacao_total` zerado e o gravador da Cam1 em freio por erro de I/O.
;
; `customInit` roda no `.onInit` do instalador (electron-builder: installer.nsi, depois de
; `initMultiUser`), ou seja ANTES da secao de instalacao que reescreve `$INSTDIR`. Aqui o acervo e'
; MOVIDO para fora da pasta do app — `%LOCALAPPDATA%\LECSOR\hd` — e o marcador
; `preservado-na-atualizacao.txt` fica escrito ao lado, para o APP declarar quantos blocos foram
; preservados. NUNCA apaga bloco, em nenhuma versao de origem.
; ============================================================================================
Var /GLOBAL acervoPreservado

Function PreservarAcervo
  ; $R0 = pasta do aplicativo onde procurar `resources\servidor\ground\hd`
  StrCpy $R1 "$R0\resources\servidor\ground\hd"
  IfFileExists "$R1\*.*" 0 preservarFim
    StrCpy $R2 "$LOCALAPPDATA\LECSOR\hd"
    CreateDirectory "$LOCALAPPDATA\LECSOR"
    CreateDirectory "$R2"
    ; quantos arquivos havia (recursivo) — e' o numero que o painel vai declarar
    nsExec::ExecToStack 'cmd /c dir /b /s /a-d "$R1" | find /c /v ""'
    Pop $R3
    ; MOVE tudo para fora da pasta do app (robocopy /MOVE: nao deixa copia para tras, nao apaga nada)
    nsExec::ExecToLog 'cmd /c robocopy "$R1" "$R2" /E /MOVE /R:1 /W:1 /NFL /NDL /NJH /NJS /NP'
    IfFileExists "$R1\*.*" 0 preservarContou
      ; robocopy nao conseguiu (arquivo travado pelo app em execucao?): RENAME como reserva (mesmo volume)
      Rename "$R1" "$R2-preservado-antes-de-instalar"
    preservarContou:
    nsExec::ExecToStack 'cmd /c dir /b /s /a-d "$R2" | find /c /v ""'
    Pop $R4
    FileOpen $R5 "$R2\preservado-na-atualizacao.txt" w
    FileWrite $R5 "na_atualizacao=1$\r$\n"
    FileWrite $R5 "de=$R1$\r$\n"
    FileWrite $R5 "para=$R2$\r$\n"
    FileWrite $R5 "arquivos_antes=$R3$\r$\n"
    FileWrite $R5 "arquivos_depois=$R4$\r$\n"
    FileClose $R5
    FileOpen $R5 "$LOCALAPPDATA\LECSOR\log-preservacao.txt" a
    FileWrite $R5 "PRESERVADO na atualizacao: $R4 de $R3 arquivo(s) sairam de $R1 para $R2 (nada foi apagado)$\r$\n"
    FileClose $R5
    StrCpy $acervoPreservado "1"
  preservarFim:
FunctionEnd

!macro customInit
  StrCpy $acervoPreservado "0"
  ; 1) a pasta do aplicativo desta instalacao
  StrCpy $R0 "$INSTDIR"
  Call PreservarAcervo
  ; 2) o instalador assistido instala em `$INSTDIR\${APP_FILENAME}` — procurar tambem ali
  !ifdef APP_FILENAME
    StrCpy $R0 "$INSTDIR\${APP_FILENAME}"
    Call PreservarAcervo
  !endif
!macroend
