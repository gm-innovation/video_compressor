# 074 — checkpoint do dono (nada de código de produção antes do `aprovado`)

**Pedido (28/12/2026):** incidente real em `DESKTOP-78DSH57` (bordo v0.74.0) — disco C a 99,6%, cota de 50 GB
"respeitada" com 95,82 GB gravados, 85,74 GB de acervo abandonado, 24.012 fragmentos <100 KB, ffmpeg morto calado,
`/api/bordo` estourando o tempo de tela, "Sem medidas de saúde ainda" com o gravador operando e o vivo não subindo
por divergência de ID. **Reversa antes de codar; um executor só; Muse revisa/prova; não misturar com a D15.**

## O que está pronto para revisão

| documento | conteúdo |
|---|---|
| `requirements.md` | estado atual medido por arquivo:linha + C1…C9 |
| `clarify.md` | RN-01…RN-08 (as regras do dono, verbatim, e as decisões) |
| `roadmap.md` | 6 fases com prioridade dentro de cada fase |
| `actions.md` | T000…T062 (T000 = este checkpoint) |
| `plano-disco-e-vivo.md` (+ `.html`) | defeito → causa medida → requisito, fases e critério de pronto |
| `evidencia/incidente-28-12-medido.md` | a medição completa, com números e instrumentos |

## O que já está provado (não se mexe)

- **"Sem medidas de saúde ainda"**: já corrigido no `main` (D14) e provado em teste (`test-088`); a bancada está na
  **0.74.0** (sem `idadeTexto`, sem a classificação no `_resumo_do_bordo`). Item **declarado**, sem código novo.
- **`/api/bordo` fora do tempo de tela**: número medido — **11,86 s** numa requisição com acervo simulado do tamanho
  do incidente (24.012 + 1.200 blocos, 2 câmeras), contra a meta de **< 2 s**.
- **Cota por câmera**: a causa do disco cheio, provada em `gravacao_continua.py:1301-1305,1325,1428-1432`.

## Perguntas para o dono antes de codar

1. **A cota passa a ser do TOTAL** (soma de todas as câmeras sob a pasta escolhida) e o painel mostra total × cota
   — confirma que a cota de 50 GB vale para a pasta inteira, não por câmera?
2. **Acervo abandonado**: quando o admin troca de pasta, o padrão é **migrar** o acervo antigo para a pasta nova, ou
   **alertar e esperar a decisão** dele na tela?
3. **Fase 5 (IDLO)**: a grade do terra deve simplesmente **ignorar** câmera que não está publicada, ou mostrar a
   linha **nomeada como divergência** (sem sessão) antes do timer?
4. **Rota da release**: com a bancada na 0.74.0, o aceite desta rodada é na **0.87.3+** (a próxima release depois
   das correções), certo?

**Aguardo `aprovado`** para começar por T010 (prova vermelha da cota do total). Sem ele, nenhum código de produção.
