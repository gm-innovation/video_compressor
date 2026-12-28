# 074 — o disco que lota e o vivo que não sobe (plano)

**Pedido (dono, 28/12/2026):** incidente real em `DESKTOP-78DSH57` (bordo **v0.74.0**): tela "SEM SERVIDOR LOCAL",
disco C a 99,6% com ~1 GB livre, cota de 50 GB "respeitada" na tela com **95,82 GB** gravados, **85,74 GB** de
acervo abandonado fora da cota/painel/alerta, **24.012 fragmentos** < 100 KB, ffmpeg morto calado, `/api/bordo`
estourando timeout de 90 s, "Sem medidas de saúde ainda" com o gravador operando, e o vivo não subindo por
divergência de ID. **Reversa antes de codar; prova vermelha antes; verde depois; aceite na máquina real.**

## Defeito → causa medida (arquivo:linha) → requisito

| # | defeito | causa medida | req |
|---|---|---|---|
| 1 | duas câmeras de 50 GB somam 95 GB "respeitando" a cota | cota cobrada por câmera: `gravacao_continua.py:1301-1305,1325,1428-1432`; pastas separadas `:950-960` | C1 |
| 2 | trocar a pasta abandona 85,74 GB sem aviso | só a pasta do pacote é migrada: `PASTA_ANTIGA_DO_ACERVO :715`, `migrar_acervo_antigo :741-786` (chamada `:1599`); a padrão de 0.34.0+ (`:699-712`) não é conferida | C2 |
| 3 | disco enchendo sem alerta; anel não reage | `manter_anel :1426-1432` (cota por câmera + reserva 512 MB `:1585-1589`) | C3 |
| 4 | 24.012 fragmentos e morte calada | laço sem freio/backoff `:1615-1623,1632`; `tee` sem `onfail` `:1470-1493` | C4 |
| 5 | `/api/bordo` estoura o tempo de tela | 3 `resumo()` por requisição com 2 câmeras (`api.py:9722-9840,9957-10025`) e 4 `blocos()` por `resumo()` — **11,86 s medidos** | C5 |
| 6 | "Sem medidas de saúde ainda" | **já corrigido no `main`** (D14: `api.py:9970-9985`); a bancada está na 0.74.0 (sem `idadeTexto`) | C6 |
| 7 | vivo não sobe por divergência de ID | a divergência é declarada (`agente_de_ordens.py:392-430`), mas a grade do terra não lê as `publicadas` (`varredura_do_bordo.py:194,213`; front do bordo `bordo/index.html:514`) | C7 |
| 8 | "conectando…" com timer sem vivo | nenhuma régua de vivo medido no mediamtx na sessão do terra | C8 |

## Fases (prioridade dentro de cada fase)

1. **F1 (P0)** — cota pelo **total** + alerta de disco por faixas + anel pelo ritmo de escrita.
2. **F2 (P0)** — toda pasta já usada é conferida no boot: migra ou registra+alerta (tamanho + caminho).
3. **F3 (P0)** — falha declarada + backoff + contador; `tee` por destino; fragmento não conta como bloco.
4. **F4 (P0)** — uma varredura por requisição; alvo **< 2 s** com o acervo simulado grande.
5. **F5 (P1)** — IDLO: grade só com o que existe e está publicado; divergência nomeada antes do timer; "conectando"
   só com vivo medido.
6. **F6 (P0)** — provas vermelhas/verdes, regressões da 073, aceite na máquina real, release só depois.

## Critério de pronto

Cada defeito com prova **vermelha** antes e **verde** depois (C1…C8); `/api/bordo` **< 2 s** com o acervo grande
simulado; regressões `test-083`…`test-089` sem quebra; aceite na máquina real com as duas câmeras gravando, painel
sem "conferindo…" eterno, cota total conferindo com o disco e disco enchendo gerando alerta antes de lotar.

## Fora de escopo

- Limpeza do que Muse já fez (não se refaz). · A **D15** (token) — segue aguardando `aprovado` separado.
- Trocar o mediamtx/SRT por outra coisa; mexer na identidade da embarcação (D12) ou no token (D15).
