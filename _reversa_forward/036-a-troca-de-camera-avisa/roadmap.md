# Roadmap: a troca de câmera avisa (e "camâra" vira "câmera")

> Feature: `036-a-troca-de-camera-avisa` · Data: `2026-12-09` · Estágio: `plan` → `to-do`
> Requisitos: `requirements.md` (RF-01…RF-05) · Plano: `.hermes/plans/2026-12-09-a-troca-de-camera-avisa.md` (`aprovado`)

## 1. Objetivo

Na tela **Gravações**, a troca de câmera (e o trabalho em andamento em geral) tem de **avisar** e **tirar da
tela** o que era da câmera anterior. E o rótulo do seletor tem de dizer **câmera**.

## 2. Estado atual (o que existe, medido)

- `app/index.html:94` — `<span class="rotulo-hd">camâra</span>`; o seletor `#hd-camera` (feature 010/F4).
- `app/app.js` (0.64.0) — `change` do `#hd-camera` (`:3174`): `S.cameraDoHd = …; S.cursor = null;
  S.selecao = null; desenharTela();` — **sem** fechar `S.tocando`.
- `app/app.js:3182-3187` — a troca de **aba** fecha o trecho (`if (aba !== 'linha' && S.tocando) S.tocando = null`).
- `app/app.js:2160-2174` — `desenharTrecho()` desenha a partir de `S.tocando`; sem trecho, `montarVazio()`.
- `app/app.js:2081-2128` — `pintaEstadoDoTrecho()`, o texto de estado do trecho (é SÓ do trecho).
- Sem nenhum aviso de "trabalhando" para os comandos da tela.

## 3. Decisões (aprovadas pelo dono em 09/12/2026 — "1. sim / 2. sim / 3. sim")

- **D1 — a troca de câmera FECHA o trecho aberto** (mesma regra da troca de aba).
- **D2 — o aviso de trabalho em andamento mora no PALCO DO TRECHO**, com `role="status"` + `aria-live="polite"`.
- **D3 — a 035 vai para `paused-features`** com o D5 (a agulha da fita) em aberto; a 036 fica só com o pedido.

## 4. Entregável (o que muda)

| Onde | O quê |
|------|-------|
| `app/index.html` | o rótulo do seletor: `camâra` → `câmera` |
| `app/app.js` | `mostrarTrabalhando()`/`esconderTrabalhando()`; o `change` do `#hd-camera` fecha o trecho; os controles de DIA e o `hoje` também avisam; o `.estado-trecho` ganha `role="status"` |
| `fronts/vms.css` | `.hd-trabalhando` (o aviso, com sinal de vida) + `prefers-reduced-motion` |
| `tests/test-a-troca-de-camera-avisa.py` | a prova (nova) |
| `tools/regressao-0130.py` | a prova entra na régua |

## 5. Critério de pronto

1. Prova vermelha **antes** do fix (código de 0.64.0) e verde **depois** — saídas coladas no `audit.md`.
2. `test-a-troca-de-camera-avisa.py` TUDO VERDE.
3. `grep -rn "camâra" app/ admin/ fronts/` = **0**.
4. Regressão (`tools/regressao-0130.py`) sem prova nova vermelha.
5. Deploy do `app/` + `fronts/` na VPS (`/opt/pipeline/app/`) e `/app/` respondendo 200.
6. Veredito escrito no `audit.md` e a nota no vault.

## 6. Fora de escopo (declarado)

- A **agulha da fita** (D5 da 035) — segue aberta, não medida.
- O **nome cru** que o seletor mostra quando o bordo publica o id da câmera como `resumo.camera`
  (`cam-device-pnp-…`): é um caso de tela, **não** deste pedido. Registrado como observação para o dono.
- Nada de bordo: esta rodada é só tela (o PC de captura não é tocado).
