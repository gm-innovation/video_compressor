# 026 — audit (medido em 07/12/2026)

## Julgamento por requisito

- **R-A (fuso) — 🟢 CONFIRMED.** Antes: o `inicio` saía `2026-12-07T08:12:00` **sem fuso**; depois: `2026-12-07T08:12:00-03:00` (`scratch/fuso-vermelho.log` = vermelho antes, verde depois). O `gerado_em` do bordo é BRT e o `recebido_em` do terra é UTC — o dado do bordo agora carrega o fuso até o terra.
- **R-B (cota sempre visível) — 🟢 CONFIRMED.** `admin/admin.js` renderiza `hd_cota_gb` fora do ramo "mais de um disco"; `node --check admin/admin.js` = OK.
- **R-C (câmeras do admin) — 🟢 CONFIRMED.** `cameras_de_gravacao()` devolve `hd_cameras` da `config.json` (admin) antes da instalação; `aplicar_hd_cameras()` valida (recusa `camera_id`, quebra de linha, >500 chars). A resposta antiga (`LECSOR_HD_CAMERAS`), rejeitada pelo dono, foi removida do caminho.
- **R-D (nada publicado) — 🟢 CONFIRMED.** `VERSION` do repo = `0.58.0`; **nenhum commit/bump/release**. A **web** foi corrigida no VPS (não é release): `ground/api.py`, `ground/gravacao_continua.py`, `ground/acervo_continuo.py`, `admin/admin.js`, `admin/index.html`, com backup em `/opt/pipeline/app/backup.antes-026*` e `/api/saude`, `/admin`, `/admin/admin.js` = 200.
- **R-E (design do painel) — 🟢 CONFIRMED.** Medido na tela real do admin (`tests/e2e-o-painel-do-hd-e-das-cameras.py`, 13/13 verdes): **2** `.hd-cartao` (1156×192 e 1156×183, **sem sobreposição**), uma linha por câmera do cadastro (9/9), **todo** `.hd-nome` com largura > 20 px (no defeito saía **0** — medido em `scratch/sonda-hd-cam.py`), campo `#hd-cota-<emb>`, ação em `.hd-acoes` e **zero** erro de JS. Com o código antigo a prova fica **vermelha** (`.hd-painel` não existe) — `scratch/e2e-hdpainel-vermelho.log`.

## Regressão

- **026b: 101 verdes / 1 vermelha.** A vermelha é `tests/e2e-gravacao-no-cliente.py` (`o mediamtx do lado terra subiu — porta 51557`) — falha **igual com e sem** a alteração (medido rodando isolada) → ambiente desta bancada, **não é regressão**.
- A 026a (antes de completar o conserto) mostrou **4 vermelhas** → 3 eram regressões reais do bloco com fuso (naive×aware) e foram fechadas com o `_com_fuso()` central.
- **026c (rede com a prova do painel, 105 provas): 103 verdes / 2 vermelhas.** `tests/e2e-o-painel-do-hd-e-das-cameras.py` = **verde**. As 2 vermelhas: `tests/e2e-gravacao-no-cliente.py` (mediamtx da bancada, **pré-existente**) e `tests/e2e-reproducao-continua-sem-travar.py` (3× **502 Bad Gateway** transitórios → **verde ao rodar isolada** de novo; o teste nem toca no `admin/`).

## GAP aberto (não fechado nesta rodada)

- **🔴 Parte C — o bordo.** O gravador está `DESLIGADO`, a pasta `hd` não existe e o app que roda tem arquivos de **19/11** (atrás do repo): enquanto isso não for alinhado, **a correção não chega ao HD** que o dono abriu. Falta também o anel/catálogo (1.620 no terra × 8.845 no resumo do bordo) — **não medido**.
