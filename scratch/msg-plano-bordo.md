plano: a maquina errada no painel do HD + a webcam do notebook (Fase 1 medida)

Dono, 07/12/2026: "configurei a cota de gravacao para 50gb e a camera do video 1
para gravar no hd, mas no app de captura parece que isso nao foi replicado... e
outra coisa, a camera 'ACER HD User Facing' e a web cam do computador que estamos
utilizando, nao do pc de captura, parece que esta misturando as coisas".

MEDIDO (nao deduzido): duas maquinas reportam como bordo da MESMA embarcacao
(bancada) -- o DESKTOP-78DSH57 (0.58.0, dono HAVOX, 4 cameras, cota 50 aplicada) e
este notebook Engenharia01 (app antigo, 1 camera: a webcam ACER). As linhas de
config_aplicada_bordo/estado_bordo/painel sao UMA por embarcacao, entao o notebook
sobrescrevia a resposta do PC de captura com "chave desconhecida".

FASE 1 (executada e medida em 07/12 15:2x-15:3x UTC):
- app deste notebook fechado (LECSOR.exe + servidor local; porta 8765 livre);
  config.json com capturaLocal:false e servidorLocal.ligado:false. Ultimo anuncio
  da Engenharia01: 15:26:50 (o DESKTOP-78DSH57 seguiu: 15:29:21).
- webcam ACER desativada (cameras.ativo=0), com trilha em auditoria_acesso.
- as chaves do HD foram republicadas (v3 -> v4) e o config_aplicada_bordo voltou a
  trazer a resposta do PC de captura (hd_cota_gb / hd_disco -> o caminho ...\Users\
  HAVOX\...); o "chave desconhecida" do notebook desapareceu.

ACHADO NOVO (muda o escopo): o app INSTALADO no PC de captura responde "chave
desconhecida: hd_cameras" -- o build instalado e anterior ao 026 (o ground/api.py
instalado tem 0 ocorrencias de hd_cameras; o do build novo tem 11). A cota chegou;
a escolha de QUAIS cameras gravam so entra instalando o build novo:
desktop/dist/unico/LECSOR-0.58.0-x64.exe (07/12 11:54, 171.966.663 B, sha256
3ade850b...).

Fases 2-4 (painel por maquina), a Fase 3 (webcam) e a prova de regressao ficam
para o proximo passo. Sem bump/release (VERSION segue 0.58.0).
