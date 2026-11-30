# C4 — Containers (Nível 2)

```mermaid
C4Container
  title Containers
  Container(bapi, "API do bordo (ground/api.py)", "Python HTTP", "Servidor local: captura, licenca, config, varredura")
  Container(mmtx_b, "mediamtx (bordo)", "Go", "Publica o fluxo local e alimenta o repasse")
  Container(rep, "repasse (ground/repasse.py)", "Python", "runOnReady: -c copy RTSP->SRT ao terra")
  Container(ag, "agentes do bordo", "Python", "agente_de_ordens, gravacao_continua, analytics")
  Container(app, "App Electron", "Node/Electron", "Sobe API+mediamtx do proprio pacote")
  Container(tapi, "API do terra (ground/api.py)", "Python HTTP", "Banco, sessao, permissao, video, licenca, saude")
  Container(mmtx_t, "mediamtx (terra)", "Go", "SRT -> WebRTC/HLS/RTSP")
  ContainerDb(db, "SQLite pipeline.db", "SQLite", "Operacao (schema*.sql)")
  ContainerDb(sb, "Supabase", "Postgres", "Cadastro/telemetria + RLS")
  Container(web, "Fronts estaticos", "HTML/CSS/JS", "app, admin, bordo, entrada, portal, licenca")

  Rel(app, bapi, "sobe")
  Rel(app, mmtx_b, "sobe")
  Rel(mmtx_b, rep, "runOnReady")
  Rel(rep, mmtx_t, "SRT")
  Rel(bapi, ag, "chama")
  Rel(ag, tapi, "HTTP de saida")
  Rel(rep, tapi, "anuncia cadastro/qualidade")
  Rel(tapi, db, "SQLite")
  Rel(tapi, mmtx_t, "stats :9997 / WHEP")
  Rel(tapi, sb, "upsert cadastro/telemetria")
  Rel(web, tapi, "HTTPS")
```
Fonte: `desktop/servidor.js:1`, `ground/repasse.py:1`, `ground/producao.py:23`,
`supabase/migrations/20261109140000_pipeline_telemetria.sql:1`. 🟢
