# Roadmap: Acervo do radar fora do aplicativo e gravação contínua no cliente

> Identificador: `002-acervo-do-radar-fora-do-app`
> Data: `2026-11-30` · Rodada: **0.35.0**
> Requirements: `_reversa_forward/002-acervo-do-radar-fora-do-app/requirements.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA

## 1. Resumo da abordagem

O acervo do radar já existe no computador de captura (blocos de 60 s, retenção em anel) e o bordo já
publica o catálogo. Dois defeitos impediam o cliente de ver o que foi gravado:

1. **O acervo morava DENTRO da pasta do aplicativo** (`resources/servidor/ground/hd`) e a instalação
   substitui essa pasta — MEDIDO em 30/11/2026: 3.998 blocos (o fim de semana) sumiram nas subidas
   0.30.0→0.31.0 (10:46:51) e 0.31.0→0.34.0 (13:13:07).
2. **O catálogo carregava só a cauda de 500 blocos** (~8 h) e o corte era por caractere — o JSON podia
   sair truncado e a lista não abrir.

O delta é **de armazenamento e de publicação**: a pasta do acervo passa a ser fixa e fora do pacote
(`_pasta_do_acervo()`, com migração do que já existe na primeira subida) e o bordo publica um **índice por
dia** (`indice()`), que diz o que o HD tem de verdade sem inflar o catálogo. Do lado do terra, a lista de
blocos é cortada por ITEM (nunca no meio do JSON) e a coluna `indice` entra por migração. A tela passa a
dizer o acervo em uma frase ("o HD do barco tem N bloco(s) em D dia(s), de … até agora") e o dia escolhido
que só existe no índice não fica mudo.

## 2. Princípios aplicados

| Princípio | Como a feature se relaciona | Status |
|-----------|------------------------------|--------|
| O terra nunca abre conexão para o bordo | nada mudou no canal: o bordo continua publicando o catálogo no caminho que ele já consulta | respeita |
| O bordo só detecta/comprime/grava/envia | o índice e a migração são locais, no bordo; o terra só guarda o que chega | respeita |
| "Nada é apagado" (trilha imutável) | a migração **move** os blocos (nunca apaga) e a auditoria não é tocada | respeita |
| Credencial de câmera nunca circula | o índice usa dia/contagem/bytes — nenhum IP ou senha | respeita |
| Mover o acervo não pode parar a gravação | a migração roda UMA vez, antes de o gravador subir, e não apaga nada | respeita |

## 3. Decisões técnicas

| ID | Decisão | Justificativa | Alternativas descartadas | Confidência |
|----|---------|----------------|--------------------------|-------------|
| D-01 | O padrão do acervo é a pasta do **usuário** (`%LOCALAPPDATA%\LECSOR\hd`) | é a mesma base de `LECSOR_BANCO`/`LECSOR_HD_CONFIG`, que a atualização já não toca, e é sempre gravável | `%PROGRAMDATA%` (permissão de escrita varia); a pasta do pacote (era o defeito) | 🟢 |
| D-02 | A escolha do admin continua vencendo o padrão | a regra do produto (dono, 27/11/2026) não mudou e já está em `hd-escolha.json` | obrigar a escolher o disco na primeira subida | 🟢 |
| D-03 | `migrar_acervo_antigo()` **move** os blocos e é idempotente | quem já tem acervo na pasta antiga não perde nada; rodar de novo não move nada | deixar para trás / copiar | 🟢 |
| D-04 | O bordo publica o `indice` (uma linha por dia) além da lista | responde "onde estão as anteriores" com o acervo inteiro em poucos KB | mandar todos os blocos (não cabe) | 🟢 |
| D-05 | O terra corta a lista por ITEM (`_json_que_cabe`) | o corte por caractere produzia JSON inválido — a lista não abria na tela | `json.dumps(...)[:200000]` (era o defeito) | 🟢 |
| D-06 | A coluna `indice` entra por migração no boot | a regra do produto: instalação que atualiza se conserta sozinha, sem passo manual no cliente | pedir `ALTER TABLE` manual | 🟢 |
| D-07 | O dia que só existe no índice é dito na tela, não fica mudo | o cliente precisa saber que o HD tem aquilo (o buraco fica explícito) | esconder o dia | 🟡 |
| D-08 | A retenção continua o anel (D3 fechado com o dono) | nenhuma regra nova de apagamento entra sem pedido | prazo fixo de dias | 🟢 |

## 4. Premissas

| Premissa | Origem | Risco se errada |
|----------|--------|-----------------|
| A instalação é por usuário (`...\AppData\Local\Programs\LECSOR`) | `desktop/package.json` (NSIS `oneClick:false`, alvo `nsis`) | `%LOCALAPPDATA%` pode ser de outro usuário; a migração não acharia a pasta antiga |
| O gravador pode ficar parado o tempo da migração | a migração é uma passada única, antes de o gravador subir | se o acervo for grande, a primeira subida demora |
| O `inicio` do bloco está no fuso local do navegador | código medido (`gravacao_continua.py`) | dia errado no índice |

## 5. Delta arquitetural

| Componente | Mudança |
|------------|---------|
| `ground/gravacao_continua.py` | `_pasta_do_acervo()`; `diretorio()` usa o padrão novo; `acervo_fora_do_aplicativo()`; `migrar_acervo_antigo()`; `indice()`; o `resumo()` publica `acervo_fora_do_app`, `acervo_comeca_em` e `indice`; `rodar()` migra antes de subir o gravador |
| `ground/agente_de_ordens.py` | `publicar_catalogo()` envia `indice` e a lista de blocos (2000, não 500) |
| `ground/api.py` | `_json_que_cabe()`; `guardar_catalogo_do_hd(..., indice)`; `catalogo_do_hd()` devolve `indice`; migração da coluna `indice` |
| `db/schema-transmissao.sql` | coluna `indice` no `hd_catalogo` (instalação limpa) |
| `app/app.js` | `acervoDoCatalogo()`, `dataLegivel()`, `notaDoAcervo()`; o `ldd-conta` diz o acervo e o dia que só existe no índice |
| `app/app.js` (já existia desde 27/11) | o player **já emenda** o próximo bloco ao terminar (D5) — a continuidade é a mesma regra |

## 6. Risco e critério de pronto

- **Risco 1:** mover arquivos em disco pode falhar no meio (arquivo travado pelo ffmpeg). Mitigado: a
  migração roda **antes** de o gravador subir, move item a item, nunca apaga e é idempotente.
- **Risco 2:** o `indice` crescer num acervo muito antigo. Mitigado: é uma linha por dia (~110 bytes);
  90 dias ≈ 10 KB.
- **Pronto:** o acervo sobrevive a uma atualização (prova de bancada), o catálogo guarda e devolve o índice,
  a tela diz o acervo, a regressão verde e as provas novas na suíte.

## 7. Fora do escopo (declarado)

| Item | Por quê |
|------|---------|
| Lista de blocos de um dia ANTIGO sob demanda (pedir a lista ao bordo) | exige um tipo novo na fila de pedidos; fica para a próxima rodada |
| Prazo de retenção por cima do anel | D3 fechado: o anel continua sendo a única regra |
| Recuperar os 3.998 blocos apagados em 30/11/2026 | os arquivos não existem mais |
