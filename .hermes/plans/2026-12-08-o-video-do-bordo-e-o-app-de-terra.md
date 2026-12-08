**Status:** APROVADO (08/12/2026) — **Fase 1 feita e medida** (o medidor parou de mentir), **Fase 2 feita**
(o pacote de terra Linux compilado e os dois publicados), **Fase 3 com o diagnóstico corrigido pela medida**
(o destino do bordo NÃO estava vazio no uso real — o retrato chega pela mesma instalação: o que falta é o
log do bordo, que mora no PC de captura). **Fase 4 (o piloto) é do dono.**

> **Prova vermelha → verde (o método do Reversa, 08/12/2026):** o teste `tests/test-a-verdade-do-no-ar.py`
> roda o ANTES e o DEPOIS com a correção guardada por `git stash`:
> - **ANTES** (`git stash` das 4 fontes): **FALHA** — `ingestoes_no_ar` devolvia **29** (os mortos inclusos) e
>   a chave `envios_mortos` **nem existia** no retrato (`KeyError`).
> - **DEPOIS**: `A-VERDADE-DO-NO-AR_OK — 13 provas` (no ar **3**, mortos **26**, telemetria listando só o
>   agora, motivo gravado mesmo partindo de `erro=''`).

# O vídeo do bordo não chega ao lado terra — e o app de terra não existe publicado

> Data: 2026-12-08 · Rodada **031** (SEM bump: a próxima versão sai só depois do seu teste) · Repo: `lecsor-pipeline-video`
> Artefato do Reversa: `_reversa_forward/031-o-video-do-bordo-e-o-app-de-terra/`
> Ordem do dono: `requirements → clarify → plan → to-do` fecham ANTES da primeira linha de código.

## O que o dono pediu (08/12/2026 — VERBATIM)

> "okay, o teto de transmissão está em 15 minutos, 50gb de cota de gravação, câmeras que gravam USB Vídeo (1) e Radar de Óleo, preciso saber se isso realmente está funcionando corretamente, e onde está o app de terra que vou instalar em vps, servidor local ou nas?" · "crie o plano de correção"

## O que está MEDIDO hoje (prova, não opinião)

| # | Fato medido | Onde foi medido |
|---|---|---|
| 1 | A configuração **está aplicada** no bordo: `hd_cameras` v4 = `USB Video (1)` + `Radar de Óleo`, `hd_cota_gb` v4 = **50**, `teto_s` v1 = **900 s (15 min)**, `gravacao_continua` = **1** | `config_bordo` (banco da VPS, embarcação `bancada`) |
| 2 | O bordo **está vivo e falando**: `DESKTOP-78DSH57`, app **0.59.0**, `estado: ok`, `ffmpeg` 9.0.2 presente, `mediamtx` ativo (1 caminho), `banco ok` | `saude_bordo`, última linha — 08/12 14:46:42Z (11:46 local) |
| 3 | O painel mostra **`Câmeras: 7 · no ar: 0 · ativas: 6`** — nenhuma câmera no ar | print do dono (08/12) + `retrato.banco` |
| 4 | As **25** ingestões do bordo voltam **todas** com `estado: "erro"` e o processo **morto** (`processo: "NoSuchProcess"`); só **2** medem (1.566,6 e 1.579,8 kbps a 30,0/29,9 fps) | `retrato.individual` |
| 5 | `erros_24h = 0` — nenhuma linha guardou **motivo** de erro: a queda é **silenciosa** | `retrato.banco.erros_24h` |
| 6 | O contador `ingestoes_no_ar` = **25** usa `estado NOT IN ('parado','fim')` — **conta `erro` como "no ar"** (o número mente) | `ground/saude_do_bordo.py:389` e `:168` |
| 7 | A mensagem some porque `COALESCE(erro, 'o envio caiu...')` **não cobre `erro=''`** (string vazia escapa do `COALESCE`) | `ground/ingestao.py:1561` |
| 8 | O campo **`Lado terra` da embarcação está vazio** (`terra_url = ''`) — e o destino do bordo vem da **CHAVE** (`licenca.base_do_terra()` vence a instalação) | `embarcacoes.terra_url` (VPS) + `ground/agente_de_ordens.py:128-140` |
| 9 | O app de terra **Windows existe** (`dist/terra-windows/lecsor-terra-0.59.0-windows.zip`, 64.547.089 B, 08/12 11:37); o **Linux não foi compilado** (`dist/terra-linux-*` não existe) | `dist/` + `desktop/construir-instalador-terra.sh:22` |
| 10 | A release `v0.59.0` tem **só** `LECSOR-0.59.0-x64.exe` — **nenhum** pacote de terra | API do GitHub `releases/tags/v0.59.0` |
| 11 | `varredura: "nenhuma varredura desde que o sistema subiu"` — o "refazer varredura" nunca rodou | `retrato.varredura` |

**O que eu NÃO medi (e por isso NÃO afirmo):** **por que** o ffmpeg do bordo morre. O log do bordo
(`agente-de-ordens.log` / o log do envio) está no **PC de captura**, não nesta máquina — é a Fase 1 que mede.

## Fases

### Fase 1 — a verdade do "no ar" e o motivo da queda
- **P0** — `ground/saude_do_bordo.py:389` (`ingestoes_no_ar`) e `:168` (`_individual`): a régua passa a ser
  `estado IN ('no_ar','no ar','iniciando')`. **Hoje `erro` conta como "no ar"** — é isso que faz o painel dizer 25
  com 0 na tela. Prova: teste novo com um banco de 25 linhas `estado='erro'` → `ingestoes_no_ar == 0` e o
  `individual` listando as 25 como `erro`, com motivo.
- **P0** — `ground/ingestao.py:1561`: `COALESCE(erro, 'o envio caiu...')` → `COALESCE(NULLIF(erro,''), 'o envio caiu...')`.
  Prova: teste com `erro=''` → a linha sai **com motivo** e o `erros_24h` deixa de ser 0.
- **P0** — Medir no **PC de captura** por que o envio morre: ler `%LOCALAPPDATA%\LECSOR\...\agente-de-ordens.log`
  e o log do envio, e guardar o trecho em `_reversa_forward/031-.../evidence/`. Se o log não existir, **"não existe
  log" também é a prova** (e vira tarefa: passar a logar a queda).
- **P1** — A tela do admin separa **`no ar`** de **`ativas`** e mostra **`envios mortos: N`**: hoje o dono lê
  "7 câmeras · 0 no ar" e não sabe o que fazer com isso.
- **P2** — Limpar as 25 linhas mortas (marcar `parado`) para o painel parar de carregar lixo histórico.

### Fase 2 — o app de terra publicado
- **P0** — Compilar o **Linux**: `bash desktop/construir-instalador-terra.sh` →
  `dist/terra-linux-*/lecsor-terra-<versão>-linux-amd64.tar.gz`, com a guarda de tamanho (< 400 MB) passando.
- **P0** — Publicar os **dois** pacotes (Linux `.tar.gz` + Windows `.zip`) na release — por
  `bash tools/publicar-releases.sh`, **nunca** `python tools/publicar-releases.py` direto (403). Prova: `curl` na
  API do GitHub mostrando os assets, com o `.exe` do bordo.
- **P1** — `docs/instalacao-terra.md` ganha o **link do release** (hoje ele manda "copie o arquivo" sem dizer de onde).
- **P2** — Deixar explícito no doc os três lugares possíveis: **VPS, servidor local ou NAS** (Linux com systemd e
  python3 ≥ 3.10, ou Windows com o `.zip` que já traz Python e mediamtx).

### Fase 3 — o destino do bordo (o que amarra a entrega)
- **P0** — Preencher o **`Lado terra`** da embarcação `bancada` (hoje **vazio**) e **gerar a chave de novo**: o
  endereço viaja DENTRO da chave (`ground/agente_de_ordens.py:135`), então a chave que está no bordo não leva
  endereço nenhum.
- **P0** — No PC de captura, aplicar a chave nova e medir: as `ingestoes` passam a `no_ar` com `kbps`/`fps` medidos
  e o painel sai de `no ar: 0` para **2** (as duas câmeras que gravam: `USB Video (1)` + `Radar de Óleo`).
- **P1** — Rodar o **"refazer varredura"** (hoje `nenhuma varredura desde que o sistema subiu`) e conferir que ela
  **só acrescenta**, sem mexer em alvo/ativo.
- **P2** — A tela diz **qual destino está ativo** (o da instalação × o da chave) — sem isso o próximo a instalar
  cai no mesmo lugar.

### Fase 4 — o piloto medido (a meta do dono)
- **P1** — Instalar o pacote de terra no destino escolhido (ver **D1**) e o bordo entregar as 2 câmeras.
- **P1** — Medir os 3 números da meta: **≥ 30 fps**, **≤ 3 s** de latência, **≥ 80 %** de redução de banda — e o
  **teto de 15 min** cortando o envio sozinho.
- **P2** — `smoke` da jornada inteira (bordo → terra → admin/cliente) e o registro do resultado no vault.

## Riscos e limites (declarados)

- Se o log do bordo não existir, a Fase 1 prova só a **ausência** do log: a causa da queda segue **🟡 INFERIDO**.
- Trocar a chave **invalida** a que está no PC de captura — o bordo tem que receber a nova (é o passo P0 da Fase 3).
- O app instalado no PC de captura é o **0.59.0**: o formato da chave nova tem que caber no que já está lá.
- Nada aqui mexe nas duas rodadas fechadas (029/030): esta é aditiva.

## Decisões (cada uma com a minha recomendação)

- **D1 — Onde o app de terra vai no piloto?** (a) na **VPS da LECSOR** (o terra que já existe, mais rápido de medir);
  (b) numa **máquina do cliente** (é o que a 030 pede para a entrega). **Recomendo (a) para o piloto e (b) na entrega.**
- **D2 — O que fazer com o "no ar" que mente?** (a) o número passa a contar só o que está no ar **e** aparece
  "envios mortos: N"; (b) some com as linhas mortas. **Recomendo (a)** — o dono precisa ver o problema, não o silêncio.
- **D3 — De onde vem o destino do bordo?** (a) preencher o `Lado terra` e **regenerar a chave** (é o desenho da
  030: a chave carrega o endereço); (b) deixar o endereço da instalação. **Recomendo (a).**

## Critério de pronto (o que o dono vê no fim)

1. O painel mostra **2 no ar** (as duas câmeras que gravam) e, se cair, mostra **o motivo** — nunca 25 "no ar" falso.
2. O **link de download do app de terra** (Linux e Windows) está na release, junto do instalador do bordo.
3. O bordo entrega no destino novo **com a chave**, e o teto de 15 min corta sozinho — medido, não presumido.
