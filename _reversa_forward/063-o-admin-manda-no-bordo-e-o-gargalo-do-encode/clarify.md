# 063 — Clarify (as decisões do dono e as técnicas)

**Dono:** Alexandre · **Data:** 14/12/2026 · **Estado:** clarify fechado (as 3 dúvidas resolvidas), pronto
para o `plan` — sem uma linha de código antes do `aprova`/`CONTINUAR`.

## D1 — Que faixa de `fps` e de `resolucao` o admin pode escolher? (decisão do dono, 14/12/2026)

> *"precisamos garantir que o que o admin definir será aplicado no bordo, tanto fps, quanto bitrate, tempo
> de transmissão, qual câmera precisa gravar, etc..."*

**Decidido:** a faixa do produto é **`fps` 1–30** — o próprio código já fixa a lei ("30 fps: menos de 30 fica
ruim, 60 gasta banda", `ground/ingestao.py:230`) — e **`resolucao` em 640x480 / 1280x720 / 1920x1080**, com o
padrão de fábrica **30 / 1280x720**. O que o admin publicar **manda**; `LECSOR_HD_FPS`/`LECSOR_HD_RESOLUCAO`
deixam de ser a fonte e viram só o padrão de fábrica (o mesmo tratamento que o `bitrate` já teve, que hoje vem
do `cameras.alvo`).

## D2 — Ao estourar o teto de carga do bordo: **recusar** ou **enfileirar**? (decisão técnica)

**Decidido:** **recusar com o motivo** (P0) — o bordo **não** pode derrubar o que já está no ar para caber mais
um, e a **gravação do HD tem prioridade** sobre um envio ao vivo extra. A fila (esperar a vaga) fica como P2,
só se a recusa incomodar em campo.

**Por que:** o pedido do dono é *"não travar tudo"*; recusar com o motivo é o comportamento mais seguro e é o
que o bordo já sabe fazer quando a câmera está ocupada (`_camera_em_uso`, `ground/ingestao.py`) — não existe
vaga, não força.

## D3 — O `h264_qsv` é **padrão** ou **interruptor do admin**? (decisão técnica)

**Decidido:** **padrão, com fallback automático** para o `libx264`. O encoder **não** é decisão de negócio — o
dono escolhe *qualidade/bitrate/tempo*, não o codec. Se o QSV falhar em campo (device, driver, perfil), o
bordo cai sozinho no software e **registra o motivo**, sem depender de release nova.

## Estado do Reversa

- `requirements` fechado · `clarify` fechado por este arquivo · **próximo:** `plan` (o `roadmap.md`) → `to-do`
  (`actions.md`) → só então código, com o `aprova`/`CONTINUAR` do dono.
