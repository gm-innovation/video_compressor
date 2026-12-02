# 016 — Roadmap em 5 fases (rodada 0.49.0)

Prioridade DENTRO de cada fase (P0 = segura a rodada · P1 = fecha o pedido · P2 = acabamento).
Regra da rodada: **nada é declarado pronto sem medida** (prova vermelha antes, verde depois, regressão inteira).

## Fase 1 — A tela fixa (P0)

* **P0** `body[data-tela="gravacoes"]` já não rola e a fita fica dentro da janela — **medido** em 1366×768
  (`document.documentElement.scrollHeight <= innerHeight + 1` e `#hd-linha-do-dia.bottom <= innerHeight`).
* **P0** A barra do trecho marcado **reserva o lugar** (`.ldd-intervalo{min-height:45px}`, sempre renderizada):
  sem isso a caixa da fita ia de **164 px → 114 px** (50 px de pulo) quando a marcação aparecia/sumia.
* **P1** O estado "sem nada marcado" da barra vira dica ("arraste na fita para marcar o trecho e baixar") — a
  fita não muda de altura e o cliente aprende o gesto sem curso (regra C-01 do dono).

## Fase 2 — O clique na fita (P0)

* **P0** O clique (sem arrasto) **não zera** `S.selecao`/`S.intervalo`: o trecho marcado é trabalho do cliente e
  só o "limpar" apaga (R-04).
* **P0** O clique **não troca** o trecho que está tocando por um bloco **sem bytes** (era o "player fechando":
  a caixa do vídeo esconde sem bytes). Com bytes em terra — ou sem nada tocando — o clique abre o trecho dali,
  como a regra do DVR (R-03).
* **P0** O clique continua **pedindo o bloco apontado** ao bordo (`pedirSeFalta`) — a fila do bordo é o que
  torna o trecho disponível depois.
* **P1** O `title` da fita diz o que o clique faz ("clique para levar o cursor · arraste para marcar…").

## Fase 3 — O "baixar o trecho" (P0)

* **P0** O `href` **só existe quando o pedido está `enviado`** (o arquivo em terra) — antes o link nascia com o
  PEDIDO e a API respondia **404 "trecho não está pronto em terra"**: o "não funciona" do dono (R-05).
* **P0** Sem o arquivo, o botão fica `aria-disabled` e o **clique pede o trecho ao bordo** e redesenha o estado
  (nada de beco sem saída) (R-06).
* **P0** O rótulo diz o **tamanho do arquivo que o botão entrega** (bloco do trecho marcado, ou o que está
  tocando) — parava de prometer os minutos da marcação ao lado do pedido de um bloco (R-09).
* **P0** `a.pil` deixa de ser link cru: sem `underline`, sem o azul `#0000ee` do navegador, `:visited` também
  (R-07).
* **P1** O arquivo único do trecho marcado continua no botão da barra ("baixar o trecho (N min)" → o intervalo
  contínuo do terra), que é outro caminho e continua inteiro.

## Fase 4 — As provas (P0)

* **P0** `tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py` (016): **5 falhas** na 0.48.0 →
  **TUDO VERDE** (9 seções). É a prova que o dono cobrou ("precisa fazer os testes corretamente").
* **P0** `tests/e2e-a-fita-o-cabecalho-e-as-abas-como-o-print.py` (015) alinhada ao contrato novo: o `href` do
  baixar só nasce com o trecho em terra — a prova agora **manda o bordo enviar** o trecho marcado antes de
  exigir o link.
* **P0** A prova 016 entra na regressão (`tools/regressao-0130.py`, 91 → **92 provas**).
* **P1** A regressão inteira verde, com as provas de interação da fita (015, 012, página única) sem mudança de
  comportamento inesperada.

## Fase 5 — Publicação (P0)

* **P0** Bump **0.48.0 → 0.49.0** (`VERSION`, `desktop/package.json`, `tools/publicar-releases.py`).
* **P0** VPS **0.49.0** `active` (deploy com backup antes), `VERSION` conferido no host e `/api/saude` = 200.
* **P0** Instalador `LECSOR-0.49.0-x64.exe` construído (`cd desktop && bash ./construir-instaladores.sh`) e
  **release `v0.49.0` publicada** por `bash tools/publicar-releases.sh`, com o `digest` do asset **igual ao
  sha256 local** (é a prova de que o que está no ar é o que foi construído).
* **P0** Commits no `origin/main` (red · feat · provas alinhadas · bump · audit · sync) e **vault** (nota +
  bullet + push, com prova no remoto).
* **P1** Fechamento do Reversa (`audit.md`, `.reversa/active-requirements.json` no estágio `sync`).
