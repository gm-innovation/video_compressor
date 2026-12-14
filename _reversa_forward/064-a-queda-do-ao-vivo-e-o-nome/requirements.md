# 064 — A queda do ao vivo e o nome divergente

**Feature:** `064-a-queda-do-ao-vivo-e-o-nome`
**Dono (verbatim, 14/12/2026):** *"as câmeras continuam caindo"* · *"a única câmera que permanece
transmitindo é a Cam1. Cam2 e Radar de óleo estão caindo"* · *"não importa se você mudou ou não o nome da
câmera, o que importa é que são nomes divergentes, isso não faz sentido, tudo é controlado pelo admin, não
pode estar uma informação no admin e outra em outro app"*.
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
| 7 | O nome do ao vivo sai do `rotulo` | `app/app.js:598` `rot.textContent = c.rotulo` |
| 8 | O nome do cartão do admin também sai do `rotulo` | `admin/admin.js:4654` `nome.value = c.rotulo || ''`; o "salvar nome" (`admin/admin.js:4657`) publica `POST /api/cameras/<id>/nome` com `{rotulo}` |
| 9 | A chave `rotulo` é o nome que desce para o bordo | `CHAVE_NOME_CAMERA = "rotulo"` (`ground/api.py:1381`) e `rotulo` em `CHAVES_DE_CONFIG` (`ground/api.py:1365-1366`) |

## Critérios de aceite

1. **A queda é diagnosticada na raiz** — o que faz o bordo não confirmar "camera no ar" para a câmera, com a
   prova por `arquivo:linha` ou log do bordo.
2. **O ao vivo não cai sozinho** — sessão com o cliente assistindo não é encerrada pelo vigia sem uma causa
   real (não "sem resposta" por um canal que o bordo novo deixou de usar).
3. **Fonte única do nome** — o nome que o cliente vê na transmissão ao vivo é exatamente o que o admin
   publica; nenhuma segunda origem.
4. **Sem regressão** — as suítes 062/063 continuam verdes.

## Fontes (medidas, não inventadas)

- Medições desta sessão (14/12/2026) no banco de terra (`/opt/pipeline/app/db/pipeline.db`) e no bordo
  (`DESKTOP-78DSH57`, via Tailscale), e leitura do código do repo.

## Fora de escopo

- O `bump`/release (a rodada fecha com o TESTE do dono — regra de versão do Reversa).
- O hardware do bordo.

## Dúvidas

- [DÚVIDA] 1. Quando o bordo não confirma "no ar" no prazo: a sessão do cliente segue com "sem confirmação"
  na tela, ou encerra (como hoje)?
- [DÚVIDA] 2. O nome: a fonte única é o `rotulo` do cadastro — e o que a tela mostra quando o `rotulo` está
  vazio (o id do dispositivo, como hoje)?
- [DÚVIDA] 3. O Radar (`vid-345f`) é o que mais cai: é um problema de captura/enlace específico desse
  dispositivo? (a medir no bordo)

## Lacunas

- A origem exata da lista de cartões do admin (o campo `emb.cameras` de `admin.js`) ainda não foi traçada —
  a medir no estágio `plan`.
