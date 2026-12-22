# 2026-12-22 — D8: o terra anuncia onde escuta, com token e com o servidor central certo

Pedido do dono (22/12/2026, defeito medido no PC do terra `DESKTOP-83326N1` — verbatim no Reversa D8).
Processo: Reversa primeiro; **este plano precisa de "aprovado" do dono antes de qualquer codigo**; prova
vermelha antes, verde depois; **release so' depois de validado**.

## Causa medida (codigo, nao presuncao)

| # | Sintoma medido | Causa no codigo |
|---|---|---|
| 1 | anuncia `10.10.100.63:8085`, nada escuta na 8085 | `api.py:9843` le a porta por ARGV (o app passa 8765) e `api.py:416` monta o anuncio com `LECSOR_PORTA_API or 8085` — argv nunca entra no ambiente |
| 2 | "falta token de ingestao" depois de ativar | token vem do `ambiente.json` do pacote (passo manual); a ativacao pela chave nao provisiona |
| 3 | "Servidor central" = IP local | `front_do_terra.py:341` imprime `identidade.endereco_do_lado_terra` (a propria `/api/licenca` local), nao o `diretorio` |
| 4 | bordo nunca visto | consequencia de 1+2: o bordo entregaria no endereco anunciado (que nao escuta) com o token (que nao existe) |

Prova vermelha MEDIDA: `tests/test-081-o-terra-anuncia-onde-escuta.py` -> **8 falhas** (anuncio
`...:8085` escutando em `59975`; `ConnectionRefusedError`; token vazio; `de_pe=false`; `servidor_central`
ausente; bordo HTTP 0; front `nunca_visto`).

## Fases

1. **P0 — Endereco anunciado = onde escuta**: `endereco_anunciavel()` recebe a porta efetiva do boot; bind
   no endereco anunciado quando o papel e' terra; auto-teste de escuta antes de anunciar (T069..T071).
2. **P0 — Token na ativacao**: ativacao pela chave provisiona o token; sem token a ativacao diz que esta'
   incompleta (T072/T073).
3. **P0 — Servidor central**: `identidade.servidor_central` = `diretorio` (VPS) na tela e no contrato (T074).
4. **P0 — Prova verde + aceite**: `test-081` verde + as 7 provas de 073 + `test-080-o-front-do-terra`;
   build; verificacao DENTRO do pacote; commit no `main`; **release so' depois**; aceite do dono (T075/T076).

## Fora de escopo

- HTTPS/dominio, 070/069/068, limpeza do app instalado, e qualquer coisa nao listada nas 4 correcoes do dono.

## Estado

Aguardando **aprovado** do dono para implementar. Nada de codigo de producao antes disso.

## Executado (medido em 22/12/2026, apos o "aprovado" do dono)

| Correcao do dono | Onde | Prova |
|---|---|---|
| 1. anuncia so' onde atende | `ground/api.py`: `os.environ["LECSOR_PORTA_API"]=str(porta)` no boot (porta do ARGV) + `escuta_no_endereco()` como portao antes de anunciar + `padrao_bind=0.0.0.0` no papel terra | `test-081` (1): porta anunciada = porta em que escuta, `/api/saude` 200 no endereco anunciado |
| 1b. o terra ATENDE a entrega (achado) | `ENTREGA_DO_BORDO_LOCAL`/`eh_entrega_do_bordo()` nos dois portoes de encaminhamento (rota **+ metodo**) | `test-081` (4): POST no endereco anunciado = **200** (antes 401, era a VPS) |
| 2. token na ativacao | `token_de_ingestao_da_chave()` + rota `POST /api/diretorio/token` + gravacao em `ambiente.json` e no ambiente da execucao | `test-081` (2): `token_ingestao=true`, `de_pe=true`, `faltando=[]`, token no ambiente (43 car.) |
| 3. servidor central = diretorio | `front_do_terra.py` `identidade.servidor_central`; `diretorio` com fallback "com quem eu falei" | `test-081` (3): central = o lado terra consultado; nunca o IP local |
| 4. front BORDO CONECTADO | `/api/saude-do-bordo` lido AQUI + `_bordo` pedindo `?embarcacao_id=` | `test-081` (4): `estado=conectado`, `ultimo_sinal=2026-12-22T20:14:49+00:00`, cameras medidas |

**Prova:** `tests/test-081-o-terra-anuncia-onde-escuta.py` **8 falhas -> 0**. As 9 provas de 073: `rc=0`
(`test-079`, `test-080-o-front-do-terra`, `o-terra-declara-o-papel`, `o-admin-do-terra-nao-pede-login`,
`a-versao-aparece-nos-apps`, `a-licenca-e-da-embarcacao`, `o-terra-ativa-com-a-chave`, `o-terra-so-a-chave`).
Nota honesta: `test-080-o-terra-ativa-com-a-chave` declarava `LECSOR_ENDERECO_PUBLICO=...:8085` enquanto o
servidor subia na 8791 — ela propria anunciava um endereco onde nada escuta; corrigida para a porta real
(era o defeito do D8 dentro da prova).

**Suite** (`tools/rodar-suites.py`): **26 falhas**, cada uma em A/B contra a base `3a3a314` para dizer o que
e' anterior ao D8 e o que e' nosso (resultado em `_reversa_forward/073-.../evidencia/`).

**Release:** NAO publicada nesta rodada — RN-23 (release so' depois de validado). Ordem: provas verdes ->
suite diagnosticada -> commit no `main` -> build -> release -> deploy -> aceite no Servidor 2.
