# 058 — roadmap (fases, com prioridade dentro de cada fase)

## Fase 1 — prova vermelha (P0)
- [x] Reproduzir a causa pelos logs do bordo (10:09/10:54 `device already in use`; relé morre 10:54:49).
- [x] `tests/test-radar-do-gravador-le-o-rele.py` — **10 vermelhos no HEAD `f27d84b`**.

## Fase 2 — o vivo não solta o dispositivo do gravador (P0)
- [x] `ligar_camera`: passar `camera_id=cam["id"]` no ramo `dshow` (`ingestao.py`).
- [x] `_camera_do_gravador(camera_id)` — a câmera é de ALGUM gravador (`hd_cameras`), com ou sem o laço de pé.
- [x] `ao_vivo`: ramo novo que RECUSA quando a câmera é do gravador e o relé não está servindo — **nunca**
      passa por `liberar_camera()`.

## Fase 3 — o cliente para de ler o defeito do terra (P0)
- [x] `/api/cameras`: o `motivo` sai do **`estado_bordo`**; com o bordo dizendo `no_ar` e o fluxo ausente,
      a tela diz a medida ("o bordo diz que está no ar, mas o fluxo não chegou ao terra").
- [x] O recado local `"esta maquina nao e' a de captura"` **não** vai mais para a tela do cliente.
      (O recado local segue como ÚLTIMO recurso.)

## Fase 4 — o relé tem identidade por câmera (P1)
- [x] `gravacao_continua.resumo(nome)`: `fluxo_do_relay(nome)`/`url_do_relay(nome)`/`gravador_de_pe(nome)`.

## Fase 4b — o bordo conta o "no ar" pela PUBLICAÇÃO VIVA (P0)
- [x] `agente_de_ordens._no_ar_medido(fluxo_id)`: o `/v3/paths/list` do mediamtx **DESTA máquina**
      (True/False — None quando não dá para medir; None **nunca** vira "no ar").
- [x] `aplicar_flag`: com a flag ligada e o fluxo **ausente** conta `erro` com o motivo escrito
      ("o envio foi aberto nesta máquina, mas o fluxo NAO está publicado neste bordo") — antes contava
      `no_ar` pela memória `LIGADOS` (medido no terra: 13:54 `no_ar` com a tela preta e sem publish).
- [x] Com o fluxo publicado, segue `no_ar`; **sem** medida, o motivo declara a dúvida.

## Fase 5 — prova e fecho (P0)
- [x] `tests/test-radar-do-gravador-le-o-rele.py` — **16/16 verde**.
- [x] `tests/test-o-bordo-conta-o-no-ar-medido.py` — **12/12 verde**; **vermelho no HEAD**.
- [x] `py_compile` dos arquivos.
- [ ] Prova de tela no bordo real (o radar subindo com o gravador rodando) — depende do instalador do BORDO.

## Pendências declaradas
- **O bordo roda 0.64.0**: a correção de `ingestao.py`/`gravacao_continua.py`/`agente_de_ordens.py` só vale
  no bordo com um **instalador novo** (`desktop/construir-instaladores.sh`) — sem bump/release até o
  teste do dono.
- A falha de SRT de 10:14 (`got: ack`) **não** foi explicada: segue sem prevenção confirmada.
- O bordo mede a publicação no **mediamtx local** (que é o que o `repasse.py` empurra para o terra): uma
  falha só no SRT até o terra (o caso do `got: ack`) ainda não é distinguida por essa medida.
