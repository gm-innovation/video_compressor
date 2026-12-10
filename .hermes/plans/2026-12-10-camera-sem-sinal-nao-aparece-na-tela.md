**Status:** aprovado

# 046 — A marca do admin ("não transmite") vence o anúncio do bordo

**Pedido (dono, verbatim, 10/12/2026).** *"não pode ser por tela preta, porque as que têm câmera às vezes
pode ficar com a tela preta, já temos até uma função para resetar, na área do admin eu devo poder marcar a
câmera se transmite ou não"* — e, depois de desativar e ver voltar: *"fiz a seleção de uma embarcação e
apareceu novamente a AFN-USB na tela de transmissões ao vivo"*.

**Status:** aprovado em 10/12/2026 (o dono respondeu "prossiga").

## 1. Evidência (medida na VPS, 10/12/2026)

| Fato | Onde |
|---|---|
| 12:35:21 `admin@lecsor.test` fez `desativar_camera` na AFN-USB (`cam-device-pnp-usb-vid-0001-pid-a001-mi-00-7-251`) | `auditoria_acesso` (VPS) |
| 12:35:23 a câmera parou (`desejo_camera_mudou … parar (v14): a operacao desativou esta camera`) | `auditoria_acesso` |
| **12:38:41 o bordo reanunciou** (`anuncio_bordo … -> bancada`) e a câmera voltou a `ativo=1` | `auditoria_acesso` |
| `SELECT ativo FROM cameras …` da AFN-USB = **1** (a desativação não ficou) | `cameras` (VPS) |
| A causa: o `_anuncio_bordo` grava `ativo=excluded.ativo`, sobrescrevendo a decisão do admin | `ground/api.py:7131-7141` |
| Já existe o padrão "o admin decide e o anúncio não sobrescreve" para o **tipo** | `ground/api.py:7139-7140`, migração em `ground/api.py:3111` |
| O botão que o admin usa (`desativar`) já existe e diz "Ela sai da tela do cliente" | `admin/admin.js:824-827`, `admin/admin.js:3594-3596` |

## 2. Causa raiz

O bordo anuncia a câmera a cada ciclo e o `_anuncio_bordo`, no `ON CONFLICT`, grava
`ativo=excluded.ativo`. A decisão do admin (o `ativo` que ele marcou) é desfeita em ~3 min.

## 3. Decisões (recomendação aprovada)

- **D1** — a marca é a que já existe (`ativo`), por câmera, no admin; o rótulo vira "transmite / não transmite".
- **D2** — a decisão do admin **vence** o anúncio: nova coluna `ativo_definido_pelo_admin` (mesmo padrão do
  `tipo_definido_pelo_admin`) e `_anuncio_bordo` só escreve `ativo` quando ninguém decidiu.
- **D3** — a parada do envio no bordo já acontece hoje (`desejo_camera_mudou … a operacao desativou`), mantida.

## 4. Fases

### Fase 1 — P0: a marca do admin não é sobrescrita pelo bordo
- `db/schema-fase4.sql`: `cameras.ativo_definido_pelo_admin INTEGER NOT NULL DEFAULT 0`.
- `ground/api.py` (migração, perto de `:3111`): `ALTER TABLE cameras ADD COLUMN ativo_definido_pelo_admin …`.
- `ground/api.py` (`POST /api/cameras/<id>/ativo`, `:6355`): grava `ativo` **e** `ativo_definido_pelo_admin=1`.
- `ground/api.py` (`_anuncio_bordo`, `:7131`): `ativo=CASE WHEN cameras.ativo_definido_pelo_admin=1 THEN cameras.ativo ELSE excluded.ativo END`; e o espelho do Supabase usa o `ativo` efetivo.

### Fase 2 — P0: o rótulo no admin
- `admin/admin.js` (`cartaoDaCamera` `:3594` e a lista "Tempo real" `:824`): o botão vira **"transmite" / "não transmite"** (mesma rota).

### Fase 3 — P1: a varredura respeita a marca
- `ground/varredura_do_bordo.py`: a câmera marcada "não transmite" não é religada pela varredura.

### Fase 4 — P0: prova, regressão e deploy
- teste novo `tests/test-a-camera-que-o-admin-desativou-nao-volta.py` (vermelho hoje / verde depois),
  chamando `_anuncio_bordo` de verdade depois de marcar `ativo=0` com a flag.
- regressão 043/044/045.
- deploy terra (VPS 8085) + bordo; vault (nota 046) + Reversa (`sync`).

## 5. Riscos e limites (declarados)

- Sem detecção automática (tela preta vetada): a decisão é manual, por câmera, no admin.
- O AFN-USB não está na bancada do agente: a prova de tela é a do dono.
- O bordo congelado precisa de atualização (pen drive) para o rótulo e a Fase 3; a Fase 1+2 (terra) é a que resolve o "volta".
