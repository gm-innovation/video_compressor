# Nota Técnica — Compressor de Vídeo (pipeline bordo→terra)

> Engenharia reversa (Reversa v1.3.6, fase Discovery) do repositório `lecsor-pipeline-video`
> (`gm-innovation/video_compressor`), versão `0.32.0` (`VERSION:1`), HEAD `2432da1` (2026-11-30).
> Confiança: 🟢 CONFIRMADO (arquivo/linha) · 🟡 INFERIDO · 🔴 LACUNA.

## Visão geral

O produto leva o vídeo das câmeras de uma embarcação do **bordo** (PC de captura, onde as câmeras estão
plugadas) ao **terra** (VPS/rede), onde é publicado em WebRTC/HLS/RTSP para as telas de cliente e
administração (`README.md:9,16`). 🟢 O bordo **captura e comprime local** e envia o vídeo já comprimido; o
terra **não reencoda** — recebe e distribui (`README.md:16`, `ground/gravacao.py:1`). 🟢 A regra central de
comunicação é que **o bordo não tem porta aberta**: ele só pergunta ao terra (configuração, ordens,
licença) e só envia dados de volta (`README.md:176-178`, `ground/agente_de_ordens.py:1`). 🟢

A autoria de negócio é do dono (Alexandre) e as decisões estão carimbadas por data dentro do próprio
código/SQL (ex.: `db/schema-fase7.sql:1-16`). O sistema está em operação real, com releases até a
`0.32.0` publicadas no GitHub (`git log`: `2432da1`, `2fb47b8`). 🟢

## Stack e arquitetura (bordo/terra)

- **Servidor/API:** Python 3 — `ground/api.py` (7.209 linhas) é o único servidor HTTP, rodando tanto no
  bordo (local) quanto no terra (`ground/api.py:1`). 🟢
- **Aplicativo desktop (LEGADO):** Electron — `desktop/main.js`, `desktop/servidor.js` (substituído
  pelo bordo autônomo `board/agent.py` + `bordo/`). 🟢
- **Mídia:** ffmpeg/ffprobe embutidos (`tools/ffmpeg/`) e mediamtx v1.21.3 (`README.md:13,359`). 🟢
- **Banco de operação:** SQLite (`db/pipeline.db`), schema em `db/schema*.sql` e migrações
  `db/migracao-*.sql`. 🟢
- **Nuvem:** Supabase/Postgres com RLS e Edge Function de ingestão de telemetria
  (`supabase/migrations/20261109140000_pipeline_telemetria.sql:1`). 🟢
- **Fronts:** HTML/CSS/JS estáticos em `app/` (cliente), `admin/` (operação), `bordo/`, `licenca/`.
  `entrada/` (login único) e `portal/` são LEGADO. (`app/index.html:5`, `admin/index.html:5`). 🟢

**Bordo:** API local + mediamtx local + agentes (`agente_de_ordens`, `gravacao_continua`, analytics). O
`runOnReady` do mediamtx dispara o **repasse** (`ground/repasse.py:1`), que reenvia o fluxo comprimido ao
terra por SRT sem reencodar. 🟢

**Terra:** API (`ground/api.py`) + mediamtx + SQLite + Supabase; publica WebRTC/HLS/RTSP e lê as
estatísticas do link na API do mediamtx em `:9997` (`ground/producao.py:23`). 🟢

Diagramas completos: `c4-context.md`, `c4-containers.md`, `c4-components.md`, `erd-complete.md`. 🟢

## Módulos e features (arquivos do legado + responsabilidade)

Granularidade `feature` (`config.toml [specs]`). Doze units geradas em `_reversa_sdd/<feature>/`:

| Feature | Arquivos do legado | Responsabilidade | Conf. |
|---|---|---|---|
| `repasse/` | `ground/repasse.py:1,158,177,207,237,369` | repassa o fluxo comprimido ao terra (`-c copy`), anuncia cadastro/qualidade; retenta a cada 2 s | 🟢 |
| `envios/` | `ground/ingestao.py:1,139,278,510,580,712`; `ground/etapas.py:1`; `ground/enviar_para_vps.py:1`; `ground/entrada.py:14` | ingestão de arquivo/link/câmera, alvo automático de bitrate, medição entrada×saída, gate de licença | 🟢 |
| `gravacoes/` | `ground/gravacao.py:1`; `ground/api.py:2294,2312,2379,2447` | grava no terra o que já chegou (`-c copy`), avisa, apaga o arquivo ao sair, preserva a linha | 🟢 |
| `hd/` | `ground/gravacao_continua.py:1,286,333`; `ground/api.py:852,956`; `ground/radar_drq.py:1` | gravação full-time do radar em blocos de 60 s com anel de disco; catálogo e pedido de trecho | 🟢 |
| `medicoes-hd/` | `ground/producao.py:1,23`; `ground/saude_do_bordo.py:419`; `ground/entrada.py:14` | tempo real e histórico minuto-a-minuto, link SRT, saúde do bordo, cards de produção | 🟢 |
| `ordens/` | `ground/agente_de_ordens.py:1,162,202,311,453`; `ground/api.py:659,1154,1415` | agente do bordo que obedece ordem e config publicada; corta envio órfão pelo teto | 🟢 |
| `relatorio-cenario2/` | `ground/gerar-relatorio-cenario2.py`; `ground/EVIDENCIA-cenario2-terra-bordo.md` | gera o relatório do cenário 2 (terra-bordo) | 🟡 |
| `trechos/` | `ground/trecho.py:1,33,179,300` | trecho de 1 minuto como prova; atestado calculado × declarado | 🟢 |
| `ffmpeg/` | `ground/ferramentas.py:30,35`; `tools/ffmpeg/` | resolve o binário embutido > PATH > nome puro | 🟢 |
| `mediamtx/` | `tools/mediamtx/`; `ground/producao.py:23` | SRT→WebRTC/HLS/RTSP; stats em `:9997` | 🟢 |
| `python/` | `tools/python/`; `README.md:349` | runtime Python portátil embutido no pacote | 🟢 |
| `smoke/` | `tools/smoke/*.py`; `docs/smoke.md:1-46` | jornadas J1–J10 com medida real | 🟢 |

Arquivos transversais: `ground/licenca.py` (licença), `ground/api.py` (núcleo), `db/*.sql` (dados).
`analytics/*.py`, `desktop/*` e `bench/*` ficaram `n/a` (ver `traceability/code-spec-matrix.md`). 🟡

## Dados e configuração

- **25 tabelas** de operação em SQLite + 2 migrações Supabase — dicionário completo em
  `data-dictionary.md`; ERD em `erd-complete.md`. 🟢
- Regra dura do módulo de acompanhamento: medição sem `valor+fonte+data+hardware_versao+comando` **não
  entra** (colunas `NOT NULL`, `db/schema.sql:2,15-25`). 🟢
- **Multi-tenant:** `clientes → embarcacoes → cameras` (`db/schema-fase4.sql:4,10,28`); escopo de visão
  por `usuario_embarcacoes` (`db/schema-fase6.sql:9`). 🟢
- **Desejo × estado real:** `desejo_camera` (versão, manual) e `estado_bordo` (`db/schema-transmissao.sql:77,88`). 🟢
- **Configuração** centralizada em `config_bordo`/`config_aplicada_bordo`/`config_local`
  (`db/schema-transmissao.sql:184,197,210`). 🟢
- **Variáveis de ambiente** `LECSOR_*` (banco, ffmpeg, destino SRT, token, embarcação, HD, teto, porta),
  resolvidas em `ground/ferramentas.py:20-22` e `ground/licenca.py:39`. 🟢
- **Retenção:** telemetria 30 dias no Supabase (`...pipeline_telemetria.sql:117`); trechos têm TTL de 1 h
  na VPS (`ground/trecho.py:33`). 🟢

## Regras de negócio (compressão, SRT, mediamtx, licença, ordem)

- **Compressão:** feita só no bordo; o terra nunca reencoda (`README.md:16`, `ground/repasse.py:1`). A
  banda bruta equivalente é `W×H×fps×bpp/8` (4:2:0 8 bits = 12 bpp) (`ground/entrada.py:14`). 🟢 O alvo de
  bitrate é `NNNNk` (milhares de bits); `800` sem `k` virava 800 bits/s — defeito medido e corrigido
  (`README.md:99-103`). 🟢
- **SRT:** transporte bordo→terra; o repasse usa `-c copy` para preservar os bytes (`ground/repasse.py:1`). 🟢
- **mediamtx:** recebe SRT e publica WebRTC/HLS/RTSP; a API `:9997` fornece `msRTT`,
  `mbpsLinkCapacity` e perda para os cards de produção (`ground/producao.py:23`). 🟢
- **Licença:** a chave `XXXX-XXXX-XXXX-XXXX` **decide o barco** (acabou o instalador por embarcação)
  (`ground/licenca.py:16`, `README.md:115`). Validade `indeterminada` ou `ate`; `maquinas_max` conta PCs
  em `licenca_usos`; revogar é **estado**, nunca `DELETE` (`db/schema-fase7.sql:12,17,38`). Sem internet o
  bordo mantém tudo; corte é só vencimento/revogação (`ground/licenca.py:9-11`). 🟢
- **Ordem:** nasce no terra (`api.py:659`), vira fila em `ordens_do_bordo` (`db/schema-transmissao.sql:38`)
  e é consumida pelo agente do bordo (`agente_de_ordens.py:162`). Config nasce em terra e o bordo aplica só
  a diferença, confirmando (`agente_de_ordens.py:311`, `api.py:1415,1510`). 🟢
- **Corte por sessão:** fechar a tela derruba só a sessão de quem saiu; com outro assistindo, continua
  (`db/schema-transmissao.sql:8-9`). Enquanto **grava**, o corte por tempo não acontece (`ground/gravacao.py:1`). 🟢
- **Auditoria nunca é apagada:** apaga-se o arquivo de vídeo, preserva-se a linha/trilha
  (`db/schema-transmissao.sql:12-14`). 🟢
- **Teto do bordo:** o agente corta o que ele mesmo ligou quando o teto estoura (padrão 2 h)
  (`ground/agente_de_ordens.py:1,202`). 🟢
- **Prova da compressão:** o atestado do trecho compara calculado × declarado com veredito e tolerância
  ±15 % (`ground/trecho.py:1,33,300`). 🟢

## Segurança e licenciamento

- **Nenhum segredo de câmera no repositório**; credencial só por ambiente/cofre
  (`README.md:435`, `db/schema.sql:31`). IP/senha da câmera ficam no bordo e **nunca** saem para o cliente
  (`db/schema-fase4.sql:25-27`, `docs/matriz-de-permissoes-0.8.0.md:53-54`). 🟢
- **Chave de licença:** alfabeto Crockford sem `I`/`O` (34 símbolos), 34^16 ≈ 2^81; a chave é recuperável
  pelo admin, mas nunca entra em log/auditoria — guarda-se a **pegada sha256** (`ground/licenca.py:35,77`,
  `db/schema-fase7.sql:14-16`). 🟢
- **RBAC:** papéis `cliente|observador|operador|admin|tecnico` (`db/schema-fase4.sql:54`); regra única
  `pode_ver_embarcacao` (`api.py:435`); observador vê por **tipo** (radar/FLIR) e só leitura
  (`api.py:469,497`, `docs/matriz-de-permissoes-0.8.0.md:8-35`). 🟢 Matriz em `permissions.md`. 🟢
- **"Local" = 127.0.0.1/::1** libera cadastro e varredura ao usuário de captura; técnico de outro IP não
  cadastra (`docs/matriz-de-permissoes-0.8.0.md:45-49`). 🟢
- **Rede:** a porta RTSP nunca é publicada na internet; sockets escutam em 127.0.0.1 (`README.md:437-438`). 🟢
- **Auditoria de acesso ao vídeo** (LGPD, imagem de pessoa identificável): tabela `auditoria_acesso`
  (`db/schema-fase4.sql:71-80`). 🟢
- **Supabase:** RLS por `papel_do_usuario()`/`cliente_do_usuario()`; cliente não lê `ip`/`porta`; escrita
  de telemetria só pela Edge Function (`...pipeline_telemetria.sql:131-196`). 🟢
- **Assinatura das releases:** os instaladores são publicados no GitHub (`tools/publicar-releases.py:1`). 🟢
  O detalhe de assinatura/segredo de publicação é 🔴 (não verificado nesta sessão).

## Operação e deploy (instaladores, releases)

- **Instalador plug & play:** leva no pacote o servidor (`resources\servidor\`), o ffmpeg, o mediamtx e o
  Python portátil — não se instala Python, não se copia repositório e não se edita JSON
  (`INSTALAR-PC-DE-CAPTURA.md:9-13`). 🟢
- **Um aplicativo só** desde a `0.6.0`: a tela que abre é a do papel de quem entra — cliente → `/app`,
  operação/admin → `/admin`, técnico → `/` (`INSTALAR-PC-DE-CAPTURA.md:5-7`). Roteamento LEGADO via `entrada/index.html:5`. 🟢
- **Licença na ativação:** instalar o app no PC de captura e inserir a chave já liga à empresa/embarcação
  cadastradas (`db/schema-fase7.sql:1-8`). 🟢
- **Publicação de releases:** `tools/publicar-releases.py` (803 linhas) + `tools/publicar-releases.sh`;
  releases até `0.32.0` (`VERSION:1`, `git log`). 🟢
- **Auto-update (LEGADO):** o app desktop verificava e baixava atualização; `desktop/configuracao.js` e
  `desktop/main.js` tratavam versão e avisos — funcionalidade substituída pelo bordo autônomo. 🟢
- **Empacotamento do servidor (LEGADO):** `desktop/baixar-servidor.sh` (`README.md:359`). 🟢
- **Deploy na VPS:** citado nos commits (`... deploy 200/200/200/200 na VPS ...`), mas o passo a passo não
  foi verificado nesta sessão. 🔴

## Testes/smoke

- **Smoke de ponta a ponta** J1–J10 com ação real de usuário, comando real de mídia (ffmpeg/SRT/mediamtx),
  efeito medido e evidência em disco (`docs/smoke.md:1-16`). Estado: J1–J6 e J7–J10 fechadas
  (`docs/smoke.md:15`). 🟢
- **Regra dura:** sem medida, o veredito **nunca** é "OK"; vereditos OK / OK_COM_RESSALVAS / NÃO MEDIDA /
  FALHA (`docs/smoke.md:33-40`). 🟢
- **Medidor:** conta os bytes que **chegam** no cano (`-c copy -f mpegts pipe:1`); `-f null` não conta
  byte e devolvia 0,0 Mbps (`docs/smoke.md:72-75`). 🟢
- **Bancada:** o atendedor de rota local (`tools/smoke/bordo_de_bancada.py`) usa a **mesma função do
  produto** (`ingestao.ligar_camera`/`desligar_camera`) (`docs/smoke.md:65-71`). 🟢
- **Suíte de testes:** 81 arquivos (`tests/`), framework `unittest` (Scout, `inventory.md:45`); grande
  volume de e2e por tela e por papel (`tests/e2e-*.py`). 🟢
- **Evidência versionada:** `smoke/saida/<data>/` com `RESUMO.md`, `resultado.json`, `qualidade.json`
  (`docs/smoke.md:44-46`). 🟢

## Limitações e lacunas

- **Radar por HDMI real** não medido em bancada: o dispositivo de vídeo abre mas não entrega quadro
  (`docs/smoke.md:58-61`); a cadeia (gravou sozinho → catálogo → pedido → bordo enviou → cliente baixou) é
  o que a J6 prova. 🔴
- **Link Starlink Maritime real** (RTT, perda, chuva) não medido (`docs/smoke.md:50`). 🔴
- **fps com máquina ocupada:** 26,4 fps com o host carregado vs. 30,0 fps isolado (`docs/smoke.md:55-57`). 🟢
- **Analytics (Fase 5)** e **aplicativo Electron** sem unit dedicada nesta rodada (ver `gaps.md`). 🟡
- **OpenAPI** reconstruído por grep sobre 81 despachos de rota, não exaustivo (`openapi/pipeline.yaml`). 🟡
- **`ground/api.py` monolítico** (7.209 linhas) — dívida técnica de manutenção (`code-analysis.md`). 🟡
- **Passo de deploy na VPS** não documentado no repositório lido. 🔴
- **Revisão cruzada por Codex** não executada nesta sessão (ferramentas `codex:*` indisponíveis); ver
  `confidence-report.md`. 🟡

---

### Artefatos gerados em `_reversa_sdd/`
Transversais: `code-analysis.md`, `data-dictionary.md`, `domain.md`, `state-machines.md`,
`permissions.md`, `architecture.md`, `c4-context.md`, `c4-containers.md`, `c4-components.md`,
`erd-complete.md`, `adrs/0001..0004`, `flowcharts/` (12), `traceability/spec-impact-matrix.md`,
`traceability/code-spec-matrix.md`, `user-stories/` (2), `openapi/pipeline.yaml`,
`confidence-report.md`, `questions.md`, `gaps.md`. Units (12 × requirements/design/tasks):
`repasse`, `envios`, `gravacoes`, `hd`, `medicoes-hd`, `ordens`, `relatorio-cenario2`, `trechos`,
`ffmpeg`, `mediamtx`, `python`, `smoke`.
