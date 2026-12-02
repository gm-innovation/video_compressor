# 016 — Audit (o que a rodada PROVA e o que continua GAP)

> Rodada **0.49.0** · 02/12/2026 · feature `016-a-tela-fixa-o-clique-na-fita-e-o-baixar`
> Escala: 🟢 CONFIRMED (medido na prova/regressão) · 🟡 INFERRED (lido do código/serviço) · 🔴 GAP (não medido)

## O que foi MEDIDO e está verde

| # | O que | Como foi medido | Escala |
|---|---|---|---|
| 1 | O clique na fita não apaga o trecho marcado | Prova 016 §2: `S.selecao` antes == depois do clique | 🟢 |
| 2 | O clique na fita não troca o trecho por um bloco sem bytes (não "fecha o player") | Prova 016 §2: `S.tocando.arquivo` antes == depois, o palco do trecho no ar e o estado inalterado | 🟢 |
| 3 | A geometria não pula com o clique (a fita no mesmo lugar, ±2 px) | Prova 016 §2: `#hd-linha-do-dia` (topo/base) antes vs depois | 🟢 |
| 4 | A página não rola e a fita inteira cabe na janela de 1366×768 | Prova 016 §1: `scrollHeight <= innerHeight + 1` e `#hd-linha-do-dia.bottom <= innerHeight` | 🟢 |
| 5 | O `href` do "baixar o trecho" NÃO existe enquanto o trecho não chegou em terra | Prova 016 §3 (o caso do print do dono: pedido ainda no bordo) | 🟢 |
| 6 | O "baixar o trecho" parece botão (sem `underline`/azul do navegador) | Prova 016 §3: `text-decoration` computado | 🟢 |
| 7 | Com o trecho em terra, o link existe e o DOWNLOAD entrega o arquivo | Prova 016 §4: `GET /api/hd/baixar?id=…` → 200 + 12 427 bytes + `attachment` | 🟢 |
| 8 | Nenhum erro de JS na tela inteira (o `atualizarPlay` com `PLAYER` null) | Prova 016 §5 + prova 015 §9 | 🟢 |
| 9 | A prova 015 continua valendo com o contrato novo (o bordo manda o trecho antes do link) | Prova 015: TUDO VERDE no código desta rodada | 🟢 |
| 10 | A regressão inteira | `tools/regressao-0130.py`: **92/92** sem falha | 🟢 |
| 11 | O que está no ar é o que foi construído | `digest` do asset (sha256 `b1db4e39…`) == sha256 local do `LECSOR-0.49.0-x64.exe` (171 948 260 B) | 🟢 |
| 12 | A VPS serve o código da rodada | VPS `0.49.0` `active`, `/api/saude` 200 e os **9 marcadores** do código publicado | 🟢 |

## O que NÃO foi medido (GAP assumido)

* 🔴 **O trecho do dono em produção** (o print dele): a bancada reproduz o MECANISMO (o clique, o `href` sem
  arquivo, a barra que fechava) — não o banco real dele no momento do print. A verificação final é o próprio
  dono abrir a tela na 0.49.0 e clicar.
* 🔴 **O arquivo único do trecho marcado** (o intervalo contínuo do lado terra, `POST /api/hd/intervalo`) não
  foi tocado nesta rodada: o que ficou medido é que o botão do cabeçalho não mente mais. O caminho do
  intervalo depende de o bordo mandar os minutos — em bancada com o bordo parado ele continua "juntando".
* 🔴 **O app de captura (bordo)**: congelado por decisão do dono até a ida presencial (build novo + pen drive).
  A correção do `SPS/PPS` e dos 16 pedidos em `erro` na VPS segue pendente de campo.
* 🟡 **O rótulo do botão nos casos de borda** (bloco sem `faixaDoBloco`, trecho fora do dia): lido do código,
  não medido na prova.

## O que a rodada revelou de errado NO PROCESSO (e ficou corrigido)

1. **A prova 015 era refém da hora do dia** — semeava blocos das 09:00 às 14:00 e a janela da fita nasce no
   *agora*: rodando às 15h4x, o arrasto caía num vazio, o "assistir dali" ficava desabilitado e a prova
   acusava o app por um defeito dela. As rodadas "verdes" anteriores só passaram porque rodaram dentro
   daquela faixa. Corrigido: semeia em volta do horário atual. (E fica o alerta: qualquer e2e cujo resultado
   mude com a hora do dia não é prova.)
2. **A prova da 015 medía o link do baixar como se o pedido bastasse** — o contrato novo exige o arquivo em
   terra; a prova agora faz o bordo enviar antes de cobrar o `href`.
3. **Um erro de JS que a suíte não pegava** (o `pause` chegando depois de o player fechar) apareceu quando a
   prova ficou honesta com o console: virou correção no app (`if (!PLAYER) return;`).

## Veredito da rodada

Funcionou 100% no que a rodada se propôs: os três pedidos do dono (tela fixa · clique na fita · baixar o
trecho) estão **medidos** em prova própria, a regressão está inteira verde e a 0.49.0 está no ar com o digest
conferido. O que resta é a **conferência do dono na tela** e os GAPs de campo do bordo.
