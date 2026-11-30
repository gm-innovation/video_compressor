# Requirements — 005: a reprodução não pode parar para carregar no fim de cada bloco

> Feature: `005-reproducao-continua-sem-travar` · Rodada proposta: **0.38.0** · Data: 30/11/2026
> Método: Reversa — requirements → clarify → plan → to-do → coding → audit → sync.
> Estado: **ESPERANDO "APROVADO"** (nada é implementado antes disso).

## 1. O pedido (verbatim)

> *"ainda não está legar, inclusive o maior problema é que quando passa para o outro bloco a imagem para
> pra carregar, o buffer tem que acontecer enquanto o bloco anterior está sendo transmitido. vou te
> fornecer alguns materiais que talvez você possa utilizar:"*
> `react-video-timelines-slider` · `topics/video-timeline` · `AI_CCTV_Intelligence_System` ·
> `CCTV_Timeline` · `ipcam-timelapse`

## 2. O defeito — medido no código (não é opinião)

O player do cliente é `desenharTrecho()` em `app/app.js` (linha ~1301). O que ele faz HOJE:

| # | Medido no código | Consequência |
|---|------------------|--------------|
| 1 | A cada mudança de `S.tocando`, ele faz `limpar(cx)` e **cria um `<video>` NOVO** (`document.createElement('video')`, linha ~1341) | o `<video>` anterior é **jogado fora** e o elemento novo começa **do zero** |
| 2 | O `<video>` novo recebe `v.src = '/api/hd/tocar?id=…'` e **não tem `preload`** (linha ~1342-1343) | o navegador só começa a **buscar o próximo bloco no instante da troca** |
| 3 | O `ended` (linha ~1346) chama `tocarTrecho(proximo)` → `desenharTrecho()` → **recria** o `<video>` | a busca do próximo bloco acontece **depois** que o atual acabou — **é a pausa "para carregar"** |
| 4 | O pedido ao bordo (`pedirTrechoDoHd`) só é feito quando o bloco **vira o corrente** (linha ~1381) | o bordo só é avisado da próxima ordem **no fim** do bloco atual |

Traduzido: **o buffer do próximo bloco começa tarde** (no fim do atual) e a troca **destrói** o player.
O pedido do dono é o oposto: *"o buffer tem que acontecer enquanto o bloco anterior está sendo
transmitido"*.

## 3. Requisitos funcionais

| ID | Requisito |
|----|-----------|
| RF-01 | O bloco seguinte da esteira é **PEDIDO ao bordo no INÍCIO do bloco atual** (não no fim). |
| RF-02 | O bloco seguinte é **PRÉ-CARREGADO** (buffer) **enquanto o atual toca**. |
| RF-03 | A troca de bloco **NÃO recria** o `<video>` (sem piscar, sem parar para carregar). |
| RF-04 | O NVR continua **emendando** (D5: bloco → bloco, e o "agora" fecha a linha). |
| RF-05 | A tela continua dizendo o **estado** (chegando / pronto) e o "agora". |
| RF-06 | Vale para **clique na fita**, **próximo automático** e **trecho marcado**. |
| RF-07 | Se o próximo bloco **NÃO estiver no terra** (ponta do ao-vivo), o player **espera** o trecho e diz — nunca trava calado (D‑02). |
| RF-08 | Nada de **sps/pps / moov** novo no bordo: é correção de **leitura** (o terra já junta blocos, 0.36.0). |

## 4. Requisitos não-funcionais

| ID | Requisito |
|----|-----------|
| RN-01 | A tela do cliente é **JS puro** (sem framework) — o material do dono (React) **não vira dependência**. |
| RN-02 | O bordo (PC de captura, Windows) **NÃO muda** nesta rodada se o defeito for só de leitura. |
| RN-03 | A prova de tela mede a **troc A sem recriar o `<video>`** — não basta "não deu erro". |

## 5. [DÚVIDAS] abertas (o dono marca)

| ID | Dúvida | Recomendação |
|----|--------|--------------|
| D-01 | A troca sem recriar: **dois `<video>` (double-buffer)** ou **MSE** (um só, `SourceBuffer`)? | **Double-buffer** — simples, sem depender de codec/MSE, e o bloco fragmentado já decodifica do prefixo |
| D-02 | Quando o próximo bloco ainda **não chegou do bordo**: **esperar** (com recado) ou **pular** o vão? | **Esperar** com o recado "o próximo trecho está vindo do barco" — pular esconderia o vão |
| D-03 | A pré-busca é de **1 bloco** à frente ou de **N**? | **1** (o vizinho); o resto é ganho de banda sem prova |
| D-04 | O material do dono (React) **entra** ou serve só de **referência**? | **Referência** — o produto é JS puro (`RN-01`); o útil deles é a **filmstrip/zoom** e o slider de intervalo |
| D-05 | Vale também para o **trecho marcado** (o intervalo contínuo juntado no terra)? | **Sim** — mesmo player |
| D-06 | O "ainda não está legal" inclui a **aparência da fita** ou só o **travar**? | Ver §7 — precisa do dono |

## 6. Fora de escopo (declarado)

- **Contínuo de GRAVAÇÃO** (arquivo único no bordo) — segue sem desenho (herdado da 0.37.0, L-03).
- **IA / detecção de evento** (os materiais `AI_CCTV_Intelligence_System` e `CCTV_Timeline` fazem isso):
  **não é** o pedido — o produto não detecta conteúdo.
- **Timelapse por snapshots** (`ipcam-timelapse`): não é o caso (nós temos o vídeo gravado).

## 7. O que o material do dono diz (triagem honesta)

| Material | Serve? | Por quê |
|----------|--------|---------|
| `prakhars144/react-video-timelines-slider` | **Referência só** | é um **slider de intervalo** (React, sem manutenção); a nossa fita já é isso |
| `topics/video-timeline` → `5HATIM5/video-timeline` | **Referência útil** | **filmstrip (miniaturas) + scrub + zoom** num web component p/ qualquer `<video>` — é o que a fita ainda não tem (miniaturas, B-03 da 0.37.0) |
| `RonitARK/AI_CCTV_Intelligence_System` | **Não** | detecção de evento por IA — fora de escopo |
| `BcKmini/CCTV_Timeline` | **Não** | detecção YOLO + export — fora de escopo |
| `Tom25/ipcam-timelapse` | **Não** | timelapse de snapshots — fora de escopo |

**Nenhum dos 5 resolve o travamento** (o defeito está no NOSSO player, §2). O material vale pela
**filmstrip/zoom** (aparência) — não pelo buffer.
