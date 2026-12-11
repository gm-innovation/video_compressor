# 058 — audit (o que ficou PROVADO, com a escala do Reversa)

## 🟢 CONFIRMED (medido, não suposto)

1. **A causa tinha DUAS falhas distintas no bordo, com os dois logs batendo** — `device already in use`
   (10:09 e 10:54) e SRT `got: ack` (10:14); todos os envios que subiram (08:01, 08:05, 10:29, 10:37)
   têm log limpo e batem 1:1 com os publishes do mediamtx do terra. (`D:\log`, `D:\log-ordens`.)
2. **O relé morre no mesmo minuto em que o vivo tenta o dispositivo**: o `repasse-…-345f….log` mede
   `saida 1285 kbps` até 10:52:52, vira `?` às 10:54:49 e nunca volta a medir — e o log do vivo de
   10:54 é o `device already in use`.
3. **A correção muda a fonte do vivo para o relé DA CÂMERA** — medido no teste: `_args_fonte_viva(...,
   camera_id="cam-device-pnp-usb-vid-345f")` devolve `-rtsp_transport tcp … -i rtsp://127.0.0.1:8554/
   gravador-cam-device-pnp-usb-vid-345f` (sem `-f dshow`).
4. **A regra dura está na ordem certa do código** — o ramo que recusa a câmera do gravador está ENTRE o
   ramo do relé e o ramo que chama `liberar_camera()` (índices 70492 < 71093 < 72078 no `ingestao.py`).
5. **O cliente deixa de ler o defeito do terra** — o `motivo` do `/api/cameras` passa a ler
   `estado_bordo`, e o recado `"…de captura"` é filtrado.
6. **Sem regressão nas provas da 055/056/057** (nenhuma delas toca `ingestao.py`/`gravacao_continua.py`).
7. **O "no ar" do bordo agora é medido (Fase 4b)** — `_no_ar_medido` lê o `/v3/paths/list` do mediamtx
   desta máquina: com a flag ligada e o fluxo ausente o bordo conta **`erro`** e o motivo diz que o fluxo
   não está publicado (medido no teste: `estado="erro"`, payload enviado ao `/api/estado-real`); com o
   fluxo publicado segue `no_ar`; sem mediamtx o retorno é `None` e o bordo **não** inventa "no ar medido".
   Isto fecha o caso medido no terra (13:54 `no_ar` no `estado_bordo` com o `path` ausente).

## 🟡 INFERRED

- Que o `liberar_camera()` (o caminho antigo) é o que derruba o relé: a correlação é exata (mesmo minuto)
  e o próprio código já documentava que esse caminho matava o gravador; **mas eu não vi o processo
  morto** — o log do bordo não traz o kill.

## 🔴 GAP (declarado, sem correção)

- **A falha de SRT de 10:14 (`processConnectResponse: CONFUSED … got: ack`)** — sem causa medida e sem
  prevenção. Só o log do bordo, no momento da falha, pode fechar.
- **O bordo mede a publicação no mediamtx LOCAL** — que é o que o `repasse.py` empurra para o terra; uma
  falha **só no SRT** até o terra (o caso do `got: ack`) não é distinguida por essa medida.
- **O bordo roda 0.64.0**: `ingestao.py`/`gravacao_continua.py`/`agente_de_ordens.py` corrigidos aqui só chegam ao
  instalador novo. O terra recebe só o `ground/api.py` (o motivo do cliente) — **o vivo do bordo
  continua como está até o dono testar e liberar um instalador.**

## Veredito

🟢 **CONFIRMED com ressalvas**: a causa do radar cair e não subir está provada e as correções estão no
verde (**16/16** na 058 e **12/12** na 4b) — mas **o efeito real no radar só aparece depois do instalador
do bordo**, e a segunda falha (SRT `got: ack`) segue sem explicação.
