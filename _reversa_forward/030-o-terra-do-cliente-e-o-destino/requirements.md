# Requirements: o terra do cliente (o instalável) e o destino

> Identificador: `030-o-terra-do-cliente-e-o-destino`
> Data: `2026-12-07`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

Hoje o lado terra é app NOSSO, instalado à mão na nossa VPS: não existe instalável (o único que o repo
constrói é o Windows do desktop, `npx electron-builder --win nsis`) e nada no produto aponta o bordo
para outro destino. Resultado: nenhum cliente que não queira o vídeo na nossa VPS pode receber em
servidor/NAS próprio. A feature entrega **o instalável do lado terra** (o mesmo app: `ground/` + mediamtx
+ `admin/`+`app/` + `db/`) para um Linux do cliente — VPS, servidor ou NAS — **e o destino como
configuração**, para o bordo entregar nesse terra e o admin/cliente olharem para ele.

## 2. Contexto a partir do legado

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `desktop/construir-instaladores.sh:49` | `npx electron-builder --win nsis` — o ÚNICO instalador do repo é Windows | 🟢 |
| `desktop/dist/{terra,admin,cliente,captura}/` | o pacote é construído por PAPEL; o de terra já existe | 🟢 |
| `desktop/package.json:57-113` | o pacote leva `ground/`, `admin/`, `app/`, `db/`, `fronts/`, `tools/mediamtx`, `tools/python` | 🟢 |
| `desktop/baixar-servidor.sh:91-95` | o instalador exige e embute o "código do servidor" | 🟢 |
| `docs/instalacao-transmissao-a-pedido.md:30-62` | o doc ensina a instalar o **bordo** (2 peças + systemd); o terra não tem instalador | 🟢 |
| `docs/instalacao-transmissao-a-pedido.md:43-50` | as envs do bordo: `LECSOR_LADO_TERRA_API`, `LECSOR_TOKEN_INGESTAO`, `LECSOR_EMBARCACAO`, `LECSOR_PORTA_LOCAL` | 🟢 |
| `ground/agente_de_ordens.py:30-33` | o destino do bordo vem da instalação (`LECSOR_LADO_TERRA_API` / `LECSOR_DESTINO_SRT`) | 🟢 |
| `ground/api.py:1168-1169` | as 9 chaves publicadas pelo admin — **nenhuma** é destino | 🟢 |
| `admin/admin.js:3014-3024` | o cadastro de embarcação é id/nome/IMO — sem destino | 🟢 |
| `ground/terra-teste.sh:1-14` | a VPS como terra: `mediamtx` (SRT 8890, RTSP 8554) sob `/opt/pipeline/app` | 🟢 |
| `scratch/deploy-*.sh` | o deploy do terra hoje é script manual, nosso | 🟢 |
| `docs/instalacao-transmissao-a-pedido.md:39-41` | o bordo **não abre porta** — ele pergunta; o terra nunca conecta para o bordo | 🟢 |
| **MEDIDO na VPS de produção, 07/12/2026** | a API roda por **systemd**: `ExecStart=/bin/bash -lc exec python3 ground/api.py 8085`, `WorkingDirectory=/opt/pipeline/app`, `Environment=LECSOR_SRT_HOST=127.0.0.1 LECSOR_SRT_PORT=8890 LECSOR_BIND=0.0.0.0` | 🟢 |
| **MEDIDO na VPS** | o **mediamtx roda em Docker**: as portas 8554 (RTSP), 8888/8889 (SRT) e 9997 (API do mediamtx) pertencem a `docker-proxy` | 🟢 |
| **MEDIDO na VPS** | `python3 3.12.3`, `psutil 5.9.8`, `ffmpeg`/`ffprobe` em `/usr/bin` — e **nenhum proxy/TLS** (sem nginx, caddy, traefik ou certbot) | 🟢 |
| **MEDIDO na VPS** | `/opt/pipeline/app` ocupa **15 GB** (com mais de 30 pastas `backup.antes-*`) e o mediamtx tem configuração em **dois** lugares: `ground/mediamtx.yml` e `/opt/pipeline/conf/mediamtx.yml` | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| cliente que não aceita a nossa VPS | receber o vídeo no próprio servidor/NAS | instala o terra dele e o bordo entrega lá |
| admin (o dono) | provisionar a embarcação de um cliente assim | gera o acesso e o endereço do terra **do cliente** |
| operação | manter a instalação do cliente | instala, confere e atualiza sem técnico indo a bordo |

## 4. Regras de negócio novas ou alteradas

1. **RN-01:** o lado terra é um **instalável** — o mesmo app do produto, **para Linux e Windows** (D2), na máquina do cliente (VPS, servidor ou NAS). 🟢
   - Origem no legado: hoje só existe o deploy manual nosso (`scratch/deploy-*.sh`) e o pacote Windows
   - Tipo: nova
2. **RN-02:** o **destino é configuração POR EMBARCAÇÃO** (D1): o bordo entrega no terra daquela embarcação e por ele é atendido. 🟢
3. **RN-03:** a arquitetura não muda: o bordo **não abre porta** e o terra **nunca inicia conexão** para o bordo. O endereço é configurado **na embarcação** e viaja na **chave de licença** (D3): o bordo o lê sem depender de rede. 🟢
4. **RN-04:** nada de token/credencial no repositório — só em arquivo de ambiente do serviço (`docs/instalacao-transmissao-a-pedido.md:88-94`). 🟢
5. **RN-05:** a nossa VPS de hoje não pode quebrar: a instalação que existe continua no ar e vira só mais um terra. 🟢
6. **RN-06:** o terra do cliente é **independente, mas não cego para nós** (D4): a nossa administração acessa **o terra e o bordo**, e **sempre sabe se os dois estão funcionando**. 🟢
7. **RN-07:** **atualização do terra**: nós **enviamos** a atualização e o **app do cliente autoriza** — nenhuma atualização entra sem a autorização dele. 🟢

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | instalável do lado terra (Linux x86_64) | Must | numa máquina limpa, o instalador deixa a API, o mediamtx, o banco e os fronts no ar | 🟢 |
| RF-02 | configurar na instalação a porta, o domínio/URL, o diretório das gravações, o banco e o token de ingestão | Must | o instalador grava a configuração (arquivo de ambiente) e não pede senha em formulário | 🟢 |
| RF-03 | o destino do bordo é apontável | Must | o bordo entrega no terra do cliente e o admin/cliente daquele terra o veem | 🟢 |
| RF-04 | o instalador deixa o serviço subindo sozinho (e o mediamtx junto) | Must | máquina reiniciada: API e mediamtx voltam sem ninguém | 🟢 |
| RF-05 | o instalador mede o resultado no fim | Should | imprime o mesmo "como saber que está funcionando" do `docs/instalacao-transmissao-a-pedido.md:96-105` | 🟢 |
| RF-06 | as migrações do banco rodam na instalação | Must | banco novo sai com o schema da versão; banco existente migra sem perder linha | 🟢 |
| RF-07 | um terra de cliente não depende da nossa VPS | Should | desligada a nossa VPS, o terra do cliente segue atendendo os usuários dele | 🟡 → [a decisão D1] |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Portabilidade | o alvo do instalável precisa ser decidido | `mediamtx` e Python portátil têm builds por arquitetura — o pacote de hoje é `win-x64` | 🔴 → [a decisão D2] |
| Segurança | o terra do cliente é exposto na internet: HTTPS e senha forte por padrão | hoje a VPS não tem proxy (`sem nginx`) | 🟡 |
| Operação | atualizar o terra do cliente tem de ser possível sem ir à embarcação (regra do dono: o app de captura congela) | `docs/instalacao-transmissao-a-pedido.md:2-4` | 🟢 |

## 7. Critérios de Aceitação

```gherkin
Cenário: um cliente com terra próprio
  Dado o cliente que não quer o vídeo na nossa VPS
  Quando o terra dele é instalado e o destino é apontado no bordo
  Então o vídeo entra no servidor dele, o admin/cliente dele o acessam ali, e a nossa VPS fica fora

Cenário: a instalação não quebra a minha VPS
  Dado o terra que já roda hoje
  Quando a nova instalação sobe
  Então o serviço continua no ar e o banco migra sem perder linha
```

## 8. Prioridade MoSCoW

| Item | MoSCoW | Justificativa |
|------|--------|---------------|
| RF-01, RF-02, RF-04, RF-06 | Must | sem isso não há instalável |
| RF-03 | Must | o terra do cliente só serve se o bordo entregar nele |
| RF-05, RF-07 | Should | o conforto e o isolamento de fato |

## 9. Esclarecimentos

> Respostas do dono em 07/12/2026, **verbatim** — fecham o estágio `clarify`.

- **D1 — "D1 - embarcação"** → o terra é **por embarcação** (não por cliente).
- **D2 — "D2- prepara para linux e windows"** → o instalável sai para **Linux e Windows**.
- **D3 — "D3- sim, chave de licença, configuro a embarcação com o endereço e a chave já leva o endereço"** → o endereço é configurado **na embarcação** e a **chave de licença carrega o endereço**.
- **D4 — "D4- sim, mas nós precisamos continuar podendo acessar através do admin"** → o terra do cliente é independente, **mas a nossa administração continua acessando**.
- **D4 (ampliada, 07/12/2026) — "D4- nós podemos acessar tanto o terra quanto o bordo, precisamos sempre saber se está tudo funcionando corretamente, no caso do terra, devemos poder enviar atualizações e o app cliente autorizar"** → a nossa operação acessa **o terra e o bordo**; o **estado dos dois** tem de estar sempre visível para nós; e **enviamos atualização ao terra**, com o **app do cliente autorizando**.
- **Lembrete do dono:** *"me lembre depois de continuar com o 029"* → a rodada 029 (o painel sem duplicados) está pausada e deve ser **retomada quando esta fechar**.

## 10. Lacunas

Nenhuma `[DÚVIDA]` aberta: as quatro decisões foram respondidas pelo dono (§9). As escolhas técnicas que
decorrem delas (serviço por sistema operacional, empacotamento do `mediamtx`, forma do vínculo de
administração) vivem no `roadmap.md`, como decisão técnica marcada 🟢/🟡.

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-07 | Versão inicial gerada por `/reversa-requirements` | reversa |
