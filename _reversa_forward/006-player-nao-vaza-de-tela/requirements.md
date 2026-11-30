# Requirements — 006: o player não pode vazar para fora da tela de Gravações

> Feature: `006-player-nao-vaza-de-tela` · Rodada proposta: **0.39.0** · Data: 30/11/2026
> Método: Reversa — requirements → clarify → plan → to-do → coding → audit → sync.
> Estado: **ESPERANDO "APROVADO"** (nada é implementado antes disso).

## 1. O pedido (verbatim)

> *"quando retorno da página 'Gravações' e vou para 'Visualizar', as páginas são 'misturadas'"*

Anexo: captura da tela **Visualizar** (cabeçalho "Transmissões ao vivo" + a grade de câmeras) com o
**player "Reprodução do trecho · 30/11/2026 15:47:00"** ainda no topo.

## 2. O defeito — medido no código (não é opinião)

| # | Medido no código | Consequência |
|---|------------------|--------------|
| 1 | `#hd-trecho` (o player) é IRMÃO de `#palco`, **fora** dos contêineres de tela (`app/index.html:123`) | ele não pertence a nenhuma tela — não some sozinho |
| 2 | `desenharTela()` esconde `#hd-filtro` e `#hd-linha-do-dia` fora de `gravacoes` (`app/app.js:1612` e `:1615`), mas **NÃO** esconde `#hd-trecho` | ao sair de Gravações o player fica na tela |
| 3 | quem liga/desliga `#hd-trecho` é só `desenharTrecho()`, chamado **apenas** no ramo `gravacoes` (`app/app.js:1642`) | indo para Visualizar, `desenharTrecho()` não roda → o player fica visível e o `<video>` continua tocando |

Traduzido: o player "vaza" da tela de Gravações. É o mesmo tipo de defeito que o `#hd-filtro`/`#hd-linha-do-dia`
já resolvem — o `#hd-trecho` simplesmente ficou de fora do `desenharTela()`.

## 3. Requisitos funcionais

| ID | Requisito |
|----|-----------|
| RF-01 | O player (`#hd-trecho`) **só** aparece na tela **Gravações**. |
| RF-02 | Ao **sair** de Gravações, o player some e os `<video>` **pausam** (não continua tocando escondido). |
| RF-03 | Ao **voltar** para Gravações, o trecho que estava aberto **volta a tocar** de onde parou. |
| RF-04 | Nada mais vaza: a grade de Visualizar, a fita e o filtro continuam certos em cada tela. |
| RF-05 | A **agulha** (`#ldd-cursor`) **acompanha o andamento do vídeo**: o minuto dela = início do bloco que toca + `currentTime`. |
| RF-06 | Com **zoom** (2h/1h/30m), quando a agulha sai da janela a fita **recentraliza** (senão ela sairia da tela). |

> **RF-05 — verbatim do dono (30/11/2026, com a tela aberta):** *"a agulha precisa movimentar para acompanhar
> o andamento do vídeo"*. O defeito medido: ninguém ligava o `currentTime` do `<video>` ao cursor da fita —
> a agulha ficava parada no minuto do clique. Correção: um `timeupdate` no `<video>` ativo leva o cursor
> para `início do bloco + currentTime/60` (move só o cursor; é leve).

## 4. Requisitos não-funcionais

| ID | Requisito |
|----|-----------|
| RN-01 | Cliente é **JS puro** (sem framework) — a correção é no `desenharTela()`. |
| RN-02 | O **bordo não muda** (`ground/api.py` sem diff). |
| RN-03 | A prova de TELA mede a jornada inteira: Gravações (com player) → Visualizar (sem player) → Gravações (player de volta). |

## 5. [DÚVIDAS] abertas (o dono marca)

| ID | Dúvida | Recomendação |
|----|--------|--------------|
| D-01 | Ao sair de Gravações e voltar, o trecho deve **voltar a tocar** ou o player deve **fechar** (voltar do zero)? | **Voltar a tocar** de onde parou — fechar perderia a posição |
| D-02 | Sair de Gravações deve **parar** o download do trecho que está chegando? | **Não** — o pedido do bordo segue; só a imagem pausa |
| D-03 | Vale também para o **observador** (Petrobras/IBAMA)? | **Sim** — mesma tela, mesmo caminho |

## 6. Fora de escopo (declarado)

- Qualquer outra tela (Alertas, Câmeras) — o mesmo vazamento não foi observado; se aparecer, é a mesma correção.
- O player em si (`005`) — esta rodada é só o **vazamento entre telas**.
