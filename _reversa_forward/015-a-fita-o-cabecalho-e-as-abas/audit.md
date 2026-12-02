# 015 — audit (rodada 0.48.0)

Auditoria da feature `015-a-fita-o-cabecalho-e-as-abas`: o que foi medido, o que ficou provado, o que ficou
de fora e o que continua GAP. **Regra da casa: nada aqui é afirmado sem a medida ao lado.**

## 1. A prova da rodada

`tests/e2e-a-fita-o-cabecalho-e-as-abas-como-o-print.py` — 9 seções, tela real com `cliente@lecsor.test`
na bancada local (server + banco semeados pela própria prova, como a prova da 014).

| quando | resultado |
|---|---|
| antes da correção (0.47.0 no ar, `scratch/015-vermelho.log`) | **14 falhas** (a faixa fora da trilha em 6 zooms · o arrasto marcando o lugar errado · a faixa marcada não desenhada · o `baixar o trecho` sem destino · as abas não trocando com o player aberto · o "sair" invisível · o campo de data vazio · a legenda e a nota longa) |
| depois da correção (`scratch/015-verde2.log`) | **TUDO VERDE** (rc=0), 9 seções |

Duas rodadas de diagnóstico no meio (`scratch/015-diag.log`) isolaram a causa da fita — a janela congelada
pelo **cursor** (789) em vez da fita **desenhada** (785), e o `janelaDaFita()` que só honrava o congelamento
**durante** o gesto. Sem a medida, a leitura do código dizia que o `pointerdown` estava certo.

**Achado honesto:** a própria prova, na primeira rodada, pedia um nome de bloco que o produto não gera
(`bloco-AAAAMMDD-HHMMSS-<camera>.mp4`; o bordo grava `bloco-AAAAMMDD-HHMMSS.mp4`). O servidor recusa esse
nome (`trecho invalido`) e a prova acusava o app por um pedido que ela mesma estragava. Corrigida a semente,
a falha do `baixar o trecho` passou a ser a real (o bloco marcado sem pedido).

## 2. A regressão inteira

`tools/regressao-0130.py` com a prova nova na lista (**90 → 91 provas**) — `scratch/regressao-015a.log`:
**89 verdes / 2 vermelhas** na primeira rodada, e as 2 vermelhas eram o contrato **antigo** do campo de data
("campo vazio = hoje"), que o print do dono derruba (componente 7: o campo com o dia em foco). As duas
provas foram alinhadas ao contrato novo e rodadas de novo: `scratch/regressao-015b.log` — **as duas verdes**.
Ou seja: **91/91**.

## 3. O que foi entregue na VPS e no GitHub (medido)

- **VPS** `187.127.60.250:8085`: `VERSION` = **0.48.0**, `pipeline-api.service` = `active`, `/api/saude` = 200,
  `/api/bordo` = 200, `/bordo` = 200, backup em `backup.antes-0480`; os 12 marcadores da rodada conferidos no
  código publicado (o `md5` do `app.js` local == o do arquivo enviado).
- **Instalador**: `desktop/dist/unico/LECSOR-0.48.0-x64.exe` — **171 946 921 B**, sha256
  `4ee55fa9563d9492655691b8f6ab2f0def48ca6d443669d209ecf64dbfc59ea3`.
- **Release**: `v0.48.0` — id **466626020**, asset `LECSOR-0.48.0-x64.exe` `uploaded` com
  `digest = sha256:4ee55fa9…` — **o mesmo** do arquivo local (é a medida que fecha "o que está no ar é o que
  eu construí").

## 4. GAP (o que esta rodada NÃO fecha)

- **A prova de campo no bordo** continua pendente: o app de captura segue **congelado** (build novo +
  pendrive na ida presencial). Nada desta rodada toca o bordo.
- **O `digest` do asset não pode ser conferido contra o interior do `.exe`**: o front do terra não aparece
  como arquivo solto no `win-unpacked` (`resources/app.asar`) e o `grep` não acha os literais — a prova do
  pacote é o `sha256` local == `digest` do asset publicado (mesma conclusão da rodada 014, registrada).
- **Blocos anteriores a 0.32.0** (sem SPS/PPS) continuam sem tocar — a correção é no app de captura, que está
  congelado.
- **Miniaturas na fita (B-03)** segue fora de escopo, como nas rodadas anteriores.
- Os bloqueios antigos (senhas dos 4 usuários de teste, J2/J8 fps 26,76/26,89, D1 `tecnico`, telas de analytics
  sem dado, webcam local sem quadro) **não foram tocados** nesta rodada.

## 5. Veredito do audit

**A rodada 0.48.0 fecha o defeito que o dono nomeou, com a medida em cada caixa da prova** (91/91 na
regressão, os marcadores no código publicado da VPS, o `sha256` do instalador == ao `digest` da release
`v0.48.0`). O que fica de fora está listado no §4, sem maquiar: **o bordo continua congelado**.
