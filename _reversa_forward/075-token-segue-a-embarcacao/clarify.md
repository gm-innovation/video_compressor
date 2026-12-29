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


## Fase 8 — FECHADAS pelo dono (29/12/2026, verbatim)

> "7: bordo entrega no terra local anunciado da própria embarcação, cai para o diretório sem ele — é o sentido
> do terra físico / 8: declarar o conflito, nunca ignorar / 9: recusa resolve quando a entrega seguinte é
> aceita / 10: nome e identidade desta máquina, não o que veio dentro da chave / 11: embarcação da chave +
> equipamento, como proposto.
> Aprovado: entrega no terra local com queda pro diretório, declarar conflito, recusa resolve na entrega aceita,
> nome desta máquina, chave embarcação+equipamento"

| DÚVIDA | resposta do dono (verbatim) | vira |
|---|---|---|
| 7 | "bordo entrega no terra local anunciado da própria embarcação, cai para o diretório sem ele — é o sentido do terra físico" | RN-42 |
| 8 | "declarar o conflito, nunca ignorar" | RN-43 |
| 9 | "recusa resolve quando a entrega seguinte é aceita" | RN-44 |
| 10 | "nome e identidade desta máquina, não o que veio dentro da chave" | RN-45 |
| 11 | "embarcação da chave + equipamento, como proposto" | RN-41 |

**Plano aprovado por inteiro** (Fase 8, `roadmap.md`/`actions.md` T026–T035) — nada de deploy do central sem a
palavra; o aceite é com sinal contínuo medido por minutos e foto.

## Fechadas nesta retomada (registro)

- **Rotações e régua (Dúvidas 1 e 2): fechadas na execução** — a rotação saiu como **operação do admin do
  diretório** (`rotacionar_token_de_ingestao` + ação `rotacionar_token` + botão na tela de Licenças) e a régua
  ficou **token-vs-env reconciliado pela chave**, com o **registro como fonte** do lado terra (D15/RN-37/RN-40).
- **Build (Dúvida 3): liberado sem release na fase** — o release `v0.96.0` saiu **depois** do commit no `main`.
- **Ordem (Dúvida 4): mantida** — D15 primeiro; as dívidas D-074 seguem fora desta rodada.

## Fase 7 — Dúvidas abertas (defeito medido no aceite da `v0.96.0`)

### [DÚVIDA] 5 — Para onde a troca de chave valida

- **Opção A (recomendada)** — a validação da troca fala com o **SERVIDOR CENTRAL** (`endereco_do_diretorio`: o
  `diretorio` guardado e, sem ele, o lado terra do ambiente) e, se ele **não atender**, o endereço é **curado uma
  vez** (mesma cura do D9/RN-25) e a validação é **repetida**; a tela passa a dizer **"não falei com o servidor
  central `<endereço>` em `<N>`s (`<motivo>`)"** — endereço tentado e tempo, os dois medidos.
- **Opção B** — validar **localmente** quando esta máquina **é** o terra (sem rede nenhuma na troca), deixando o
  central só para as máquinas que não são terra.
- **Opção C** — A + B: valida no central e, quando o endereço do central for esta própria máquina, valida local
  (o caminho já existe no `if not self._base_do_lado_terra()`).

**Pergunta:** A, B ou C? (A é a que corrige o defeito medido com o menor raio; C cobre também o terra "sozinho".)

### [DÚVIDA] 6 — Teto do timeout

Hoje a validação da troca usa o default de `pedir_ao_terra` — **15 s** — e é isso que o dono viu duas vezes.
Mantenho **15 s** (a central responde em **0,07 s**; os 15 s só são gastos quando o endereço **não atende**) ou o
dono quer um teto menor (**8 s**) para o erro aparecer mais rápido na tela?

**Pergunta:** 15 s ou 8 s?


## DÚVIDAS ABERTAS — Fase 9 (adendo do aceite da 0.98.0, 29/12/2026 16:46)

**DÚVIDA 12** — a câmera que não reporta mais (0 no ar) segue marcada ou a marcação CAI? Pela ordem ("não pode
seguir marcada nem aguardando sem declaração de idade e origem") leio **duas** coisas: (a) a marcação fica,
mas DECLARA a idade do último retrato e a origem; (b) a marcação cai sozinha por idade. Qual?

**DÚVIDA 13** — a IDADE e a ORIGEM de uma marcação pendente: a idade é desde o carimbo do pedido publicado
(a `versao` do `config`), medida pelo relógio do terra? A origem é a INSTALAÇÃO que publicou (o nome desta
máquina) ou o usuário do admin que clicou?

**DÚVIDA 14** — a varredura pedida em 22/12 (4 dias): o pedido **expira/cancela** com a idade declarada, ou só
é DECLARADO como pendente de 4 dias e segue esperando o bordo?

**DÚVIDA 15** — a limpeza do cadastro de teste: vira **botão na tela do admin** (com o backup consistente antes
e a linha de auditoria) ou o caminho nomeado fica no CLI (`tools/limpar-cameras-teste.py`) com a tela declarando
o caminho e como rodar?


## DÚVIDAS 12–15 — FECHADAS pelo dono (29/12/2026, verbatim)

> 12: marcação fica, declarando idade e origem — cair sozinha apaga intenção do operador sem ele saber
> 13: idade desde o carimbo do pedido, origem é quem publicou — usuário do admin e máquina, os dois nomeados
> 14: varredura expira declarando a idade — pedido de 4 dias esperando bordo que não vem é ruído, não pendência
> 15: botão no admin com backup e auditoria — roteiro solto é semi-automatização pela tua mão
> Aprovado: marcação fica declarando idade e origem, varredura expira declarando, limpeza por botão no admin com backup

**Leitura vinculante:** RN-46 (a marcação fica e DECLARA idade+origem), RN-47 (idade desde o carimbo; origem =
usuário do admin + máquina; a varredura EXPIRA no teto de 24 h), RN-48 (botão no admin, backup consistente,
linha na auditoria), RN-49 (nada automático, nada por tempo).


## DÚVIDAS ABERTAS — Fase 10 (8.8/RN-42)

**DÚVIDA 16** — quando a embarcação TEM terra anunciado, mas ele está fora do ar na hora da entrega: a entrega
cai para o diretório já na primeira falha, ou tenta o anunciado (com backoff) e só então cai?

**DÚVIDA 17** — o "caminho usado" declarado na tela nomeia também a INSTALAÇÃO de destino (o nome/`terra_id`
desta máquina do outro lado), ou basta `anunciado`/`diretorio`/`cache`/`chave` + o endereço?

**DÚVIDA 18** — o endereço que veio dentro da chave deixa de ser usado PARA SEMPRE (só o anunciado e o
diretório), ou fica como último recurso quando nem anunciado nem diretório respondem?
