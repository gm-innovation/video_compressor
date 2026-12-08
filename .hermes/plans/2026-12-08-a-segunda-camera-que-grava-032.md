# Plano — 032 · a segunda câmera que grava não liga

**Pedido do dono (08/12/2026, com print da tela de admin):** *"marquei também 'USB Video (1)', mas no
bordo só está gravando o radar de óleo"* — os dois quadros estão marcados (`USB Video (1)` e
`Radar de Óleo`).

## O que eu medi (a causa, não o palpite)

1. **A ordem está certa e a lista chegou.** A config `hd_cameras` (v4) foi publicada com os **dois
   ids** e o bordo **aplicou** (16:07:03): *"gravacao das cameras do admin:
   `cam-device-pnp-usb-vid-534d-pid-2109-mi-00-6-37f`, `cam-device-pnp-usb-vid-345f-pid-2131-mi-00-6-f69`"*.
2. **O dispositivo da segunda câmera é encontrado.** O catálogo do bordo (16:11:55) traz a linha da
   `USB Video (1)` com `dispositivo: @device_pnp_\\?\usb#vid_534d&pid_2109&mi_00#6&37f61ad5...` —
   o problema **não** é achar a câmera.
3. **O que falta é o DESEJO da segunda câmera.** Essa mesma linha diz **`ligada: false`** e
   `gravando: false`. E aqui está a causa: `gravacao_continua.ligar()` (`ground/gravacao_continua.py:391`)
   escreve o arquivo do desejo **sem nome** (`_arquivo_do_desejo()` → `ligada.txt`) — e o desejo sem
   sufixo é **só da câmera "radar"** (`_sufixo_do_estado()`, `:830`). As câmeras que vieram depois têm
   o desejo próprio (`ligada-<slug>.txt`), que **ninguém escreve**. `_garantir_uma()` (`:194`) então
   responde `"desligada pelo desejo"` e **o laço do gravador da segunda câmera nunca sobe**.
4. **Ninguém percorre as câmeras ao ligar.** `aplicar_gravacao_continua` (`ground/api.py:1515`) chama
   `g.ligar()`/`g.desligar()` e nunca o `g.garantir()` (`:221`, o único que percorre as câmeras).
5. **A lista do admin fala em ID e o gravador de sempre fala "radar".** `cameras_de_gravacao()`
   (`:854`) devolve a lista publicada, que vem com os **ids do cadastro** (`cam-device-…`) — inclusive
   o **id da câmera do radar** (`…345f-pid-2131…`). O laço que grava de verdade roda com o nome
   `radar` (`camera()` = `LECSOR_HD_CAMERA` ou `CAMERA_PADRAO`), e é `radar` (sem sufixo) que tem o
   desejo (`ligada.txt`) e o gravador de pé (pid 11860). Nada mapeia o id da câmera do radar de volta
   para `radar` — por isso o próprio catálogo do radar chega em terra com **`ligada: false`**
   (a linha do catálogo é a do id, não a do "radar").

**Em uma frase:** o bordo sabe que a `USB Video (1)` deve gravar (`hd_cameras` aplicado), mas o
interruptor de gravar só escreve o "ligado" para o `radar` — a câmera nova fica sem ordem, e a câmera
do radar tem **duas identidades** (o id no catálogo e o nome `radar` no gravador).

## O que NÃO mudar

- O radar continua gravando como hoje (pasta plana, sem sufixo) — o acervo instalado não muda.
- A lista vazia continua valendo como "a instalação decide" (`LECSOR_HD_CAMERAS`).
- Casa câmera continua com a sua pasta (`blocos/<camera>/`), o seu pid e o seu bloco.

## Fases

**Fase 1 — P0 · o desejo é de TODAS as câmeras que gravam, e o radar volta a se chamar `radar`.**
(a) `cameras_de_gravacao()` normaliza: o id do cadastro que **é** a câmera do radar
(`resolucao()["camera"]`) entra na lista como `radar` — e não como o id cru (senão o radar vira duas
identidades: o laço de verdade `radar` e uma linha de catálogo presa no id).
(b) `ligar()`/`desligar()` escrevem o desejo para **cada** câmera da lista (o radar sem sufixo, as
outras com o seu) — hoje escrevem só o do radar.
(c) A aplicação de `hd_cameras` chama `garantir()` logo depois (a câmera que entra na lista sobe o laço
**na hora**, sem esperar a rodada seguinte) e o desligar derruba **todos** os laços.
Prova: `tests/test-a-segunda-camera-que-grava.py` — duas câmeras, ligar, **os dois laços de pé**;
antes do conserto falha (medido: 1), depois passa (2).

**Fase 2 — P1 · o desligar não pode deixar órfão.**
`desligar()` desliga **todas** as câmeras (hoje desligaria só o radar e a segunda ficaria gravando
para sempre) — o inverso do defeito, com prova no mesmo teste.

**Fase 3 — P2 · a tela diz por câmera.**
O `hd_catalogo` já carrega as duas linhas; o cartão do HD no admin (e a tela do bordo) passa a dizer
`gravando` / `desligada` **por câmera**, para o defeito não voltar invisível (`ligada: false` não
aparecia em lugar nenhum).

**Fase 4 — P0 · o selo do HD parou de mentir ("parado" com a gravação em curso).**
2ª queixa do dono, no mesmo dia, com a tela do admin na frente: *"as imagens do radar estão sendo
gravadas no hd, mas no painel admin está como 'parado'"*. Medido no retrato do bordo (`DESKTOP-78DSH57`,
16:37:49): o disco `C:\` com **33 blocos** e o último escrito às 13:37:47, **segundos** antes do retrato
— a gravação estava acontecendo, e o selo dizia "parado". A causa: o cartão escolhe o selo pelo campo
`gravando` da linha do disco (`emUso = discosDoBordo.find(d => d.gravando)`), e a linha que o bordo
publica no retrato (`saude_do_bordo._discos()`) **não levava esse campo** — o `find` cai no primeiro
disco e o selo escreve "parado" sempre, com gravador ou sem. Conserto: a linha passa a publicar
`gravando` com a **medida** do gravador (`gravacao_continua.gravando_agora()` por câmera: desejo + laço
de pé + bloco recente) e `False` quando não há medida (nunca inventado). Prova:
`tests/test-o-selo-do-hd-diz-a-verdade.py` — VERMELHO antes (5 falhas: o campo não existia), VERDE
depois (8 provas). O retrato é **gerado pelo bordo**: o selo só fica certo no PC de captura com o app
que tem este conserto.

## Prova e entrega

- Regressão: `python tools/regressao-0130.py --rapido` (0 falhas) + o teste novo.
- Sem bump (regra do dono: o release é depois do teste dele).
- Deploy do lado terra (`ground/*.py` + `admin/admin.js` por `scp`, md5 conferido, `pipeline-api`
  reiniciado) e o instalador do bordo fica para o próximo pacote — **o conserto do gravador é código
  do BORDO**, então o PC de captura precisa do app novo para gravar a segunda câmera.

## O que é do dono (declarado, não é defeito)

O conserto acima é no **bordo**: sem instalar o app com o conserto no `DESKTOP-78DSH57`, a segunda
câmera continua sem gravar (o app que está lá não tem a correção).
