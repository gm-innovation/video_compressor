**Status:** aguardando aprovação

# O terra do cliente: o instalável e o destino (rodada 030)

> Artefato do Reversa: `_reversa_forward/030-o-terra-do-cliente-e-o-destino/requirements.md`
> Data: 2026-12-07 · Rodada 0.59.0 (SEM bump e SEM release) · Repo: `lecsor-pipeline-video`

## O que o dono pediu
"precisamos de um instalável no lado terra, para poder instalar em uma vps, servidor ou nas do cliente" +
"há clientes que não querem que as imagens sejam enviadas para a nossa vps… precisamos poder apontar a url".

## Evidência (medida — o instalável do terra não existe)
| Fato | Como foi verificado |
|---|---|
| o único instalador é Windows | `desktop/construir-instaladores.sh:49` = `npx electron-builder --win nsis` |
| o pacote já carrega o servidor inteiro | `desktop/package.json:57-113` (`ground/`, `admin/`, `app/`, `db/`, `fronts/`, `tools/`) |
| o pacote é construído por papel | `desktop/dist/terra/`, `admin/`, `cliente/`, `captura/` (`win-unpacked`) |
| o bordo entrega onde a INSTALAÇÃO manda | `ground/agente_de_ordens.py:30-33` (`LECSOR_LADO_TERRA_API`/`LECSOR_DESTINO_SRT`) |
| o admin não publica destino | `ground/api.py:1168-1169` (9 chaves, nenhuma é destino) |
| o cadastro de embarcação não tem o campo | `admin/admin.js:3014-3024` (id/nome/IMO) |
| o deploy do terra é manual e nosso | `scratch/deploy-*.sh`; doc de instalação só do BORDO (`docs/instalacao-transmissao-a-pedido.md:30-62`) |
| o bordo não abre porta | `docs/instalacao-transmissao-a-pedido.md:39-41` |

## Fases

### Fase 1 — P0: o desenho do instalável (e a sonda)
- **P0** inventário fechado do que o terra precisa: Python + `psutil`, `ffmpeg`, `mediamtx`, o `ground/`, os fronts (`admin/`+`app/`), o `db/` (schema + migrações), as portas (API 8085, SRT 8890, RTSP 8554, API do mediamtx 9997) e o `ground/mediamtx.yml`.
- **P1** sonda `scratch/sonda-030-terra.py` que instala numa máquina limpa (ou container) e mede: `/app` responde, o mediamtx sobe, o banco tem o schema.
- **Critério:** a sonda lista o que falta para uma máquina limpa; nada instalado à mão.

### Fase 2 — P0: o destino como configuração
- **P0** decidir e implementar COMO o endereço chega ao bordo (D3) — respeitando a regra dura: o bordo não abre porta e o terra não inicia conexão.
- **P1** o destino por embarcação/cliente no admin (a chave nova na `CHAVES_DE_CONFIG` ou o campo no cadastro) e o que o bordo faz com ele.
- **Critério:** um bordo apontado para outro terra entrega lá; o admin daquele terra o vê.

### Fase 3 — P0: o instalável
- **P0** o pacote do lado terra para o alvo decidido (D2), com serviço que sobe sozinho e o mediamtx junto.
- **P1** a configuração na instalação (RF-02) sem senha em formulário; segredo só em arquivo de ambiente.
- **Critério:** máquina limpa → `/app`, `/admin` e o SRT no ar; reiniciar a máquina traz tudo de volta.

### Fase 4 — P1: a migração e a verificação
- **P0** as migrações do banco na instalação (RF-06): banco novo sai pronto, banco existente migra sem perder linha.
- **P1** o instalador mede e imprime o "como saber que está funcionando" (RF-05).
- **Critério:** o resumo final do instalador mostra cada item verde/vermelho com o número medido.

### Fase 5 — P2: a prova de ponta a ponta e a documentação
- **P0** a prova: um terra do cliente + um bordo apontado para ele, com a NOSSA VPS desligada (o vídeo entra, o cliente assiste e baixa).
- **P1** o doc de instalação do terra (hoje só existe o do bordo) e a lição no runbook.
- **Critério:** a prova roda verde com a nossa VPS fora; o doc permite um terceiro instalar sem nos perguntar.

## Riscos e limites (declarados)
- **Não muda:** o bordo continua só perguntando; nada de porta aberta.
- **Não medida ainda:** a arquitetura do NAS do cliente (ARM?) e o build do `mediamtx`/Python para ela — depende da D2.
- **Dívida declarada:** a rodada **028** (a resposta do bordo por máquina) foi codificada fora do `reversa-coding`; registro em `_reversa_forward/028-a-resposta-e-por-maquina/`.

## Decisões (cada uma com a recomendação)
## Decisões — RESPONDIDAS pelo dono (07/12/2026, verbatim)
- **D1 — "D1 - embarcação"** → o terra é **por embarcação**.
- **D2 — "D2- prepara para linux e windows"** → o instalável sai para **Linux e Windows**.
- **D3 — "D3- sim, chave de licença, configuro a embarcação com o endereço e a chave já leva o endereço"**.
- **D4 — "D4- sim, mas nós precisamos continuar podendo acessar através do admin"**.
- **Lembrete:** *"me lembre depois de continuar com o 029"* — a 029 fica pausada e volta quando esta fechar.
