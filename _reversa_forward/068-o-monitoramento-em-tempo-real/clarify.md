# 068 — Esclarecimentos (estágio `clarify`)

**Data:** 17/12/2026 · **Fonte das respostas:** pedido do dono (verbatim no `requirements.md`) + decisão técnica
(quando ele não fixou o número), fechadas sob a luz verde dele (`prossiga`) — o estágio não trava.

### Sessão 17/12/2026

**Q1 — Cadência alvo do retrato do bordo.**
**R:** **10 s** (o piso do produto em `ground/agente_de_ordens.py:993`). Ligado pelo PRODUTO — o default de
`intervalo_da_saude()` passa de 60 s para 10 s —, e a variável `LECSOR_ESPERA_DA_SAUDE` continua mandando quando
alguém quiser subir/descer (bancada). *Fonte: decisão técnica* (o dono não fixou o número; a tela já relê a cada
5 s — `admin/admin.js:2768` —, então o retrato de 10 s é o menor passo que faz a comparação com a máquina fechar
dentro de um ciclo da tela).

**Q2 — O que o clique em "Atualizar" tem de fazer.**
**R:** Duas coisas, sempre: (a) **redesenhar o corpo** a cada clique (hoje `_bloco` corta o redesenho quando a
assinatura é igual — `admin/admin.js:3060`), e (b) quando o corpo lido for **idêntico** ao anterior (mesmo hash,
ignorando o relógio), escrever no lugar onde a pessoa está olhando: **"sem novidade desde HH:MM:SS"** — com a
hora do último retrato recebido. O botão nunca fica mudo. *Fonte: decisão técnica* (o dono descreveu o sintoma —
"cliquei várias vezes e nada mudava").

**Q3 — Idade por número.**
**R:** A idade visível passa a ser **por bloco**, não só a do retrato mais novo da frota: o bloco do equipamento
(CPU/memória/disco/rede) e o "no ar" de cada embarcação mostram "há X s" a partir do `em` do retrato **daquela**
embarcação (o dado já vem na API: `ground/api.py:2691`, `2753`). *Fonte: decisão técnica* (o dono não tinha como
saber se o valor estava velho — medido: só existe a idade do retrato mais novo, `ground/api.py:2804`).

**Q4 (nova, levantada pela própria medição) — o pisca que a 058 consertou não volta?**
**R:** Não. Com o retrato de 10 s, um CPU oscilando em volta do limiar (75%/90% —
`admin/admin.js:3253`, régua em `ground/api.py:2473`) trocaria de estado até 6× mais vezes. Entra um **dwell de
30 s** (3 leituras consecutivas no estado novo) na classificação do servidor, e a prova mede o caso de borda:
2 leituras no estado novo **não** mudam o selo; a 3ª muda. *Fonte: decisão técnica*, com a dívida nomeada no
`closed-features` da 058 ("o CPU oscila em volta de 75% e o cartão piscava a cada ~1 min").

### Lacunas

Nenhuma aberta. O número que falta é do dono só se ele quiser mudar o que está acima; enquanto isso, os valores
fechados são 10 s (retrato), 30 s (dwell) e defasagem de aceite ≤ 2 ciclos do retrato (≤ 20 s).
