# Auditoria — 028 (a resposta do bordo é por máquina)

## Medições (fato | como foi verificado)
| Fato | Como foi verificado |
|------|---------------------|
| O banco da VPS ganhou a coluna `maquina` e manteve as 12 linhas | `PRAGMA table_info(config_aplicada_bordo)` + `select count(*)` no `db/pipeline.db` da VPS |
| A licença ativa da `bancada` é `DESKTOP-78DSH57-dd02cbca` | `select u.maquina,l.status from licenca_usos u join licencas l …` na VPS |
| A prova é 7/7 com o código novo e vermelha com o antigo | `python tests/test-a-resposta-e-por-maquina.py` (RC=0) e a rodada do `git stash` |
| O serviço voltou | `systemctl is-active pipeline-api` = `active`; `admin=200 app=200` |

## Julgamento
- Rodada **codificada fora do `reversa-coding`** (despacho direto no repo) — registrado aqui e no `actions.md`, com o artefato que faltava.
- **Tropeço MEDIDO:** o 1º restart subiu em crash-loop (`activating`, `admin=000`, ~8 min) porque
  `ground/sem_janela.py` (do 027) nunca tinha sido levado ao VPS e o `api.py` novo importa `sem_janela`.
  Corrigido enviando `ground/*.py` + `ground/sem_janela.py` → `active`. **Lição:** o deploy não pode
  mandar um arquivo de dentro de `ground/` sem o `ground/` inteiro.
- **Pendente:** a regressão completa da rodada (ficou em 92/0 com o run ainda fechando) e o teste do dono no PC de captura.
