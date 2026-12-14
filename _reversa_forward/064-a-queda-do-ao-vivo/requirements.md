# 064 — A queda do ao vivo

**Feature:** `064-a-queda-do-ao-vivo`
**Dono (verbatim, 14/12/2026):** *"as câmeras continuam caindo"* · *"a única câmera que permanece
transmitindo é a Cam1. Cam2 e Radar de óleo estão caindo"* · *"o nome divergente parece que já foi
resolvido"* — **o nome da câmera SAI do escopo desta rodada**.
**Estado:** requirements (antes da primeira linha de código — regra do Reversa).
**Antecessor:** 063 (pausada nesta rodada) · **próximo:** clarify → plan → to-do.

## O que foi MEDIDO (a prova de cada item — nada estimado)

| # | Item | Prova (`arquivo:linha` / medição) |
|---|---|---|
| 1 | Toda sessão de ao vivo que caiu fecha com o MESMO motivo | `transmissoes` (banco de terra `/opt/pipeline/app/db/pipeline.db`): `estado='sem_sinal'`, `motivo='a maquina de captura nao concluiu o pedido (sem resposta)'` (ex.: `5d5e3a80c8d02a2f` criada 20:06:43 → encerrada 20:08:19) |
| 2 | Quem encerra é o vigia de terra | `ground/api.py:3176-3226` (`_vigiar_uma_vez`, bloco `sem_resp`) fecha a sessão `pedida` como `sem_sinal` com esse motivo |
| 3 | Os prazos do vigia | `SEGUNDOS_SEM_RESPOSTA = 30` (`ground/api.py:678`) e `SEGUNDOS_ENTREGA_LENTA = 90` (`ground/api.py:690`) |
| 4 | A ordem do RADAR **entra** no bordo mas nunca é "atendida" | `ordens_do_bordo`: as `iniciar` de `cam-device-pnp-usb-vid-345f-...` ficam `estado='entregue'`, `entregue_em` preenchido, `atendida_em=''`, `resultado=''` (ex.: `c781bddc6bdfec50`, `c0ea77298ad928ee`) |
| 5 | As câmeras USB são "atendidas" | `ordens_do_bordo`: as `iniciar` de `cam-device-pnp-usb-vid-534d-...` ficam `estado='atendida'`, `atendida_em` preenchido, `resultado='feito: camera no ar (flag de estado)'` (ex.: `70b0463445ac801a`, `addeb10f2f285087`) |
| 6 | O bordo está VIVO | `tasklist` via Tailscale: 4× `LECSOR.exe`, 5× `python.exe`, 5× `ffmpeg.exe`; `ping` 0% de perda — não é queda do computador |
| 7 | O **vivo** do bordo está MORTO (a prova do print, 17:29) | `Get-CimInstance` no bordo: só 2 `ffmpeg.exe`, e os DOIS são os **GRAVADORES** (`-f tee` → bloco do HD + `streamid=publish:gravador-…`); **nenhum** do vivo |
| 8 | O `mediamtx` do bordo só tem as paths do GRAVADOR | `http://127.0.0.1:9997/v3/paths/list` (bordo, 17:29): só `gravador-cam-…-345f` (radar) e `gravador-cam-…-534d-37f` (Cam1); **nenhuma** path `cam-…` (a do vivo) — por isso a tela diz "o fluxo NAO está publicado neste bordo" |
| 9 | O bordo acha que o vivo está ABERTO — e por isso NÃO o reabre | `ground/ordens/ligados.json` (bordo) marca `cam-…-534d-37f` e `cam-…-345f` (`desde` 17:28); `agente_de_ordens._ligado()` devolve o fluxo, então o `aplicar_flag` cai no ramo "já ligado" e não reabre |
| 10 | O último log do vivo morreu no meio | `ground/envios/log/cam-…-534d-253-…` termina em `[vf#0:0] More than 1000 frames duplicated` (o vivo lia um relé sem quadros) |
| 11 | As 2 câmeras que o dono diz que caem são as 2 que GRAVAM | os 2 `ffmpeg` no ar são os gravadores de `345f` (radar) e `534d-37f` (Cam1); a Cam2 (`253`) não tem gravador rodando e é a que aparece na tela |

## Critérios de aceite

1. **A queda é diagnosticada na raiz** — o que faz o bordo não confirmar "camera no ar" para a câmera, com a
   prova por `arquivo:linha` ou log do bordo.
2. **O ao vivo não cai sozinho** — sessão com o cliente assistindo não é encerrada pelo vigia sem uma causa
   real (não "sem resposta" por um canal que o bordo novo deixou de usar).
3. **Sem regressão** — as suítes 062/063 continuam verdes.

## Fontes (medidas, não inventadas)

- Medições desta sessão (14/12/2026) no banco de terra (`/opt/pipeline/app/db/pipeline.db`) e no bordo
  (`DESKTOP-78DSH57`, via Tailscale), e leitura do código do repo.

## Fora de escopo

- **O nome divergente entre o admin e a transmissão** — o dono fechou em 14/12/2026 (*"o nome divergente
  parece que já foi resolvido"*). Medição de contexto: o admin (`admin/admin.js:4654`) e o ao vivo
  (`app/app.js:598`) leem o mesmo `rotulo`, e a chave que desce para o bordo é `rotulo`
  (`ground/api.py:1381`, `CHAVE_NOME_CAMERA`).
- O `bump`/release (a rodada fecha com o TESTE do dono — regra de versão do Reversa).
- O hardware do bordo.

## Esclarecimentos

### Sessão 2026-12-14

- **Q:** Quando o bordo não confirma "no ar" no prazo: a sessão do cliente segue com "sem confirmação" na
  tela, ou encerra (como hoje)?
  **R:** Se a queda for por um **problema interno** (não o fechamento da tela nem o tempo esgotado), o bordo
  **tem que se reconectar sozinho, o mais rápido possível** — o `ligados.json` deixa de ser a palavra final.
- **Q:** O Radar (`vid-345f`) é o que mais cai: é um problema de captura/enlace específico desse dispositivo?
  **R:** **Não é caso à parte.** Medido no bordo: o agente abre o `345f` (`flag: o desejo virou LIGAR → abri a
  camera cam-…-345f…`) e em seguida registra `aviso: nao consegui medir o fluxo 'cam-…-345f…' no mediamtx
  local (TimeoutError: timed out)`; às 17:27:52 o próprio `8085` do bordo deu `nao alcancei a API local
  (TimeoutError: timed out)`. O painel do bordo (`bordo/index.html:1140`) mostra "parada" porque lê o
  **processo** do vivo, que não está rodando.

## Lacunas

- **A CAUSA de o vivo morrer** (o que mata o `ffmpeg` do vivo no bordo) — a medir: o relé do gravador some no
  meio (o `[vf#0:0] More than 1000 frames duplicated`), ou o dispositivo fica ocupado pelo gravador, ou o teto
  de envios recusa.
- **Por que o `LIGADOS` não reconcilia** com o `mediamtx` — o vivo morre, o `ligados.json` continua dizendo
  "aberto" e o bordo não o reabre.
