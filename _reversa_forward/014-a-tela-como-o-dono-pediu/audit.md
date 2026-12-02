# 014 — audit (o veredito, com a medida na mão)

Regra da rodada: **caixa não medida não é marcada**. Escala: 🟢 CONFIRMED · 🟡 INFERRED · 🔴 GAP.

## O que o dono pediu × o que foi medido

| # | pedido (verbatim) | medida | escala |
|---|---|---|---|
| 1 | *"não está com o layout novo, onde estão esses componentes?"* ① seletor de câmera no cabeçalho | a prova mede `#hd-camera-caixa` **visível** na faixa do dia com **uma** câmera e trazendo "Radar de óleo" | 🟢 |
| 2 | ② pausa na BARRA | a prova mede a pausa como **primeiro** filho de `.barra-trecho` e **ausente** do `.chapeu-trecho` | 🟢 |
| 3 | ③ "baixar o trecho (N min)" com rótulo | a prova lê o cabeçalho e exige `baixar o trecho (` — o rótulo não sai vazio | 🟢 |
| 4 | ④ "tela cheia" | a prova exige o texto `tela cheia` no cabeçalho (não só o ⛶) | 🟢 |
| 5 | ⑤ as abas (R-C05 = 3) | 3 abas no ar, "Linha do tempo" inicial — mantidas | 🟢 |
| 6 | *"C-04 o trecho marcado"* | com marcação viva, o `href` do "baixar o trecho" aponta o pedido **da marcação** (`id=ped-11`) e o rótulo mostra os minutos marcados | 🟢 |
| 7 | *"C-01 … tem que ser simples, intuitivo"* | "assistir dali" abre o bloco do ponto marcado **num clique** (`S.tocando.arquivo` = o bloco das 11:00) | 🟢 |
| 8 | *"C-02 some"* | a fita mostra **3** faixas: a do bloco em erro por SPS/PPS **sumiu** (eram 4) | 🟢 |
| 9 | *"C-03 só no que vem do hd"* | o seletor governa `catalogosDoHd()` (a fita e o dia); a lista do ao vivo não muda com ele | 🟢 |
| 10 | *"a tela … agora nem abrindo o player está mais"* | o trecho que chega abre **sozinho em até 6 s**, com ninguém tocando na tela (relógio de 3 s) | 🟢 |
| 11 | o defeito da fita (o print `00:07 → 11:16 (120 min)`) | no zoom de 20m, um arrasto marca **≤ 10 min**, a fita **não** salta para 00:00 e a janela desenhada não muda; a causa (`Number(null) === 0`) está isolada na sonda 019 e presa à prova | 🟢 |
| 12 | o id cru da câmera na lista (M-09) | a lista mostra "Radar de óleo" e **não** contém `cam-device-xyz` | 🟢 |

## Provas

- **Prova da rodada:** `tests/e2e-a-tela-de-gravacoes-como-o-dono-pediu.py` — **VERMELHA** com **13 falhas**
  (commits `00611f7` para a prova + o plano) e **verde com a correção** (10 seções, 22 checagens, rc=0).
  Logs: `scratch/014-vermelho.log`, `scratch/014-verde-3.log`.
- **Causa medida em casa:** `scratch/sonda-019-marcacao-na-fita.py` — no zoom de 24h o arrasto marca
  `07:12 → 07:55` ✔; no de 20m marcava `00:07 → 07:08 (120 min)` e a fita saltava para `00:00` ✗.
- **Regressão inteira:** **90/90 TUDO VERDE** (`scratch/regressao-014b.log`) — a rodada entrou na lista
  curada (`tools/regressao-0130.py`).
- **Prova antiga ajustada:** `tests/e2e-play-do-trecho-e-seletor-sem-digitar.py` exigia o seletor de câmera
  **escondido** com uma câmera só (o contrato da 010). O dono mudou o contrato (componente ① + R-C03): a
  expectativa passou a ser **visível**, com o porquê escrito na prova. rc=0 depois do ajuste
  (`scratch/014-prova-seletor.log`), e verde na regressão `014b`.
- **Conferência visual:** `%LOCALAPPDATA%\Temp\014-a-tela-como-o-dono-pediu.png` (a tela real da prova:
  seletor à vista, 3 abas, cabeçalho com os rótulos, pausa abrindo a barra e a fita marcando 11:00 → 11:04).

## GAP honesto (não fechado nesta rodada)

- 🔴 **A prova de campo é do dono**: a tela dele, no PC dele, diz se "é isso". Nada substitui isso.
- 🔴 **F3-P1** (quando o bordo responde erro, oferecer **o próximo bloco**) não entrou: o motivo aparece na
  hora, mas o cliente ainda escolhe o próximo na fita.
- 🔴 **O app de captura continua congelado** até a ida presencial (build novo + pendrive) — a correção do
  SPS/PPS é lá, e por isso o acervo anterior a 0.32.0 **some** da fita em vez de tocar.
- 🔴 **Não medido**: com o navegador **fechado** no meio de um trecho em voo, o pedido cancela pela regra da
  012 (testado na 012; não re-medido aqui).
