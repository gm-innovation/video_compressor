# 058 — o radar do gravador lê o relé (e o cliente para de ler o defeito do terra)

## requirements (o que o dono pediu, verbatim)

- 11/12/2026: *"estrou tentando testar a câmera do radar de óleo e não está rodando!"*
- 11/12/2026: *"pro cliente também não está subindo a imagem do radar de óleo, é um problema crítico!"*
- 11/12/2026: *"mas a regra é poder gravar e transmitir ao mesmo tempo"*
- 11/12/2026: *"e como impedir que isso aconteça novamente?"*

## O que foi MEDIDO (logs do PC de captura, `D:\log`, 11/12/2026)

| quando | log | o que diz |
|---|---|---|
| 10:09:24 | `…vid-345f…-1796994561.log` | `Could not run graph (sometimes caused by a device already in use by other application)` + `Error opening input file video=@device_pnp_…vid_345f…` |
| 10:14:28 | `…vid-345f…-1796994861.log` | `SRT.cn: processConnectResponse: CONFUSED … got: ack` + `Connection to srt://187.127.60.250:8890 … failed: I/O error` |
| 10:52:52 → 10:54:49 | `repasse-…-345f….log` | o envio do relé ao terra (`saida 1285 kbps`, a cada ~31 s) **para de ser medido** e nunca volta |
| 10:54 | `…vid-345f…-1796997288.log` | de novo `device already in use` — no MESMO minuto em que o relé morre |

No terra: o `path` do radar ausente do mediamtx com sessão `no_ar`, e a `ingestoes` **do terra** (id 207,
reescrita 10:54:49) alimentando a tela do CLIENTE com *"esta maquina nao e' a de captura"*.

## Causa-raiz (2 defeitos de código)

- **(A)** `ground/ingestao.py` — `ligar_camera` (ramo `dshow`) chamava `ao_vivo` **sem `camera_id`**. Sem
  o id do cadastro, `_rele_do_gravador(None)`/`dono_da_camera("")` davam **False** → o vivo não sabia que
  a câmera era a do gravador, caía em `_camera_em_uso` + **`liberar_camera()`** (que mata quem segura o
  dispositivo) e abria o `dshow` direto. O próprio código dizia que esse caminho matava o gravador
  (`ingestao.py:1226-1229`, "5 blocos de 1 s e o laco morto — medido no PC real do dono").
- **(B)** `ground/api.py` — o `motivo` de cada câmera no `/api/cameras` vinha da tabela `ingestoes`
  **do terra** (que só tem testes locais do terra), então o cliente lia *"esta máquina não é a de
  captura"* como se fosse defeito do bordo. Mesma classe da 057 (a tela lia a coisa errada).

## Regra do produto que isto materializa

"Gravar e transmitir ao mesmo tempo" só é verdade pelo **relé**: o gravador segura o `dshow` 24 h e
publica no mediamtx local; o vivo **lê** esse fluxo. O vivo nunca pode abrir o dispositivo do gravador.
