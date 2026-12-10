# 053 — actions (arquivo por arquivo)

- **`ground/api.py`** — `/api/transmissao/iniciar`:
  - `eh_observador = u["papel"] == PAPEL_OBSERVADOR` entra na lista de quem pede; `quem` passa a poder ser
    `"observador"` (a auditoria registra `transmissao_pedida … — observador`).
  - a mensagem do 403 ficou: *"quem inicia a transmissao e' o cliente, o observador (radar de oleo e FLIR) ou a
    operacao (admin/operador/tecnico) acompanhando"*.
  - **nova checagem de TIPO** logo depois do `pode_ver_camera`: `if u["papel"] == PAPEL_OBSERVADOR and not
    pode_o_observador_ver(cam): 403 "o observador (Petrobras/IBAMA) pede apenas o radar de oleo e a camera
    FLIR — esta camera nao e' dele"`. Sem ela, o `pode_ver_camera` (que para o observador é "tudo") deixaria
    abrir uma câmera comum pelo id.
- **`app/app.js`**:
  - `:90-92` — os dois botões aparecem para `cliente` **e** `observador`.
  - `abrirObservador()` — não esconde mais os botões; define os `title` (*"Ligar o radar de óleo e a câmera FLIR
    das embarcações marcadas"*) e o chip da conta (*"Observador (Petrobras/IBAMA) · radar de óleo e FLIR de todas
    as empresas"*).
  - `desenharTela()` — o subtítulo da tela de visualizar vira, para o observador, *"Você vê o radar de óleo e a
    câmera FLIR de todas as embarcações — e nada mais."*
  - `ligarTodasAsCameras()` — para o observador o escopo é `embarcacoesDaConsulta()` (as **marcadas**); sem nada
    marcado ele avisa e não pede nada. O cliente segue com a carteira inteira (043).
- **`tests/e2e-ligar-todas-no-observador.py`** — **novo**: 13 checagens de tela (botões visíveis, título,
  subtítulo, chip, grade só radar/FLIR, as 3 sessões do tipo dele das 2 marcadas, a câmera comum fora,
  "Desligar todas", desmarcar muda o alcance, nada marcado avisa, 0 erro de JS).
- **`tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py`** — a checagem do 403 virou: o observador
  **pede** (201, sessão dele, plateia sustenta o LIGAR, auditoria registra) e continua **recusado (403)** numa
  **câmera comum**; o admin segue pedindo (201).
- **`.hermes/plans/2026-12-10-ligar-todas-no-observador.md`** — o plano (aprovado com emenda).
- **`scratch/run-053-{verde,vermelho}-{e2e,aovivo}.txt`** — as provas.
