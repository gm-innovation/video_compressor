# Requirements: a troca de câmera avisa (e "camâra" vira "câmera")

> Identificador: `036-a-troca-de-camera-avisa`
> Data: `2026-12-09`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

Na tela **Gravações**, quando o cliente troca a câmera no seletor, a tela **continua mostrando o trecho da
câmera anterior** e **não avisa** que o comando está em execução — o cliente acha que não funcionou. A
feature entrega o **aviso de trabalho em andamento** na troca de câmera (e no carregamento do trecho) e
corrige a grafia do rótulo do seletor (**"camâra" → "câmera"**). Não muda dado, rota nem contrato.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `app/index.html:94` | o rótulo do seletor de câmera da tela de Gravações é `camâra` | 🟢 |
| `app/app.js:3172-3176` | o `change` do `#hd-camera` troca `S.cameraDoHd` e chama `desenharTela()` — **não fecha o trecho aberto** | 🟢 |
| `app/app.js:3182-3187` | a troca de ABA fecha o trecho (`if (aba !== 'linha' && S.tocando) S.tocando = null`) — a troca de CÂMERA devia seguir a mesma regra | 🟢 |
| `app/app.js:2576-2577` | `desenharTela()` → `desenharLinhaDoDia()` + `desenharTrecho()` | 🟢 |
| `app/app.js:2160-2174` | `desenharTrecho()` desenha a partir de `S.tocando`; sem trecho, `montarVazio()` (o palco vazio instrui) | 🟢 |
| `app/app.js:2081-2128` | `pintaEstadoDoTrecho()` — o texto do estado do trecho (pedindo / enviando / chegando) | 🟢 |
| `_reversa_forward/015-a-fita-o-cabecalho-e-as-abas/requirements.md` | "O trecho pertence à fita" — sair da fita fecha o trecho | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Cliente (armador) | ver a gravação da câmera que escolheu | troca a câmera no seletor e precisa VER que o comando está andando |
| Observador (Petrobras/IBAMA) | conferir uma câmera específica | troca de câmera e não pode ficar com a imagem da anterior na tela |

## 4. Regras de negócio novas ou alteradas

1. **RN-01: o trecho pertence à FITA — e a fita é da câmera da vez.** Trocar a câmera no seletor **fecha o
   trecho aberto** (mesma regra da troca de aba, `app.js:3184`): a imagem da câmera anterior **não fica** na
   tela. 🟢
   - Origem no legado: `_reversa_forward/015-.../requirements.md` (o trecho pertence à fita)
   - Tipo: alterada (hoje só a aba fecha o trecho)
2. **RN-02: comando em execução tem aviso visível.** Enquanto um comando da tela está em curso (trocar de
   câmera, trocar de dia, abrir/carregar um trecho), a tela mostra **um aviso de "trabalhando"** — nunca
   "nada aconteceu". 🟢
   - Tipo: nova
3. **RN-03: a grafia é "câmera".** O rótulo do seletor diz **câmera** (não "camâra"). 🟢
   - Tipo: alterada (defeito de texto)

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | Trocar a câmera no `#hd-camera` **fecha o trecho aberto** e limpa o vídeo da câmera anterior | Must | com um trecho aberto na câmera A, trocar para B não deixa nenhum quadro de A no `#hd-trecho` | 🟢 |
| RF-02 | Há **aviso de trabalho em andamento** enquanto a troca de câmera/dia e o carregamento do trecho não terminam | Must | existe um elemento de estado visível (`aria-live="polite"`) com o texto de "trabalhando" durante o comando | 🟢 |
| RF-03 | O rótulo do seletor é **"câmera"** | Must | `app/index.html` não contém a palavra `camâra` | 🟢 |
| RF-04 | O aviso some sozinho quando o conteúdo novo entra | Must | com o trecho novo pronto, o aviso de "trabalhando" desaparece sem clique | 🟢 |
| RF-05 | A troca de câmera **não** gera requisição nova (o catálogo é do cliente) | Must | nenhuma chamada `/api/hd/*` a mais no `change` do seletor | 🟢 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Acessibilidade | o aviso usa `role="status"`/`aria-live="polite"` (leitor de tela anuncia) | o app já usa rótulos em PT-BR; o aviso não pode ser só cor | 🟡 |
| Desempenho | o aviso aparece no MESMO quadro do clique (sem esperar rede) | o `change` é síncrono | 🟢 |
| Observabilidade | nada novo no servidor | a feature é de tela | 🟢 |

## 7. Critérios de Aceitação

```gherkin
Cenário: o trecho da câmera anterior não fica na tela
  Dado a tela Gravações com um trecho da câmera A aberto
  Quando eu troco o seletor para a câmera B
  Então o palco do trecho NÃO mostra mais nenhum quadro da câmera A

Cenário: o comando em execução avisa
  Dado a tela Gravações
  Quando eu troco a câmera (ou o dia, ou abro um trecho ainda não recebido)
  Então aparece um aviso visível de que está trabalhando
  E o aviso desaparece quando o conteúdo novo entra

Cenário: a grafia
  Dado a tela Gravações com mais de uma câmera publicada
  Quando eu olho o rótulo do seletor
  Então está escrito "câmera"
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01 | Must | é o defeito que o dono mediu ("fica aparecendo ainda a primeira na tela") |
| RF-02 | Must | é o pedido explícito ("precisa ter algo que mostre o usuário que o comando está em execução") |
| RF-03 | Must | pedido explícito e é uma linha |
| RF-04 | Should | sem isso o aviso vira mentira (fica preso) |
| RF-05 | Should | garante que o conserto não vire rede nova |

## 9. Esclarecimentos

**Sessão de 09/12/2026 (respondida pelo dono: "1. sim / 2. sim / 3. sim").** As três dúvidas de desenho
fecharam no mesmo dia, antes de qualquer linha de código:
- **D1 — a troca de câmera fecha o trecho aberto?** SIM (a mesma regra da troca de aba). É o que tira o
  quadro da câmera anterior da tela.
- **D2 — onde mora o aviso de trabalho em andamento?** No **palco do trecho**, com `role="status"`.
- **D3 — a 035 fica pausada com o D5 em aberto?** SIM — a 036 fica só com o pedido do dono.

A `[DÚVIDA]` da §10 ("qual etapa demora") ficou **coberta pelo escopo**: o aviso vale para os TRÊS comandos
(troca de câmera, troca de dia e trecho sendo buscado), então atende a qualquer das leituras.

## 10. Lacunas

- (resolvida em 09/12/2026 — ver §9) A demora relatada não pôde ser medida no navegador do dono (o login do
  app não se digita em chat), e por isso o aviso cobre os TRÊS comandos. Fica como ponto de OBSERVAÇÃO para
  ele: se ainda houver uma etapa sem aviso na tela dele, ela vira uma linha no próximo round.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-09 | Versão inicial gerada por `/reversa-requirements` | reversa |
| 2026-12-09 | Esclarecimentos do dono (D1–D3) e a dúvida da §10 resolvida pelo escopo | reversa-clarify |
