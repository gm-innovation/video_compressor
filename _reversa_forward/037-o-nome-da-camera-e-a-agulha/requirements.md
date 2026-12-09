# 037 — O nome da câmera no seletor e a agulha da fita (medida)

- **feature-dir:** `_reversa_forward/037-o-nome-da-camera-e-a-agulha`
- **rodada:** 0.66.0
- **aberta em:** 2026-12-09
- **origem:** as DUAS lacunas que a 036 declarou FORA DE ESCOPO (`.reversa/active-requirements.json`, `note` da 036):
  1. a AGULHA DA FITA (D5 da 035, "NÃO medida");
  2. o NOME CRU NO SELETOR de câmeras.
  Dono (09/12/2026): *"'a única lacuna segue declarada: a agulha da fita (D5/035) e o nome cru no seletor.' trabalhe nisso agora"*.

## 1. O que o dono vê

### L1 — o nome cru no seletor (o que se vê)
O seletor de câmera da tela de Gravações mostra **o id do dispositivo**:
`cam-device-pnp-usb-vid-534d-pid-2109-mi-00-6-37f`. O dono não reconhece a câmera por esse texto.

**A causa (medida no código):** o id `cam-<slug>` nasce em `ground/varredura_do_bordo.py` (o `seletor` do
DirectShow, `@device_pnp_…`). O BORDO já publica o rótulo amigável no catálogo —
`resumo.camera_rotulo` ("USB Video (1)") — e o app JÁ o usa nas LISTAS (`rotuloDe`, `app/app.js:42`).
Mas o SELETOR (`preencherSeletorDeCamera`, `app/app.js:923`) montava o texto pelo mapa de TIPOS
(`NOMES_DE_TIPO[k] || k`): quando o tipo é conhecido (`radar`, `flir`) a tela ficava certa; quando o bordo
publica o **id do dispositivo como tipo**, o `|| k` mostrava o id. **Uma fonte de nome só para a tela toda.**

### L2 — a agulha da fita ("instável", e o dono: "não é possível conseguir medir")
A agulha da fita (`#ldd-cursor`) **nunca foi MEDIDA** na tela real (a sonda da 025/035 parou no login). O
dono relatou-a "instável". **Regra dura do repo: sem medida, a jornada é "NÃO MEDIDA" — nunca "OK".**

## 2. Requisitos funcionais

- **RF-01** — a opção do seletor de câmera mostra o **NOME do catálogo** (`resumo.camera_rotulo`); sem ele,
  cai no mapa de tipos; sem os dois, mostra o tipo. O **VALOR** da opção continua o TIPO (o filtro do cliente
  não muda).
- **RF-02** — o nome do seletor é o **mesmo** da lista e do `rotuloDe` (**uma fonte só**: sem dois nomes na
  mesma tela).
- **RF-03** — a agulha da fita é **MEDIDA** em dois regimes, na tela real:
  - **B1 (agulha do usuário):** um clique num bloco que o `<video>` não tem (sem bytes) põe a agulha onde o
    dono apontou e **o filme NÃO a puxa de volta** (feature 021). Mede o desvio em 4 s.
  - **B2 (agulha do filme):** com o bloco na tela e tocando, a agulha **ACOMPANHA** o vídeo (o desenho).

## 3. Regras de negócio

- **RN-01** — um nome por câmera: o seletor, a lista e o cabeçalho leem a **mesma** fonte (`camera_rotulo`).
- **RN-02** — a tela nunca mostra o id do dispositivo (`cam-device-pnp-…`, `@device_pnp_…`) para o cliente.
- **RN-03** — a medida da agulha é **impressa** (`MEDICAO DA AGULHA: {…}`) e vai ao `audit.md`: a agulha é o
  que se MEDIU, não o que se supôs.

## 4. Fora de escopo

- Mudar a RECEITA da agulha (a 021 já a fechou): aqui ela é **medida**, e só.
- A grafia `camâra` (fechada na 036) e a troca de câmera avisar (fechada na 036).

## 5. [DÚVIDA]

- A agulha "instável" que o dono viu é a **agulha do filme** avançando (o desenho, B2) ou a agulha do
  usuário voltando (o defeito que a 021 fechou, B1)? A medida do B1 (desvio 0,000 s) diz que **não volta**;
  se o dono ainda vê salto, é noutro regime (o `timeupdate`/ciclo de bloco) e precisa de outra medida.
