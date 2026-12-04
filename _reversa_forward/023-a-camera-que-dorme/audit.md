# 023 — auditoria (Reversa, 04/12/2026)

| Item | Escala | Evidência |
|---|---|---|
| SPEC ↔ CODE (o pedido do dono ↔ o que o código faz) | 🟢 CONFIRMED | `ground/ingestao.py` (`_comando`/`quadro_preto`) + `ground/enviar_para_vps.py` (`_quadro_preto_da_linha`) |
| CODE ↔ TEST | 🟢 CONFIRMED | `tests/e2e-a-camera-que-dorme-e-o-quadro-preto.py` (A/B/C verdes) |
| Causa MEDIDA antes de corrigir | 🟢 CONFIRMED | sonda 032: o preto manda **52.264 B/5 s** contínuos → o vigia de bytes é cego |
| Prova VERMELHA | 🟢 CONFIRMED | com o fix guardado (`git stash`), a prova não roda (`ImportError`, rc=1) |
| Rede de caracterização | 🟢 CONFIRMED | o vigia de BYTES (link caiu, `SEM_BYTES_S=30`) e o vigia do gravador não mudaram |
| Caminho do filtro no `-vf` | 🟢 CONFIRMED | tem de ser **RELATIVO** (o `:` de `C:\` é separador de opções do filtro — medido) |
| Bordo CONGELADO | 🟢 CONFIRMED | o fix entra na **ida presencial** (não se atualiza o app de captura por rede) |
| Regressão | 🟢 CONFIRMED | 99/99 (`scratch/regressao-023a.log`) |

## Ressalvas
- A prova exercita a **mecânica** (um `blackdetect` real → arquivo lateral → `quadro_preto`), não a câmera
  física que dorme: o defeito original é intermitente e exige a câmera no estado "sono". O gatilho real
  (uma câmera de verdade mandando preto) só se confirma na **ida presencial**.
- O app de captura a bordo **não** é atualizado nesta rodada — o dono já fixou esse ponto.
