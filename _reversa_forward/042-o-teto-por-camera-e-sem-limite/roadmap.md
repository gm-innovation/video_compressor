# 042 — roadmap (Reversa: requirements → clarify → plan → to-do → coding → audit → sync)

| Etapa | Estado | Evidência |
|---|---|---|
| **requirements** | ✅ | este diretório; `requirements.md` (o pedido + o medido) |
| **clarify** | ✅ | as 4 decisões A/B/C/D do plano, respondidas pelo dono com *"prossiga"* (recomendações adotadas) |
| **plan** | ✅ | `.hermes/plans/2026-12-09-teto-de-transmissao-por-camera-sem-limite.md` (92 linhas) |
| **to-do** | ✅ | Fases 1–5 do plano (T1.1…T5.3) |
| **coding** | ✅ | `ground/api.py`, `ground/agente_de_ordens.py`, `admin/admin.js`, `app/app.js` (working tree) |
| **audit** | ✅ | `audit.md` — prova vermelho→verde + a varredura dos testes afetados |
| **sync** | ⏳ | commit + push + deploy na VPS + nota no vault (gates de aprovação) |

## Fases (do plano)

- **Fase 1 (P0)** — o teto POR CÂMERA no admin (cartão da câmera, "vazio = sem limite").
- **Fase 2 (P0)** — validação (`0` = sem teto; exige `camera_id`) e leitura por câmera (`teto_da_camera`,
  `duracao_da_transmissao`).
- **Fase 3 (P0)** — a sessão e a tela do cliente (`termina_em=''`, `tempo_maximo_s=0`, `/continuar` não
  inventa prazo, "· sem limite" no lugar do cronômetro).
- **Fase 4 (P0)** — o bordo por câmera (`aplicar_config_local` grava na câmera; `teto_do_bordo` por câmera;
  rede de 2 h mantida).
- **Fase 5 (P1)** — as regras que encerram + a prova + deploy.

## Situação

Coding concluído; **audit** com a prova verde; **sync** pendente dos gates (commit/push/deploy).
