# Plano — 075 · D15 · Fase 8: a tela do terra mostra UM bordo só

**Status:** **APROVADO pelo dono em 29/12/2026** e **IMPLEMENTADO** (8.A–8.C, 8.E–8.G) com prova
`tests/test-091-a-tela-do-terra-mostra-um-bordo-so.py` (4 falhas no código antigo → 0 no conserto); falta a
frente própria do 8.D/RN-42 (entrega no terra anunciado) e o nível equipamento (uid) do RN-41. **APROVADO pelo dono em 29/12/2026** (verbatim: *"Aprovado: entrega no terra local com queda pro
diretório, declarar conflito, recusa resolve na entrega aceita, nome desta máquina, chave
embarcação+equipamento"*). DÚVIDAS 7–11 fechadas → RN-41 a RN-45 (`requirements.md §3.5`). Executando a Fase 8.
Deploy do central só com aprovado.

**Artefato do Reversa:** `_reversa_forward/075-token-segue-a-embarcacao/` —
`requirements.md §3.3` (defeitos 8.1–8.9, medidos), `roadmap.md` (Fase 8, P0/P1/P2 dentro da fase),
`actions.md` (T026–T032), `clarify.md` (DÚVIDA 7–10), `plan.html`.

## Origem (verbatim do dono, 29/12/2026 15:56)

> "parece que ele está misturando os dois bordos" … "Corrigir para a tela mostrar um bordo só, o da embarcação
> da chave, com estado medido e sem contradição; recusa de auditoria nomeada com quem/quando e some quando
> resolvida. Prova vermelha reproduzindo a mistura e verde na corrigida; aceite na tela do Servidor 2 com foto."
> Adendo 15:56: "selo virou SEM SINAL DO BORDO há 3 min, último retrato 15:53, recusas na auditoria subiram de
> 2 para 10 … Investigar também: para onde o bordo deve entregar quando existe terra local anunciado
> (10.10.100.25:8765), por que as recusas crescem, e por que o aceite de 15:53 não se sustenta. Aceite só fecha
> com sinal contínuo medido por minutos, não foto de um instante."

## Escopo exato (alvos)

| # | mudança | arquivo |
|---|---|---|
| 8.A | origem única das leituras (câmeras/radar/recusas pela regra da entrega, nunca o cadastro de outra instalação) | `ground/api.py:9776-9820` |
| 8.B | radar: linha genérica só quando a embarcação não tem radar cadastrado | `ground/front_do_terra.py:203,234-238` |
| 8.C | uma fonte para "último sinal"; `mudo_s` nomeia a idade medida | `ground/front_do_terra.py:129-198`, `ground/api.py:3938-3957` |
| 8.D | regra da entrega (DÚVIDA 7) no agente + cura | `ground/agente_de_ordens.py:117,1247-1270,1285,1331` |
| 8.E | faixa de recusas nomeada (quem/quando) com desfecho | `ground/front_do_terra.py:284-294,512`, `ground/api.py:737-752` |
| 8.F | identidade da tela = a DESTA máquina | `ground/front_do_terra.py:429-432` |
| 8.G | rodapé de leitura por bloco na página `/terra` | `ground/front_do_terra.py:399` |
| 8.H | prova vermelha → verde | `tests/test-091-a-tela-do-terra-mostra-um-bordo-so.py` |
| 8.I | chave de isolamento única (RN-41): embarcação da chave + equipamento (uid); `fluxo_id` só casa câmera dentro dela; linha sem origem não é desenhada | `ground/api.py:7076-7081,7136-7145,6074-6084` |
| 8.J | cada linha da grade declara a embarcação/equipamento de origem | `ground/front_do_terra.py:470-478` |

## Números do critério de pronto (proposta; fecham com o dono)

0 câmera de outra embarcação/equipamento na grade · 0 fluxo sem cadastro de outra máquina sem origem declarada · 0 câmera de outra instalação na grade · 1 radar por radar físico · 0 frase contraditória · 0 recusa sem nome e
hora · **≥ 5 min de sinal contínuo** no aceite · 0 divergência de endereço entre os blocos 1 e 4.

## Caminhos do produto que esta fase precisa liberados no `allowedPaths` (ato do dono)

`ground/api.py`, `ground/front_do_terra.py`, `ground/agente_de_ordens.py`, `tests/test-091*`,
`_reversa_forward/075-*/**`.

## Adendo do dono (16:01) — acrescentado ao escopo

Grade ao vivo com DUAS embarcações e `vivo-standby-1901` (Notebook) "conectando" sem ninguém assistindo ⇒
defeitos 8.10-8.12 e a pergunta da **chave de isolamento** (DÚVIDA 11, proposta (a): embarcação da chave +
equipamento/uid). Medição: `api.py:7076-7081` (sem parâmetro = todas), `:7136-7145` (fluxo no ar sem cadastro),
`api.py:6074-6084` (radar sem parâmetro = primeira embarcação da tabela).

## Regras da rodada (mantidas)

commit sozinho, push sozinho, release pelo GitHub só validada, deploy do central só com aprovado do dono;
Reversa primeiro; prova vermelha antes do fix; aceite na instalação do dono com sinal contínuo medido; valor de
token nunca em chat, log ou memória.
