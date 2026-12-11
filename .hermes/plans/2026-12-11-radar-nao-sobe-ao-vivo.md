# O radar de óleo não sobe no "testar ao vivo" (plano)

**Pedido (dono, verbatim, 11/12/2026):** *"estrou tentando testar a câmera do radar de óleo e não está rodando!"*
(+ print do player do admin: **preto**, "aguardando o bordo ligar esta câmera…").
**Status:** PLANO — nada de código antes do "aprovado".

## O que foi MEDIDO (a VPS-terra é a testemunha; arquivo:linha)

### 1. O bordo NÃO publica o radar no terra — mas publica as outras duas

`v3/paths/list` do mediamtx do terra (`127.0.0.1:9997`), 13:19 UTC:

| caminho | ready | tracks | origem |
|---|---|---|---|
| `…-534d-pid-2109-mi-00-6-253` (Cam2) | true | H264 | srtConn |
| `…-534d-pid-2109-mi-00-6-37f` (Cam1) | true | H264 | srtConn |
| `vps-sintetica` | true | H264 | srtConn |
| **`…-345f-pid-2131-mi-00-6-f69` (Radar de Óleo)** | **ausente** | — | — |

No log do mediamtx, o caminho do radar só aparece como
`closed: no stream is available on path '…345f…'` (o cliente e o admin pedindo e não achando). O radar
**publicou por último às 11:05:56** de hoje (`docker logs`: 6 publishes no dia, o último 11:05:56) — das
13:08 às 13:19, **nenhum**.

→ **Não é o player, não é a senha, não é permissão: o fluxo do radar não chega ao terra.** Cam1 e Cam2,
do MESMO bordo (mesmos IPs 189.1.136.122 / 191.190.39.68), chegam.

### 2. O bordo diz "no ar" e não está (o terra não vê)

`estado_bordo` (o que o bordo CONTA) para o radar: `estado='no_ar'`,
`motivo='no ar por ordem de quem assiste'`, `gravando=1`, `versao_desejo=252` (13:14:38). O terra,
porém, não tem o fluxo. O bordo mede "no ar" pelo que ELE aceitou (`ligar` local respondeu 200 — a
memória `LIGADOS` do `agente_de_ordens.py`), **não** pela publicação SRT de fato.

### 3. O radar É a câmera que o GRAVADOR segura 24h

`hd_catalogo` (o `resumo()` que o bordo publica) para o radar:

```
camera: radar · ligada: true · gravando: true · gravador_de_pe: true · laco_pid: 13164
dispositivo_origem: cadastro · relay: true
relay_fluxo: gravador-cam-device-pnp-usb-vid-345f-pid-2131-mi-00-6-f69
relay_url:   rtsp://127.0.0.1:8554/gravador-cam-device-pnp-usb-vid-345f-pid-2131-mi-00-6-f69
blocos: 3867 · segundos_sem_bloco: 4.2
```

`hd_cameras` (config aplicada, `maquina=DESKTOP-78DSH57-dd02cbca`):
`…-534d-pid-2109-mi-00-6-37f, …-345f-pid-2131-mi-00-6-f69` → **gravam Cam1 E o radar**.
O gravador abre o `dshow` do radar 24h; o vivo tem de **ler o relé** (`rtsp://127.0.0.1:8554/gravador-…`),
nunca reabrir o dispositivo (`gravacao_continua.py:81-90`, `ingestao.py:999-1014`).

### 4. O recado ERRADO que o CLIENTE vê (print do dono, 11/12/2026)

O painel do cliente do radar mostra, em vermelho: *"esta maquina nao e' a de captura: esta camera abre
no PC de bordo — ligue por ordem para o bordo (a tela do lado terra so' envia a ordem)"* — e Cam1/Cam2
mostram imagem. Essa frase **só existe em `ground/ingestao.py:517`** (`_motivo_da_falha`, quando o ffmpeg
diz `unknown input format: 'dshow'`) — ou seja, é o erro de um envio tentado **no próprio terra** (Linux,
sem dshow). Medido no banco do terra, tabela `ingestoes`:

| id | câmera | estado | atualizado | erro |
|---|---|---|---|---|
| 207 | **Radar de Óleo** | **erro** | 11/12 10:14:27 | "esta maquina nao e' a de captura…" |
| 206 | Cam2 | no_ar | 11/12 10:21:44 | "esta maquina nao e' a de captura…" |
| 205 | Cam1 | no_ar | 11/12 10:21:51 | "esta maquina nao e' a de captura…" |

A tela do cliente mostra `c.motivo` quando a câmera **não** está `no_ar` (`app/app.js:692`) — e o
`motivo` que o terra publica para o radar é esse erro local obsoleto. Cam1/Cam2 têm a MESMA linha no
banco, mas ficaram `no_ar` (o fluxo do bordo chega) → o aviso fica escondido e a imagem aparece.
→ **Segundo defeito de exibição:** o terra alimenta o `motivo` da câmera com um erro de captura
**local e velho**, que não diz nada sobre o bordo. O cliente lê um recado que não é dele.

## Os dois defeitos de código ENCONTRADOS (confirmados no repo)

**(A) `ligar_camera` NÃO passa `camera_id` para o `ao_vivo`** — `ground/ingestao.py:804-808`
(igual em `v0.64.0` e em `HEAD`; o `grep`/`git show` confirmam). Consequência: em `ao_vivo`,
`_rele_do_gravador(camera_id=None)` (`ingestao.py:1225`) → `dono_da_camera("")` → **False** →
o caminho do relé NÃO é reconhecido ali, e o vivo cai no `elif` (`ingestao.py:1232-1250`):
`_camera_em_uso()` + **`liberar_camera()`** — que é exatamente o que o comentário do próprio código diz
que **matava o gravador** ("5 blocos de 1 s e o laco morto — medido no PC real do dono",
`ingestao.py:1226-1229`). O `camera_id` do relé só chega depois, por dentro do `iniciar` (via
`camera_id=fluxo_id`), tarde demais para pular o `liberar_camera`.

**(B) `resumo()` publica o `relay_fluxo`/`relay_url` da câmera ERRADA** —
`ground/gravacao_continua.py:1318` chama `fluxo_do_relay()`/`url_do_relay()` **sem o nome da câmera**;
elas caem em `camera_id()`, que é sempre a do RADAR. Medido: o catálogo do **Cam1** veio com
`relay_fluxo = gravador-…-345f…` (o do radar). Prova de que a identidade do relé é por câmera — e de que
já erramos isso uma vez (`gravacao_continua.py:226-230`).

## Hipótese de causa-raiz (a confirmar no log do bordo)

O vivo do radar cai no `liberar_camera()` (defeito A) → derruba o ffmpeg do **gravador** do radar (o
"5 blocos de 1 s" do dono) → o relé morre → o vivo do radar não tem de onde ler → **não publica no terra**;
e o agente do bordo segue contando "no_ar" (item 2), então a tela não mostra a falha. Cam2 não grava (não
tem relé) e Cam1... **é o ponto a fechar**: por que Cam1 (que TAMBÉM grava) sobrevive.

## Fases

### Fase 1 — fechar a causa no bordo (P0, sem código ainda)
Coletar no PC de captura (`DESKTOP-78DSH57`, `%LOCALAPPDATA%\Programs\LECSOR\resources\servidor`):
1. `ground\hd\log\gravador.log` (o radar reiniciou? "received signal 15"?);
2. `ground\hd\log\gravacao-continua.log` e `ground\hd\gravador*.pid`;
3. `ground\ingestao.log`/`api.log` do radar (`a camera nao abriu: pode estar em uso`);
4. `sqlite3`/python no banco do bordo: as últimas 10 `ingestoes` do radar (`estado`, `fonte`, `pid`).
   **Saída:** 📄 1 lauda com a MEDIDA que diz se o gravador foi morto pelo `liberar_camera` (defeito A).

### Fase 2 — o vivo do gravador NUNCA passa por `liberar_camera` (P0)
Passar `camera_id=cam["id"]` no `ligar_camera` (`ingestao.py:804`) **e** usar o MESMO `camera_id` na
checagem do `ao_vivo` (`ingestao.py:1225`, `_rele_do_gravador`), de modo que a câmera do gravador pule o
`_camera_em_uso`/`liberar_camera` por inteiro. Teste vermelho antes (o `liberar_camera` chamado quando não
deve), verde depois.

### Fase 3 — a tela diz o motivo CERTO (P0 para o cliente, não só o relé)
**(3a) O `motivo` da câmera sai do bordo, não do teste local do terra.** `ground/api.py:5541-5548` monta o
`motivo` de CADA câmera a partir da tabela `ingestoes` **do terra** (a última linha daquele `fluxo_id`) —
que só tem os testes locais do terra (o erro "esta maquina nao e' a de captura", id 207/206/205). É a
mesma classe do defeito da 057: a tela lia o `no_ar` (prontidão do mediamtx) e não o ESTADO DO BORDO.
A fonte certa é `estado_bordo` (o que o bordo conta: `estado`/`motivo`) — com o `ingestoes` local apenas
como último recurso, e nunca com recado de máquina errada. Teste vermelho hoje é medível: o radar
publica `motivo = "esta maquina nao e' a de captura…"`.
**(3b) O relé tem IDENTIDADE por câmera.** `gravacao_continua.py:1318`: `fluxo_do_relay(nome)`/
`url_do_relay(nome)` no `resumo()`. Teste: dois gravadores, cada catálogo com o SEU `relay_fluxo`
(o vermelho já é medível hoje: o catálogo do Cam1 publica o relé do radar).

### Fase 4 — o bordo conta a VERDADE sobre o "no ar" (P1) — **FEITO (Fase 4b, 11/12/2026)**
O agente não pode dizer `no_ar` só porque o `ligar` local respondeu 200: a medida do "no ar" tem de ser a
publicação viva (o mediamtx do bordo / o processo), como já se faz com `gravando_medido`. Sem isso a tela
mente (item 2) — e é o que fez o radar parecer "no ar" para o admin.
**Feito:** `_no_ar_medido(fluxo_id)` lê o `/v3/paths/list` do mediamtx DESTA máquina; com a flag ligada e o
fluxo ausente o bordo conta `erro` com o motivo escrito; sem medida (`None`) o motivo declara a dúvida.
Prova: `tests/test-o-bordo-conta-o-no-ar-medido.py` (**12/12**, vermelho no HEAD).

### Fase 5 — prova e fecho (P0)
Prova de tela no navegador (Playwright, `channel="chrome"`): o radar sai do preto no "testar ao vivo";
`tests/` novo verde e o HEAD vermelho; deploy na VPS (3 arquivos) + o instalador do BORDO (é o bordo que
precisa da correção — `desktop/construir-instaladores.sh`). Sem bump/release até o teste do dono.

## Pendências / limites declarados
- **O bordo roda 0.64.0** (o terra, 0.66.0): o `camera_id` ausente está nas DUAS (medido por `git show`),
  então a correção vale para o bordo — mas **o instalador do bordo tem de ser reemitido** para valer.
- **A causa-raiz só fecha com o log do bordo** (Fase 1) — não vou afirmar antes de ver.
- A tela do cliente/admin mostra o `no_ar` do **terra** (mediamtx), então ela já está "certa" hoje.
