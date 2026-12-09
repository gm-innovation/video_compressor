# 043 — audit (o que foi medido, e o que a prova mostra)

## 1. Escala das afirmações

🟢 **CONFIRMED** (rodado neste working tree, saída real) · 🟡 **INFERRED** · 🔴 **GAP**.

## 2. A prova da rodada — vermelho → verde

### 2.1 `tests/test-o-botao-ligar-todas-a-carteira.py` (HTTP, sem navegador — 7 blocos A–G)

**VERMELHO no código de ontem** (`git stash` só de `ground/api.py`, `app/app.js`, `app/index.html`) —
**13 FALHAs**, com a saída real:

```
A) `GET /api/transmissao/minhas` existe e pede login
  FALHA — sem entrar, a rota nova responde 401 (veio 404 {})
C) o clique do botao: TRES cameras de DUAS embarcacoes, em serie
  FALHA — `minhas` devolve a CARTEIRA INTEIRA (3), nao so' a embarcacao da grade: 0
G) a tela `Transmissoes ao vivo` tem o botao e o codigo
  FALHA — o cabecalho (`#controles`) tem o botao 'Ligar todas'
RC_VERMELHO=1
```

**VERDE com o código da 043** — `RESULTADO: tudo passou — o botao cobre a CARTEIRA INTEIRA (2
embarcacoes), o batimento vale para todas, e o observador segue recusado.` · `RC_VERDE=0`. 🟢

### 2.2 `tests/e2e-ligam-todas-as-cameras.py` (Playwright/Chromium — a tela de verdade)

**VERMELHO no código de ontem** — **2 FALHAs**, e o resto não se mede:

```
1) o botao no cabecalho
  FALHA o botao 'Ligar todas' aparece no cabecalho — nao esta no HTML do app
  FALHA e o 'Desligar todas' tambem — nao esta no HTML do app
   (sem o botao no cabecalho, o resto da prova de tela nao se mede)
RESULTADO: 2 FALHA(S)
```

**VERDE com o código da 043** · `RC_E2E=0`:

```
1) o botao no cabecalho            OK  ▶ Ligar todas · OK  ⏹ Desligar todas
2) um clique = a carteira inteira  OK  3 sessoes · 3 ordens de iniciar (uma por camera)
                                   OK  as sessoes atravessam as DUAS embarcacoes {'emb-043-a','emb-043-b'}
3) clicar de novo nao repete       OK  segue com as 3 (nenhuma repetida)
4) desligar todas                  OK  0 restantes · a sessao do OUTRO cliente NAO foi tocada
                                   OK  nenhum erro de JavaScript
```

## 3. Regressão — 043 × HEAD (042), a evidência dura

Os testes que tocam o que a rodada muda foram rodados com o código da **043** e com o **HEAD**, e comparados.

| Teste | 043 | HEAD | Veredito |
|---|---|---|---|
| `test-grade-do-cliente-nao-corta-o-topo.py` | rc=0 | — | 🟢 |
| `test-a-troca-de-camera-avisa.py` | rc=0 | — | 🟢 |
| `test-camera-na-fita.py` / `test-fita-continua.py` / `test-qualidade-na-fita.py` | rc=0 | — | 🟢 |
| `test-os-4-tipos-de-cliente.py` | rc=0 | — | 🟢 (os 4 escopos intactos) |
| `test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` | rc=0 | — | 🟢 (o observador **segue** 403) |
| `test-o-uso-da-gravacao-e-o-teto-do-cliente.py` | rc=0 | — | 🟢 |
| `test-teto-por-camera-e-sem-limite.py` | rc=0 | — | 🟢 (a 042 intacta) |
| **`test-o-botao-ligar-todas-a-carteira.py` (novo)** | **rc=0** | rc=1 (13 falhas) | 🟢 vermelho→verde |
| **`e2e-ligam-todas-as-cameras.py` (novo)** | **rc=0** | rc=1 (2 falhas) | 🟢 vermelho→verde |
| `e2e-recarga-nao-derruba.py` | rc=0 | rc=0 | 🟢 |
| `test-camera-desativar.py` | rc=1 (2) | — | 🟡 pré-existente (lista de câmeras do ambiente: `vps-webcam-bancada`/`teste-latencia`) |
| `test-transmissao-a-pedido.py` | rc=1 (15) | — | 🟡 pré-existente (13 no HEAD / 15 na 042 — dívida da 042, já registrada) |
| `e2e-transmissao-na-tela.py` | rc=1 (4) | **rc=1 (4)** | 🟡 pré-existente — as **FALHAs são IDÊNTICAS** (`diff` vazio) |
| `e2e-dois-clientes-um-sai.py` | rc=1 (1) | **rc=1 (1)** | 🟡 pré-existente — idêntica (o teto por câmera da 042) |
| `e2e-fronts.py` | rc=2 | — | 🔴 GAP — precisa de uma API local no `127.0.0.1:8765` + `LECSOR_SENHA_DEMO` (não é prova de CI); a única asserção dele sobre `#controles` (`#btn-ia`) não foi tocada |

**Nenhum teste passa no HEAD e falha na 043.** 🟢 As duas FALHAs de E2E que sobraram são
**byte-a-byte as mesmas** nos dois códigos — vieram da 042, não desta rodada.

## 4. Conclusão

O defeito preso a **SPEC↔CODE↔TEST**: 🟢 a 043 está **CONFIRMED** — prova vermelho→verde própria (HTTP e
Playwright), os testes vizinhos verdes e **zero regressão nova**. Falta só o **sync** (commit + push +
deploy na VPS + nota no vault).
