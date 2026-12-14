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

## Dúvidas

- [DÚVIDA] 1. Quando o bordo não confirma "no ar" no prazo: a sessão do cliente segue com "sem confirmação"
  na tela, ou encerra (como hoje)?
- [DÚVIDA] 2. O Radar (`vid-345f`) é o que mais cai: é um problema de captura/enlace específico desse
  dispositivo? (a medir no bordo)

## Lacunas

- Nenhuma aberta.
