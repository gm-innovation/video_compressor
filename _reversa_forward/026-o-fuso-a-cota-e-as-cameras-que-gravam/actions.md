# 026 — ações

## Notas de execução
- O `coding` desta rodada saiu **FORA** do agente `reversa-coding`: o dono autorizou ("prossiga") e as alterações foram feitas direto (patch em `ground/` e `admin/`), com **prova vermelha ANTES** de cada conserto e regressão depois.
- O plano do Hermes (`.hermes/plans/2026-12-07-correcao-hd-fuso-cota-cameras.md`) é o **apontador**; este diretório é o artefato do Reversa.

- [x] Fuso: `gravacao_continua._quando()` carimba o fuso; `api._fuso_do_bordo()` + `_hora_do_bloco()`; `acervo_continuo._com_fuso()` + `achar()`. Eixo único (naive×aware) corrigido em `gravando_agora`/`blocos_no_intervalo`/`_segundos_desde`.
- [x] Cota: `admin/admin.js` — cota sempre visível (deixou de ficar atrás do caso "mais de um disco").
- [x] Câmeras: `cameras_de_gravacao()` (admin vence) + `aplicar_hd_cameras()` + `hd_cameras` no `CHAVES_DE_CONFIG` + `cameras` no `/api/hd/escolher`.
- [x] Provas: `tests/test-o-fuso-do-bloco-e-do-dono.py` e `tests/test-as-cameras-que-gravam-e-o-admin.py` (vermelhas antes, verdes depois); `tools/regressao-0130.py` +2 (rede = 104).
- [x] Regressão: 026a = 98 verdes / 4 vermelhas (as 3 minhas + a de ambiente) → 026b = **101 verdes / 1 vermelha**.
- [x] **Design do painel do HD (R-E, dono 07/12/2026: *"UI horrível!…"*):** `admin/admin.js` — o painel saiu da `.linha-form` (grid auto-fit de 190px, onde cada rótulo/checkbox/nota virava coluna) e virou `.hd-painel` com DOIS `.hd-cartao` (disco+cota / câmeras), `.hd-cams` em grade, `.hd-nome` com elipse e a ação em `.hd-acoes`; `admin/index.html` ganhou as regras `.hd-*`. O rótulo da câmera saía com **largura 0** (invisível) — medido e corrigido.
- [x] Prova do design: `tests/e2e-o-painel-do-hd-e-das-cameras.py` — 13 checagens na tela REAL do admin (2 cartões, sem sobreposição, nome visível, 1 linha por câmera, campo da cota, sem erro de JS). **Vermelha com o código antigo** (`.hd-painel` nem existe → timeout), **verde com o novo** (`scratch/e2e-hdpainel.log` / `-vermelho.log`).
- [x] **Deploy na web (VPS) feito** — `ground/api.py`, `ground/gravacao_continua.py`, `ground/acervo_continuo.py`, `admin/admin.js`, `admin/index.html` (backup `/opt/pipeline/app/backup.antes-026*`); `/api/saude`, `/admin`, `/admin/admin.js` = 200. **Sem bump/release** (R-D).
- [ ] **Parte C (o bordo) — NÃO fechada:** `D:\logs\gravacao-continua.log` = `DESLIGADA`; pasta `hd` inexistente; app instalado com arquivos de **19/11** (`gravacao_continua.py` 10.365 B × 67.295 B no repo) — a correção não chega ao HD.
