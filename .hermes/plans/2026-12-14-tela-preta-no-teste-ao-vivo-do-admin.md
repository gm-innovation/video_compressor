# Plano — Tela preta no "testar ao vivo" do admin (Cam1)

> **ABSORVIDO pela rodada 062** (14/12/2026, à tarde) — o nó é o mesmo: o gravador abre o mesmo `dshow` do
> envio. Plano vigente: `.hermes/plans/2026-12-14-transmissao-que-cai-e-gravacao-que-nao-desliga.md`
> (Reversa: `_reversa_forward/062-a-transmissao-que-cai-e-a-gravacao-que-nao-desliga/`).

Data: 2026-12-14 · Autor: Hermes (pedido do Alexandre) · **Status: aguardando "aprovado"**

## O que foi MEDIDO (não é hipótese)

**1. O envio da Cam1 está MORTO no PC de captura.** O relatório de saúde do bordo
(`saude_bordo`, `DESKTOP-78DSH57`, app 0.67.0, recebido 2026-12-14T11:44:03Z = 08:44:03):

- `estado = "problema"`, **`cpu_pct = 100.0`**
- `individual` (envios VIVOS) = **só 2**:
  - Radar de Óleo — `no_ar`, 1239,5 kbps, 29,7 fps, **cpu 42,6 %**
  - Cam2 — `no_ar`, 895,7 kbps, 30,1 fps, **cpu 62,5 %**
- `envios_mortos` = **36**, e o mais novo é a **Cam1**:
  `{"ingestao_id": 583, "camera_id": "...534d-pid-2109-mi-00-6-37f", "rotulo": "Cam1",
    "motivo": "a camera nao abriu: pode estar em uso por outro envio o[u desconectada]"}`

**2. A Cam1 nem chega ao mediamtx.** `GET :9997/v3/paths/list` traz só
`...345f...` (radar) e `...253...` (Cam2) `ready=True`; o `...37f...` (Cam1) **não está na lista**.
Logo não há o que o player do admin tocar → **tela preta**.

**3. Medição anterior do mesmo envio:** Cam1 com `velocidade = 0,56` (roda a 56 % do tempo real,
16,6 fps) contra Cam2 `1,0` (30,1 fps) — coerente com o PC a **100 % de CPU**.

**4. A janela do teste ao vivo MENTE.** `admin/admin.js:4584-4590`: o aviso
"no ar — a transmissão para quando você fechar esta janela" é escrito **assim que `ligar()`
é chamado**, antes de qualquer quadro; e o status real do player
(`fronts/video.js` → `marcar('estado-'+id)`) não tem elemento no modal (o id é `adm-cam-<id>`),
então é descartado. Resultado: tela preta com "no ar" verde por cima.

**5. `no_ar` não é quadro.** `ground/api.py:2080`:
`"no_ar": bool(p.get("ready")) and bool(p.get("tracks"))` — é a prontidão do mediamtx, não
a confirmação de que existe imagem.

## Fase 1 — (P0) Liberar a câmera no PC de captura — SEM CÓDIGO

O erro "a câmera não abriu: pode estar em uso por outro envio" é acesso exclusivo do dshow:
um ffmpeg anterior ficou com o dispositivo `USB Video (1)` (Cam1) preso.

- Fechar a janela de teste e **reiniciar o app de captura** (ou, no Gerenciador de Tarefas,
  encerrar os `ffmpeg.exe` restantes que seguram `USB Video (1)`).
- Religar a Cam1 pelo admin.
- Confirmação da cura: `...37f...` volta a aparecer em `paths/list` e a Cam1 entra em
  `individual` no relatório de saúde.

## Fase 2 — (P0) A janela do teste ao vivo não pode mentir

- O modal passa a refletir o **estado real do player** (`fronts/video.js`), com um
  `estado-<id>` dentro do modal (ou callback de estado), no lugar do texto fixo.
- O aviso "no ar" só aparece **depois do primeiro quadro** (o `video.js` já tem a régua:
  `vigiar()` compara `currentTime`); antes disso: "conectando / aguardando imagem".
- Se o envio estiver morto, o modal diz o motivo do bordo (ex.: "a câmera está em uso por
  outro envio — a imagem não vai subir") em vez de preto mudo.

## Fase 3 — (P1) O cartão da câmera mostra o envio morto

- A tela "Empresas e configuração" usa os `envios_mortos` do relatório de saúde do bordo
  (já chegam em `saude_bordo.retrato`) para marcar a câmera com o motivo e a ação ("religar").
- Hoje o cartão só olha `no_ar` (prontidão do mediamtx) — foi o que fez a Cam1 aparecer
  "no ar" com o envio morto.

## Fase 4 — (P1) O dispositivo tem de ser liberado quando o envio cai

- No PC de captura, garantir que o ffmpeg do envio é encerrado e o dshow fechado quando o
  envio termina por erro (hoje um envio morto continua segurando o dispositivo e derruba o
  próximo — foram 36 envios mortos, com o mesmo "em uso por outro envio" repetido).
- Medir antes/depois: nº de `envios_mortos` por hora.

## Fase 5 — (P2) Prova

- Reproduzir a cadeia inteira (abrir o teste ao vivo da Cam1 no admin com o envio vivo e com
  o envio morto) e anexar: o JSON do bordo, o `paths/list`, o print do modal nos dois casos.

## Fora de escopo (declarar)

- Baixar a CPU do PC de captura (2 encoders já somam ~105 % de um núcleo) — é capacidade do
  PC de bordo, não deste bug; entra em medição separada se o dono quiser.
