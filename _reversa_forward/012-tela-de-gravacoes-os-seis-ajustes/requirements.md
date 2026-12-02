# 012 — a tela de GRAVAÇÕES: os seis ajustes que o dono pediu

- **Feature:** 012
- **Capacidade:** Gravações (cliente e observador) — carga, player, abas e as regras de parada
- **Rodada alvo:** 0.45.0
- **Origem:** dono, 02/12/2026, com o print da tela de Gravações aberta (trecho de 02/12/2026 07:49,
  "488 minuto(s) gravado(s) neste dia · gravando agora · o HD do barco tem 2591 bloco(s) em 3 dia(s)") e a
  lista de **6 questões**: (1) se além do radar de óleo estiver gravando as câmeras também, precisa
  selecionar o que quer carregar; (2) botão de pausar reprodução; (3) selecionar trecho para baixar;
  (4) botão tela cheia; (5) aba para gravações ao vivo e do HD; (6) mesmas regras de parar transmissão do
  ao vivo.
- **Estado:** **D-01…D-06 respondidas pelo dono em 02/12/2026 — aguardando "aprovado".** Nada de código
  antes disso.

## Respostas do dono (02/12/2026)

- **D-01 (item 1):** *"se o admin puser no bordo"* → as **câmeras comuns** entram na lista **só quando o
  administrador as puser no bordo** (o `LECSOR_HD_CAMERAS` continua sendo decisão do admin); a lista mostra
  o **nome do catálogo**.
- **D-02 (item 2):** **botão nosso** de play/pausa na barra do player (não só expor a barra nativa).
- **D-03 (item 3):** marcar o trecho **na fita** (o desenho de NVR; caminho que já existe).
- **D-04 (item 5):** a aba chama-se **"Gravado do HD"** — *"não é o que está gravado no hd, é o que foi
  gravado do hd, os trechos selecionados"* — e esses trechos **ficam gravados na VPS / no servidor local
  (terra) por 7 dias ou até serem baixados**. A outra aba segue **"Gravado ao vivo"** (o que o cliente
  gravou na tela ao vivo).
- **D-05 (item 6):** *"apagar o quê? a questão é a transmissão, para o streaming, como no ao vivo, só mantém
  o streaming enquanto o cliente estiver acompanhando"* → **não há apagamento nesta regra**: o item 6 é a
  **transmissão/streaming** — mantida só enquanto o cliente está acompanhando, igual ao ao vivo.
- **D-06 (item 4):** tela cheia = **vídeo + fita + controles** (a janela do player).

## Requisito novo que a D-04 traz

- **RF-09** Os trechos guardados pela aba **"Gravado do HD"** ficam no lado terra **por 7 dias ou até o
  download** (o que vier primeiro); depois disso são removidos. (Hoje não há prazo nenhum no lado terra.)

## Contexto medido (no código; a sonda de produção é a Fase 1)

| # | o que o dono pede | o que existe hoje | o que falta |
|---|---|---|---|
| 1 | escolher o que carregar quando há mais de uma câmera gravando | seletor `#hd-camera` (`app/index.html:88-91`), `preencherSeletorDeCamera()` (`app/app.js:900-915`), a chave é o **tipo** (`chaveDaCamera`, `app.js:865-868`) e a troca zera cursor/seleção (`app.js:2419-2422`) | a caixa só aparece com **2+ tipos** (`caixa.hidden = chaves.length < 2`, `app.js:906`) e mostra o **tipo cru** (`o.textContent = k`, `app.js:911`). Câmera comum não tem entrada nenhuma: o `LECSOR_HD_CAMERAS` é do admin, no bordo |
| 2 | pausar a reprodução | os `<video>` do player têm `controls = true` (`app.js:1513-1516`) — a barra **nativa** (play/pause/seek) | **nenhum botão próprio** de play/pause. E o print do dono mostra o player **sem barra de controles visível** — hipótese a medir (`.duplo-video{overflow:hidden}` + `.video-trecho{height:100%}`, `vms.css:300,305,404`) |
| 3 | selecionar trecho para baixar | **já existe**: arrastar na fita (`ligarTrilha`, `app.js:1366-1407`, `S.selecao` em `app.js:1385`), a faixa "trecho marcado de X a Y (N min) — assistir dali / **baixar o trecho (N min)** / limpar" (`desenharIntervalo`, `app.js:1294-1327`) e o pedido ao terra (`pedirIntervalo`, `app.js:1409-1416` → `POST /api/hd/intervalo`) | a marcação **não tem caminho pelo player** (o botão de baixar do player, `app.js:1652-1656`, baixa **só o bloco atual**); a faixa de ações só nasce **depois** do arraste |
| 4 | tela cheia | `alternarTelaCheia()` (`app.js:513-516`) **da GRADE ao vivo**, com a regra registrada (tela cheia na **janela**, nunca no `<video>` — `app.js:509-512`) e o `#btn-cheia` (`index.html:70`) | o player do trecho (`#hd-trecho`) **não tem** botão de tela cheia — o cabeçalho dele tem só "fechar" (`app.js:1507-1511`). Ficou **fora de escopo na 009** por decisão (D-03 de `009/requirements.md`) |
| 5 | abas (ao vivo × do HD) | as duas listas ficam **empilhadas**: a tabela do cliente (`blocoDeTerra`, `app.js:1725-1759`) logo abaixo da fita, no mesmo `#palco` (`app.js:1869`) | **não há abas**: o cliente rola a página para achar a outra lista. Para o **observador** o palco é vazio por desenho (`app.js:1869`) |
| 6 | mesmas regras de parar transmissão do ao vivo | as regras do ao vivo: batimento de 10 s só na tela `visualizar` e com a aba visível (`baterPonto`, `app.js:2236-2242`; `setInterval(...,10000)` em `app.js:2440`), a janela de 60 s sem batimento (`app.js:2229-2235`), `pararTransmissao` (`app.js:2222-2227`), a saída (`avisarQueSaio` em `app.js:2352-2360`; `pagehide` em `app.js:2373` e `app.js:2455-2463`; `beforeunload` em `app.js:2363-2369`; botão sair em `app.js:2385-2389`) | os **pedidos de trecho do HD** (`/api/hd/pedir`) **não têm batimento nem regra de saída**: sair da tela não para o que o bordo está enviando. **Sem apagar nada** (D-05) — a regra é só a **transmissão** |

## Fora de escopo

- `ground/` (o bordo): nada de captura, transporte ou acervo. **Exceto** o que a D-01 decidir (quantas
  câmeras o bordo grava — hoje é o `LECSOR_HD_CAMERAS`, do admin; mudar isso entra só no próximo build
  presencial).
- O arquivo único no bordo (L-03), as miniaturas na fita e o re-encode dos blocos antigos.

## Prova (o que a rodada tem de medir)

- `tests/e2e-gravacoes-abas-e-carga.py` — as abas ("Gravado do HD" com os trechos e a retenção de 7 dias;
  "Gravado ao vivo") e o seletor de câmera com 1 e com 2+ catálogos.
- `tests/e2e-o-player-tem-controles.py` — play/pausa nossos movem o `<video>` de verdade (o `currentTime`
  para) e a barra fica **dentro da janela** (1366×768 e 1600×950); a tela cheia do player (vídeo+fita+
  controles) entra e sai.
- `tests/e2e-o-trecho-marcado-baixa.py` — arrastar marca, o botão "baixar o trecho" pede o intervalo e o
  arquivo chega **sem sair da tela**; o trecho passa a aparecer em "Gravado do HD".
- `tests/e2e-sair-da-tela-para-a-transmissao.py` — sair da tela de Gravações **para** o envio do bordo
  (medido no lado terra), como no ao vivo — **sem** apagar trecho nenhum.
- `tests/test-trecho-vive-sete-dias.py` — o lado terra remove o trecho de "Gravado do HD" depois de 7 dias
  (ou na hora do download), sem tocar no acervo do bordo.
- A regressão inteira verde (hoje 87 provas) — e a sonda de produção da Fase 1 (a **vermelha** desta
  rodada): a barra de controles do player, o botão de tela cheia (não existe), a marcação e o que acontece
  hoje com um pedido de HD em voo ao sair da tela.
