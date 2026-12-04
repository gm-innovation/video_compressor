# Requirements — 022-a-agulha-volta-no-ate

Fonte (dono, 03/12/2026): *"quando a agulha chega ao final do trecho marcado, ela deveria retornar ao início
do trecho, mas ela passa alguns segundos e somente depois retorna ao início do trecho"*.

## Requisitos

- **R-A — A agulha PARA no `ate` marcado.** Ao tocar o último bloco de um trecho marcado, a agulha NÃO pode
  passar do `ate`. Hoje ela ia até o fim do bloco (medido: 10,6 s além do `ate`).
- **R-B — Ao alcançar o `ate`, volta para o INÍCIO do trecho.** O ciclo D-1 (dono, 020: "repete o trecho")
  dispara no instante do `ate`, não no fim do bloco.
- **R-C — Não regride a agulha onde o dono clica (021).** O `pararNoAte` roda antes da bandeira
  `S.agulhaDoUsuario`, mas só no **último** bloco do trecho; cliques na fita seguem mandando nos demais.
- **R-D — Sem trecho marcado, nada muda.** O `pararNoAte` sai cedo quando não há `S.selecao`.
- **R-E — Sem erro de JavaScript.** A jornada da fita não pode deixar `pageerror`.

## Fora de escopo

Encoder/bordo (congelado), qualidade/bitrate, o marcador do "agora" (020), a fita/recorte (019).
