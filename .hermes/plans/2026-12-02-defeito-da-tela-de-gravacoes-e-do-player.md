# Defeito da tela de Gravações — o dono diz "continua da mesma forma e nem abrindo o player está mais"

- **Data:** 02/12/2026 (11:33, UTC-03:00)
- **Rodada:** 0.46.0 publicada (feature 013, `origin/main` = `a17c7a3`)
- **Reportado por:** dono, com print `image_69f606.png`
- **Regra do dono:** `requirements → clarify → plan → to-do` fecham **antes** da primeira linha de código (02/12/2026).
  Este arquivo é o **plan**; nada é codado antes do "aprovado".

---

## 1. O QUE FOI MEDIDO (nada aqui é suposição)

Sondas descartáveis (ficam no repo, não são prova): `scratch/sonda-014-player-nao-abre.py` (bancada local),
`scratch/sonda-015-vps-cliente.py`, `scratch/sonda-016-player-espera.py` e `scratch/sonda-017-marcar-na-fita.py`
(**na VPS de produção 0.46.0, entrando como o cliente da bancada** — senha lida de `ground/.env.local`, nunca impressa).

| # | Medida | Resultado |
|---|---|---|
| M-01 | O front servido pela VPS é o da 013? | **Sim.** `app.js` 148 616 B com os marcadores novos (`prazo-abas`, `cartao-gravacao`, `barra-trecho`), `Cache-Control: no-store` (não é cache velho do navegador) |
| M-02 | O print do dono é o front novo? | **Sim.** O print dele tem as **3 abas** (Linha do tempo · Gravado do HD · Gravado ao Vivo) e a nota "os trechos ficam no terra 7 dias ou até o download" |
| M-03 | O player abre? | **Abre.** `#hd-trecho` visível, 1188×535, com cabeçalho (⏸ · baixar · ⛶ · ←) e a barra (−10 s · fita · +10 s · tempo · volume) |
| M-04 | O player toca um trecho que já está em terra? | **Toca.** clicando num bloco da fita: `<video src="/api/hd/tocar?id=…&q=11247208">`, e em **6 s** `readyState=4`, duração 60 s, `currentTime` correndo — **sem um único erro de javascript** |
| M-05 | E quando o trecho ainda não chegou? | A tela diz *"o bordo está enviando este trecho — o vídeo abre assim que os primeiros bytes chegarem"* e **só reconsulta a cada 15 s** (`app.js:2704`), sem progresso. O bloco pedido chegou ~1 min depois; o vídeo abriu no relógio seguinte |
| M-06 | Blocos antigos abrem? | **Não.** O bordo responde erro: *"o bloco foi gravado sem SPS/PPS (versão anterior a 0.32.0): o player não abre"* — **16 pedidos em erro** na VPS (30/11 e parte de 01/12) |
| M-07 | **Arrastar na fita marca o quê?** | **O acervo inteiro.** arrasto de 30 %→33 % (≈3 min na janela de 20 min) gravou `S.selecao = {7, 681}` = **00:07 → 11:21 (674 min)** — e o rótulo esconde o tamanho: *"(120 min)"* (o teto, `app.js:1121`). **É byte a byte o que o print do dono mostra: "00:07 → 11:16 (120 min)"** |
| M-08 | "assistir dali" toca o trecho marcado? | **Não.** pede **um bloco só** (o do início da marcação) e cai no estado do M-05 |
| M-09 | A lista "Gravado do HD" mostra a câmera? | Mostra o **id cru**: `cam-device-pnp-usb-vid-345f-pid-2131-mi-00-6-f69` em vez de "Radar de Óleo" |

**Leitura:** a tela **mudou** (M-02) e o player **funciona** (M-04). O que o dono bateu é o resto:
a fita marcando o acervo inteiro (M-07 — o print dele é exatamente isso) e, ao pedir um trecho que o bordo
não tem/não consegue mandar, um player que parece morto (M-05, M-06).

## 1.1 ONDE ESTÃO OS 6 COMPONENTES QUE ELE CIRCULOU (medido com um trecho aberto, VPS 0.46, 1366×768)

Ele mandou 5 recortes do **mockup congelado** com os números dos 6 pedidos dele. Medido componente por componente:

| # | Componente (no mockup) | No ar agora (0.46.0) | Veredito |
|---|---|---|---|
| 1 | seletor de câmera **"Radar de óleo ▾" no cabeçalho**, entre "hoje" e as abas | existe, mas **`visivel: false`** (`#hd-camera-caixa` com `hidden`) | **falta** (P0) |
| 2 | **pausa na barra de reprodução** (primeiro botão, azul) | a pausa está **no cabeçalho do player** (`app.js:1542`), a barra tem só −10 s / +10 s / tempo / volume (`app.js:1565`) | **mudou de lugar** (P0) |
| 3 | **"baixar o trecho (11 min)"** no cabeçalho do player | está no cabeçalho ✔ (`app.js:1771`) mas **abriu VAZIO** (pílula sem texto) no print | **quebrado** (P0) |
| 4 | **"tela cheia"** com rótulo, no cabeçalho | o botão existe, mas **saiu só o símbolo ⛶** (sem o rótulo) | **meio** (P1) |
| 5 | **2 abas**: "Gravado do HD" (ativa) · "Gravado ao Vivo" | **3 abas**: "Linha do tempo" (ativa) · "Gravado do HD" · "Gravado ao Vivo" | **divergência de desenho** (decisão) |
| 6 | **"sair"** no alto à direita | ✔ presente | ok |
| — | **cartão "Linha do tempo" com a fita ABAIXO do player** | ✔ exatamente assim (abas y=115 → player y=160-566/726 → fita y=583) | **ok** |
| — | a nota "os trechos ficam no terra 7 dias ou até o download" | ✔ presente | ok |

Comparação lado a lado: `%LOCALAPPDATA%\Temp\comparacao-mockup-x-app.png` (mockup em cima, o que está no ar embaixo).

## 2. FASES (P0 = sem isso a tela não serve; P1 = incômodo)

### Fase 1 — a tela igual ao mockup (P0)
- **F1-P0** o **seletor de câmera volta ao cabeçalho**, visível, entre o "hoje" e as abas (hoje está escondido).
- **F1-P0** a **pausa volta para a barra de reprodução** (primeiro botão da barra, como no mockup) e sai do cabeçalho.
- **F1-P0** o **"baixar o trecho (N min)" aparece com o rótulo desde o primeiro desenho** (hoje abriu vazio).
- **F1-P1** o **"tela cheia" com o rótulo**, não só o ⛶.
- **F1-P0** as **abas** conforme a decisão C-05.

### Fase 2 — a fita (P0)
- **F2-P0** arrastar na fita marca **só o que foi arrastado** (hoje vira o acervo inteiro — M-07).
- **F2-P0** o rótulo não esconde o tamanho real: *"00:07 → 11:21 (674 min — vamos mandar no máximo 120)"* em vez de *"(120 min)"*.
- **F2-P1** o trecho que **não pode** ser assistido (M-06) já vem marcado na fita como *"não dá para assistir"*.

### Fase 3 — o player enquanto espera (P0)
- **F3-P0** progresso real (*"chegaram 4,2 de 10,7 MB"*) em vez de texto solto.
- **F3-P0** enquanto há trecho esperando, reconsultar a cada **3 s** (hoje 15 s — M-05).
- **F3-P1** quando o bordo responde erro, mostra o motivo na hora e oferece o próximo bloco.

### Fase 4 — os nomes (P1)
- **F4-P1** a câmera nas listas usa o rótulo do catálogo ("Radar de Óleo"), não o id do dispositivo (M-09).

### Fase 5 — prova (P0)
- **F5-P0** prova nova (vermelha primeiro) cobrindo F1…F4 + regressão inteira verde antes do push.
- **F5-P0** o dono abre na bancada dele e diz se **toca**, se a **fita marca o que ele arrastou** e se o **layout está igual ao mockup**.

## 3. RESPOSTAS DO DONO (02/12/2026, 11:4x)

- **R-C05 = 3 ABAS** (Linha do tempo · Gravado do HD · Gravado ao Vivo) — como está no ar.
- **R-C01** = *"tem que ser simples, intuitivo, o usuário não deve precisar de um curso"* → "assistir dali" toca **do ponto marcado** (o primeiro bloco), sem pedir trecho inteiro e sem passo extra.
- **R-C02** = o trecho que não pode ser assistido **SOME** da fita.
- **R-C03** = o seletor de câmera no cabeçalho vale **só para o que vem do HD**.
- **R-C04** = "baixar o trecho" baixa **o trecho marcado na fita**.

### Efeito nas fases
- **F1**: o seletor de câmera vai ao cabeçalho visível **apenas quando o HD está em jogo** (R-C03); as **3 abas ficam** (R-C05); a pausa volta para a barra; o "baixar o trecho" baixa **o marcado** (R-C04) e o rótulo nunca sai vazio.
- **F2**: a fita marca só o arrastado; o trecho que não abre **some** da fita (R-C02).
- **F2/F3**: "assistir dali" = toca do ponto apontado, direto (R-C01).

## 4. A CAUSA MEDIDA DA FITA (sonda 019, 02/12/2026) — o defeito é de CÓDIGO, não de desenho

`scratch/sonda-019-marcacao-na-fita.py` reproduz o print do dono **em casa**, sem depender da VPS:

| zoom | o que o arrasto de 3 % marca | o que a fita faz |
|---|---|---|
| **24h** | `07:12 → 07:55` (43 min) ✔ correto | fica na janela do dia ✔ |
| **20m** | `00:07 → 07:08` **com rótulo `(120 min)`** ✗ (o print `image_69f606.png`) | **salta para `00:00`** ✗ |

**Causa:** em `ligarTrilha`, o `pointerdown` faz `S.arrastando = true` **antes** de `S.janelaIni = janelaDaFita()` (linhas 1377-1378), e `janelaDaFita()` trata o `S.janelaIni` **nulo** como janela inteira porque `Number(null) === 0` **passa** no teste `Number.isFinite(0)`. Ou seja: fora do zoom de 24h o índice do arrasto passa a ser **relativo a 00:00**, a fita **salta para o começo do dia** e a marcação corre até a posição do dedo — o acervo inteiro de `00:07` até o fim. É exatamente o `00:07 → 11:16 (120 min)` do print dele.

**Conserto (F2-P0):** `janelaDaFita()` só aceita uma janela **desenhada** (número finito e diferente de `null`), e o `pointerdown` **congela a janela vigente num número** antes de ligar o `S.arrastando`.

## 5. FORA DE ESCOPO
- Re-encodar blocos antigos sem SPS/PPS (o dono já decidiu: acervo antigo não muda).
- Miniatura na fita (B-03, já fora de escopo desde a 010).
