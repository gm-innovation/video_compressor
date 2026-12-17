# 068 — T016: cross-check (o que foi provado, como, e o que NÃO foi)

**Data:** 17/12/2026 · **Base:** `HEAD` = `a25f5b8` (main) · **Feature:** `_reversa_forward/068-o-monitoramento-em-tempo-real/`
**Números vigentes:** cadência do retrato **10 s** · relógio da tela **10 s** · painel por embarcação **10 s** ·
limiar de silêncio **60 s / 180 s** · anti-pisca **300 s** (existente, intocada) · aceite de campo **≤ 2 ciclos**.

---

## 1. As duas queixas do dono e a prova de cada uma

| Queixa (verbatim) | Onde foi provada | Resultado |
|---|---|---|
| *"demora mais de 60 s para atualizar"* | tela REAL (`/admin`, Chrome+CDP) com o servidor real: um retrato NOVO (CPU 95 %) apareceu na tela **sozinho em 4,9 s** (sem clique, sem recarregar) | **PROVADO** — `audit/prova-monitoramento-real-cdp.py` |
| *"cliquei várias vezes em Atualizar e nada mudava"* | mesmo arnês: clique com dado idêntico escreveu **"sem novidade desde 15:58:37"** e o corpo foi **redesenhado** (a marca posta no 1º KPI visível sumiu); o caminho manual foi chamado (`atualizarFrota(true)`) | **PROVADO** |
| *"eu estava conferindo com os dados reais ao vivo no pc de bordo"* | a idade do retrato de CADA embarcação está no cartão ("há 5 s · PC-BORDO-PROVA · v0.74.0") e o topo diz "o bordo reportou há X s"; a medida nova (memória 88 %) apareceu **1,2 s** depois do clique | **PROVADO** |

**Prova da tela (verbatim, 12 checagens, 0 falhas):**

```
   OK a tela do /admin carrega com a sessao e o admin.js pronto
   OK o monitoramento monta (KPI + cartao do bordo desenhados)
   OK a linha do topo diz o relogio NOVO (auto-refresh 10 s) :: atualizado há 1 s · auto-refresh 10 s ·
      o bordo reportou há 5 s · idade por embarcação no cartão
   OK descer para a embarcacao (a lista de embarcacoes com CPU/memoria monta)
   OK o cartao mostra a IDADE do retrato da embarcacao ("ha X s") :: há 5 s · PC-BORDO-PROVA · v0.74.0
   OK o cartao mostra CPU e memoria DESTE bordo :: CPU 12.0% · memória 30.0%
   OK o clique com dado identico escreve "sem novidade desde HH:MM:SS" :: sem novidade desde 15:58:37
   OK o clique CHEGOU no caminho manual (atualizarFrota(true) chamado) :: [True, None]
   OK o corpo foi REDESENHADO no clique (a marca do no antigo sumiu)
   OK a resposta do clique tem HORA cheia (HH:MM:SS) :: sem novidade desde 15:58:37
   OK a tela mostra o retrato NOVO sem ninguem clicar nada (CPU 95 %) :: 4.9 s
   OK a tela mostra o retrato novo em ate 2 ciclos (<= 20 s) + 1 tique :: 4.9 s
   OK a idade do retrato no cartao ficou FRESCA (<= 1 ciclo de 10 s, nao congelou) :: idades lidas: [6, 6]
   OK a medida nova (memoria 88 %) aparece na tela
   OK com dado novo o clique responde "atualizado HH:MM:SS" :: atualizado 15:58:49

RESULTADO: 0 falha(s)
```

Captura da tela da prova: `audit/capturas/068-monitoramento-real.png` (painel no nível da embarcação, selo
**Crítico**, "CPU 95.0% · memória 88.0% · há 2 s", alertas `cpu_pct` (Crítico) e `memoria_pct` (Atenção) com a
causa "Equipamento").

## 2. A prova de código (pytest, o produto de verdade)

| Rodada | Comando | Resultado |
|---|---|---|
| ANTES (HEAD) | `uv run --with pytest --python 3.14 pytest -q .../test-068-monitoramento.py` | **3 failed, 6 passed** (é o que faz a prova valer) |
| DEPOIS | idem | **9 passed** |

Os 3 vermelhos do início e o verde depois, com o texto verbatim, estão em
`audit/T001-T003-medicoes-e-prova-vermelha.md`.

## 3. A suíte da ÁREA — antes × depois, na MESMA árvore

Método: os 3 arquivos de produto foram guardados, revertidos para o `HEAD`, a suíte rodou e os arquivos foram
restaurados (md5 conferido antes/depois). O `worktree` do `HEAD` foi usado primeiro, mas **não serve para os
e2e** (eles chamam binários que não estão versionados) — por isso a comparação válida é na mesma árvore.

| Teste (área do monitoramento) | HEAD | Com as mudanças | Veredito |
|---|---|---|---|
| `test-dashboard-frota.py` | rc=0 | rc=0 | igual |
| `test-monitoramento-da-frota-055.py` | rc=0 | rc=0 | igual |
| `test-monitoramento-por-nivel-056.py` | rc=0 | rc=0 | igual |
| `test-dashboard-do-bordo-o-que-grava-e-o-que-transmite.py` | rc=0 | rc=0 | igual |
| `e2e-saude-do-bordo-no-admin.py` | rc=0 | rc=0 | igual |
| `e2e-dashboard-de-verdade-e-card-compacto.py` | rc=1 · **FALHOU: 3** | rc=1 · **FALHOU: 3 (mesmo texto)** | **pré-existente, idêntico** |
| `e2e-escopo-no-admin.py` | rc=1 (Playwright: `text=escopo de acesso`) | rc=1 (mesmo) | pré-existente |
| `e2e-tamanho-fixo-dashboards-e-telemetria.py` | rc=1 | rc=1 | pré-existente |
| `e2e-admin-unificado.py` | rc=1 (Playwright: `Petrobras`) | rc=1 (mesmo) | pré-existente |

**Nenhum teste que passa no `HEAD` falha com as mudanças.**

### 3.1 A suíte COMPLETA do repositório (`tests/suite.py`), mesma árvore, dois commits

Comando canônico do repositório: `uv run --python 3.14 python -m unittest discover -s tests -p 'suite.py' -t .`
Rodado duas vezes na MESMA árvore (trocando de branch com `git checkout`, não cópia de arquivo):

| Rodada | Resultado | Falhas |
|---|---|---|
| branch `068-…` (com as mudanças) | `FAILED (failures=13)` em 1044 s | 13 nomes |
| `main` `a25f5b8` (sem as mudanças) | `FAILED (failures=13)` em 1031 s | **os MESMOS 13 nomes** |

Comparação por nome de script: **só na branch 068 = nenhum**; **só no `main` = nenhum**; interseção = 13.
**Zero regressão** — e nenhum teste que passava no `main` deixou de passar. As 13 falhas são de
ambiente/ferramenta desta máquina (`test-instalador-plug-and-play.py`, `test-app-no-celular.py`,
`test-transmissao-a-pedido.py` e outros que dependem de navegador/binário), idênticas antes e depois.

## 4. Os números, com `arquivo:linha`

| O que | Antes | Depois | Onde |
|---|---|---|---|
| Cadência do retrato | 60 s | **10 s** | `ground/agente_de_ordens.py:986-1001` |
| Limiar de silêncio (`mudo_s`) | 180 / 600 s | **60 / 180 s** | `ground/api.py:2819-2825` |
| Relógio da tela | 15 s | **10 s** | `admin/admin.js:103` |
| Painel de saúde por embarcação | 60 s | **10 s** | `admin/admin.js:109` |
| Texto do topo | "auto-refresh 5 s" (errado) | "auto-refresh 10 s" | `admin/admin.js:3244` |
| Faixas do diagnóstico | 180 / 600 s | **60 / 180 s** | `admin/admin.js:3324` |
| Clique manual | mudo com dado igual | redesenho + "sem novidade desde HH:MM:SS" | `admin/admin.js:3058-3066`, `3220-3250` |
| Idade no cartão | congelava (assinatura sem o carimbo) | `_baldeDaIdade(e.em)` na assinatura | `admin/admin.js:3393`, `3070-3078` |

## 5. O que NÃO foi provado (declarado, não escondido)

1. **A cadência de 10 s no bordo REAL** — provada nesta build (`intervalo_da_saude() == 10.0` no arnês e no
   pytest), mas quem mede no barco é o **aceite de campo (T018)**, com o dono. O pacote ainda não saiu.
2. **O tráfego/banco no mundo real** — com 10 s o `saude_bordo` cresce ~6× (1.440 → ~8.640 linhas/dia por
   embarcação; a retenção de 30 dias e o `LIMIT 30` continuam). Medido na conta, não medido em produção.
3. **O limiar de silêncio contra uma queda real de link** — 60 s de atenção pode alarmar numa virada de
   provedor (o failover observado nesta instalação). Escolha declarada: alertar cedo é melhor que verde falso.
4. **P0 da 067 (o motor da trilha não viaja no pacote)** — continua aberto e **fora** desta rodada (o pacote
   desta feature só sai depois do teste do dono, junto do P0 resolvido).
