# D13 — fechar o aceite na máquina real (instalação migrada) — 073

Plano de correção pelo Reversa, pendente de "aprovado". Documento completo (o que ler primeiro):

- `_reversa_forward/073-instalador-do-terra-windows/plano-aceite-real-do-terra.md` (+ `.html`)
- Medição na máquina real: `_reversa_forward/073-instalador-do-terra-windows/evidencia/d13-medicao-na-maquina-real-23-12.md`

Resumo: a 0.87.2 não fechou no Servidor 2 — `BORDO NUNCA VISTO` com o anúncio de pé. Medido: **nenhuma entrega chegou a
esta instalação** (diretório: 0 linhas para `Bancada testes 2`; único fluxo vivo é `bancada`/`DESKTOP-78DSH57`/0.74.0),
o front não diz isso; `empresa` vem de leitura remota sem prova local (401 → "não medida"); o anel de saúde local só é
escrito no papel bordo (disco "não medido"); `_quando` imprime UTC (anúncio 3h à frente).

5 fases: F1 prova vermelha de instalação **migrada** (P0) · F2 empresa/escopo lidos onde existem (P0) · F3 anel local no
papel terra (P1) · F4 fuso local (P0) · F5 a tela diz por que não há bordo (P1) + aceite na tela do Servidor 2 (P0).

Sem código, sem commit de produção e sem release até o "aprovado"; sem deploy na VPS.
