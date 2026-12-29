# 074 Fase 12 — a dúvida só existe com processo MEDIDO (o irmão nunca é órfão; o incerto não é terminal)

**Data:** 29/12/2026 · **Rodada:** 074 · **Fase:** F12 (P0) · **Aceite da 0.92.0 REPROVADO em 29/12 09:49 (Muse + fotos do dono)**
**Plano:** `.hermes/plans/2026-12-29-074-fase-12-a-duvida-so-com-processo-medido.md` · **Gate (ato do dono):** os quatro caminhos liberados junto com o `aprovado`.

## 1. O que o aceite reprovou (verbatim do dono)

> "O defeito original foi corrigido e a operação piorou na camada seguinte. ... Nenhum ffmpeg de pé e o gravador novo não subiu. Estado GRAVAÇÃO INCERTA, órfãos-em-dúvida, com pid VAZIO no texto — dúvida declarada sem processo nenhum segurando dispositivo. Cam1 e Radar parados na API, só um path no mediamtx ... A dúvida falsa travou a gravação que os órfãos mantinham. Os cards novos ... estouram texto para fora da grade nas fotos do dono."

Passou: 14 processos da árvore encerrados, 0 vivos; ffmpeg 40332/38332 inexistentes; acervo preservado (2.214 blocos).

## 2. Causa MEDIDA na máquina (sonda `f12-diagnostico.py`, 29/12 09:56)

| # | Defeito | Onde (arquivo:linha, 0.92.0) |
|---|---|---|
| 1 | O ffmpeg do **irmão da MESMA versão** (o encoder da outra câmera desta instalação) era classificado como **prova** e **encerrado** — `provados: [(62568, 62516, {pai_registrado: True, pasta_de_blocos: True})]` | `ground/gravacao_continua.py` `orfaos_de_ffmpeg` (sem verificação de versão em ponto nenhum) |
| 2 | `segura_o_dispositivo` ficava **True por processo JÁ ENCERRADO** (pid morto) e `presos` não listava os provados | `:1218-1219` / `:1220-1222` |
| 3 | A pasta **PLANA** do radar é **prefixo** de `blocos/cam1` → o encoder de uma câmera casava a pasta da outra | `pasta_dos_blocos()` + casamento por substring |
| 4 | O incerto era **terminal** (`return 3`) — nenhuma re-medição | `rodar()` (fim do bloco de órfãos) |
| 5 | Os cards novos estouravam a coluna: `.num` com token de ~178px (`"2 encerrado(s)"` colado no `<small>` da versão) dentro de coluna de 199px | `fronts/dashboard.css:35-36` (`.dash-kpi` sem `min-width:0`) e `.dash-kpi .num` sem quebra |

## 3. O conserto (por item da ordem)

- **F12.1 (P0) — dúvida só com processo medido.** `orfaos_de_ffmpeg`/`orfaos_de_outra_versao` identificam cada item com **pid + hora de criação (`create_time`) + os sinais medidos**; o texto nunca imprime pid vazio (`nenhum processo medido`). Dúvida nascida de **registro/marcador** da subida anterior **expira** com a medição de zero processo e isso fica **declarado** (`registro_expirado` + `registros_mortos` + log `duvida de registro expirada`).
- **F12.2 (P0) — o irmão da mesma instalação nunca é órfão.** **SELO da subida** (`%LOCALAPPDATA%\LECSOR\subida.json`, `SELO_DA_SUBIDA` + `FOLGA_DO_SELO_S=5.0`, criterio único em `_do_selo_para_tras`): o que nasceu **antes** do selo pode ser órfão; o que nasceu **depois** é **irmão** — não se encerra e **não vira dúvida**. Versão anterior em `versao-anterior.txt` (instalador), versão atual em `RAIZ/VERSION`.
- **F12.3 (P0) — o INCERTO não é terminal.** `esperar_o_dispositivo_livre()` (chamada pelo `rodar()`): re-medição **a cada 30 s** (`ORFAOS_REMEDICAO_S`, padrão do dono) e teto de **10 min** (`ORFAOS_ALERTA_S`) **só para escalar o alerta nomeado** — **nunca** para desistir de subir o gravador. Ao medir 0 processo segurando o dispositivo, declara a **transição** (`incerto → no ar`, motivo nomeado) e sobe. `return 3` eliminado do caminho do órfão.
- **F12.4 (P1) — cards na grade.** `fronts/dashboard.css`: `min-width:0` no `.dash-kpi`, `overflow-wrap:anywhere` no `.rot`, `.dash-kpi .num` e `.dash-kpi .num small`; classe própria `.dash-kpi .pe` para o **pé longo** (caminho/pid). `bordo/index.html`: `tile(..., pe_longo)` nos três cards do defeito (acervo preservado, gravação incerta, órfãos) — o pé curto dos demais cards não muda.
- **F12.5 (P0) — prova vermelho→verde.** `tests/test-104-a-duvida-so-existe-com-processo-medido.py` (NOVO) com processos **reais** nesta bancada.

## 4. Provas desta sessão (medidas, não a olho)

| Prova | Comando | Resultado |
|---|---|---|
| **F12.5 — vermelho na 0.92.0** | `python tests/test-104-…py` em worktree no HEAD público (`git worktree add … HEAD`) | **VERMELHA — 16 falhas, rc=1** (irmão encerrado como prova; sem selo; sem re-medição; cards estourando) |
| **F12.5 — verde na corrigida** | `python tests/test-104-…py` | **VERDE, rc=0** — órfão (pai morto, antes do selo) **PROVADO e ENCERRADO**; encoder do **irmão** e da **outra câmera** VIVOS; `segura_o_dispositivo=False` e **nenhuma dúvida** → o gravador **sobe**; registro velho **expira**; re-medição 3 ciclos → **transição declarada** para `no ar` |
| **F12.4 — sem estouro (DOM)** | `python tests/test-102-o-texto-solto-vira-card.py` | **VERDE** — `estouro: []` a **1280px** e a **760px** com o pé/valor de texto longo **forçado**; prints `prova/f10-5-painel-em-cards.png` e `prova/f12-4-painel-com-texto-longo-sem-estouro.png` |
| **Regressão da área** | `LECSOR_SUITE_APENAS='test-100*.py,…,test-104*.py' python -m unittest discover -s tests -p 'suite.py' -t .` | **OK** (88,9 s) |

Conferido também, por `arquivo:linha`: `ORFAOS_REMEDICAO_S = … or 30.0`, `ORFAOS_ALERTA_S = … or 600.0`, `def esperar_o_dispositivo_livre(`, `def _do_selo_para_tras(`, `min-width:0` no `.dash-kpi`, `pe_longo` no `tile()` com os **três** cards do defeito.

## 5. Arquivos desta fase

`ground/gravacao_continua.py` (constantes F12, selo, `_versao_anterior`/`_versao_instalada`, listas `irmaos`/`mortos`, `registro_expirado`, `esperar_o_dispositivo_livre`, `rodar`) · `fronts/dashboard.css` · `bordo/index.html` · `tests/test-104-…py` (NOVO) · `tests/test-101-…py`, `tests/test-102-…py`, `tests/test-103-…py` (linha do tempo do selo + pé `.pe` + asserção da re-medição).

## 6. Pendente (F12.6)

Bump **0.93.0** → commit no `main` **primeiro** → build → verificação **dentro do pacote** → **release só validada** → **aceite refeito na bancada por Muse**: instalar por cima com **Cam1 e Radar gravando**, medir **zero órfão**, gravador **no ar sem freio nem incerteza**, **2 paths ready**, **blocos novos regulares das duas** gerados pelo app novo e **foto do painel no pacote instalado**.
