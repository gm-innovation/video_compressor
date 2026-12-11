# 056 — os três níveis do monitoramento (frota → empresa → embarcação)

## O pedido (dono, verbatim, 11/12/2026)

> "quero que crie a imagem antes para vermos se vai ficar bom, depois vamos ao código"
> "preciso do dashboard geral e de um para cada empresa e para cada embarcação"

Ou seja: o Monitoramento (aplicado na 055) passa a se **desdobrar em três níveis** — a **frota** inteira, uma
**empresa** e uma **embarcação** — e o dono quer **ver a imagem antes** do código.

## MEDIDO ANTES (arquivo:linha)

- A leitura é uma só: `GET /api/frota-resumo` → `resumo_da_frota(usuario)` (`ground/api.py:2369`), que monta
  `empresas → embarcações → câmeras` por `arvore_do_painel` (`ground/api.py:2007`).
- A tela é uma só: `telaFrota` (`admin/admin.js:3040`), esqueleto montado uma vez e atualizado por bloco
  (`_bloco`, `admin/js:2996`).
- A árvore JÁ tem tudo por empresa e por embarcação (`empresas[].embarcacoes[].cameras[]`,
  `arvore_do_painel`), mas o corpo do monitoramento **achatava** tudo numa lista (`grupos`, `api.py:2330`):
  não havia recorte.
- A telemetria de reinício do bordo (`medicoes.valor = "cam-01: reinicio #7 apos queda…"`) é gravada pelo
  `board/agent.py:92` no banco **do bordo** e **não sobe para o terra** (grep em `board/` e `ground/`: nenhuma
  rota leva `medicoes` do bordo para a VPS). Ou seja: **não existe reinício por embarcação no terra**.
- A queda de ENVIO **existe** por câmera no terra: `ingestoes.camera_id` → `cameras.embarcacao_id`
  (`ground/api.py`, `db/pipeline.db`).

## Os RFs

1. **Um corpo, três níveis.** `resumo_da_frota(usuario, empresa="", embarcacao="")` e a rota aceitam
   `?empresa=<id>` e `?embarcacao=<id>`. A resposta traz `nivel` (`frota` | `empresa` | `embarcacao`) e
   `escopo` (id + nome da empresa e da embarcação, para a trilha).
2. **O recorte é do SERVIDOR.** `kpis`, `alertas`, `embarcacoes`, `auto_correcoes` e `conexoes` saem
   restritos ao escopo pedido — a tela não esconde linhas, o número já vem recortado.
3. **A lista de empresas** (`empresas[]`) acompanha SEMPRE a resposta: é o que o nível 1 desenha (nome,
   embarcações, câmeras no ar, ok/atenção/crítico) com o pior estado primeiro.
4. **As câmeras do bordo.** No nível 3 a resposta traz `cameras[]` (id, rótulo, no ar, ativo, tipo) — a
   grade de câmeras do bordo.
5. **A trilha.** A tela mostra o caminho `Monitoramento (frota) › Empresa › Embarcação`, com link para
   subir; clicar num cartão de baixo DESCE um nível (`irParaFrota(empresa, embarcacao)`).
6. **A auto-correção POR BORDO/EMPRESA.** No recorte a prova passa a ser a **queda de envio medida no terra**
   (`ingestoes`): `caiu` = um envio daquela câmera terminou em `erro`; `corrigidas` = a câmera voltou ao ar
   sozinha depois; a resposta marca `escopo: "envio"`. Sem recorte continua valendo a telemetria `medicoes`
   do conjunto. Onde não houve medição: `medido: False` → a tela escreve "não medido".
7. **O menu volta para a frota.** Clicar em "Monitoramento (frota)" no menu zera o escopo.

## Restrições

- Nada de release/bump (VERSION segue 0.66.0) antes do teste do dono.
- Nada de credencial/IP de câmera no lado terra (regra de 25/11/2026) — o nível 3 mostra as câmeras do
  catálogo (rótulo/estado), nunca IP/senha.
- Regra de ouro: nada começa sem o Reversa.

## [DÚVIDA]

— (nenhuma aberta; o dono aprovou os mockups e mandou `prossiga`.)
