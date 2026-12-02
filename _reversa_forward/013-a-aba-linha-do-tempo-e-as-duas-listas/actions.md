# Ações — 013: a tela de Gravações igual ao mockup congelado

> Feature `013-a-aba-linha-do-tempo-e-as-duas-listas` · rodada **0.46.0** · 02/12/2026
> Prova da rodada: `tests/e2e-a-tela-de-gravacoes-igual-ao-mockup.py` (**44 checagens**)
> Front alvo: `mockup-hd-player-1366x768.png` (`sha256:640461c5…`)

| # | Ação | Onde | Como fica provado |
|---|------|------|-------------------|
| A-01 | As 3 abas na ordem certa, **"Linha do tempo" inicial** | `app/index.html` (`#grav-abas`) + `app/app.js` (`desenharAbas`) | a prova lê os 3 rótulos na ordem e qual está ativa ao abrir |
| A-02 | A janela do player/fita é o conteúdo da aba "Linha do tempo"; nas duas listas ela sai (com trecho aberto volta) | `desenharAbas` (`#hd-janela-player`) | a prova abre cada aba e mede quem está visível |
| A-03 | A nota *"os trechos ficam no terra 7 dias ou até o download"* à direita das abas | `app/index.html` + `.prazo-abas` em `fronts/vms.css` | a prova lê o texto e a geometria (à direita) |
| A-04 | Cartão do HD: cabeçalho, botão *"escolher outro trecho no HD"* e tabela `embarcação/câmera/trecho/duração/tamanho/guarda até` + `assistir`/`baixar` | `desenharListaDoHd` (o `S.hd.pedidos`) | a prova conta as colunas e clica o botão (a aba vira "Linha do tempo") |
| A-05 | O acervo do HD do bordo **não** entra na aba do HD (decisão "a" do dono) | `desenharListaDoHd` (não lê `S.hd.catalogo`) | a prova pede o acervo (o filtro `#hd-filtro`) e ele não aparece na lista |
| A-06 | `guarda até` em **data válida** (`dd/mm/aaaa hh:mm`) | `prazoDeGuarda()` (o `criado_em` já vem com offset — o defeito era `+ "Z"` → `Invalid Date`) | a prova exige o formato de data no texto da lista |
| A-07 | Cartão do Ao Vivo: cabeçalho, a nota da regra J5 e a tabela `embarcação/câmera/quando/duração/tamanho` + `baixar` | `desenharListaDoVivo` (o `blocoDeTerra()`) | a prova lê o cabeçalho, a nota e as colunas |
| A-08 | Cabeçalho do player do mockup: título **sem o sufixo do arquivo** + pausa + `baixar o trecho (N min)` + tela cheia + `← voltar para a lista` | `montarPlayer` + o título em `desenharTrecho` | a prova mede os 4 controles e o título |
| A-09 | Barra de reprodução própria: `−10 s`, a fita, `+10 s`, `atual / total`, volume | `montarPlayer` (`data-papel` = `volta10/progresso/avanca10/tempos/volume`) | a prova mede os 5 controles na ordem |
| A-10 | A linha única do trecho: *trecho marcado na fita A → B · N min* · *X MB — guardado no lado terra* · *o streaming só se mantém enquanto você está acompanhando* | `pintaEstadoDoTrecho` | a prova lê os três pedaços no texto abaixo do player |
| A-11 | O `baixar` do trecho mora **no cabeçalho** (não embaixo do player) | `pintaEstadoDoTrecho` (a barra de ações perdeu o botão) | a prova mede 1 botão de baixar dentro da janela |

## Contratos preservados (rede de caracterização)

- `fronts/vms.css` `.janela` continua sendo a **célula da grade** do "Visualizar" (o wrapper do player é
  `.janela-do-player`) — nada foi renomeado.
- `section.bloco-gravacao` continua existindo na lista do "Gravado ao Vivo" (a prova da 012 procura essa classe).
- Os nomes das abas no DOM seguem `data-aba` = `linha` / `hd` / `vivo` (o clique é por atributo).
- `ground/api.py` **não foi tocado**: a rodada é de tela.

## Erros e correções

- O primeiro desenho deixava um `baixar` **solto** embaixo da linha do trecho (herança da 012) — o mockup tem o
  download só no cabeçalho: o botão da barra de ações foi removido (A-11).
