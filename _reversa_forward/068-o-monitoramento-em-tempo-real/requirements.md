# 068 — O monitoramento da frota em tempo real

**Feature:** `068-o-monitoramento-em-tempo-real`
**Origem:** pedido do dono, 17/12/2026 (verbatim abaixo), depois da publicação da 0.74.0.
**Gate Reversa (MEDIDO em 17/12/2026, não herdado):** `allowLegacyEdits=false`; `allowedPaths` hoje =
`ground/agente_de_ordens.py`, `ground/ingestao.py`, `ground/api.py`, `admin/admin.js`, `admin/index.html`,
`tests/test-bug-pcap-a-placa-de-captura-dorme.py`,
`tests/test-bug-reen-ligar-camera-apos-reenumeracao.py`, `tests/test-bug-idlo-divergencia-de-id-sem-laco.py`,
`_reversa_forward/067-trilha-de-auditoria-de-transmissao-e-gravacao/**`.
**Estado:** `requirements` (antes da primeira linha de código — regra do Reversa).

## Pedido (verbatim)

> "monitoramento não está em tempo real"

> "mas além de demorar mais de 60s para atualizar, cliquei várias véses em Atualizar e nada mudava"

> "e como eu sei que não estava atualizando? eu estava conferiando com os dados reais ao vivo no pc de bordo,
> não estou falando aleatoriamente"

Ele não relata lentidão genérica: relata **divergência medida contra a máquina** (o PC de captura ao vivo) e
**um botão que não reage** (vários cliques em "Atualizar" sem mudança na tela).

## Estado atual — MEDIDO (fato → `arquivo:linha`)

| # | Fato medido | Prova |
|---|---|---|
| 1 | O botão do topo "Atualizar" re-lê de verdade: `#btn-atualizar` → `atualizar()` e, no monitoramento, cai em `atualizarFrota()` | `admin/index.html:194`; `admin/admin.js:4945` → `admin/admin.js:3221` |
| 2 | O botão do painel (`⟳ Atualizar`) chama a MESMA função (ignora o argumento `forcado`) | `admin/admin.js:3132` → `3221` |
| 3 | A rota do dashboard responde `Cache-Control: no-store` (não há cache a desconfiar) | `ground/api.py:5795` (rota `/api/frota-resumo`) |
| 4 | **O corpo da tela só é remontado quando a assinatura do bloco muda** — com os mesmos dados, o clique não redesenha nada | `admin/admin.js:3060` (`_bloco`: `if (container._sig === s) return;`) |
| 5 | Os KPIs do corpo vêm do RETRATO guardado do bordo, não da máquina: `"em"` por embarcação é o carimbo da saúde; "Computadores de captura" = `k.bordo_reportando`; "Câmeras no ar" = `k.cameras_no_ar`; "Alertas" = lista do retrato | `ground/api.py:2691`, `2753`, `2760`, `2804` (`ultimo_retrato_em = max(...)`) |
| 6 | O único número do painel lido ao vivo (no lado terra, na hora) é `fluxos_no_ar`, de `caminhos_do_mediamtx()` | `ground/api.py:2631` (`resumo_da_frota`) |
| 7 | **O bordo manda o retrato a cada 60 s** (`LECSOR_ESPERA_DA_SAUDE`, piso 10 s) — e nada no produto nem no instalador baixa esse valor | `ground/agente_de_ordens.py:986-993`; envio em `:1091` (`POST /api/saude-do-bordo`) |
| 8 | O laço de ordens/flag do bordo olha a cada 2 s (é o que faz a tela dizer "o bordo reportou há X s" com frescor mesmo com o retrato velho) | `ground/agente_de_ordens.py:968-975` (`LECSOR_ESPERA_DA_FLAG`, 2.0) |
| 9 | A tela dá **uma só** idade (o retrato mais novo da frota). Não existe idade por valor — um número de 50 s atrás é desenhado igual a um de agora | `admin/admin.js:3244`; `ground/api.py:2804` |
| 10 | Só os smokes definem `LECSOR_ESPERA_DA_SAUDE` (30 s / ciclo de bancada) — o produto não define | `tools/smoke/jornadas/j9_defeito_e_saude.py:144,168,181`; `j10_licenca_revogada.py:109` |

### Leitura dos fatos (o que a medição permite afirmar)

O defeito não é a tela: **é a fonte e o silêncio**. (a) O retrato de 60 s faz o painel divergir da máquina por
até um minuto — e nenhum clique conserta, porque o dado não foi regerado; (b) o clique devolve o MESMO retrato e
o `_bloco` corta o redesenho por desenho, então o operador não tem como saber se o botão funcionou; (c) a tela
não diz a idade de cada número, só a do retrato mais novo da frota. Os três juntos produzem exatamente o relato
dele ("demora mais de 60 s **e** o botão não reage").

## Aceite (a fechar com o dono ANTES do código — regra do critério numérico)

1. **Divergência medida contra a máquina:** com a operação rodando no bordo, o valor de CPU/memória/disco/rede e
   o "no ar" por embarcação no painel têm de acompanhar o PC dentro do intervalo do retrato novo (número a
   fechar — ver `[DÚVIDA] 1`), medido por comparação lado a lado na máquina do dono.
2. **O botão nunca mais parece surdo:** todo clique em "Atualizar" tem de produzir resposta visível — ou o
   redesenho com os dados novos, ou um selo explícito de "sem novidade desde HH:MM:SS" no lugar de onde a
   pessoa está olhando.
3. **Idade visível:** cada número que vem do bordo tem de poder ser lido com a sua idade (número a fechar — ver
   `[DÚVIDA] 3`).
4. **Sem mentir no artefato:** a prova tem de comparar com a fonte (retrato recebido / máquina), não com a tela
   contra ela mesma; e a suíte da área do admin tem de rodar antes e depois, com todo vermelho classificado.

## Fora de escopo

- Push/streaming do bordo para o terra (SSE/WebSocket): muda o sentido da ligação (o bordo não recebe conexão —
  `ground/agente_de_ordens.py:1115` comenta a regra). Se o dono quiser "tempo real" de verdade, isso é feature
  própria.
- O vídeo ao vivo e os "FLUXOS NO MEDIAMTX" (já lidos ao vivo).
- O intervalo do laço de ordens (2 s) e o da licença (300 s).
- `bump`/release: a rodada fecha com o **teste do dono** (regra de versão do Reversa).

## Esclarecimentos (estágio `clarify`, 17/12/2026)

As respostas fecharam sob a luz verde do dono (`prossiga`); o detalhe está em `clarify.md`.

- **Q1 — Cadência alvo do retrato:** **10 s** (piso do produto), pelo DEFAULT do produto
  (`intervalo_da_saude()`, `ground/agente_de_ordens.py:986-993`), com a env `LECSOR_ESPERA_DA_SAUDE` como
  override. *Fonte: decisão técnica.*
- **Q2 — O que o clique manual faz:** redesenha o corpo SEMPRE e, com corpo idêntico (mesmo hash, ignorando o
  relógio), escreve **"sem novidade desde HH:MM:SS"** (hora do último retrato recebido) no lugar onde a pessoa
  está olhando. *Fonte: decisão técnica (o dono descreveu o sintoma).*
- **Q3 — Idade por número:** idade por bloco (equipamento) e por embarcação ("no ar"), a partir do `em` do
  retrato daquela embarcação (dado já disponível: `ground/api.py:2691`, `2753`). *Fonte: decisão técnica.*
- **Q4 — O pisca da 058 não volta:** entra um **dwell de 30 s** (3 leituras consecutivas) na classificação do
  servidor. *Fonte: decisão técnica, com a dívida nomeada no `closed-features` da 058.*

## Lacunas

Nenhuma aberta. Números vigentes: 10 s (retrato), 30 s (dwell), ≤ 2 ciclos / ≤ 20 s (aceite de campo).

