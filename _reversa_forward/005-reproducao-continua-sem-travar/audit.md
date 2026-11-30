# Auditoria — 005: reprodução contínua sem travar (0.38.0)

> Feature: `005-reproducao-continua-sem-travar` · Rodada: **0.38.0** · Data: 30/11/2026
> Método: Reversa. Cada requisito é preso a **SPEC ↔ CÓDIGO ↔ TESTE**. Escala:
> 🟢 CONFIRMED (há linha de código e prova de tela) · 🟡 INFERRED (lido no código, sem prova própria) ·
> 🔴 GAP (sem cobertura).

## 1. Defeito e causa (medidos antes da correção)

O dono, com o acervo real do fim de semana: *"quando passa para o outro bloco a imagem para pra carregar,
o buffer tem que acontecer enquanto o bloco anterior está sendo transmitido"*.

| # | Medido no código ANTES | Consequência |
|---|------------------------|--------------|
| 1 | `desenharTrecho()` fazia `limpar(cx)` + `createElement('video')` a cada troca | o `<video>` era jogado fora e recomeçava do zero |
| 2 | o `<video>` novo não tinha `preload` | o navegador só buscava o próximo **no instante da troca** |
| 3 | o `ended` recriava o player | a busca do próximo começava **depois** do atual — a pausa "para carregar" |
| 4 | `pedirTrechoDoHd` só corria quando o bloco virava corrente | o bordo era avisado **no fim** do bloco atual |

## 2. Matriz requisito → código → prova

| ID | Requisito | Código (0.38.0) | Prova | Estado |
|----|-----------|-----------------|-------|--------|
| RF-01 | O próximo bloco é pedido ao bordo no **início** do atual | `desenharTrecho` → `pedirSeFalta(proximo)` | `e2e-reproducao-…` §2 | 🟢 |
| RF-02 | O próximo é **pré-carregado** enquanto o atual toca | `preBuscar` (blob) + `usarSlot(livre, proximo, false)` | `e2e-reproducao-…` §2 | 🟢 |
| RF-03 | A troca **não recria** o `<video>` | `montarPlayer` (dois `<video>`) + `usarSlot` (classe `na-tela`) | `e2e-reproducao-…` §1/§3, `e2e-play-…` §6 | 🟢 |
| RF-04 | O NVR continua **emendando** (D5) | `aoTerminarSlot` → `proximoBlocoDe` | `e2e-reproducao-…` §3 | 🟢 |
| RF-05 | A tela diz o **estado** (chegando/pronto) | `pintaEstadoDoTrecho` | `e2e-play-…` §7, `e2e-tela-do-radar-…` | 🟢 |
| RF-06 | Vale para clique na fita / próximo / trecho marcado | `tocarTrecho` + `aoTerminarSlot` + `clicar_no_minuto` | `e2e-reproducao-…`, `e2e-play-…` §4/§7 | 🟢 |
| RF-07 | Próximo fora do terra: **esperar com recado** (D-02) | `aoTerminarSlot` cai em `desenharTrecho`; `pintaEstadoDoTrecho` escreve "pedindo…/chegando…" | `e2e-play-…` §7 | 🟢 |
| RF-08 | Nada de SPS/PPS novo no bordo (leitura) | `ground/api.py` **não** mudou | deploy não toca `ground/` | 🟢 |
| RN-01 | Cliente é **JS puro** (sem framework) | sem dependência nova | — | 🟢 |
| RN-02 | O **bordo NÃO muda** | `workspace` do bordo intocado | `deploy-0380.sh` só manda `app/`, `fronts/`, `VERSION` | 🟢 |
| RN-03 | A prova mede a **troca sem recriar o `<video>`** | — | `e2e-reproducao-…` §1/§3 (conta 2 nós e confere que continuam conectados) | 🟢 |

## 3. Provas (números reais)

- `tests/e2e-reproducao-continua-sem-travar.py` (**novo**) — os dois `<video>` (2 nós, 1 `na-tela`), o
  próximo **já baixado inteiro** (blob) no oculto enquanto o atual toca, e a **emenda por visibilidade**
  (mesmo par de elementos, `data-arquivo` do emendado = o do meio, `src` = blob). **PASSOU**.
- `tests/e2e-play-do-trecho-e-seletor-sem-digitar.py` — §4/§6/§7 agora olham `.video-trecho.na-tela`;
  §6 exige **DOIS `<video>`** e nenhum recriado. **PASSOU**.
- `tests/e2e-tela-do-radar-hd-do-cliente.py` — §3 lê o `<video>` **ativo** (`data-pedido`). **PASSOU**.
- `tests/e2e-pagina-unica-de-gravacoes.py` — **PASSOU**.
- **Regressão completa: `70/70`, EXIT=0** (`reg0380.txt`).

## 4. Lacunas (declaradas, honestas)

| ID | Lacuna | Estado |
|----|--------|--------|
| L-01 | **Contínuo de GRAVAÇÃO** (arquivo único no bordo) — herdado da 004 | 🔴 fora de escopo, sem desenho |
| L-02 | **Miniaturas/filmstrip na fita** (B-03) — aparência, não o travar | 🔴 fora de escopo (o material do dono cobre) |
| L-03 | A pré-busca é de **1 bloco** (D-03); N blocos não foi medido | 🟡 INFERRED |
| L-04 | Prova de **campo** com o acervo real do bordo (a bancada usa blocos sintéticos) | 🟡 pendente no PC de captura |

## 5. Publicação

- **Release `v0.38.0` id 463901720** (*latest*) — `LECSOR-0.38.0-x64.exe` **171.923.192 B** sha256
  **`21989bc5750c7e9a76cfd2b8cff339a8402e650befb1a8fa4e0f759ef4dd2d39`**.
- **VPS** `VERSION = 0.38.0`, `pipeline-api.service` active; `/app/app.js` serve `preBuscar` e
  `/fronts/vms.css` serve `duplo-video`.
- Commits: `ebcb54e` (código + provas + Reversa) → `44fd8d7` (bump + sync).

## 6. Veredito

A correção é de **leitura** (o bordo não muda) e a causa medida (recriação do `<video>` + pedido tardio do
próximo) está **presa à prova**: a emenda de bloco passa a ser troca de visibilidade, com o próximo bloco
já baixado inteiro antes de precisar. **Sem ressalva técnica**; resta a prova de campo (L-04).
