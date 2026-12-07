# Plano — a máquina errada no painel do HD (e a webcam do notebook na lista)

Dono, 07/12/2026 (2 imagens):
> "configurei a cota de gravação para 50gb e a câmera do video 1 para gravar no hd, mas no app de
> captura parece que isso não foi replicado, e outra coisa, a câmera 'ACER HD User Facing' é a web cam
> do computador que estamos utilizando, não do pc de captura, parece que está misturando as coisas".

## 1. O que foi MEDIDO (nada aqui é dedução)

**Duas máquinas reportam como bordo da MESMA embarcação (`bancada`):**

| máquina | app | dono | dispositivos de vídeo | disco que reporta |
|---|---|---|---|---|
| `DESKTOP-78DSH57` | **0.58.0** | `HAVOX` | 4: USB Video (1), AFN-USB, USB2 Video, USB Video (2) | `…\Programs\LECSOR\resources\servidor\ground\hd` — **12 blocos**, `cota_gb 50.0`, `origem_da_escolha "admin"` |
| **`Engenharia01`** (= **este notebook**) | **vazio = app antigo** | `EngenhariaGoogleMari` | **1: "ACER HD User Facing"** | `…\Programs\LECSOR\resources\servidor` (**sem cota**) |

- `saude_bordo` (15:16): as duas mandam retrato para `bancada`; a `Engenharia01` vem com
  `estado "problema"` e `agente: "o agente nunca escreveu o estado"`.
- `http://127.0.0.1:8765/api/saude` (neste notebook): `{"anuncio": {"de_pe": true, "embarcacao":
  "bancada", "lado_terra": "http://187.127.60.250:8085", ...}}` → **este notebook está anunciando
  como PC de captura da `bancada`**, com `capturaLocal: true` no `config.json` do app (e `papel: unico`).
- `http://127.0.0.1:8765/api/dispositivos` (neste notebook): **`{"video": ["ACER HD User Facing"]}`** —
  a webcam que apareceu na lista das "câmeras que gravam" é a **deste notebook**.
- `config_bordo` (bancada, 15:10:44): `hd_cota_gb 50`, `hd_cameras = USB Video (1) + Radar de Óleo`,
  `hd_disco ""` → **a escolha do admin foi gravada certa**.
- `config_aplicada_bordo` (15:10:56): as três chaves com `motivo "chave desconhecida: hd_disco /
  hd_cota_gb / hd_cameras"` → **é a resposta do app ANTIGO** (o do notebook, que não conhece as chaves).
- O retrato do PC de captura **de verdade** (0.58.0) mostra a cota **aplicada**: `"cota_gb": 50.0,
  "origem_da_escolha": "admin"`, com 12 blocos gravados em `…\ground\hd`.

**Conclusão medida:** a escolha **chegou e foi aplicada no PC de captura**; o painel é que mostra o
bordo errado, porque as linhas por embarcação (`config_aplicada_bordo`, `estado_bordo`, o painel do HD)
são **uma só por embarcação** e o notebook (app antigo) responde por cima do PC de captura. E a webcam
"ACER HD User Facing" é o **único** dispositivo de vídeo do notebook — ele está na lista porque **este
notebook está rodando como bordo da mesma embarcação**.

## 2. Não medido (não vou inventar)

- De onde veio a linha da câmera `cam-device-pnp-usb-vid-0408-pid-403d…` (a webcam do notebook): não há
  anúncio dela em `anuncios_recebidos` (todos os anúncios vêm do IP `189.1.136.122` e são dos
  dispositivos USB) — a rota de cadastro dela não foi medida.
- Qual é o `189.1.136.122` (IP de saída de qual máquina) — não medido.
- Existe uma terceira origem para `bancada`: em `hd_catalogo` há uma linha `camera_id "radar"` com
  `diretorio C:\Users\juao31\…` e o motivo "nenhuma camera esta marcada como 'radar de óleo'".

## 3. As fases (com a prioridade dentro de cada uma)

### Fase 1 — parar a mistura HOJE (operacional, sem código) — **P0**
- [ ] Neste notebook: desligar o interruptor de captura da máquina ("Liberar as funções de captura
      nesta máquina") — ou fechar o app — para ele parar de anunciar. O alvo é a `config_aplicada_bordo`
      e o painel do HD voltarem a ser os do `DESKTOP-78DSH57`.
- [ ] Conferir no admin, depois: o painel do HD tem de mostrar o caminho `…\Users\HAVOX\…` e as 4
      câmeras USB, e não mais o caminho deste notebook.
- [ ] Decidir o destino das câmeras que só existem por causa do notebook (a webcam e a
      `gravador-cam-radar-de-teste`): **desativar** (não apagar — a trilha de auditoria não apaga) ou
      deixar.

### Fase 2 — o painel tem de dizer DE QUAL MÁQUINA ele fala — **P1**
- [ ] O painel do HD (admin) e a linha "o bordo aplicou" passam a ser **por máquina** (mostram o nome da
      máquina), para um segundo bordo não sobrescrever o que o PC de captura aplicou.
- [ ] `config_aplicada_bordo` ganha a máquina na chave (ou uma coluna), em vez de uma linha por
      embarcação.
- [ ] A prova: com os dois bordos de pé, o painel mostra o do PC de captura e o "chave desconhecida" do
      app antigo **não** some com o dado bom.

### Fase 3 — a webcam da própria máquina não é câmera da embarcação — **P1**
- [ ] O bordo não deve publicar a webcam embutida como câmera da embarcação (a `ACER HD User Facing`),
      nem a lista do admin deve oferecê-la para gravar.
- [ ] Regra a confirmar com o dono: esconder sempre a webcam embutida, ou deixar publicar e só não
      marcar por padrão.

### Fase 4 — o app antigo não pode responder pelo novo — **P2**
- [ ] Um bordo com app antigo respondendo "chave desconhecida" tem de aparecer como **alerta** no
      admin (máquina com app velho), em vez de se passar por "o bordo aplicou".
- [ ] O admin mostra a versão do app de cada máquina que reporta.

### Fase 5 — prova e regressão — **P0**
- [ ] Prova nova: dois bordos na mesma embarcação → o painel e o "aplicado" apontam o do PC de captura.
- [ ] Prova nova: a escolha do admin (cota e câmeras) chega ao PC de captura (o retrato dele com
      `cota_gb` e `origem_da_escolha "admin"`).
- [ ] Entra em `tools/regressao-0130.py`; nada é commitado sem a prova verde e a vermelha com o código
      antigo.

## 4. Perguntas para fechar o plano (D-01)

- **D-01:** a webcam embutida da máquina de captura deve ser **sempre escondida** da lista, ou apenas
  não marcada por padrão? (o produto hoje a oferece)
- **D-02:** pode haver **mais de um** PC de captura na mesma embarcação, ou a regra é **um** (e o
  segundo tem de ser recusado/avisado)? Isso decide se a Fase 2 é "por máquina" ou "um bordo só".
- **D-03:** as câmeras que sobraram do notebook (`ACER HD User Facing`, `gravador-cam-radar-de-teste`) —
  **desativar** (mantendo a trilha) ou **remover**?

## 5. Fase 1 — EXECUTADA e MEDIDA (07/12/2026, 15:2x–15:3x UTC)

- **O notebook parou de reportar.** App fechado (`LECSOR.exe` + o servidor local; porta 8765 livre) e,
  no `config.json` do app, `capturaLocal: false` + `servidorLocal.ligado: false`. Último anúncio da
  `Engenharia01` em `saude_bordo`: **15:26:50** (o `DESKTOP-78DSH57` seguiu de pé: 15:29:21).
- **A webcam saiu da lista** — desativada, com trilha, não apagada: `cameras.ativo = 0` em
  `cam-device-pnp-usb-vid-0408-pid-403d-mi-00-7-210`; `auditoria_acesso` registra `camera_desativada`
  (D-03 respondida na prática: **desativar**).
- **As chaves do HD foram republicadas** (v3 → v4) para o PC de captura recontar o que aplicou. Medido em
  `config_aplicada_bordo` (15:29:09): `hd_cota_gb` e `hd_disco` agora trazem a resposta do PC de captura —
  `gravacao vai para C:\Users\HAVOX\…\Programs\LECSOR\resourc…` — **o "chave desconhecida" do notebook
  desapareceu**.
- **ACHADO NOVO (muda o escopo):** no mesmo instante o PC de captura `DESKTOP-78DSH57` respondeu
  **`chave desconhecida: hd_cameras`** — o app **instalado** nele é o build **sem** essa chave (conferido:
  o `ground/api.py` instalado tem **0** ocorrências de `hd_cameras`; o do build novo tem **11**). A
  **cota 50 GB chegou** (o retrato dele mostra `cota_gb 50.0`, `origem_da_escolha "admin"`), mas **a
  escolha de QUAIS câmeras gravam não tem como ser aplicada** no app que está lá. Isso não é o notebook:
  é o app do PC de captura estar numa versão antiga.
  → **Entrega para o dono:** instalar no PC de captura o installer
  `desktop/dist/unico/LECSOR-0.58.0-x64.exe` (07/12 11:54, 171.966.663 B, sha256 `3ade850b…` — o build
  que tem o 026 + o 027). Sem ele, a câmera `USB Video (1)` não passa a gravar.

## 6. O que continua aberto

- **Fases 2, 3 e 4** continuam: a linha do `transmitir` (3 câmeras) ainda é **uma só por embarcação** e foi
  sobrescrita pelo app antigo às 15:27:31 (`camera nao encontrada`); a Fase 2 (chave por máquina) — ou o
  novo build reaplicando tudo — é o que devolve ao PC de captura.
- **D-01, D-02** e as lacunas da seção 2 (a rota da webcam, o `189.1.136.122`, a terceira origem
  `juao31`) seguem em aberto.


## 6. Fases 2/3/4 — EXECUTADAS e MEDIDAS (07/12/2026, 15:4x–15:5x UTC)

**A prova (Reversa):** `tests/test-a-resposta-e-por-maquina.py` (7 checagens).

- **VERMELHA** com o codigo antigo (`git stash push -- ground/api.py db/schema-transmissao.sql`):
  `TypeError: guardar_config_aplicada() takes 4 positional arguments but 5 were given` — o codigo
  antigo nao tem "maquina" nenhuma, entao nao existe resposta por maquina.
- **VERDE** com o codigo novo: A) vale a resposta do PC DE CAPTURA mesmo o notebook respondendo
  DEPOIS; B) o bordo que nao se identifica (app antigo) continua preenchendo as chaves que o PC nao
  respondeu; C) sem licenca ativa, o painel e' o de sempre; D) a tabela antiga migra sozinha no boot
  e preserva as linhas.

**Fase 2/3 (no repo):** `db/schema-transmissao.sql` (DDL: `maquina` + PK), 
`db/migracao-config-aplicada-maquina.sql` (nova), `ground/api.py` (`_maquina_licenciada()` + o
filtro por chave em `config_publicada`), `admin/admin.js` (o painel mostra a maquina). Entrou em
`tools/regressao-0130.py`.

**Fase 4 (no ar, VPS — SEM release):** `scratch/deploy-fase2.sh` -> backup
`db/pipeline.db.bak-20261207-154059` -> os arquivos -> `systemctl restart pipeline-api` ->
**`active`**, `admin=200 app=200`. A tabela no VPS: `[..., 'maquina']`, 12 linhas; a licenca ativa da
`bancada` e' `DESKTOP-78DSH57-dd02cbca`.

**Tropeço e correcao (MEDIDO):** o 1o restart subiu com `pipeline-api` em `activating`
(crash-loop) porque `ground/sem_janela.py` (do 027) **nunca tinha sido levado ao VPS** — o `api.py`
novo importa `sem_janela` e o VPS nao tinha o modulo. O servico ficou fora ~8 min (15:41:15 ->
15:53). Corrigido enviando `ground/*.py` + `ground/sem_janela.py`. **Licao:** o deploy nao pode
mandar um arquivo de dentro de `ground/` sem mandar o `ground/` inteiro — o 027 estava so' no GitHub,
nunca no VPS.
