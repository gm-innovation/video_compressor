# 046 — audit (a prova, vermelho→verde e a regressão)

## 1. A prova nova

`tests/test-a-camera-que-o-admin-desativou-nao-volta.py` — `ground/api.py` de verdade (servidor + banco
novos), 15 checagens, **0 falhas**:

- **A** o admin marca "não transmite" (`POST /api/cameras/<id>/ativo`): a câmera fica `ativo=0`, a coluna
  `ativo_definido_pelo_admin=1` é gravada e a câmera sai de `GET /api/cameras` do cliente.
- **B** o bordo **reanuncia** (`POST /api/cameras/anuncio` com o token): o `ativo` **segue 0**, o cliente
  continua sem ver, e a resposta do anúncio devolve o `ativo` **efetivo** (`False`).
- **C** controle: na câmera que o admin **não** marcou, o anúncio do bordo ainda manda (`ativo` vai a 0 e
  volta a 1) — a correção não deixou o anúncio inerte.
- **D** a coluna da migração existe.

## 2. Vermelho → verde (a regra do Reversa)

`git stash push -- ground/api.py db/schema-fase4.sql admin/admin.js tests/e2e-admin-unificado.py` (o código
antigo; o teste novo fica) e a prova rodada de novo:

| prova | VERMELHO (código antigo) | VERDE (com a 046) |
|---|---|---|
| A/B/C/D | **6 falhas** — entre elas *"o anúncio NÃO trouxe a câmera de volta (ativo segue 1)"* (o defeito medido na VPS) e *"a coluna `ativo_definido_pelo_admin` existe"* | 15 ok, 0 falhas |

## 3. Regressão

| prova | rodada |
|---|---|
| `test-teto-por-camera-e-sem-limite` (042) | ✅ tudo passou |
| `test-o-botao-ligar-todas-a-carteira` (043) | ✅ tudo passou |
| `test-a-uniao-das-embarcacoes-na-grade` (045) | ✅ tudo passou |
| `test-o-endereco-do-terra-por-embarcacao-e-por-empresa` (045) | ✅ tudo passou |
| `e2e-admin-unificado` (toca a rota e o botão mudados) | ✅ tudo passou |
| `e2e-grade-no-icone-e-cabecalho-limpo` (044) | ✅ 22/22 |
| `e2e-o-seletor-de-embarcacoes-do-cliente` (045) | ✅ 15/15 |

Vermelho **pré-existente** (idêntico no HEAD, confirmado com `git stash push -m "046-head-check"`):
`test-camera-desativar` (2 — o script de limpeza, `t2_script_de_limpeza`, alheio a esta rodada).

## 4. Escala do veredito

- 🟢 **CONFIRMED** — a marca do admin vence o anúncio do bordo; a câmera desativada sai e **não volta**
  (A e B, com vermelho antes e verde depois).
- 🟢 **CONFIRMED** — a regressão da §3.
- 🟡 **INFERRED** — a parada do **envio** no bordo pelo `desejo` (medida na auditoria da VPS: `parar (v14): a
  operacao desativou esta camera`), não re-testada nesta rodada.
- 🔴 **GAP** — o AFN-USB não está na bancada do agente: a prova de tela ("some da tela") é a do dono.

## 5. Fecho (sync)

- Commit **`<sha>`** no `main`. **Sem bump/release** (a regra do dono: não empacotar antes do teste dele).
- Deploy terra (VPS 8085): `ground/api.py`, `admin/admin.js`, `db/schema-fase4.sql` (backups `*.antes-046`,
  migração da coluna conferida, `/api/saude`). Bordo (o pacote de captura) na mesma ida do PC.
- Vault + Reversa `sync`.
