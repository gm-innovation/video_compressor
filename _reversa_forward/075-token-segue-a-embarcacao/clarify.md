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


## Fase 8 — Dúvidas abertas (defeito medido no aceite de 29/12 15:56)

### [DÚVIDA] 7 — Para onde o bordo entrega quando existe um terra anunciado para a embarcação dele na mesma rede

Medido: o bordo entrega no DIRETÓRIO (`187.127.60.250:8085`) e o terra físico da bancada (`10.10.100.25:8765`)
anuncia-se e não recebe nada (`agente_de_ordens.py:117,1285,1331`; cura em `:1247-1270`). Precisa da sua palavra:

- **(a)** o bordo procura o terra anunciado da PRÓPRIA embarcação (na rede local / na LAN) e entrega nele;
  sem ele, cai no diretório. *(menos carga na VPS, vídeo não sobe pela internet)*
- **(b)** o bordo entrega sempre no diretório; quem redireciona é o diretório.
- **(c)** outro arranjo que você definir.

### [DÚVIDA] 8 — O que a tela faz quando o cadastro do diretório tem a MESMA embarcação apontando para outro terra

A tela deve (a) declarar em uma linha "esta embarcação também está anunciada em `<endereço>`" ou
(b) ignorar o cadastro alheio e desenhar só esta instalação?

### [DÚVIDA] 9 — Quando uma recusa está "resolvida" e sai da faixa

(a) a entrega seguinte da MESMA embarcação ACEITA apaga as anteriores; (b) a recusa sai por idade (ex.: 1 h
sem repetir); (c) fica até alguém marcar na tela (operador). Hoje a faixa só conta (`front_do_terra.py:512`).

### [DÚVIDA] 10 — O nome do terra na tela e o `terra_id` que vem dentro da chave

Medido: esta máquina é `servidor-2`/`DESKTOP-83326N1-…` mas a tela mostra "Este terra: **vps-principal**"
(campo do payload da chave da bancada, junto com `endereco` do central). A tela deve mostrar o nome DESTA
máquina e, se a chave traz um `terra_id` de outra instalação, isso (a) é ignorado na tela, (b) é declarado como
divergência, ou (c) o `terra_id` da chave passa a ser conferido contra esta máquina no aceite da licença?

### [DÚVIDA] 11 — A chave de isolamento da grade: embarcação só, ou embarcação + equipamento

Medido: hoje convivem QUATRO chaves na mesma tela (tabela em `requirements.md §3.4`) — a grade isola por
**embarcação só** e cai em "todas" quando o parâmetro falta (`api.py:7076-7081`), o radar cai na **primeira
embarcação da tabela** (`api.py:6074-6084`), o card do bordo isola por **embarcação + uid**
(`front_do_terra.py:121-127`) e a gravação casa por **fluxo_id** (`api.py:7094-7097`).

- **(a) proposta:** a tela isola por **embarcação da chave + equipamento (uid)** — uma embarcação pode ter mais
  de um bordo (RN-28), e é o uid que separa a instalação anterior da atual na MESMA máquina; linha sem origem
  não é desenhada (ou é desenhada com a origem escrita nela).
- **(b)** isolar só por **embarcação** e mostrar todos os equipamentos dela (sem separar a instalação antiga).
- **(c)** outro arranjo que você definir.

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
