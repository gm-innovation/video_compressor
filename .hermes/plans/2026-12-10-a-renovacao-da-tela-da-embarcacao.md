**Status:** aprovado (10/12/2026 — o dono respondeu *"aprovado"*); implementado e provado no mesmo dia (rodada 050)

# A renovação da tela da embarcação (UI/UX)

Rodada 050. Pedido do dono, verbatim (10/12/2026):

> *"a tela de detalhes da embarcação está bem bagunçada e alguns elementos espremidos, precisa criar um plano
> de renovação de UI/UX"*

Emendas do dono na mesma data, verbatim:

> *"o bloco de gravação precisa também de quantidade de espaço utilizado, não apenas percentual"*
> *"nas câmeras poderia poder abrir um player para eu testar, ao invés de eu precisar abrir o monitoramento da
> frota para ver ao vivo"*

Este documento é só o **plano**. Nada de código até o "aprovado".

---

## 1. O que está errado — medido, não opinado

Sonda `scratch/mede-050-detalhe.py` (API de verdade + Chromium, janela 1440×900; a área útil da tela =
**1224 px**), medindo **cada filho direto** do cartão completo da embarcação:

**O cartão: 1188 × 2136 px. Doze filhos diretos, todos irmãos, sem nenhuma seção.**

| # | y | altura | bloco | o que tem dentro |
|---|---|---|---|---|
| 0 | 153 | 160 | `IMG.foto-embarcacao` | a foto ocupando a largura toda |
| 1 | 323 | 24 | `H2` | nome + selo |
| 2 | 353 | 28 | `DIV.linha-form` | **botão 1156 px (100%)** "editar embarcação" |
| 3 | 385 | 17 | `P.nota` | a nota do teto |
| 4 | 406 | 42 | `DIV.linha-form` | **botão 379 px (33%)** "refazer varredura" + **nota 379 px (33%, 34 px de altura)** |
| 5 | 448 | 28 | `DIV.linha-form` | **botão 573 px (50%)** "ligar/desligar a gravação contínua do radar" + a nota ao lado |
| 6 | 488 | **326** | `DIV.hd-painel` | nota 1126 px + **input de 96 px (8%)** para o "C:\" + a cota num campo solto |
| 7 | 824 | 28 | `DIV.hd-acoes` | botão 155 px (13%) "aplicar no PC de captura" |
| 8 | 856 | 17 | `P.nota` | — |
| 9 | 881 | 146 | `DIV.saude-emb` | 2 notas de 1134 px + botão 136 px (12%) "ver o JSON do bordo" |
| 10 | 1035 | 78 | `DIV.ficha-licenca` | nota 1134 px + **botão "Gerar chave" de 98% de largura** |
| 11 | 1123 | **1140** | `DIV.cartes-cameras` | **3 colunas de 351 px**, até **10 controles** por cartão de câmera |

### Os cinco defeitos, cada um com o número

- **D1 — pilha sem hierarquia (visual).** 12 blocos irmãos, sem `<h3>`, sem divisória, sem seção: a foto, o
  botão de editar, o HD, a saúde, a licença e as câmeras têm todos o mesmo peso. **2136 px** de rolagem num nó
  só, e **1140 px (53%)** são a grade de câmeras.
- **D2 — controle espremido (`DIV.linha-form` divide em partes iguais).** "refazer varredura": botão em
  **33%** e a explicação em **33%**, espremida em **34 px** de altura — quebra no meio da frase (no print:
  *"…só entram as câmeras que ainda não aparece-"* / *"mexido."*). A gravação contínua: botão em **50%** e o
  texto ao lado **estourando** a linha de **28 px** (começa acima do botão).
- **D3 — texto de estado cru virou parede.** O estado publicado despeja a concatenação do bordo
  (*"gravação contínua: publicada LIGADA — o bordo: ligada (gravacao continua ligada (gravador no ar, pid
  12996); … pid 13164)) · app do PC de captura v0.64.0 (em dia)"*) como **uma frase corrida**, no mesmo estilo
  das notas.
- **D4 — o mesmo botão parece cinco coisas.** `BUTTON.acao` aparece com **1156, 573, 379, 155 e 136 px** de
  largura, e "Gerar chave" e "desligar a gravação" (ação destrutiva) têm o mesmo peso das neutras.
- **D5 — a grade de câmeras é o aperto.** **3 colunas de 351 px** com **10 controles** cada (nome, salvar,
  2 notas, não transmitir, qualidade, aplicar, teto, publicar teto, tipo) — campo de nome em **30%** da
  coluna, tudo empilhado sem agrupamento.

---

## 2. A proposta

**Uma tela, cinco seções com cabeçalho — nada de aba nova.** (Aba esconde estado; o admin precisa ver o
conjunto. Seção com `<h3>` + divisória resolve o "bagunçado" sem inventar navegação.)

### 2.1 Cabeçalho da embarcação (sai do corpo)

```
┌──────────────────────────────────────────────────────────────────────────┐
│ [foto 96px]  PSV LECSOR I — emb-1   [saúde ok]  app 0.66.0              │
│              Petrobras · 5 câmeras · 0 no ar       [editar]  [← voltar]  │
└──────────────────────────────────────────────────────────────────────────┘
```

- foto **96 px** (era 160 na largura toda), nome + **selo**, versão do app, o resumo (empresa, câmeras, no
  ar) e o **"editar" à direita** como botão secundário (era 1156 px de largura).
- o "← voltar para {empresa}" fica no topo da tela (já está) — não muda.

### 2.2 As cinco seções, na ordem de uso

| ordem | seção (`h3`) | o que entra | por quê nesta ordem |
|---|---|---|---|
| 1 | **TRANSMISSÃO** | varredura (botão + explicação ao lado, sem espremer) | é o que se olha todo dia |
| 2 | **GRAVAÇÃO (HD DO RADAR)** | faixa de **3 números em GB** (usado pela gravação, livre no disco, gravação contínua), disco, cota, "quais câmeras gravam", "aplicar no PC de captura", a gravação contínua do radar | a segunda pergunta de todo dia |
| 3 | **CÂMERAS** | a grade (2 colunas) com os controles agrupados | o trabalho mais longo |
| 4 | **SAÚDE** | o painel da 047 + o JSON do bordo | diagnóstico |
| 5 | **LICENÇA** | a chave do PC de captura | quase nunca |

### 2.3 A linha de ação: rótulo | controle | explicação (colunas fixas)

```
┌ TRANSMISSÃO ─────────────────────────────────────────────────────────────┐
│ Varredura     [ refazer varredura ]   Só entram as câmeras que ainda não  │
│                                       aparecem; nada configurado é mexido.│
└──────────────────────────────────────────────────────────────────────────┘
```

`.linha-form` deixa de dividir em partes iguais: **240 px de rótulo · controle com largura natural (mín. 180) ·
explicação no resto**, com `flex-wrap` para telas estreitas (abaixo de 900 px a explicação desce para a linha
de baixo em vez de espremer).

### 2.4 O estado publicado vira chips, não parede (D3)

```
GRAVAÇÃO CONTÍNUA DO RADAR
  Publicado: [LIGADA]  ·  bordo: [gravando]  ·  app do PC de captura: [0.66.0 em dia]
  ▸ detalhe técnico        (o texto cru do bordo, dentro de um <details>)
```

### 2.4a Os GB da gravação (emenda do dono)

Hoje o bloco mostra **só a cota e um `%`** — e o `%` que aparecia no selo era do **disco inteiro** (o
comentário em `ground/api.py:2140` registra a mesma reclamação do dono em 09/12/2026). O dado **já existe**:
`hd_radar_bytes` (bytes que a pasta da gravação ocupa) e `hd_escolha_cota_gb`, e o `textoDaGravacao()`
(`admin/admin.js:3179`) já formata "gravação 12,3 GB de 50 GB (25%)". A renovação põe isso **na cara**, em três
números:

```
┌ Usado pela gravação ─┐ ┌ Livre no disco do radar ─┐ ┌ Gravação contínua ──┐
│  12,3 GB             │ │  800,0 GB                │ │  ligada             │
│  de 50 GB de cota    │ │  de 1.000,0 GB           │ │  no bordo ·  gravador│
│  ▓▓▓░░░░░░  25%      │ │  200,0 GB usados (20%)   │ │  no ar              │
└──────────────────────┘ └──────────────────────────┘ └─────────────────────┘
```

**Sem medida = "gravação sem medida"** (nunca `0 GB`): o bordo pode não ter mandado o retrato.

### 2.5 Hierarquia de botões (D4)

- **primário** (1 por seção, fundo cheio): "aplicar no PC de captura", "Gerar chave".
- **secundário** (contorno): "refazer varredura", "publicar teto", "salvar nome".
- **perigo** (contorno vermelho): "não transmitir", "desligar a gravação contínua do radar" — com
  confirmação, como hoje.

### 2.6 As câmeras: 2 colunas, a linha essencial sempre visível, os ajustes no próprio cartão (D5)

```
┌ CÂMERA 1 · Proa   cam-00   [no ar]            800 kbps  ▶ ┐  ┌ CÂMERA 2 · Popa  cam-01  [no ar]  800 kbps ▶ ┐
│ Identidade  [Proa ............] [salvar nome]            │  │ (recolhida)                                  │
│ Envio       [800 kbps ▾] [aplicar]  [câmera comum ▾]     │  └──────────────────────────────────────────────┘
│ Gravação    [teto em GB .......] [publicar teto]          │
│             [ não transmitir ]                            │
└───────────────────────────────────────────────────────────┘
```

Cada câmera é um **`<details>`**: a **linha de cima** (número, nome, fluxo, selos, qualidade) fica sempre
visível — é o que o admin varre para saber o que está no ar; **os ajustes abrem ali mesmo**, sem sair da
tela. Um "expandir todos" no cabeçalho da seção abre tudo de uma vez.

**O player ao vivo (emenda do dono).** Cada câmera tem **"▶ testar ao vivo"** na própria linha: abre uma
janela (`<dialog>`) com a imagem, o botão **■ parar** e a nota "a câmera para quando você fecha esta janela".
Não é player novo: o admin **já tem** `window.Video.ligar(id, cameraId, video)` e o par
`ligarCameraNoAdmin`/`pararCameraNoAdmin` do **Monitoramento da frota** (`admin/admin.js:2333` em diante) — a
renovação **reusa** os dois na tela da embarcação, sem sair dela.

**Medido no mockup** (1224 px de largura, **7** câmeras): a seção Câmeras vai de **1140 px** (hoje) para
**413 px** recolhida — os ajustes e o player continuam a um clique.

---

## 3. As fases (com a prioridade DENTRO de cada uma)

### Fase 1 — A estrutura (P0)
- **P0** o cabeçalho da embarcação (2.1): foto 96, nome+selo+app, resumo, "editar" secundário à direita.
- **P0** as cinco `<section class="bloco">` com `<h3>` + subtítulo + espaçamento (2.2), na ordem da tabela.
- **P0** o `cartaoCompletoDaEmbarcacao` passa a **distribuir** os blocos que já existem nas seções — os
  corpos (`painelDeSaude`, `fichaLicenca`, `cartes-cameras`, `hd-painel`) **não** são reescritos.
- **P1** o `"← voltar para {empresa}"` ganha o nome da tela ("Embarcação") no título do painel.

### Fase 2 — As linhas e os botões (P0)
- **P0** `.linha-form` com colunas fixas (240 · natural · resto) + `flex-wrap` (2.3) — mata o D2.
- **P0** a explicação da varredura e da gravação contínua deixa de ser espremida.
- **P0** hierarquia de botões (2.5) com a classe de perigo no "não transmitir" e no "desligar a gravação".
- **P1** os inputs ganham rótulo associado (`<label for>`): "disco", "cota de gravação (GB)", "teto (GB)".

### Fase 3 — O estado, as câmeras e o player (P0/P1)
- **P0** a faixa de **3 números em GB** no bloco de gravação (2.4a) — emenda do dono.
- **P0** o **"▶ testar ao vivo"** por câmera, abrindo a janela do player (2.6) — emenda do dono; reusa
  `window.Video.ligar` + `ligarCameraNoAdmin`/`pararCameraNoAdmin`, e **para a câmera ao fechar**.
- **P0** o estado publicado vira chips + `<details>` com o texto cru (2.4) — mata o D3.
- **P0** as câmeras em **2 colunas de 560** com os 3 grupos (2.6) — mata o D5.
- **P1** "0 de 5 marcadas" e o "aplicar" ficam numa **barra** da seção, não no meio da lista.

### Fase 4 — Prova e fechamento (P0)
- **P0** teste e2e novo `tests/e2e-a-tela-da-embarcacao-arrumada.py` medindo, no navegador de verdade:
  (a) **nenhuma** `.nota` com menos de **120 px** de largura (o espremido);
  (b) **nenhum** controle com altura menor que **28 px**;
  (c) **nenhum** texto estourando o seu bloco (`scrollWidth <= clientWidth + 1`);
  (d) a altura da tela **abaixo de 1800 px** com as 7 câmeras recolhidas (medido no mockup: **1752**;
      hoje 2136) e a seção Câmeras **abaixo de 430 px** (medido: **413**; hoje 1140) — se não bater, o
      número é corrigido no plano, nunca escondido;
  (e) as 5 seções existem, na ordem, e cada uma tem `<h3>`;
  (f) **vermelho** no código atual (o mesmo teste tem de falhar antes).
- **P0** a regressão: 049 (o cartão compacto e o clique), 048, 047, `e2e-admin-unificado`,
  `test-a-embarcacao-e-o-endereco`, `e2e-saude-e-desempenho-na-area` — todas verdes (as que tocam o cartão
  completo passam a navegar pelas **seções**, não por `nth-child`).
- **P1** retratos antes/depois com a **sonda** (a mesma janela, o mesmo seed) para o dono comparar.
- **P1** commit + push + deploy + vault + Reversa `sync`. **Sem bump/release.**

---

## 4. O que NÃO muda

- **O servidor (`ground/`), o banco (`db/`) e o bordo** — a renovação é CSS + montagem de nós no `admin.js`.
- **O comportamento**: as rotas, o botão de cada ação, o texto de cada nota, o estado, a confirmação das
  ações destrutivas, a licença, o JSON do bordo.
- **O cartão compacto da lista (049)** e o clique que abre a tela.
- **A tela de empresas (048)** e o cartão da empresa.

## 5. Riscos

| risco | mitigação |
|---|---|
| a seção nova esconder um controle que o dono usa | a ordem das seções sai da frequência de uso; nenhum controle é removido, só muda de lugar |
| o teste de regressão quebrar por `nth-child` | os testes passam a procurar por **seção + rótulo**, nunca por posição |
| a grade de 2 colunas ficar alta demais com 14 câmeras | a sonda mede com 7 e com 14; com o cartão recolhido, 14 câmeras = 7 linhas (~440 px) |
| o `<details>` do estado cru esconder o que o dono quer ver sempre | o **resumo em chips** fica sempre visível; o `<details>` só guarda o texto técnico |
| o player abrir e não ter imagem (o bordo só transmite com alguém assistindo) | o botão usa `ligarCameraNoAdmin` — que **pede** a câmera ao bordo — e mostra "aguardando o bordo ligar" em vez de tela preta muda, como o monitoramento da frota faz |
| mexer no CSS global afetar a tela de empresas | as classes novas são todas `bloco-*`/`linha-acao`, escopadas na tela da embarcação |

## 6. Critério de pronto

- [ ] as **5 seções** com `<h3>`, na ordem da tabela 2.2;
- [ ] **nenhuma** nota espremida (< 120 px) e **nenhum** texto estourando o bloco;
- [ ] o estado publicado **em chips** + `<details>` com o texto cru;
- [ ] as câmeras em **2 colunas**, a linha essencial sempre visível e os ajustes no cartão;
- [ ] a gravação mostra **GB usados e GB livres** (não só %);
- [ ] cada câmera abre o **player ao vivo** e o para ao fechar;
- [ ] a tela **< 1800 px** com as 7 câmeras recolhidas (de 2136) e a seção Câmeras **< 430 px** (de 1140);
- [ ] **vermelho antes do verde**; a regressão inteira verde;
- [ ] o dono vê os retratos antes/depois.
