# Ações — 028 (a resposta do bordo é por máquina)

> **Notas de execução (registro retroativo, 07/12/2026):** esta rodada foi codificada **FORA do agente
> `reversa-coding`** — o pedido do dono ("prossiga") veio sobre o plano
> `.hermes/plans/2026-12-07-bordo-duplicado-e-a-webcam-no-painel.md` (Fases 2/3/4) e o código saiu
> direto em `ground/api.py`, `ground/agente_de_ordens.py`, `admin/admin.js` e `db/`. Este `actions.md`
> e o `audit.md` entram DEPOIS do código, para a rodada não ficar fora do Reversa em silêncio.

## O que foi feito
- `db/schema-transmissao.sql`: `config_aplicada_bordo` ganha `maquina TEXT NOT NULL DEFAULT ''` e a PK passa a `(embarcacao_id, camera_id, chave, maquina)`.
- `db/migracao-config-aplicada-maquina.sql` (novo): a migração que preserva as linhas.
- `ground/api.py`: `_maquina_licenciada(embarcacao_id)` + `config_publicada()` mostrando a resposta do PC de captura (fallback por chave para quem não se identifica).
- `ground/agente_de_ordens.py`: o POST do `config-aplicada` leva `maquina` (`licenca.maquina()`).
- `admin/admin.js`: o painel diz de que máquina é a resposta.
- `tests/test-a-resposta-e-por-maquina.py` (novo, 7 checagens) + a entrada em `tools/regressao-0130.py`.
- VPS: `scratch/deploy-fase2.sh` (backup `db/pipeline.db.bak-20261207-154059`, migração, restart).
- Commit `8152afc` (pushado). **Sem bump e sem release** (o dono testa antes).

## Prova vermelha (antes da correção)
`git stash push -- ground/api.py db/schema-transmissao.sql` → `python tests/test-a-resposta-e-por-maquina.py`:
`TypeError: guardar_config_aplicada() takes 4 positional arguments but 5 were given` — falha de
assinatura (o código antigo não tem "máquina" nenhuma), não de asserção.
