# D8 (073) — fechar na máquina instalada

Data: 2026-12-23 · Pedido do dono (verbatim): *"D8 nao fechou na maquina instalada… Relate o que mudou
com arquivo:linha e a prova verde. Nao declare fechado sem a saude do terra de pe."*

## Medição de entrada (Muse, SSH, 23/12 09:32)

| Onde | Medido |
|---|---|
| TERRA `DESKTOP-83326N1`, 0.86.0 | API escuta `0.0.0.0:8765`; `/api/saude`: `sou_o_lado_terra=false`, `papel="esta maquina envia o cadastro para o lado terra"`, `anuncio.de_pe=false`, faltando token, `token=false`; `licenca.json`: Notebook/servidor-2 ativa, diretório VPS, **endereço gravado `http://10.10.100.63:8085`, onde nada escuta** |
| BORDO `DESKTOP-78DSH57` | embarcação bancada, lado terra VPS, `de_pe=true`, identidade diferente da do terra (o dono troca a chave) |
| Reprodução local (esta máquina, pacote 0.86.0 real, userData novo) | `painel="/terra"` em `/api/licenca` → o **papel do pacote está certo**; `/api/saude` `sou_o_lado_terra=false` |

## Causa (por arquivo:linha)

1. `ground/repasse.py:94` — `sou_o_lado_terra()` responde por **endereço** (`eh_esta_maquina(_base_do_terra_efetiva())`)
   e ignora o **papel**. `_base_do_terra_efetiva()` (`repasse.py:81`) lê `licenca.endereco_do_terra()` →
   `licenca.py:249` devolve o `endereco` **gravado**. Com o endereço gravado em outra porta (o "8085
   fantasma"), `eh_esta_maquina()` (`ferramentas.py:202`, exige IP **e porta**) dá `False` → o terra se
   declara bordo: `de_pe=false`, `faltando=["token de ingestão"]` e a frase errada na tela.
2. `ground/api.py:9529` (`_assentar_no_terra`) — grava `"endereco": lic.get("endereco","")`: o endereço que
   quem **validou** devolveu, não o endereço que **esta máquina mediu**. É assim que o fantasma entra e
   **persiste** na licença (mesmo re-ativando).
3. Máquina **já ativada** não tem quem provisione o token: `_assentar_no_terra` (`api.py:9546`) só roda na
   ativação. A do dono ativou sob a 0.85.0 (a rota `/api/diretorio/token` só passou a existir na VPS hoje)
   → ficou ativa, sem token e sem anúncio, para sempre.

## Correções (P0)

- **F1 — o papel manda** (`ground/repasse.py`): `LECSOR_PAPEL=terra` → `sou_o_lado_terra()` verdadeiro, antes
  de qualquer medição de endereço. O app já grava o papel (`desktop/configuracao.js:41` → `papel: PAPEL`;
  `desktop/servidor.js:112` → `LECSOR_PAPEL`).
- **F2 — grava o endereço MEDIDO** (`ground/api.py` `_assentar_no_terra`): `endereco` = `endereco_anunciavel()`
  (o mesmo que se anuncia), nunca o eco de quem validou.
- **F3 — cura no boot** (`ground/api.py`, nova `retomar_o_terra_no_boot()`, chamada em `principal()`): se
  esta máquina é o lado terra e há licença ativa → (1) provisiona o token que falta (da chave, aqui ou no
  lado terra) e grava no ambiente da instalação; (2) corrige um `endereco` guardado que não é onde se
  escuta; (3) mede a escuta no próprio endereço e **anuncia** (pendente e explícito quando não mede).

## Prova

- **P1** `tests/test-082-o-terra-ja-ativado-se-cura-no-boot.py` (novo): licença com **endereço fantasma**
  (`:8085` de mentira), **sem** token → sobe o servidor → mede: `sou_o_lado_terra=true`, `papel` correto,
  `de_pe=true`, token provisionado e guardado, `endereco` da licença corrigido para a porta real, e o
  anúncio no central no endereço que escuta; o central recebe a entrega do bordo e o front diz CONECTADO.
- **P2** `tests/test-081-…` (o vermelho→verde do D8) continua verde, e as 9 provas de 073.
- **P3** reprodução no pacote instalado (esta máquina): `LECSOR-Terra.exe` com licença fantasma → `/api/saude`
  com `de_pe=true` e `papel` de lado terra.

## Ordem de entrega

commit no `main` → push → **release só depois do aceite do dono** (a 0.86.0 publicada não fecha o D8; o
dono troca a chave do bordo de teste e faz o aceite no Servidor 2).
