# 068 — T001/T002/T003: o que foi MEDIDO e o que o plano teve de corrigir

**Data:** 17/12/2026 · **Base:** `HEAD` = `a25f5b8` (main, sem as mudanças desta rodada) · **Branch:** `main`
**Comando da prova:** `uv run --with pytest --python 3.14 pytest -q _reversa_forward/068-o-monitoramento-em-tempo-real/test-068-monitoramento.py`

---

## 1. T001 — o estado vivo, medido em `arquivo:linha`

| # | O que foi medido | Onde | Número |
|---|---|---|---|
| M1 | Cadência do retrato do bordo | `ground/agente_de_ordens.py:986-992` (`intervalo_da_saude`) | **60 s** (env `LECSOR_ESPERA_DA_SAUDE`, piso 10 s) |
| M2 | Relógio que relê o painel | `admin/admin.js:103` (`A.timer`) | **15 s** |
| M3 | Relógio do painel de saúde de CADA embarcação | `admin/admin.js:109` (`A.timerSaude`) | **60 s** |
| M4 | O que a tela DIZ que o relógio é | `admin/admin.js:3244` | dizia **"auto-refresh 5 s"** — **texto errado** (era 15 s) |
| M5 | Classificação do estado | `ground/api.py:2851` (`classificar_saude`) | por sinal, o pior manda |
| M6 | Limiar de "sem reportar" | `ground/api.py:2819-2825` (`mudo_s`) | **180 s** atenção / **600 s** problema |
| M7 | Faixas do diagnóstico da tela | `admin/admin.js:3323-3325` | 180 s / 600 s (espelha o M6) |
| M8 | **Anti-pisca JÁ EXISTE** | `ground/api.py:2342` (`JANELA_ALERTA_S = 300.0`) + `_sinais_com_janela` (`:2345-2391`) + `_saude_resumida` (`:2414-2417`) | o estado é o PIOR sinal dos últimos **300 s** |
| M9 | **A idade por embarcação também JÁ EXISTE** | `admin/admin.js:2926` (`dashQuando(e.em)` no cartão) e `:3817-3818` (`idadeDoRetrato(s.em)` no painel) | "há X s" por embarcação |
| M10 | A idade da embarcação **congelava** | `admin/admin.js:3393` — a assinatura do `_bloco` tinha `[id, estado, cpu, mem, no_ar, câmeras, gravando, versão]` e **não** o carimbo `e.em` | com número repetido, o bloco não redesenhava |
| M11 | Custo de banco com a cadência nova | `ground/api.py:2355` (`LIMIT 30`) + retenção de 30 dias | 6× mais linhas em `saude_bordo` (1440 → 8640/dia/embarcação) |

## 2. T002 — as correções que a medição impôs ao plano

O plano foi escrito antes de medir. A medição mudou três coisas — e a regra é esta: **achado que muda escopo
volta para o plano** (não se "segue o plano" contra a medição).

| Item do plano | O que a medição disse | Decisão |
|---|---|---|
| **T009** (dwell de 30 s na classificação) | **Já existe anti-pisca e é mais forte**: a janela de **300 s** com o pior-sinal (M8) | **T009 CANCELADO** — implementar dwell de 30 s seria duplicar (e enfraquecer) o que existe. O que entra é a **prova** de que a janela continua de pé com a cadência nova (`test_janela_anti_pisca_continua_de_pe`) |
| **T011** (criar idade por bloco/embarcação) | **Já existe** (M9): cartão e painel já escrevem "há X s" do retrato daquela embarcação | **T011 REDEFINIDO** — o defeito real é outro: a assinatura do bloco não carregava o carimbo, então a idade **congelava** (M10). Vira: "a idade entra na assinatura do bloco" (`_baldeDaIdade`) |
| **§6 números** | A cadência de 10 s **sem mexer no limiar de silêncio** deixaria o painel verde com o bordo calado 3 min (M6) | **NÚMERO NOVO:** `mudo_s` 180/600 → **60 s / 180 s** (6 e 18 retratos perdidos a 10 s), espelhado na tela (M7) |

E dois achados que **entram no escopo** (a queixa do dono é "não está em tempo real"):

- **Relógio do painel de saúde de cada embarcação era 60 s** (M3) — o painel que a tela da embarcação
  mostra andava 1 min atrás mesmo com o resto vivo. Vai para **10 s**.
- **O texto "auto-refresh 5 s" estava errado** (M4) — era 15 s; passa a 10 s (o relógio novo) e o texto
  passa a bater com o relógio.

## 3. T003 — a prova vermelha (rodada ANTES do código)

Saída real, verbatim, do `HEAD` (sem nenhuma mudança desta rodada):

```
F..F.F...                                                                [100%]
================================== FAILURES ===================================
_____________________ test_cadencia_padrao_e_dez_segundos _____________________
>       assert AG.intervalo_da_saude() == CADENCIA_ALVO
E       assert 60.0 == 10.0
__________________ test_limiar_de_mudo_acompanha_a_cadencia ___________________
>       assert lim["atencao"] == LIMIAR_ATENCAO_ALVO
E       assert 180.0 == 60.0
____________________ test_bordo_calado_ha_61s_ja_nao_e_ok _____________________
>       assert estado != "ok", "o painel diria 'ok' de um bordo que parou de reportar há 6 ciclos"
E       AssertionError: o painel diria 'ok' de um bordo que parou de reportar há 6 ciclos
E       assert 'ok' != 'ok'
=========================== short test summary info ============================
FAILED ...::test_cadencia_padrao_e_dez_segundos
FAILED ...::test_limiar_de_mudo_acompanha_a_cadencia
FAILED ...::test_bordo_calado_ha_61s_ja_nao_e_ok
3 failed, 6 passed in 0.21s
```

O `3 failed` é a prova de que a prova morde: ela mede o produto de verdade (`ground/` no `sys.path`), não uma
cópia. Os `6 passed` são as guardas (env mandando, piso, retrato fresco ok, janela de 300 s, CPU/memória no
teto) que **não** podem quebrar nesta rodada.

## 4. O que foi mudado (depois da prova vermelha)

| Arquivo | Mudança | Linha |
|---|---|---|
| `ground/agente_de_ordens.py` | padrão do retrato 60 s → **10 s** (env continua mandando; piso 10 s) | `986-1001` |
| `ground/api.py` | `mudo_s`: 180/600 → **60/180** | `2819-2825` |
| `admin/admin.js` | relógio 15 s → **10 s**; painel de saúde 60 s → **10 s** | `103`, `109` |
| `admin/admin.js` | `atualizarFrota(manual)`: clique sempre desenha + **"sem novidade desde HH:MM:SS"** | `3220+` |
| `admin/admin.js` | `_bloco` fura a assinatura no clique (`A.forcarRedesenho`) | `3058-3066` |
| `admin/admin.js` | `_baldeDaIdade(e.em)` na assinatura do cartão (a idade não congela) | `3393` |
| `admin/admin.js` | faixas do diagnóstico 180/600 → **60/180**; texto "auto-refresh 10 s" | `3324`, `3244` |
| `admin/admin.js` | comentários que diziam 60 s | `3786`, `3978` |

**Fora do escopo (não tocado):** `desktop/**`, `entrada/**`, `portal/**`; nenhum `bump`/release.
