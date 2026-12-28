# 074 — Fase 10: órfãos da versão anterior e texto solto na grade (plano CORRIGIDO pelo dono)

Data: 28/12/2026 · Rodada: 074 (o disco que lota e o vivo que não sobe)
Estado do aceite: acervo **APROVADO bloco a bloco (hash igual)** na bancada em 28/12; a **operação reprovada**
por dois P0 medidos por Muse em 28/12 16:56 (órfãos da versão anterior; texto solto no painel).
**Nada de código de produção antes do `aprovado` do dono sobre este texto.**

> Texto do dono (28/12/2026) — **substitui o plano anterior onde houver conflito**; a medição de apoio no fim
> não substitui este texto.

## Texto do dono (verbatim)

**Defeito A (P0) — órfãos da versão anterior.**

**F10.1 (P0)** Instalador, no `customInit` e antes de substituir a pasta, encerra a árvore inteira do app
daquela instalação: `LECSOR.exe`, `mediamtx`, `api`, agente de ordens, gravadores e `ffmpeg` filhos. O
casamento é pela **pasta da instalação na linha de comando** e pelo **usuário da instalação**, nunca "todo
python" nem "todo ffmpeg". Processo de outra instalação ou de outro usuário na mesma máquina não se toca.

**F10.2 (P0)** App, na subida e antes de gravar, identifica órfão de outra versão com **identidade provada**:
pid registrado, hora de criação conferindo e linha de comando apontando para a pasta desta instalação. **Sem os
três, não encerra e declara a dúvida no log.** Encerrando, declara no log e no painel quantos órfãos foram
encerrados e de que versão eram. Depois de encerrar, **espera o dispositivo liberar** antes de abrir o gravador
novo, com prazo e declaração se não liberar — nada de freio em laço por dispositivo ainda preso no órfão morrendo.

**F10.3 (P0)** Prova real: instalar **por cima com o app aberto e gravando** e medir zero processo da versão
anterior, gravador no ar **sem freio**, blocos novos das duas câmeras gerados pelo app novo e acervo
preservado bloco a bloco.

**F10.4 (P1)** Prova em código vermelha na 0.90.0 e verde na corrigida, incluindo o **caso negativo**: processo
de outra pasta/usuário com o mesmo nome **não** é encerrado.

**Defeito B (P0) — texto solto na grade.**

**F10.5 (P0)** "Acervo preservado" e "gravador em freio" viram **CARD** no padrão `tile` dos demais, dentro da
grade, sem `div` solta. Encoder em **frase única**: encoder vigente e teto vigente, sem rótulo e valor partidos.

**F10.6 (P1)** Prova de **tela no pacote INSTALADO**: foto/print do painel depois da atualização por cima,
conferida pelo dono ou por Muse na bancada. **Marca no HTML não fecha.**

**Regras:** pelo Reversa, commit sozinho, push sozinho, release nova pelo GitHub só validada, aceite refeito na
bancada por Muse instalando por cima com o app aberto e gravando. Não mistura com **D15**, **D-074-1**,
**D-074-4** nem **D-074-5**.

## Medição de apoio (âncoras medidas nesta árvore — não substituem o texto acima)

- **A — o que virou órfão e por quê:** o gravador sobe por `subprocess.Popen` desacoplado
  (`ground/gravacao_continua.py:2146`, com re-spawn em `:413`); o estado do laço fica em
  `gravador[-<camera>].pid` com **pid + hora de criação** (`:345-390`) e a identidade de processo já existe em
  `ground/processos.py` (`criado_em`, `vivo`, `mesmo_processo`, `reciclado`) — base dos três sinais de F10.2.
  O instalador hoje encerra o app, não os filhos que rodam script da pasta antiga (eles não têm o nome do app).
- **A — onde entra F10.1:** `desktop/build/installer.nsh`, `!macro customInit` (roda no `.onInit`, antes da
  seção de instalação que substitui `$INSTDIR`); `$INSTDIR` é a pasta da instalação a casar na linha de comando,
  e o usuário a casar é o do `$PROFILE`/`$LOCALAPPDATA` desta instalação.
- **B — onde está o texto solto:** `bordo/index.html:1154-1158` (`avPr`, `painel.appendChild(avPr)`) e
  `:1168-1171` (`gLinha`, `painel.appendChild(gLinha)`) criam `div.fraco` **fora do padrão `tile(...)`**; o
  encoder (`:1177-1186`) monta o cartão com o rótulo `'QuickSync (hardware)'` e o valor `'ao vivo'` partidos.

## Registro

- Este texto **substitui** a primeira versão deste plano onde houver conflito: a v1 dizia "nunca python de
  terceiros" de forma genérica, e aqui o casamento é pela **pasta da instalação** e pelo **usuário da
  instalação**; a v1 não exigia os **três sinais** de identidade nem a **espera do dispositivo liberar** —
  agora exige, e sem os três o app **não encerra e declara a dúvida** no log.
- Itens Reversa: **T119** (defeito A) e **T120** (defeito B) no `actions.md` da 074.
- Aguardando **`aprovado`** do dono sobre este texto; nenhum código de produção antes disso.
