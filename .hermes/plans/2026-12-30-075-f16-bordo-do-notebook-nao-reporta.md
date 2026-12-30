# Plano — F16 (075): o bordo do notebook não reporta ao terra anunciado

**Status:** aguardando aprovação (ordem do dono 30/12 ~16:22 — *"Diagnosticar e resolver pelo Reversa, com
causa em arquivo:linha e prova, nesta ordem"*).

## Medição (30/12, máquinas reais; `arquivo:linha` e API)

- **App em execução nesta máquina (bordo do notebook)**: `LECSOR.exe` de
  `…\AppData\Local\Temp\f11-prova\app\LECSOR\` (cópia da prova da F11, versão **0.106.0**), `api.py 8765` de pé
  (PID 416000). `%APPDATA%\LECSOR\licenca.json`: chave `…7UBN`, `embarcacao_id` **`Bancada testes 2`**,
  `embarcacao_nome` **`Notebook`**, `terra_id` `servidor-2`, `endereco` `http://10.10.100.25:8765`.
- **Diretório (central, medido no banco da VPS)**: `embarcacoes` tem `id='Bancada testes 2'`, `nome='Notebook'`;
  `licencas` `lic-be16a59b23eb.embarcacao_id='Bancada testes 2'`. **O `id` é essa string; "Notebook" é o NOME.**
- **Banco local do bordo** (`%APPDATA%\LECSOR\pipeline.db`): `embarcacoes` só tem `bancada` e `psv-exemplo`
  (**não existe linha `Bancada testes 2`**); `cameras`: cam-01/cam-02 de `bancada`; `radar_fonte` vazio em todas;
  `gravacoes` 0 linhas.
- **Log do bordo** (`…\servidor\desktop-logs\api.log`): `[api] bordo: token de ingestao retomado pela chave
  (Bancada testes 2, fonte diretorio)` — **a F15 funciona** — e, duas vezes, `[api] varredura do bordo nao
  cadastrou nada: a embarcacao 'Bancada testes 2' do pacote nao existe no banco desta maquina`.
- **`/api/bordo` do bordo**: `agente.no_ar=false`, motivo *"o agente de ordens ainda não deu sinal nesta máquina"*;
  `gravacao.ligada=false`, motivo *"nenhuma camera esta marcada como 'radar de óleo' no app do admin"*;
  `lado_terra.base = http://10.10.100.25:8765` (o alvo está certo).
- **Processos**: só `api.py` — **não há `agente_de_ordens.py`, `repasse.py` nem `gravacao_continua.py`** no ar.

## Causa de cada item (medida, não presunção)

1. **Radar desligado**: `desktop/servidor.js:259` — sem `LECSOR_GRAVACAO_CONTINUA=1` o gravador não sobe
   (`gravacao-continua.log`: *"DESLIGADA (o admin liga com LECSOR_GRAVACAO_CONTINUA=1)"*); e **nenhuma câmera
   está marcada como radar de óleo** no banco local (motivo do `/api/bordo`, `embarcacoes.radar_fonte` vazio).
   É **configuração**, não fonte inalcançável. Bônus medido: o `hd-escolha.json` aponta o HD para
   `…\Programs\LECSOR\resources\servidor\ground\hd`, que **não é a pasta do app em execução** (o app roda de
   `Temp\f11-prova`).
2. **Agente de ordens sem sinal**: `desktop/servidor.js:240-245` — o subidor só sobe `agente_de_ordens.py`
   quando o **pacote** traz `LECSOR_TOKEN_INGESTAO`; sem ele, `ordens = "DESLIGADO — falta o
   LECSOR_TOKEN_INGESTAO do pacote"` (`agente-ordens.log`, medido). A F15 pôs a retomada pela chave no
   **API** (`ground/api.py`, medido no log), mas **o subidor ficou com o portão velho** → o agente nunca sobe,
   não há batida (`no_ar=false`) e **nada é entregue**. **É o mesmo defeito da 0.105.0** (o portão do subidor),
   agora com a prova de que o token já é retomável.
3. **Divergência de identidade — e ela IMPEDE a entrega**: `ground/varredura_do_bordo.py:67-70` pega a
   embarcação da **licença**; `:117` aborta com *"a embarcacao '…' do pacote nao existe no banco desta
   maquina"* quando o `id` não tem linha local. Como o diretório usa `id='Bancada testes 2'` e o banco local só
   tem `bancada`, a varredura **não cadastra e não publica nada** → o terra do Servidor 2 fica com
   `tentativas={}` e `ultimo=""` (o "nunca reportou"). **A tela do terra mostrar "Notebook" (nome) esconde o
   `id` divergente** — o descasamento é real e é a causa do silêncio de cadastro.
4. **Entrega com o radar gravando**: não medida ainda — depende de (2) e (3); sem os processos (agente/repasse)
   e sem a varredura publicar, não há o que entregar.
5. **Separação**: as recusas `bancada → licença bancada` no central são do **outro** pareamento (bordo da
   bancada 0.95.0 → central, token velho; cura = instalar a 0.106.0 na bancada) — fora deste defeito.

## Correção proposta (uma frente, sem tocar no que já funciona)

1. `desktop/servidor.js` (portão do subidor): subir `agente_de_ordens.py` e `gravacao_continua.py` quando houver
   **licença ativada** (a embarcação vem da licença) ou token do pacote — nunca exigir o token do pacote
   (F15/RN-64 vale para o subidor também).
2. `ground/varredura_do_bordo.py` + caminho da licença: quando a licença traz uma embarcação que **não existe
   localmente**, **adotar a da licença** (criar a linha a partir do diretório — id, nome, cliente, terra),
   declarando a origem, em vez de abortar a varredura; registrar em auditoria.
3. Item 1 não é código: declarar o que falta (marcar a câmera como radar de óleo no admin + ligar
   `LECSOR_GRAVACAO_CONTINUA=1`) e, com o seu `aprovado`, ligar no ambiente de teste e dizer o que o bordo
   passa a gravar (blocos de 60 s em `ground/hd`, cota 50 GB da pasta).
4. Onde o app roda: hoje ele está em `Temp\f11-prova\...` (cópia da prova da F11). Para o aceite valer é preciso
   a **0.107.0 instalada por cima** no notebook — a correção sai em versão nova, nenhum asset se troca.

## Prova

- Suíte: regressão permanente (teste novo) — "licença com embarcação que não existe localmente ⇒ a varredura
  adota a da licença e publica" + "subidor sobe o agente sem token do pacote, com licença ativa"; vermelho no
  HEAD atual, verde no conserto.
- Campo: com a versão nova instalada, o terra sai de `nunca reportou`, identifica o equipamento e o sinal fica
  **≥ 5 min vivo na grade**, medido nas duas telas (notebook → Servidor 2).
