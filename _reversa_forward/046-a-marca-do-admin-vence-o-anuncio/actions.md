# 046 — actions (o que mudou)

| # | Arquivo | Mudança |
|---|---|---|
| 1 | `db/schema-fase4.sql` | `cameras.ativo_definido_pelo_admin INTEGER NOT NULL DEFAULT 0` (instalação nova) |
| 2 | `ground/api.py` (migração, ~`:3113`) | `ALTER TABLE cameras ADD COLUMN ativo_definido_pelo_admin …` (instalação que atualiza) |
| 3 | `ground/api.py` (`POST /api/cameras/<id>/ativo`, ~`:6371`) | grava `ativo` **e** `ativo_definido_pelo_admin=1` |
| 4 | `ground/api.py` (`_anuncio_bordo`, ~`:7147`) | `ativo=CASE WHEN cameras.ativo_definido_pelo_admin=1 THEN cameras.ativo ELSE excluded.ativo END` |
| 5 | `ground/api.py` (`_anuncio_bordo`, espelho + resposta) | o espelho do Supabase e a resposta usam o `ativo` **efetivo** do banco |
| 6 | `admin/admin.js` (`cartaoDaCamera`, ~`:3569`) | o selo vira "transmite" / "não transmite" |
| 7 | `admin/admin.js` (`cartaoDaCamera`, ~`:3597`) | o botão vira "não transmitir" / "transmitir" (mesma rota) |
| 8 | `tests/e2e-admin-unificado.py` (~`:293`) | o clique passa a procurar "não transmitir" |
| 9 | `tests/test-a-camera-que-o-admin-desativou-nao-volta.py` | **novo** — a prova (A/B/C/D) |

Sem mudança em `ground/varredura_do_bordo.py`: a varredura já só atualiza o `rotulo` (preserva o `ativo` local).
