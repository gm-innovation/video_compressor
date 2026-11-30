# Dicionário de dados — Compressor de Vídeo

> Fonte: `db/schema*.sql`, `db/migracao-*.sql`, `supabase/migrations/`. Confiança 🟢 (DDL lido).
> O banco de operação é SQLite (`db/pipeline.db`); o Supabase é a base de cadastro/telemetria.

## Núcleo multi-tenant e acesso — `db/schema-fase4.sql`
- **clientes**(`id` PK, `nome`, `ativo`) — `schema-fase4.sql:4`
- **embarcacoes**(`id` PK, `cliente_id` FK, `nome`, `imo`, `estado`, `radar_fonte`, `radar_modo`,
  `radar_taxa`, `radar_alvo`) — `schema-fase4.sql:10`
- **cameras**(`id` PK, `embarcacao_id` FK, `rotulo`, `fluxo_id`, `local`, `ativo`, `ip`, `porta`,
  `protocolo`, `canal`, `alvo`, `tipo`∈{camera,radar,flir}, `tipo_definido_pelo_admin`) — `schema-fase4.sql:28`
- **usuarios**(`id` PK, `email` UNIQUE, `nome`, `papel`∈{cliente,operador,admin,tecnico,observador},
  `cliente_id`, `senha_hash`, `salt`, `interacoes`, `ativo`) — `schema-fase4.sql:50`
- **sessoes**(`token` PK, `usuario_id`, `criado_em`, `expira_em`, `user_agent`) — `schema-fase4.sql:63`
- **auditoria_acesso**(`id`, `usuario_id`, `email`, `acao`, `alvo`, `em`, `ip`) — `schema-fase4.sql:72`
- **usuario_embarcacoes**(`usuario_id`+`embarcacao_id` PK, `concedido_em`, `concedido_por`) — `schema-fase6.sql:9`

## Transmissão, ordens e configuração — `db/schema-transmissao.sql`
- **transmissoes**(`id` PK, `seq`, `embarcacao_id`, `camera_id`, `fluxo_id`, `usuario_email`,
  `segundos_max`, `estado`∈{pedida,no_ar,encerrada,expirada,sem_sinal,erro}, `gravando`) — `schema-transmissao.sql:16`
- **ordens_do_bordo**(`id`, `seq`, `embarcacao_id`, `camera_id`, `acao`∈{iniciar,parar},
  `estado`∈{pedido,entregue,atendida,erro}) — `schema-transmissao.sql:38`
- **configs_do_cliente**(`usuario_id` PK, `tempo_maximo_s`=900) — `schema-transmissao.sql:56`
- **configs_do_produto**(`chave` PK, `valor`, `atualizado_em`) — `schema-transmissao.sql:65`
- **desejo_camera**(`camera_id` PK, `desejo`∈{ligar,parar}, `versao`, `manual`) — `schema-transmissao.sql:77`
- **estado_bordo**(`camera_id` PK, `estado`, `gravando_medido`, `versao_desejo`) — `schema-transmissao.sql:88`
- **hd_catalogo**(`embarcacao_id`+`camera_id` PK, `resumo`, `blocos` JSON) — `schema-transmissao.sql:104`
- **hd_pedidos**(`id` PK, `arquivo`, `estado`∈{pedido,enviado,erro}, `trecho`, `bytes`) — `schema-transmissao.sql:113`
- **gravacoes**(`transmissao_id` PK, `pronta_em`, `avisada_em`, `baixada_em`, `apagada_em`) — `schema-transmissao.sql:135`
- **saude_bordo**(`id`, `embarcacao_id`, `recebido_em`, `estado`, `retrato`) — `schema-transmissao.sql:162`
- **config_bordo**(`embarcacao_id`+`camera_id`+`chave` PK, `valor`, `versao`, `origem`) — `schema-transmissao.sql:184`
- **config_aplicada_bordo** / **config_local** — `schema-transmissao.sql:197`/`:210`
- **embarcacoes_supabase**(`slug` PK, `uuid`, `nome`) — ponte SQLite↔Supabase — `schema-transmissao.sql:219`

## Licença — `db/schema-fase7.sql`
- **licencas**(`id` PK, `chave` UNIQUE, `embarcacao_id` FK, `validade_tipo`∈{indeterminada,ate},
  `validade_em`, `maquinas_max`, `status`∈{ativa,revogada}, `motivo`) — `schema-fase7.sql:17`
- **licenca_usos**(`licenca_id`+`maquina` PK, `primeiro_em`, `ultimo_em`) — `schema-fase7.sql:38`

## Ingestão de teste — `db/schema-ingestao.sql`
- **ingestoes**(`id`, `fluxo_id`, `fonte`, `tipo`∈{arquivo,url}, `codec`, `bitrate_*`, `pid`,
  `pid_criado_em`, `estado`, `srt_host`, `declarado_em/por`, `recebido_em`) — `schema-ingestao.sql:3`
- **ingestoes_amostras**(`id`, `ingestao_id`, `taxa_saida_kbps`, `fps`, ...) — `schema-ingestao.sql:31`

## Acompanhamento e analytics — `db/schema.sql`, `db/schema-fase5.sql`
- **fases**, **medicoes** (regra: valor+fonte+data+hardware_versao+comando NOT NULL),
  **inventario_cameras**, **evidencias** — `db/schema.sql:3,15,27,35`
- **analytics_eventos**, **analytics_contagens** — `schema-fase4.sql:93,105`
- **analytics_agentes**, **analytics_marcas** — `schema-fase5.sql:5,25`
- **decisoes** (ADR) — `schema-fase4.sql:118`

## Supabase — `supabase/migrations/20261109140000_pipeline_telemetria.sql`
- **clientes/embarcacoes/perfis/cameras**, **telemetria_minuto**, **link_amostras**,
  views `v_producao_30d`, `v_disponibilidade_30d`, `v_cameras_cliente`; RLS por `papel_do_usuario()`/
  `cliente_do_usuario()`; retenção 30 dias via `fechar_janela()` + cron. 🟢
