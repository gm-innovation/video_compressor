# ERD — Compressor de Vídeo (SQLite de operação)

```mermaid
erDiagram
  CLIENTES ||--o{ EMBARCACOES : possui
  EMBARCACOES ||--o{ CAMERAS : tem
  EMBARCACOES ||--o{ LICENCAS : licencia
  CLIENTES ||--o{ USUARIOS : emprega
  USUARIOS ||--o{ SESSOES : abre
  USUARIOS ||--o{ USUARIO_EMBARCACOES : vinculo
  EMBARCACOES ||--o{ USUARIO_EMBARCACOES : concedida
  CAMERAS ||--o{ TRANSMISSOES : gera
  CAMERAS ||--o{ ORDENS_DO_BORDO : recebe
  CAMERAS ||--o{ DESEJO_CAMERA : desejo
  CAMERAS ||--o{ ESTADO_BORDO : estado_real
  CAMERAS ||--o{ CONFIG_BORDO : config
  CAMERAS ||--o{ ANALYTICS_EVENTOS : evento
  CAMERAS ||--o{ ANALYTICS_CONTAGENS : contagem
  CAMERAS ||--o{ ANALYTICS_AGENTES : agente
  CAMERAS ||--o{ ANALYTICS_MARCAS : marcas
  TRANSMISSOES ||--o| GRAVACOES : grava
  EMBARCACOES ||--o{ HD_CATALOGO : catalogo
  EMBARCACOES ||--o{ HD_PEDIDOS : pedido
  EMBARCACOES ||--o{ SAUDE_BORDO : retrato
  LICENCAS ||--o{ LICENCA_USOS : usos
  INGESTOES ||--o{ INGESTOES_AMOSTRAS : amostra
```
Atributos principais em `data-dictionary.md`. Fonte: `db/schema-fase4.sql`, `schema-fase6.sql`,
`schema-fase7.sql`, `schema-transmissao.sql`, `schema-fase5.sql`, `schema-ingestao.sql`. 🟢
