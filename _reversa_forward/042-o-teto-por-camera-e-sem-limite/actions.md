# 042 — actions (o que mudou, arquivo a arquivo)

## `ground/api.py`
- `teto_da_embarcacao(emb)` → **`teto_da_camera(embarcacao_id, camera_id)`**: lê o `teto_s` **daquela
  câmera** em `config_bordo`; **`0` = nada publicado = sem teto**; faixa válida `60–7200`, senão `0`.
- **`duracao_da_transmissao(embarcacao_id, camera_id, usuario_id, pedido)`** (fonte única): o `teto_s` da
  **câmera** manda; `0` = **sem limite**; o **teto do produto** corta por cima; o `pedido` do cliente só é
  **conferido** contra a lista fechada (não manda no tempo).
- **`POST /api/config` (validação do `teto_s`)**: passa a **exigir `camera_id`** (`422`
  "teto_s e' por camera: informe camera_id"); aceita **`0` = sem limite** além da faixa `60–7200`.
- **`POST /api/transmissao/iniciar`**: usa `duracao_da_transmissao(...)`; com `seg == 0` a sessão nasce com
  **`termina_em = ''`** (sem prazo).
- **`POST /api/transmissao/{id}/continuar`**: com `segundos_max == 0` **não inventa** prazo
  (`termina_em` continua vazio).
- **`GET /api/transmissao`** (`_tempo_do_cliente`): delega a `duracao_da_transmissao(emb, "", u["id"], None)`.
- **`texto_do_tempo`**: `0` → **"sem limite"**.
- **`aplicar_config_local`**: o `teto_s` é gravado **no `camera_id` recebido** (antes fixava `''`).

## `ground/agente_de_ordens.py`
- **`teto_do_bordo()`**: a **rede de segurança do envio órfão** passa a ser **só o env**
  `LECSOR_TETO_DO_BORDO` (padrão 2 h) — o teto **publicado** deixa de alimentá-la (ele é da **sessão**, por
  câmera, e quem o aplica é o lado terra). `vigiar_teto()` acompanha.

## `admin/admin.js`
- O campo **"Teto de transmissão (minutos)"** **sai do cartão da embarcação** e entra no **cartão de cada
  câmera**, com o rótulo **"— vazio = sem limite"**; publica com o **`camera_id` da câmera**.

## `app/app.js`
- `const temTeto = !!(minha && minha.termina_em);` — sem `termina_em` a tela mostra **"· sem limite"** no
  lugar do cronômetro e **não** dispara o aviso do último minuto.

## Testes
- **Novo** `tests/test-teto-por-camera-e-sem-limite.py` (6 blocos A–F) — a prova da rodada.
- Atualizados para a API por câmera: `tests/test-o-uso-da-gravacao-e-o-teto-do-cliente.py`,
  `tests/test-papeis-de-config.py`, `tests/e2e-config-do-bordo-vinda-de-terra.py`,
  `tests/e2e-qualidade-e-teto-em-empresas.py`, `tests/e2e-tela-do-captura-so-cadastra.py`,
  `tests/e2e-contagem-aviso-e-reconectar.py` (este passou a **publicar** o `teto_s` da câmera — sem ele a
  câmera é sem limite e não há `mm:ss` para contar).
