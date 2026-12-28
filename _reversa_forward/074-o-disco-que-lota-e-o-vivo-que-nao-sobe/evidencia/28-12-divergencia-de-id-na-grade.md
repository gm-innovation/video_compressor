# 074 F5 — a divergência de ID NOMEADA na grade do terra

## Medido (28/12/2026)
- A grade do terra pedia `cam-01`/`cam-02`/webcam `0408` a uma máquina que publica OUTROS ids
  (`...534d...37f` Cam1, `...534d...253` Cam2, `...345f...f69` radar HDMI). O bordo **declarava** a
  divergência (`agente_de_ordens.py`: "divergencia de ID — o terra pede 'cam-01', que NAO existe neste
  bordo") e **ninguém no terra consumia**: a declaração morria no log do bordo.
- Dono (28/12/2026): *"mostrar a linha NOMEADA como divergencia na grade do terra, sem sessao e sem timer"*.

## Conserto (074/F5)
- **Bordo**: `agente_de_ordens.divergencias_de_id()` (nome, motivo, quando, quando reconfere; declaração
  VENCIDA sai da lista — nesse ponto o agente já voltou a conferir) e `saude_do_bordo.retrato()` publica
  `divergencias_de_id` — é o único caminho do bordo para o terra.
- **Terra**: `api._saude_resumida()` leva `divergencias_de_id` ao painel.
- **Grade**: `admin/admin.js` — quadro "Divergência de ID — o bordo não tem esta câmera" na grade de
  câmeras, **uma linha por id pedido** (`data-divergencia-id` com o nome), e a mesma linha no painel de
  saúde do bordo. **Sem sessão e sem timer** (a nota diz isso e o bloco não abre sessão nem arranca
  `setInterval`).

## Prova A/B (test-095)
- **Base `829634e`**: **11 falhas** — sem `divergencias_de_id()`, sem o campo no retrato, sem o campo no
  painel do terra, sem a linha na grade. **VERMELHO**.
- **Árvore**: 12 verificações verdes — declaração nomeada, motivo, vencimento (TTL), retrato, painel do
  terra (`['cam-01']`) e a linha na grade.
- **Regressões**: `test-090`, `test-091`, `test-093`, `test-088` e `e2e-saude-do-bordo-no-admin` verdes.
  `e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo` vermelho **igual na base** (locator `.cartao-empresa`
  com "Petrobras" não existe em nenhuma das duas árvores — defeito do próprio teste, registrado assim).

## Pendente de máquina
Aceite na bancada (próxima release validada instalada pelo GitHub): a grade do terra mostrando a linha
nomeada da câmera que o bordo não tem, sem sessão e sem timer — e sumindo quando o cadastro for alinhado.
