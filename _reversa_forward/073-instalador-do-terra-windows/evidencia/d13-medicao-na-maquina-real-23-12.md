# D13 — o aceite que não fechou na máquina real (instalação migrada)

Medição: **2026-12-23**, v0.87.2, terra **Servidor 2** (`10.10.100.63:8765`, `DESKTOP-83326N1`), diretório VPS `187.127.60.250:8085`.
Origem: ordem do dono ("D12 não fechou na máquina real... investigue com o cadastro e os dados reais desta instalação
— licença antiga migrada, uid gerado na migração, equipamento_uid do bordo e onde a entrega está gravando — e mostre
por arquivo:linha onde o casamento quebra").

## 1. O que a máquina real mede (dados, não opinião)

Front do terra (`GET /terra/dados` em `10.10.100.63:8765`, resposta JSON completa):

| bloco | campo | valor medido |
|---|---|---|
| identidade | `embarcacao`, `embarcacao_id` | `Notebook`, `Bancada testes 2` |
| identidade | `empresa` | `` (vazio) |
| identidade | `terra_id`, `servidor_central` | `servidor-2`, `http://187.127.60.250:8085` |
| identidade | `chave_ultimos4`, `ativada` | `7UBN`, `true` |
| bordo | `estado`, `equipamento`, `ultimo_sinal` | `nunca_visto`, ``, `` |
| bordo | `equipamentos`, `resumo` | `[]`, `{equipamentos:0, conectados:0, nunca_vistos:0}` |
| conexao | `anuncio_de_pe`, `estado_do_anuncio` | `true`, `pendente` |
| conexao | `endereco_anunciado`, `anunciado_em` | ``, `` |
| saude | `disco.usado_pct` | `null` |

O próprio terra, sobre o próprio anel de saúde (`GET /api/bordo/serie`, rota aberta):
`"o anel local desta maquina ainda nao tem ponto nenhum de saude"`.

O diretório central (VPS, `db/pipeline.db`):

- `saude_bordo` com `embarcacao_id='Bancada testes 2'` → **0 linhas**.
- Único fluxo vivo: `embarcacao_id='bancada'`, `maquina=DESKTOP-78DSH57`, `versao_app=0.74.0` — **194 entregas**
  depois de `16:00Z`, última `2026-12-23T19:28:14+00:00`.
- `terras`: `servidor-2` → `http://10.10.100.63:8765`, `estado='anunciado'`, `anunciado_em='2026-12-23T19:14:04+00:00'`.
- Durante a investigação o Servidor 2 parou de responder: `http://10.10.100.63:8765/api/licenca` → `http 000`.

## 2. Onde quebra, por `arquivo:linha`

**(a) `BORDO NUNCA VISTO` — não é o casamento D12 que quebra; não há entrega nenhuma para casar.**
O front lê o bordo **localmente** (`ground/front_do_terra.py:103-104` chama `/api/saude-do-bordo?embarcacao_id=`; a
rota está na lista de rotas PRÓPRIAS em `ground/api.py:9552-9558`, logo é lida de `127.0.0.1`, não do lado terra).
Sem `atual` e sem item de frota, `_bordo` cai em `estado='nunca_visto'` (`ground/front_do_terra.py:126-129`). O
casamento em si (`_uid_no_banco` → `uid='Bancada testes 2'`, `_tem_saude`) **não é exercido** porque não existe
linha alguma: o diretório confirma 0 linhas para este vaso e o terra confirma anel vazio. Ou seja: a entrega não
está chegando a esta instalação — e o front não diz isso, diz "nunca visto" (mesmo texto de um casamento quebrado).

**(b) `Empresa não medida` — o front lê o escopo de uma rota que não é própria e sem a prova local.**
`ground/front_do_terra.py:264` lê `/api/frota-resumo?embarcacao=...` e a empresa sai só de `escopo.empresa_nome`
(`:269`); `/api/frota-resumo` **não** está na lista de rotas próprias (`ground/api.py:9552-9558`), então a leitura vai
para o lado terra configurado — a VPS (`ground/api.py:9560`). O cabeçalho de prova `X-LECSOR-Terra-Local` só é
enviado quando a requisição é loopback (`ground/api.py:9565-9572` + `_local()`, `ground/api.py:5378-5379`); o
navegador do dono bate em `10.10.100.63` (não é loopback) → o diretório responde `401 "entre no sistema"`
(`ground/api.py:6147`) → `buscar` devolve `{}` (`ground/api.py:9579-9581`) → empresa vazia.
**Sinal medido que prova o caminho**: `empresa=''` mas `embarcacao='Notebook'` — este último tem fallback para a
licença local (`ground/front_do_terra.py:270`), aquele não tem fallback nenhum.

**(c) `Disco não medido` — no papel terra ninguém escreve o anel local.**
`_saude_do_terra` lê o anel por `/api/bordo/serie` (`ground/api.py:6075-6088`); o anel é
`saude/historico-da-saude.jsonl` (`ground/saude_do_bordo.py:516-519`) e só é escrito por
`saude_do_bordo.registrar_historico` a partir do **agente do bordo** (`ground/agente_de_ordens.py:1114`). Uma
instalação com papel **terra** não roda esse agente → anel vazio → CPU/disco "não medidos" na tela do próprio terra.

**(d) `Horário do anúncio três horas à frente` — o carimbo é impresso em UTC.**
`ground/front_do_terra.py:54-63 _quando`: `datetime.fromisoformat(...)` preserva o offset `+00:00` e imprime com
`strftime("%d/%m %H:%M")`, **sem** converter ao fuso da máquina. O diretório guarda
`anunciado_em='2026-12-23T19:14:04+00:00'` e a tela mostrou `19:14` com o relógio local em `16:14` — exatamente as
três horas. (`_ha_quanto` e o campo `agora` já usam `astimezone()`; só o carimbo ISO com offset ficou errado.)

## 3. Onde a entrega está gravando (resposta medida)

Nas instalações que **existem** no diretório, a entrega grava onde o vínculo manda:
`embarcacao_id='bancada'` → `terra_id='vps-principal'` → a entrega cai **no próprio diretório** (VPS), e é o que se
vê: `DESKTOP-78DSH57` entregando `0.74.0` a cada minuto, sob a licença antiga `'bancada'`. O vaso **`Bancada testes 2`**
(licença `7UBN`, criada 21/12 20:16Z, token de ingestão criado 23/12 13:56Z) **não tem entrega nenhuma** — nem no
diretório, nem no Servidor 2. O terra do Servidor 2 anuncia-se (`terras.anunciado_em=19:14:04Z`) e fica de pé, mas
nada chega.

## 4. Escopo da correção (Reversa) — ver `plano-aceite-real-do-terra.md`

F1 prova vermelha de instalação **migrada**; F2 empresa/escopo lidos onde existem; F3 anel local no papel terra;
F4 fuso local; F5 a tela diz **por que** não há bordo. Release só depois de validado, **aceite na tela do Servidor 2**,
sem deploy na VPS.
