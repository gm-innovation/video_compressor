# 075 — clarify (as `[DÚVIDA]` que só o dono fecha)

**Estágio:** `clarify` · **status:** aguardando o checkpoint do dono · nada de código de produção antes do
`aprovado`.

## Dúvidas abertas

### [DÚVIDA] 1 — Onde mora a rotação do token da bancada

A ordem diz *"incluir rotação do token da bancada, porque quem baixa o instalador leva essa credencial"*.
O mecanismo não está decidido.

- **Opção A (recomendada)** — rota nova no **diretório** (`POST /api/diretorio/token/rotacionar`, admin), botão na
  tela do admin; o token daquela embarcação é reemitido e os dois lados o retomam pela chave.
- **Opção B** — operação na bancada: apagar o registro `tokens_ingestao` da embarcação e deixar a chave reemitir no
  próximo boot dos dois lados.
- **Opção C** — declarar como operação manual do dono, com a receita escrita na evidência.

**Pergunta:** A, B, C — e **quem aperta**? (Sem valor de token em nenhum caso.)

### [DÚVIDA] 2 — Régua de aceitação do lado terra

- **Opção A (recomendada)** — mantém **token-vs-env**, agora **reconciliado pela chave nos dois lados** (F1/F2);
  custo mínimo, resolve o defeito medido, e a tela nomeia o descasamento.
- **Opção B** — a entrega passa a conferir a **embarcação do token** contra o **diretório** a cada aceitação
  (mais forte, custo de rede por entrega e o terra deixa de aceitar em modo degradado).

**Pergunta:** A ou B?

### [DÚVIDA] 3 — Build sem release

- **Opção A (recomendada)** — libero a fase do build (`desktop/construir-instaladores.sh`) e o portão **sem**
  publicar release; a release só depois do aceite na tela do Servidor 2.
- **Opção B** — o build entra só na fase final, junto do pacote da rodada.

**Pergunta:** A ou B?

### [DÚVIDA] 4 — Ordem das frentes

**Confirmo D15 → D-074-4/5 → D-074-1..3**, ou o dono inverte no checkpoint?

## Fechadas nesta retomada (registro)

- **Nenhuma.** As quatro acima saem da ordem de 29/12 e da medição do repositório; nenhuma foi respondida ainda.
