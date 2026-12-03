# Plano — a agulha no trecho e o marcador do "agora" (feature 020 / rodada 0.53.0)

Pipeline Reversa: `requirements` → `clarify` → **este plano** → `to-do` → `coding` → `audit` → `sync`.
Requisitos medidos: `_reversa_forward/020-a-agulha-no-trecho-e-o-marcador-do-agora/requirements.md`
(sonda 025 para o marcador; leitura do código para o player).

## O que o dono pediu (verbatim)

> *"quando eu seleciono um trecho, a agulha precisa ir para esse trecho e ficar mostrando só esse trecho no
> player"*

> *"como o marcador amarelo mostra o momento atual se não está em sincronia com o horário do computador e está
> 1 minuto antes do final da gravação?"*

## As causas (medidas — não supostas)

1. **O marcador do "agora" congela e nasce no minuto cheio.** A sonda 025 mediu, na tela real: o `#ldd-agora`
   ficou em **814,01** enquanto o relógio andou **0,70 min** em 45 s (o marcador andou **0,00 min**); a
   defasagem foi de **0,42 → 1,17 min**. O `S.agoraMin` = `getHours()*60 + getMinutes()` (**sem os segundos**)
   e só é lido dentro do `desenharLinhaDoDia()` — que só roda quando a **tela é redesenhada**. Como o acervo
   termina no bloco do minuto corrente, o marcador aparece **1 min antes do fim da gravação** (o que o dono
   viu).
2. **O player vaza além do trecho.** O `aoTerminarSlot()` (app.js l. 1799) chama
   `proximoBlocoDe(S.tocando.arquivo)` **sem consultar a `S.selecao`** — acabando o bloco, ele segue para o
   próximo do catálogo, dentro ou fora do trecho. O mesmo vale para a pré-busca e a ordem do próximo bloco
   (l. 1993–1994).
3. **A agulha no trecho.** Hoje só o **arraste** faz `S.cursor = S.selecao.de`; o player que já está aberto
   **não** é levado ao trecho, e a fita pode ficar com a janela longe dele.

## Fase 1 — o marcador do "agora" anda no relógio (P0)
- **P0** `agoraMin` passa a ter os **segundos** (`getHours()*60 + getMinutes() + getSeconds()/60`).
- **P0** O `#ldd-agora` ganha um **tique** (o mesmo caminho leve da agulha do vídeo): um `setInterval` de
  **1 s** que só roda na tela de Gravações e só **move** o marcador (o `left` em %), sem redesenhar a fita.
- **P0** O `agoraMin` é recalculado a cada tique (não só no redesenho), preservando o "só no dia de hoje" e o
  "oculto fora da janela".
- **P0** Nada muda no resto da fita (a agulha, a faixa, a seleção) — a rede de caracterização da 019 fica.

## Fase 2 — a agulha vai para o trecho (P0)
- **P0** Ao marcar (fim do arraste), a agulha vai para o **começo do trecho** e a **janela** passa a mostrar o
  trecho marcado (o mesmo `janelaDaFita`/recentralizar da agulha do vídeo).
- **P0** O player aberto é levado ao **bloco do `de`** (o `tocarTrecho` no bloco que cobre o começo do
  trecho), para o "mostrar só esse trecho" começar já no ponto marcado.

## Fase 3 — o player mostra SÓ o trecho (P0)
- **P0** No **fim do trecho** (o `aoTerminarSlot` chegando ao último bloco do `ate`), o player **volta ao
  bloco do `de` e repete o trecho** — em vez de vazar para o próximo do acervo.
- **P0** A **pré-busca e a ordem do próximo** (l. 1993–1994, 2014–2024) respeitam o mesmo teto: não se pede ao
  bordo (nem se pré-busca) um bloco fora do trecho.
- **P0** **Sem marcação**, o comportamento de hoje continua (tocar o acervo em sequência).
- **P0 (D-1) — DECIDIDO pelo dono (03/12/2026): NO FIM DO TRECHO, REPETE O TRECHO.** O player volta ao `de` e
  repete, em ciclo, enquanto o trecho estiver marcado.

## Fase 4 — a prova (P0)
- **P0** `tests/e2e-a-agulha-no-trecho-e-o-marcador-do-agora.py`: mede na tela real (API + Chromium, blocos
  semeados **em volta do agora**) que (a) o marcador **anda** (o `left` muda em ~10 s e a defasagem fica
  ≤ 1 s), (b) a agulha fica no **começo do trecho** depois do arraste e (c) o player **repete o trecho**
  (chegando ao `ate`, o `S.tocando` volta ao `de` e não avança para além do `ate`).
- **P0** Vermelha contra a 0.52.0 (`git stash` de `app/`+`fronts/`), verde depois; entra em
  `tools/regressao-0130.py` (95 → **96**).

## Fase 5 — a publicação (P0)
- **P0** Bump 0.52.0 → **0.53.0**; deploy na VPS; build do exe; `bash tools/publicar-releases.sh`
  (release `v0.53.0`, sha256 local == digest); audit + sync + nota no vault.

## O que NÃO muda (rede de caracterização)
- O app de captura (congelado) e o protocolo de blocos de 60 s.
- A agulha e o recorte da fita da 0.52.0 (019): o clique e o arraste no segundo, a fita firme.
- A agulha que acompanha o vídeo (007), a janela congelada do arraste (015) e a banda/"ninguém acompanhando"
  do HD (018).
