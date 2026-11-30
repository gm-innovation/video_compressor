# Plano — o intervalo contínuo: o cliente pede o período e baixa UM arquivo

**Data:** 30/11/2026 · **Rodada:** 0.36.0 · **Repo:** `lecsor-pipeline-video` (branch `main`)
**Estado:** APROVADO pelo "prossiga" do dono · **Implementado e provado** (falta publicar)

**Reversa (método padrão, ordem do dono 30/11/2026) — este arquivo é o APONTADOR do gate.** A fonte da
verdade é o artefato do pipeline forward:

- Feature: `_reversa_forward/003-intervalo-continuo/`
  - `requirements.md` — a fala do dono, RF-01..RF-08, D-01..D-04 (fechadas)
  - `roadmap.md` — a abordagem e D-01..D-08 (a junção é no terra, pelo canal `hd_pedidos`)
  - `actions.md` — A-01..A-14 (A-14 = publicação, pendente do portão)
  - `audit.md` — a matriz requisito ↔ código ↔ prova

---

## 1. O que o dono pediu (verbatim)

> "no cliente, gravações, **não quero por blocos, preciso que seja contínuo**, e onde estão as gravações
> anteriores? ficou o final de semana inteiro gravando e não posso ver nada"

O "onde estão as anteriores" foi resolvido na `002` (0.35.0, publicada). Este plano é o **"não quero por
blocos"**.

## 2. A medição que sustenta o pedido

| # | Medida | Valor |
|---|--------|-------|
| M1 | Como o intervalo era visto | 1 minuto = 1 pedido (`POST /api/hd/pedir`) = 1 arquivo; 10 minutos = 10 pedidos e 10 arquivos |
| M2 | O que faltava no código | nenhuma função pedia um intervalo nem juntava trechos (`grep` em `ground/api.py`) |
| M3 | O que já existia para reusar | o catálogo com todos os blocos do dia (`002`), a fila `hd_pedidos` e o `hd_dir()` |

## 3. A entrega (o que mudou)

- **Terra** (`ground/api.py`): `_blocos_do_intervalo()` (os blocos do catálogo em `[de, de+minutos)`),
  `_juntar_intervalo()` (`ffmpeg -f concat -c copy` num MP4 só, com cache por chave), `intervalo_do_hd()`
  (pede pelo canal do bordo e só junta com o período completo) e a rota `POST/GET /api/hd/intervalo`.
  Teto `INTERVALO_MAX_MINUTOS = 120`.
- **Bordo:** **nenhuma linha mudou** — ele continua entregando um bloco por pedido.
- **Tela** (`app/app.js` + `index.html` + `fronts/vms.css`): a faixa "Baixar o intervalo contínuo a partir
  de HH:MM" dentro da hora escolhida na fita, com o seletor 5/10/15/30/60 min, o botão e o estado
  ("juntando: N de M minutos…" → "M minuto(s) em UM arquivo — baixar"), atualizado pelo ciclo de 15 s.

## 4. Prova

- `tests/test-intervalo-continuo.py` — 15/15: a fronteira do intervalo não entra; o terra junta 3 blocos
  num MP4 que **abre** (ffprobe: 6,0 s); faltando trecho, o intervalo DIZ; o teto é recusado com o limite.
- `tests/e2e-pagina-unica-de-gravacoes.py` §9 — 5/5 novas: a faixa aparece na hora com bloco, o seletor tem
  as 5 opções, o clique leva o pedido ao bordo (`hd_pedidos`) e a tela conta os minutos, sem erro de JS.
- Regressão `tools/regressao-0130.py` — bloco `RODADA 0.36.0`.

## 5. O que este plano NÃO faz (declarado)

- Não muda a **gravação** do bordo: o bloco de 60 s continua sendo a unidade (o "contínuo" aqui é a leitura).
- Não recupera os 3.998 blocos apagados em 30/11/2026 (não existem mais).
- Não põe miniatura na fita nem lista de um dia antigo sob demanda (herdado, fora de escopo).
