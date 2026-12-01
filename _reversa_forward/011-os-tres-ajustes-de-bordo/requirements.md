# 011 — os três ajustes de bordo (pré-congelamento) · requisitos

**Origem:** fecho da 010 (01/12/2026). Ao entregar a 0.43.0 ficaram três itens **medidos e não
implementados** no app de captura. O dono perguntou *"o que eu preciso aprovar?"*, recebeu a lista e
respondeu **"prossiga"**.

**Plano:** `.hermes/plans/2026-12-01-os-tres-ajustes-de-bordo.md`.

## R1 — a PSI do bloco

- **R1.1** O bloco TS (acervo ligado) tem de sair com a PSI mais barata que o **muxer do produto** aceitar.
- **R1.2** Com o relé ligado (o `tee`, o estado de fábrica) o spec tem de ser **aceito** pelo ffmpeg —
  provado com o ffmpeg do produto, não presumido.
- **R1.3** O mp4 (acervo desligado) **não** leva a opção: ela é do muxer mpegts, e lá viraria erro.
- **R1.4** Quem é medido é o **bloco** (é o que a tela mostra). O vivo/relé fica fora desta rodada.

## R2 — a janela do console

- **R2.1** Os **dois** `spawn` do `desktop/servidor.js` (subida e reinício automático) escondem a janela.
- **R2.2** Nada mais do desktop muda.

## R3 — o fim da sombra

- **R3.1** `anexar_fechados()` apaga o bloco **depois** de anexá-lo (D-01: *"tem que manter o mesmo
  arquivo"*).
- **R3.2** O bloco que o ffmpeg **ainda escreve** continua fora (a regra de sempre) e continua no disco.
- **R3.3** O produto tem de continuar servindo o trecho (**byte a byte**) com o bloco fora do disco — o
  catálogo e a fita continuam vendo pelo índice do acervo.
- **R3.4** O caminho antigo (a sombra) continua existindo por parâmetro, para a bancada medir os dois.
- **R3.5** Sem limite de disco novo: o anel do acervo (cota do admin ou espaço livre − reserva) é o que
  segura.

## Requisitos de prova

- **P1** Medição na bancada da PSI, com o ffmpeg do produto (matriz com/sem relé; o vermelho da restrição).
- **P2** O comando do produto, nos dois ramos do bloco, e o mp4 intocado.
- **P3** O bloco fechado sai do disco / com `apagar=False` fica / o pedaço do acervo bate byte a byte.
- **P4** Os dois `spawn` com `windowsHide` (e o `subir()` de verdade continua subindo).
- **P5** Regressão inteira verde, com o teste do app de captura dentro da lista.

## Limites (declarados)

- Não entra: miniaturas na fita (B-03), re-encode dos 4:2:2 antigos, nada no front de terra.
- O ganho de PSI é do **bloco** (gravação); o enlace do vivo não é medido aqui.
