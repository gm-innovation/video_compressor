# Audit — a troca de câmera avisa (e "camâra" vira "câmera")

> Feature: `036-a-troca-de-camera-avisa` · Data: `2026-12-09` · Agente: audit
> Auditoria sobre o **delta**. Toda verificação tem comando e saída.

## 1. Prova vermelha (antes da correção)

`python tests/test-a-troca-de-camera-avisa.py` — a corrida inteira, em sequência:

| Árvore | rc | Saída |
|--------|----|-------|
| **Com o fix** | **0** | `TUDO VERDE — a troca de camera avisa` |
| **Código de 0.64.0** (`git stash push -- app/app.js app/index.html`) | **1** | **12 FALHAS** |
| **Com o fix de volta** (`git stash pop`) | **0** | `TUDO VERDE — a troca de camera avisa` |

Saídas gravadas: `scratch/036-verde.txt`, `scratch/036-vermelho.txt`, `scratch/036-verde2.txt`.

As FALHAS do vermelho **são o defeito do dono**, medidas na tela real (Chromium + API local + 2 câmeras):

```
FALHA a palavra 'camâra' nao existe mais no app/index.html
FALHA o rotulo da tela diz 'câmera' (li: 'camâra')
FALHA o trecho aberto FECHOU na troca (na 0.64.0 continuava aberto: bloco-20261209-084000.mp4)
FALHA nenhum <video> carregado sobrou no palco (videos=['bloco-20261209-084000.mp4'])
FALHA o aviso de trabalho em andamento esta' VISIVEL na troca
…
```

A 3ª e a 4ª linha são o "fica aparecendo ainda a primeira na tela" (o `<video>` da câmera anterior no palco);
a 5ª é o "sem nenhum aviso".

## 2. Matriz SPEC ↔ CODE ↔ TEST

| Requisito (`requirements.md`) | Código | Prova | Escala |
|---|---|---|---|
| RF-01 — a troca **fecha** o trecho | `app/app.js` (`change` do `#hd-camera`: `S.tocando = null` antes do `desenharTela()`) | bloco 1 da prova (fechado + `videos=[]`) | 🟢 CONFIRMED |
| RF-02 — aviso de trabalho em andamento | `app/app.js` (`mostrarTrabalhando()`/`esconderTrabalhando()`; chamado na troca de câmera e nos controles de dia) | bloco 2 (visível, nomeando a câmera, `role="status"`) | 🟢 CONFIRMED |
| RF-03 — "câmera", não "camâra" | `app/index.html:94` | bloco 0 (`grep` = 0; o rótulo na tela) | 🟢 CONFIRMED |
| RF-04 — o aviso sai sozinho | `app/app.js` (o `setTimeout` de 1,5 s) | bloco 2 (depois, `oculto: true`) | 🟢 CONFIRMED |
| RF-05 — a troca não vira rede nova | não muda (o catálogo é do cliente) | bloco 3 (nenhum `/api/hd/*` novo além do batimento de 10 s) | 🟢 CONFIRMED |
| RNF acessibilidade | `role="status"` + `aria-live="polite"` no aviso **e** no `.estado-trecho` | bloco 2 (`papel == "status"`) | 🟢 CONFIRMED |
| RN-01 (o trecho pertence à fita) | a mesma regra da troca de aba (`:3184`) | bloco 1 | 🟢 CONFIRMED |

## 3. O que NÃO muda (e a prova de que não mudou)

- O **bordo** não é tocado (a rodada é de tela). Nenhum arquivo de `ground/` no delta.
- O **catálogo** (`/api/hd/catalogo`) e o **pedido de trecho** seguem iguais (bloco 3).
- As abas, a fita, a agulha e o player não mudam de desenho — a prova fecha sem erro de JavaScript.

## 4. Hipóteses alternativas e onde morrem

| Hipótese | Onde morre |
|---|---|
| "é lentidão do servidor" | a troca **não faz requisição** (bloco 3) — o catálogo é do cliente (`catalogosDaCamera`) |
| "o cliente está vendo a câmera errada" | o `seletor` e `S.cameraDoHd` passam para a câmera nova no mesmo quadro (bloco 1) |
| "o `<video>` sai sozinho depois" | o vermelho mostra o `<video>` de A **ainda montado** no palco depois da troca |
| "o aviso atrapalha a leitura" | ele é `role="status"` (o leitor de tela anuncia) e some em 1,5 s |

## 5. Leitura do fluxo (o defeito "repete?")

- `change` do `#hd-camera` → `S.tocando = null` → `desenharTela()` → `desenharTrecho()` → `montarVazio()`
  (o palco vazio instrui) → `mostrarTrabalhando(...)` (o aviso entra por último, depois do redesenho).
- O MESMO defeito existia só nesse ponto: a troca de **aba** já fechava o trecho; a de **dia** já limpava a
  seleção. A varredura dos outros caminhos não achou um segundo ponto sem aviso.
- `mostrarTrabalhando()` reusa o nó `.hd-trabalhando` quando ele já existe — o redesenho de 3 s do trecho
  aberto não deixa o aviso duplicado.

## 6. Veredito

🟢 **CONFIRMED** para RF-01…RF-05 e RN-01 (prova vermelha→verde na tela real + deploy na VPS com `/app/` 200).
🔴 **GAP declarado, fora do escopo**: a **agulha da fita** (D5 da 035, não medida) e o **nome cru** no seletor
quando o bordo publica o id da câmera como `resumo.camera` (`cam-device-pnp-…`).

Delta: `app/app.js`, `app/index.html`, `fronts/vms.css` (produto) + `tests/test-a-troca-de-camera-avisa.py`,
`tools/regressao-0130.py` (régua). **Sem** mudança de dado, rota, contrato ou migração.
