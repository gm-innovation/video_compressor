# 062 — A transmissão que cai sozinha ("ninguém assistindo") e a gravação que não desliga

**Feature:** `062-a-transmissao-que-cai-e-a-gravacao-que-nao-desliga`
**Dono (verbatim, 14/12/2026):** *"desmarquei a gravação da cam1 e apliquei no bordo, parece que continua
gravando e parou de transmitir! mesmo sem passar o tempo determinado (15 minutos), as câmeras estão
desligando e informando que não tem ninguém assistindo. investigue e inclua isso no plano, não esqueça de
utilizar o reversa"*.
**Estado:** requirements (antes da primeira linha de código — regra do Reversa).
**Antecessor:** 061 (capacidade medida) · **próximo:** clarify → plan → to-do.

## O que foi MEDIDO (a prova de cada sintoma — nada estimado)

| # | Sintoma do dono | Prova (`arquivo:linha` / medição) |
|---|---|---|
| 1 | "sem passar o tempo determinado (**15 minutos**)" | `transmissoes.segundos_max = 900` nas 3 câmeras da bancada — e as sessões de HOJE morreram em **75–100 s**: 11:40:08→11:41:45 · 11:43:23→11:44:38 · 11:47:14→`sem_sinal` 11:48:54 |
| 2 | "informando que **não tem ninguém assistindo**" | o motivo é literal: `ground/api.py:898` `desejo, motivo = "parar", "ninguem esta' assistindo"` e `ground/agente_de_ordens.py:392` `estado, motivo = "parado", "parada (ninguem assistindo)"` |
| 3 | quem decide que ninguém assiste | `ground/api.py:860-898` (`_desejo_das_cameras`): `desejo="ligar"` **só** com transmissão viva (`estado IN ('pedida','no_ar')`); sem ela, `"parar"` — e o `desejo` sustenta o `ligar` do bordo |
| 4 | por que a sessão morre cedo | `ground/api.py:617` `SEGUNDOS_SEM_BATIMENTO = 60`; o batimento só corre na tela **`visualizar`** e com a aba **visível** (`app/app.js:3277`); `SEGUNDOS_SEM_RESPOSTA = 30` e `SEGUNDOS_ENTREGA_LENTA = 90` (`api.py:678/690`) fecham como `sem_sinal` |
| 5 | **os motivos reais** das últimas sessões (medidos na `transmissoes`) | "a tela do cliente foi fechada" · "o cliente saiu do sistema" · "a transmissao foi encerrada na tela do cliente" · `sem_sinal` ("a maquina de captura nao concluiu o pedido (sem resposta)") |
| 6 | "desmarquei a gravação … **continua gravando**" | a caixa do painel é o **PEDIDO**; o "HD: gravando" é a **MEDIDA do bordo** (`admin/admin.js:4360-4382`, via `/api/hd/catalogo`) — no print do dono a Cam1 está desmarcada e mesmo assim "HD: gravando" |
| 7 | "…e **parou de transmitir**" | relatório de saúde do bordo (`saude_bordo`, 08:44:03): `estado=problema`, **`cpu_pct=100`**, `envios_mortos` com a **Cam1** — *"a camera nao abriu: pode estar em uso por outro envio o[u desconectada]"*; o `individual` (vivos) só tem Radar (42,6 % CPU) e Cam2 (62,5 % CPU) |
| 8 | a raiz da disputa pela câmera | o **gravador** (`ground/gravacao_continua.py:1474-1490`, `comando_do_gravador`) abre o **mesmo dispositivo dshow** (`-f dshow -i video=<dispositivo>`) que o envio ao vivo — **dois processos para o mesmo device** |
| 9 | o admin diz "no ar" com a tela preta | `ground/api.py:2080` `"no_ar": bool(ready) and bool(tracks)` (prontidão do mediamtx) + `admin/admin.js:4584-4590` escreve o aviso "no ar" **antes** de qualquer quadro (o `estado-<id>` do player não existe no modal) |

## Critérios de aceite

1. Com a tela "Transmissões ao vivo" aberta e a aba visível, a sessão **vive os 15 min** do `segundos_max` —
   as câmeras não caem sozinhas antes disso.
2. Quando a sessão cair, a tela diz **quem** a encerrou e **por quê** (a tela do cliente / o bordo não
   respondeu), com o motivo vindo do `transmissoes.motivo` — nunca um "parada (ninguém assistindo)" genérico.
3. O "HD: gravando" e o **desmarque** do painel param de divergir: desmarcar a câmera e aplicar **encerra a
   gravação dela**, ou o painel diz por que não deu.
4. O envio ao vivo e a gravação da MESMA câmera **não disputam o dispositivo** — o envio não morre com
   *"a câmera não abriu: pode estar em uso por outro envio"*.
5. O painel do admin **não escreve "no ar"** quando não está chegando quadro (o aviso só depois do primeiro).
6. Com o PC de captura a 100 % de CPU e 3 envios + gravação, o **limite fica medido** (não sobra "é o CPU"
   como explicação).

## Fontes (medidas, não inventadas)

- `transmissoes` (o `segundos_max`, o `motivo`, o `batimento_em`) e `desejo_camera` (`ground/api.py:2037`).
- `saude_bordo.retrato` → `individual` (por envio) e `envios_mortos` (com o motivo do bordo).
- `ground/agente_de_ordens.py:340-400` (o bordo age na DIFERENÇA do desejo publicado).
- `app/app.js:3267-3300` (o batimento) e `ground/api.py:3064-3130` (`_vigiar_uma_vez`: sem_batimento,
  sem_resposta, bordo_mudo, por_tempo).

## Fora de escopo

- A capacidade do PC de bordo (quantas câmeras 720p30 ele aguenta) — medição separada, se o dono quiser.
- O isolamento por cliente (060) e a capacidade do terra (061).

## Dúvidas — RESPONDIDAS pelo dono em 14/12/2026 (ver `clarify.md`)

- **[D1 — RESPONDIDA]** *"são as duas coisas"*: as DUAS regras encerram (sair da tela > 60 s **e** bater o
  tempo determinado). A tela tem de dizer QUAL disparou — não o genérico "ninguém assistindo".
- **[D2 — RESPONDIDA]** *"estava funcionando gravação e transmissão ao mesmo tempo, só quero que volte a
  funcionar e resolva a quebra"*: é **regressão** — restaurar a operação simultânea.
- **[D3 — RESPONDIDA]** *"como eu vou saber? só sei o que te enviei"*: **decisão técnica**, não do dono
  (sai do que for medido na Fase 1/3).
