# Plano — a tela fixa, o clique na fita e o "baixar o trecho" (0.49.0 / feature 016)

Dono, 02/12/2026, sobre a **0.48.0 no ar**, com o print da tela de Gravações:
> *"precisa ficar tudo fixo na tela, quando clico na faixa o player fecha, está cheio de bugs, o botão de baixar
> o trecho também não funciona, precisa fazer os testes corretamente!"*

## 1. O que o print mostra (medido)

* player em **"Reprodução do trecho · 02/12/2026 13:42:00"** com **"pedindo o trecho ao computador de captura…"**
  e a caixa do vídeo vazia (a tela parece com o player fechado);
* o **"baixar o trecho (3 min)"** do cabeçalho é **link azul sublinhado** (`#0000ee`, `underline`);
* a barra de baixo: **"Trecho marcado: 13:37 → 13:40 (3 min)"** + "assistir dali / baixar o trecho (3 min) /
  limpar", com a agulha em **13:42:05** — o clique na fita levou o cursor a 13:42 e o trecho com imagem virou
  um trecho sem bytes.

## 2. As causas (bancada, prova 016 vermelha — 5 falhas)

1. No ramo "sem arrasto" do `soltar()`: `S.selecao = null; S.intervalo = null` → **o trecho marcado sumia** e a
   barra de ações fechava (a fita **164 → 114 px**, 50 px de pulo).
2. Ainda nesse ramo: `tocarTrecho` do bloco debaixo do ponteiro → **troca por um bloco sem bytes** → sem bytes
   a caixa do vídeo esconde (`pintaEstadoDoTrecho`) → a tela vazia = "o player fechou".
3. Em `desenharTrecho()`: o `href` do "baixar o trecho" era escrito junto com o **PEDIDO** (o app do dono tinha
   `href='/api/hd/baixar?id=…'` com o pedido ainda não enviado) e a API responde **404 "trecho não está pronto
   em terra"** — o "não funciona".
4. O rótulo usava `minutosDaSelecao` (3 min) para um `href` de **um bloco** (1 min).
5. `a.pil` sem estilo de link: a pílula saía com o azul e o sublinhado do navegador.

## 3. As correções (por fase)

1. **Tela fixa** — `.ldd-intervalo{min-height:45px}` e a barra sempre renderizada (dica quando vazia): marcar,
   limpar ou abrir as ações do intervalo **não move** a fita nem o player.
2. **Clique na fita** — não apaga o trecho marcado (só o "limpar"); **pede** o bloco apontado ao bordo e **só
   troca** o trecho quando ele já tem bytes em terra (ou quando nada está tocando).
3. **Baixar o trecho** — o `href` só existe com o pedido `enviado`; sem o arquivo, `aria-disabled`, rótulo
   "aguardando o barco" e o clique **pede** o trecho ao bordo; o rótulo passa a dizer o tamanho do arquivo que o
   botão entrega; `a.pil` deixa de ser link cru (sem azul/sublinhado).
4. **A prova** — `tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py`: 5 falhas → TUDO VERDE; a prova
   015 alinhada (o bordo manda o trecho antes de o `href` existir) e a 016 na regressão (92 provas).
5. **Publicação** — bump 0.49.0, VPS `active`, instalador + release `v0.49.0` (digest == sha256 local), commits
   em `origin/main`, vault, audit e sync do Reversa.

## 4. Fora de escopo

Nada do **app de captura (bordo)** — congelado até a ida presencial. O arquivo único do trecho marcado (o
intervalo contínuo do terra) continua no botão da barra do trecho marcado, que não foi tocado.

## 5. Veredito esperado

A prova 016 verde + regressão inteira verde + VPS `0.49.0` no ar + release publicada com o digest conferido.
