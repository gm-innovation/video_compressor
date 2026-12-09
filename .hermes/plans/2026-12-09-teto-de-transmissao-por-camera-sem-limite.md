# Plano — teto de transmissão POR CÂMERA (vazio = sem limite de tempo) — rodada 042

**Status: APROVADO e EXECUTADO** (o dono mandou *"prossiga"* em 09/12/2026; as decisões A, B, C e D
seguiram a recomendação deste plano — A sim, B sem teto, C mantém a rede de 2 h, D o teto por embarcação
deixa de valer). Documentos do Reversa em `_reversa_forward/042-o-teto-por-camera-e-sem-limite/`.

## O pedido (dono, verbatim, 09/12/2026)

> *"se deixar o teto de transmissão vazio, a câmera continua transmitindo enquanto a tela estiver aberta,
> pausa a transmissão nas outras regras, saindo da tela por mais de 60s desligando o computador..."*

e, emendando o escopo:

> *"isso precisa ser definido por câmera, não por embarcação e nem por empresa"*

Duas coisas, então: **o teto vazio = SEM LIMITE de tempo** (a sessão vive enquanto houver alguém na tela; o
que a encerra são as regras que já existem — 60 s sem batimento, bordo mudo — e o "parar" do
cliente/admin) e **o teto é POR CÂMERA** (não por embarcação, não por empresa).

## O que foi medido hoje

| # | O que | Medido | Onde |
|---|---|---|---|
| 1 | O teto é publicado **por embarcação**, não por câmera | a tela manda `camera_id: ''` | `admin/admin.js:3184-3193` |
| 2 | O BANCO e a função já suportam por câmera | `config_bordo` tem `camera_id` na chave primária `(embarcacao_id, camera_id, chave)`; `publicar_config(embarcacao_id, camera_id, chave, valor)` já recebe o `camera_id` | `db/schema-transmissao.sql:185-194`; `ground/api.py:1368` |
| 3 | O BORDO aplica o teto **por embarcação** | `aplicar_config_local(camera_id, chave, valor)` **recebe** o `camera_id`, mas o trecho do `teto_s` grava com `('', chave, ...)` fixo; e o `teto_do_bordo()` lê `config_local WHERE camera_id=''` | `ground/api.py:1727-1736`; `ground/agente_de_ordens.py:85-110` |
| 4 | O campo do admin **não aceita vazio** | publicar vazio manda `teto_s = 0` e a API **recusa** ("fora da faixa do produto (60 a 7200 s)") | `admin/admin.js:3188`; `ground/api.py:1427-1433` |
| 5 | Mesmo sem nada publicado, a sessão **tem prazo** | `duracao_da_transmissao` cai no cadastro do cliente ou em `TEMPO_MAXIMO_PADRAO` = **900 s** | `ground/api.py:693-720`, `524` |
| 6 | O que **já encerra** a sessão (e não muda) | 60 s sem batimento; bordo mudo; ordem sem resposta; o "parar" | `ground/api.py:2658-2725`, `529` |
| 7 | Precedentes úteis | "vazio = sem limite" já existe na mesma tela (cota do HD); o teto do PRODUTO já tem "sem teto" (0) | `admin/admin.js:3398`, `1420` |
| 8 | A rede do bordo | `teto_do_bordo()` = o publicado **ou** o padrão **7200 s (2 h)**; corta só o envio **órfão** | `ground/agente_de_ordens.py:52,85-110,211` |

**Conclusão:** o teto hoje é por embarcação, o campo vazio dá erro e, sem publicação, a sessão ainda cai em
900 s — o pedido não está atendido em nenhum dos dois pontos.

## Fase 1 — o teto POR CÂMERA no admin (P0)

- **T1.1** `admin/admin.js`: o campo "Teto de transmissão (minutos)" **sai do cartão da embarcação** e entra
  no **cartão de cada câmera** (onde já vivem alvo/transmitir/gravação), com o rótulo
  **"— vazio = sem limite"** e a publicação mandando o `camera_id` da câmera.
- **T1.2** o cartão da embarcação deixa de publicar `teto_s` (a chave fica só por câmera); a nota de estado
  por câmera diz "publicado — sem teto (a transmissão segue enquanto a tela estiver aberta), aguardando o
  bordo / aplicado (vN)".

## Fase 2 — validação e leitura por câmera (P0)

- **T2.1** `ground/api.py` (`validar_config`, `teto_s`): aceitar **`0` = sem teto** e manter **60–7200** para
  os tempos; a chave passa a **exigir `camera_id`** (como o `transmitir` já exige).
- **T2.2** `teto_da_embarcacao` → **`teto_da_camera(embarcacao_id, camera_id)`**: lê o `teto_s` daquele
  `camera_id`, distinguindo **"0 publicado = sem teto"** de **"nada publicado"**.
- **T2.3** `duracao_da_transmissao(embarcacao_id, camera_id, usuario_id, pedido)`: com "sem teto" na câmera
  → **sem limite**; o teto do PRODUTO, se existir, continua cortando por cima (Decisão A).

## Fase 3 — a sessão e a tela do cliente (P0)

- **T3.1** `POST /api/transmissao/iniciar`: usa o teto **da câmera**; sem limite, `termina_em = ''` (o vigia
  **já** ignora `termina_em = ''` na regra "por tempo" — `_vigiar_uma_vez`, `:2690`).
- **T3.2** `GET /api/transmissao` e `/continuar`: `tempo_maximo_s = 0` (sem limite) e **não inventar prazo**
  (`/continuar` hoje cai em `TEMPO_MAXIMO_PADRAO`, `:6358`).
- **T3.3** `app/app.js`: sem `termina_em`, mostrar **"no ar · sem limite"** no lugar do cronômetro e **não**
  disparar o aviso do último minuto (hoje apareceria "será encerrada em 00:00", `app/app.js:2742-2803`).

## Fase 4 — o bordo, por câmera (P0)

- **T4.1** `aplicar_config_local`: no `teto_s`, gravar com o **`camera_id` recebido** (hoje fixa `''`).
- **T4.2** `agente_de_ordens.teto_do_bordo()` / `vigiar_teto()`: teto **por câmera/fluxo** (hoje um só,
  lido de `camera_id=''`), com a rede padrão de 2 h mantida para o envio órfão (Decisão C).

## Fase 5 — as regras que encerram e a prova (P1)

- **T5.1** provar que, **com o teto da câmera vazio**, a sessão continua encerrando por **60 s sem batimento**,
  **bordo mudo** e **"parar"** (cliente/admin) — e que o teto de **outra** câmera não a afeta.
- **T5.2** prova vermelho→verde em `tests/test-teto-por-camera-e-sem-limite.py`; revisar os testes que hoje
  contam com o teto por embarcação.
- **T5.3** deploy na VPS (`ground/` + `admin/` + `app/`), medida real, audit + sync + nota no vault.

## Decisões que precisam do "aprovado" (com a minha recomendação)

- **A) Com o teto da câmera vazio, o teto do PRODUTO ainda corta?** — **Recomendado: SIM** (é a política
  global; sem teto no produto também, é ilimitado de verdade).
- **B) Câmera que NUNCA publicou nada (nunca mexeram no campo):** — **Recomendado: tratar igual a "sem
  teto"** (uma regra só; a fonte do tempo é o cartão da câmera e o cadastro antigo por cliente sai de cena).
- **C) A rede de segurança do BORDO (2 h, só envio órfão):** — **Recomendado: manter**, e declarar o efeito
  colateral: uma sessão "sem limite" com alguém na tela **também** seria cortada pelo bordo ao passar de 2 h
  — se quiser "sem limite de verdade", digo o custo de subir/tirar a rede e faço junto.
- **D) O teto por embarcação que já está publicado** (a `bancada` tem `teto_s=900` com `camera_id=''`): —
  **Recomendado: ele deixa de valer** e o admin republica por câmera; digo no deploy o que fica sem efeito.

## Riscos e o que NÃO muda

- **Não muda**: o teto do produto, o batimento de 60 s, o "bordo mudo", a ordem sem resposta, o "parar", a
  gravação (o corte por tempo já espera a gravação) e a lista fechada de tempos.
- **Risco**: `camera_id` no `teto_s` é uma migração de dado (o que está publicado por embarcação fica para
  trás) e o `termina_em = ''` precisa ser conferido em toda leitura (histórico, relatórios, a tela).
