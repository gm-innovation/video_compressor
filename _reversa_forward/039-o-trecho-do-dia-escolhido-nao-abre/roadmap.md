# 039 — roadmap

1. **A troca de dia fecha o trecho** (`app/app.js`: o `change` do campo, o `<`/`>` e o **hoje**) — a mesma
   regra do seletor de câmera (036) e das abas. O player não fica com o quadro/título de outro dia.
2. **O clique na fita aponta o trecho** (`app/app.js`, o `soltar()`): sai a guarda do `trechoTemBytes` — o
   clique manda (a regra do DVR), sem bytes o player mostra a frase de estado e toca quando os bytes chegam.
3. **O pedido não muda** (`pedirSeFalta` / `/api/hd/pedir`): o clique continua pedindo ao bordo.
4. **A prova e2e** (`tests/test-o-trecho-do-dia-escolhido-nao-abre.py`): A (o dia fecha o trecho), B (o clique
   aponta o trecho — o caso do dono, 20:39 de ontem), C (os bytes chegam e o vídeo toca), D (o "hoje" fecha e
   volta), E (sem erro de JS).
5. **A prova é VERMELHA** no código de ontem (9 OK / as falhas do dia e do clique) e verde com a 039.
6. **Regressão** (`tools/regressao-0130.py`) + **audit** + **deploy da tela na VPS** + **commit/push**.
7. **SEM bump/release** — a regra do dono: não empacotar antes do teste dele.
