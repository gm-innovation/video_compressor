# Auditoria: A linha do tempo vira um DVR/NVR (a FITA CONTÍNUA)

> Feature: `004-linha-do-tempo-dvr-nvr` · Rodada: **0.37.0** · Auditoria em `2026-11-30`
> Método: cada requisito preso a SPEC ↔ CODE ↔ TEST, com a evidência **medida**.
> Escala: 🟢 CONFIRMADO · 🟡 INFERIDO · 🔴 LACUNA

## 0. A prova vermelha (o estado ANTES)

O dono, com a tela aberta: *"essa tela de gravações não é o que buscamos, e o player nem funciona"* e
*"modelo 3, mas a gravação deve ser contínua, mesmo que seja gravado em blocos, na linha do tempo não
deve ter a divisão dos blocos"*. MEDIDO no código da 0.36.0: `#ldd-horas` desenhava **24 quadrados**
(um por hora) e `#ldd-minutos`, **60 quadradinhos** (um por minuto) — uma grade de botões, não um DVR.
A costura dos blocos numa faixa só **não existia** (o defeito fica preso por `tests/test-fita-continua.py`).

## 1. Matriz requisito → código → prova

| Requisito | Código | Prova | Status |
|-----------|--------|-------|--------|
| RF-01 A linha do tempo é UMA fita (um trecho gravado = uma faixa) | `faixasDoDia()` | `test-fita-continua.py` (120 blocos seguidos = **1** faixa) | 🟢 |
| RF-02 Bloco vizinho não vira emenda | `FAIXA_TOLERANCIA_SEGUNDOS = 90` | prova: buraco de **1** bloco **não** abre vão; **2** abrem | 🟢 |
| RF-03 O que não existe fica vazio (nada inventado) | `#ldd-fita .ldd-faixa` só com bloco real | `e2e-dvr-linha-do-tempo.py` § | 🟢 |
| RF-04 O cursor marca o ponto e mostra HH:MM | `blocoDoCursor()`, `hhmm()` | e2e § (o cursor anda com o clique) | 🟢 |
| RF-05 Clicar puxa o trecho do bordo (canal existente) | `desenharLinhaDoDia` → `POST /api/hd/pedir` | `e2e-tela-do-radar-hd-do-cliente.py` §4 (`201`, `ped-…`) | 🟢 |
| RF-06 O trecho marcado vira "assistir dali / baixar (N min)" | `blocoDaSelecao()`, `desenharIntervalo()` | e2e-dvr § (a seleção vira as duas ações) | 🟢 |
| RF-07 O download REUSA o intervalo contínuo da 0.36.0 | `POST /api/hd/intervalo` | `test-intervalo-continuo.py` (0.36.0) + e2e § | 🟢 |
| RF-08 O catálogo é a fonte (o vazio é vazio) | `blocosDoDia` ← `S.catalogo` | e2e § (buraco não pintado) | 🟢 |
| RF-09 A faixa é contínua (blocos não aparecem como emenda) | `faixasDoDia` (costura) | `test-fita-continua.py` prova 1 | 🟢 |
| RN-01 O bordo não muda (bloco de 60 s segue a unidade) | `ground/api.py` **sem diff** | `git diff --stat` = vazio em `ground/` | 🟢 |
| RN-02 Meia-noite = `24:00` (fim não aparece antes do começo) | `hhmm()` (`m >= 1440`) | prova (23:58→24:00 ×2) | 🟢 |
| RN-03 A fita não guarda estado entre chamadas | funções puras sobre `S` | prova "não guarda estado entre chamadas" | 🟢 |
| RN-04 O cliente recebe a tela nova pela VPS | deploy 0.37.0 | `curl /app/app.js` traz `faixasDoDia` ×2; `ldd-horas` = **0** | 🟢 |

## 2. O que NÃO foi provado (lacunas declaradas)

| ID | Lacuna | Motivo |
|----|--------|--------|
| L-01 | A fita com o acervo REAL do bordo (fim de semana inteiro) | a bancada usa blocos sintéticos; no bordo real a prova é o instalador novo rodando no PC de captura |
| L-02 | Miniaturas na faixa | fora de escopo (B-03); a faixa é chapada de propósito |
| L-03 | A "gravação contínua" como ARQUIVO único no bordo | decisão em aberto: o bloco de 60 s continua sendo a unidade; o contínuo desta rodada é a **leitura** (a fita) e o **download** (a junção no terra, 0.36.0) |

## 3. Riscos residuais

| Risco | Mitigação já no código |
|-------|------------------------|
| Zoom muito fechado esconder o trecho | a janela respeita a largura do campo e o trecho aparece quando o zoom cabe nele (e2e § zoom) |
| Arraste sem soltar deixar seleção presa | os handlers de `pointerup`/`pointercancel` fecham o arraste |
| Cursor em `null`/`''` pular o "agora" | guarda `!Number.isFinite(Number(S.cursor))` |
| A costura "colar" buracos grandes | a tolerância é 1,5 bloco: só **2** blocos perdidos abrem vão |

## 4. Fechamento

- Regressão: **69/69** (`tools/regressao-0130.py`, `RODADA 0.37.0`), com a prova nova em duas frentes:
  `tests/test-fita-continua.py` (8/8, a costura medida no Node com as funções REAIS) e
  `tests/e2e-dvr-linha-do-tempo.py` (17/17, a prova de tela da fita, do cursor e do clique).
- Deploy: VPS `VERSION = 0.37.0`, `pipeline-api.service` **active**, `/app/` serve `faixasDoDia`.
- Release: **`v0.37.0`** (id **463849706**, *latest*) — `LECSOR-0.37.0-x64.exe` **171.921.456 B**, sha256
  `40b66068675e7140df39878ee3db970b14c19072c624825071b8a1d7c10d2a19` (digest do ar bate com o local).
- **Veredito: funcionou 100%** para o escopo declarado (a **leitura** contínua). Fica fora, declarado, o
  "contínuo" de **gravação** (arquivo único no bordo) — L-03.
