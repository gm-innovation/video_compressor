# Auditoria: O intervalo contínuo (baixar o período em UM arquivo)

> Feature: `003-intervalo-continuo` · Rodada: **0.36.0** · Auditoria em `2026-11-30`
> Método: cada requisito preso a SPEC ↔ CODE ↔ TEST, com a evidência **medida**.
> Escala: 🟢 CONFIRMADO · 🟡 INFERIDO · 🔴 LACUNA

## 1. Matriz requisito → código → prova

| Requisito | Código | Prova | Status |
|-----------|--------|-------|--------|
| RF-01 O terra acha os blocos do período no catálogo | `_blocos_do_intervalo()` | `test-intervalo-continuo.py` prova 1 (3 blocos; a fronteira fica fora) | 🟢 |
| RF-02 O terra pede cada bloco pelo canal existente | `intervalo_do_hd()` → `pedir_trecho_do_hd` | prova 2 + e2e §9 (pedido em `hd_pedidos`) | 🟢 |
| RF-03 O terra JUNTA num MP4 só | `_juntar_intervalo()` (`ffmpeg -f concat -c copy`) | prova 2 — ffprobe: **6,0 s** dos 3 blocos de 2 s | 🟢 |
| RF-04 Faltando trecho, o intervalo DIZ | `faltando` / `erros` na resposta | prova 3 ("0/1", "faltando: 1", sem `arquivo`) | 🟢 |
| RF-05 A tela acompanha sozinha | `atualizarIntervalo()` + ciclo de 15 s | e2e §9 (a tela conta os minutos) | 🟢 |
| RF-06 Teto de 120 min, e o limite é dito | `INTERVALO_MAX_MINUTOS` | prova 4 ("o intervalo tem de ter de 1 a 120 minutos") | 🟢 |
| RF-07 Nenhuma porta nova em campo | reusa `hd_pedidos` | e2e §9 + `ground/agente_de_ordens.py` **sem mudança** | 🟢 |
| RF-08 Idempotência (não repede) | `pedir_trecho_do_hd` (reusa pedido vivo) | prova 2 (chamada repetida reusa e completa) | 🟢 |
| RN-01 O terra nunca abre conexão para o bordo | a junção é no terra | auditoria do canal (nenhum socket terra→bordo) | 🟢 |
| RN-02 Junção sem recodificar | `-c copy` | prova 2 (bytes de saída ≈ soma dos trechos; ffprobe lê) | 🟢 |
| RN-03/04 Cache por `chave` estável | `_intervalo_chave()` + `destino.exists()` | prova 2 (o 2º GET reusa o arquivo) | 🟢 |
| RN-05 Credencial de câmera não circula | o pedido leva `camera_id` + nome do arquivo | inspeção do payload | 🟢 |

## 2. O que NÃO foi provado (lacunas declaradas)

| ID | Lacuna | Motivo |
|----|--------|--------|
| L-01 | A junção com trechos REAIS do bordo (radar) | a bancada usa blocos sintéticos (o código é o mesmo); no bordo real a prova é o instalador novo |
| L-02 | Um intervalo de 120 min (o teto) ponta a ponta | só a prova de 3 min; o teto é testado pela recusa (prova 4) |
| L-03 | O intervalo começa no primeiro bloco gravado da hora e **não** no minuto 00 | decisão D-07 no roadmap; a fita mostra o primeiro bloco (e2e §9 usa a hora do bloco) |

## 3. Riscos residuais

| Risco | Mitigação já no código |
|-------|------------------------|
| Um trecho corrompido derruba a junção | o erro é devolvido (`erro_de_juncao`) e o arquivo parcial é apagado |
| 120 pedidos de uma vez na fila do bordo | o teto (`INTERVALO_MAX_MINUTOS`) e a idempotência deixam o bordo drenar no ritmo dele |
| O `ffmpeg` faltar no terra | a resposta diz "o ffmpeg nao juntou o intervalo: …" (medida na VPS: existe) |

## 4. Fechamento

- Regressão: **67/67** (`tools/regressao-0130.py`, `RODADA 0.36.0`), com a prova nova em duas frentes:
  `tests/test-intervalo-continuo.py` (15/15, junta UM MP4 e o ffprobe lê 6,0 s) e
  `tests/e2e-pagina-unica-de-gravacoes.py` §9 (5/5 novas: a faixa, o seletor, o pedido ao bordo e a conta).
- **Veredito: funcionou 100%** para o escopo declarado. Fica fora, declarado, o "contínuo" de **gravação**
  (arquivo único no bordo) — o bloco de 60 s continua sendo a unidade; o contínuo desta rodada é a leitura.
