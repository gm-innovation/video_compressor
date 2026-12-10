# 046 — roadmap

## 1. Objetivo

A marca "transmite / não transmite" que o admin faz no cartão da câmera **vence o anúncio do bordo**: a câmera
desativada não volta sozinha para a tela do cliente.

## 2. Contrato (interfaces)

- `cameras.ativo_definido_pelo_admin` (nova coluna, 0/NULL default) — mesmo padrão do `tipo_definido_pelo_admin`.
- `POST /api/cameras/<id>/ativo` grava `ativo` + `ativo_definido_pelo_admin=1`.
- `_anuncio_bordo`: `ativo=CASE WHEN cameras.ativo_definido_pelo_admin=1 THEN cameras.ativo ELSE excluded.ativo END`.

## 3. Decisões

- **D1** — a marca é a que já existe (`ativo`), por câmera, no admin; o rótulo passa a "transmite / não transmite".
- **D2** — a decisão do admin vence; o bordo só propõe enquanto ninguém decidiu.
- **D3** — a parada do envio no bordo já acontece pelo `desejo` (`parar … a operacao desativou`), mantida.

## 4. Fases

- **F1 (P0)** — `db/schema-fase4.sql` + migração (`ground/api.py:3111+`): a coluna.
- **F1 (P0)** — `ground/api.py` (`/ativo`): grava a marca.
- **F1 (P0)** — `ground/api.py` (`_anuncio_bordo`): o `ON CONFLICT` preserva o `ativo` do admin; o espelho do
  Supabase e a resposta usam o `ativo` efetivo.
- **F2 (P0)** — `admin/admin.js` (`cartaoDaCamera`): o selo e o botão no vocabulário do dono.
- **F3 (P1)** — `ground/varredura_do_bordo.py`: já só atualiza o rótulo (o `ativo` local é preservado) —
  verificado, sem mudança.
- **F4 (P0)** — teste `tests/test-a-camera-que-o-admin-desativou-nao-volta.py`, regressão 042/043/044/045,
  deploy terra + bordo, vault + Reversa `sync`.

## 5. Riscos

| Risco | Mitigação |
|---|---|
| Deixar o anúncio do bordo inerte | o controle (C) do teste prova que, sem a marca, o bordo ainda manda |
| A coluna nova em `cameras` | migração idempotente (mesmo padrão do `tipo_definido_pelo_admin`) |
| O espelho do Supabase com o valor do aviso | o espelho passa a ler o `ativo` efetivo do banco |

## 6. Critério de pronto

- [x] marcar "não transmite" → sai da lista do cliente.
- [x] o anúncio do bordo **não** traz a câmera de volta.
- [x] sem a marca, o anúncio do bordo ainda manda (controle).
- [x] a coluna da migração existe.
- [x] prova vermelha antes do verde.
