# 035 — O envio que não volta depois do reinício, e a agulha da fita

Dono, 08/12/2026 (2 prints): *"a cam 1 não transmite mais no player de transmissão ao vivo, e na tela de
gravações o funcionamento da agulha na fita está instável, às vezes funciona, às vezes não"*.

## D1 — O ENVIO NÃO VOLTA DEPOIS DO REINÍCIO (medido)

Medido no lado terra (`ingestoes`, 08/12/2026 **16:26:45**), os quatro fluxos da `bancada`:

| id | rótulo | estado | erro | última medida |
|---|---|---|---|---|
| 192 | **USB Video (1)** | `parado` | “o envio caiu quando o servico foi reiniciado” | — (nunca mediu) |
| 193 | USB Video (2) | `parado` | o mesmo | 577,4 kbps · 30,0 fps · 139,9 s |
| 196 | Radar de Óleo | `parado` | o mesmo | 1.561,2 kbps · 30,0 fps · 151,2 s |
| 197 | AFN-USB | `parado` | `null` | 81,3 kbps (de **26/11**) |

**A causa:** `ground/ingestao.py::limpar_vivos_mortos()` (`:1547`) — que roda quando o serviço sobe —
encontra o ffmpeg morto (o app do bordo foi **reiniciado**, foi o que a marca do `16:26:45` registra) e
**só marca** os fluxos como parados: *“marca como parado o envio que ficou 'no_ar' mas cujo ffmpeg morreu
(ex.: reinicio da API)”*. Não existe passada que **retome** — então o que o admin tinha “no ar” não volta
sozinho, e é isso que o dono vê como “não transmite **mais**”.

**Os quase-certos:** marcar é certo (sem isso a câmera parecia ocupada para sempre). **O que falta:** na
mesma subida, **religar** os fluxos que estavam no ar e cuja câmera continua ativa — do mesmo jeito que o
`aplicar_hd_cameras` da 032 religa a gravação contínua.

**Correção (P0):** em `limpar_vivos_mortos()` (ou numa `retomar_os_que_estavam_no_ar()` chamada logo
depois), os fluxos que estavam em `no_ar`/`iniciando`, com o ffmpeg morto, com a câmera **ativa** e
`local='bordo'`, voltam por `iniciar(...)` — a mesma função de sempre, com o mesmo rótulo/alvo. Os de
câmera desativada/removida **não** voltam. Medida: `/api` do bordo com os fluxos de volta em `no_ar`.

## D2 — A AGULHA DA FITA (a medir antes de mexer)

“Às vezes funciona, às vezes não” não é medida: pode ser o arraste (a seleção), o tique do “agora”
(`tiqueDoAgora`, `app/app.js:1182`), a agulha do vídeo (`agulhaDoVideo`) ou o toque/clique de 1 px que o
`blocoDoCursor` (`:1132`) trata. **P0:** uma sonda no navegador real (o padrão da sonda 025, que mediu o
`#ldd-agora` a cada 45 s) medindo por **10+ cliques e arrastes** o que muda o quê — só depois apontar e
corrigir a causa. **Sem medida, é “NÃO MEDIDA” — nunca “OK”.**

## Fora de escopo

- O `AFN-USB` (id 197): `parado` desde **26/11**, sem erro — câmera fora; estado normal, não é defeito.
- O nome dos blocos e o gravador (032), o painel do bordo (033) e o trecho por câmera (034) — fechados.
- **É código do bordo** (o `limpar_vivos_mortos` corre no app de captura): a correção só vale no PC de
  captura com o app novo (**0.63.0**).
