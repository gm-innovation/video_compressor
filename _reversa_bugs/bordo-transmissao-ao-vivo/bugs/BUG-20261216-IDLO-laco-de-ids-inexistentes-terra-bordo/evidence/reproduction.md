# Reproducao - BUG-20261216-IDLO

- **Commit base:** `dfd8f0c` (main, 0.72.0 publicada).
- **Ambiente:** PC de captura do bordo, app 0.72.0, agente de ordens em execucao.
- **Taxa medida (Muse):** 1 mensagem a cada ~4 s, de 11:28 a 12:04 (36 min), para `cam-01`, `cam-02` e
  `cam-device-pnp-usb-vid-0408-pid-403d-mi-00-7-210`.
- **Banco do bordo (contraste):** os IDs existentes sao `cam-device-...-37f` (Cam1), `...-253` (Cam2) e
  `...-f69` (Radar). Nenhum dos tres IDs pedidos existe la.
- **Classificacao:** deterministica (basta um ID inexistente no desejo do terra).
- **`reproduced_in_lab: false`** - a medicao foi a do log do agente no PC de captura, feita pelo Muse
  (relatorio de 16/12/2026).

## Caminho causal (codigo)

1. `ground/agente_de_ordens.py:492` - `if desejo == "ligar" and not fluxo_ligado:` chama `_chamar_local`
   a cada ciclo.
2. `ground/agente_de_ordens.py:502` - no erro, so registra o log e segue. Sem freio para este caso:
   `_deixo_reabrir` (394) e `TETO_REABERTURAS` (384) cobrem a **reabertura** de um fluxo que existia.
3. Nenhum ponto distingue "nao encontrada" (divergencia de cadastro) de falha transitoria de abertura.
