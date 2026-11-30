# Plano — a reprodução não pode parar para carregar no fim de cada bloco

**Data:** 30/11/2026 · **Rodada proposta:** 0.38.0 · **Repo:** `lecsor-pipeline-video` (branch `main`)
**Estado:** ESPERANDO O SEU "APROVADO" (nada implementado; o plano itera até você dizer que está 100%)
**Reversa (método padrão):** feature forward `005-reproducao-continua-sem-travar` —
`_reversa_forward/005-reproducao-continua-sem-travar/requirements.md` (**6 [DÚVIDA] abertas**).

---

## 1. O seu pedido (verbatim)

> *"ainda não está legar, inclusive o maior problema é que quando passa para o outro bloco a imagem para
> pra carregar, o buffer tem que acontecer enquanto o bloco anterior está sendo transmitido."*

## 2. A medição — por que a imagem para (código, não opinião)

`app/app.js`, player `desenharTrecho()` (~linha 1301):

1. **A cada troca de bloco, o `<video>` é DESTRUÍDO e criado de novo** (`limpar(cx)` + `createElement`).
2. O `<video>` novo **não tem `preload`** e o `src` só aponta para o bloco **no instante da troca**.
3. O `ended` chama `tocarTrecho(proximo)` **depois** que o atual acaba → o pedido ao bordo e a busca do
   próximo bloco **só começam no fim do atual**.

Ou seja: **o buffer do próximo bloco é pedido tarde e a troca joga o player fora.** É exatamente a pausa
que você viu.

## 3. As fases (com a prioridade marcada DENTRO de cada uma)

### Fase 1 — pré-busca e troca sem travar (o P0 do P0)
- **P0 — Blueprint duplo (double-buffer):** o player mantém **dois `<video>`** (A e B). O que toca fica
  visível; o outro fica **oculto e pré-carregado** com o **próximo** bloco.
- **P0 — Pré-busca:** ao COMEÇAR o bloco atual, o player: (a) pede o próximo bloco ao bordo
  (`pedirTrechoDoHd`, se ainda não foi) e (b) aponta o `<video>` oculto para ele com `preload="auto"`.
- **P0 — Troca sem recriar:** no `ended`, **troca A↔B** (visibilidade + `play()`), sem `limpar`, sem
  `createElement`. Não pisca e não espera.
- **P0 — Prova de tela:** um teste mede que a troca de bloco **NÃO recria o `<video>`** (mesma referência
  de nó antes/depois) e que o próximo bloco **já estava com `readyState >= 3`** no momento do `ended`
  (isto é: pré-carregado). Sem essa medida, é "NÃO MEDIDO".
- **P1 —** Antecipar a ordem ao bordo em **2 blocos** se a rede do barco atrasar (medido, não chutado).

### Fase 2 — o vão e o "agora" (P0/P1)
- **P0 —** Se o próximo bloco **não estiver no terra** (ponta do ao-vivo), o player **espera** mostrando o
  recado ("o próximo trecho está vindo do barco…") — **nunca** trava calado (RF-07).
- **P0 —** O "agora" continua fechando a linha (D5) e a **fita continua contando** ("N min já chegaram").
- **P1 —** Ao chegar no fim **sem próximo**, o player para na **última imagem** (não volta ao início).
- **P2 —** Pré-buscar também o bloco **anterior** (para o "voltar 1 bloco" ficar instantâneo).

### Fase 3 — o trecho marcado (P1)
- **P1 —** O **intervalo contínuo** (0.36.0, o terra junta num arquivo só) usa **o mesmo player** — sem
  troca de bloco nenhuma, porque é **um arquivo**. O "Baixar trecho" segue igual.
- **P2 —** Quando o trecho marcado ainda está **juntando no terra**, a tela avisa ("juntando: N de M min").

### Fase 4 — a fita (a aparência — o que o material do dono cobre) (P2)
- **P2 —** **Miniaturas (filmstrip)** na faixa — o material `5HATIM5/video-timeline` faz isso; hoje a
  faixa é chapada (B-03 da 0.37.0, declarado fora de escopo).
- **P2 —** **Pan** da régua (arrastar a fita sem sair do dia).
- **P2 —** **Marcadores** de evento por cor (só se o bordo passar a medir evento — hoje só mede "gravado").

## 4. [DÚVIDAS] — preciso da sua marca (as mesmas do `requirements.md`)

| ID | Dúvida | Minha recomendação |
|----|--------|--------------------|
| D-01 | Troca sem recriar: **dois `<video>` (double-buffer)** × **MSE**? | **Double-buffer** (simples; o bloco já é fragmentado e decodifica do prefixo) |
| D-02 | Próximo bloco ainda **não chegou**: **esperar** (com recado) × **pular**? | **Esperar** (pular esconderia o vão — é o que o NVR mostra) |
| D-03 | Pré-busca de **1** bloco × **N** à frente? | **1** (o vizinho); N só com a rede medida |
| D-04 | O material **React** entra × é só **referência**? | **Referência** — o produto é JS puro (sem framework) |
| D-05 | O **trecho marcado** usa o mesmo player? | **Sim** |
| D-06 | O "ainda não está legal" é **só o travar** × também a **aparência da fita**? | **Você decide** — se for a aparência também, a Fase 4 sobe para P1 |

## 5. Triagem do material que você mandou (honesta)

| Material | Serve? | Por quê |
|----------|--------|---------|
| `react-video-timelines-slider` | Referência só | é um **slider de intervalo** (React, sem manutenção); a nossa fita já é isso |
| `5HATIM5/video-timeline` (do `topics/video-timeline`) | **Útil** | **filmstrip + scrub + zoom** num web component — é o que a fita ainda não tem (Fase 4) |
| `AI_CCTV_Intelligence_System` | Não | detecção de evento por IA — fora de escopo |
| `BcKmini/CCTV_Timeline` | Não | detecção YOLO + export — fora de escopo |
| `Tom25/ipcam-timelapse` | Não | timelapse de snapshots — fora de escopo |

**Nenhum dos 5 resolve o travamento** — o defeito é no nosso player (§2). O material vale pela
**filmstrip/zoom** (aparência), não pelo buffer.

## 6. O que este plano NÃO faz

- **Não** mexe no bordo (o defeito é de leitura).
- **Não** traz IA/detecção (os materiais de CCTV com IA não são o pedido).
- **Não** faz o "contínuo de gravação" (arquivo único no bordo) — segue declarado fora (0.37.0, L-03).
- **Não** troca o produto por React — a tela é JS puro.

## 7. Como vai ser provado (o mesmo padrão de sempre)

- **Prova de tela** (Playwright, `channel="chrome"`): a troca de bloco **não recria o `<video>`** e o
  próximo **já está pré-carregado** no `ended` (medido, não presumido).
- **Regressão curada** `tools/regressao-0130.py` — bloco `RODADA 0.38.0`.
- Deploy na VPS + release `v0.38.0` (só se você mandar publicar).
