# C4 — Contexto (Nível 1)

```mermaid
C4Context
  title Contexto — Compressor de Video (bordo->terra)
  Person(cliente, "Cliente", "Ve o video da sua embarcacao pelo navegador")
  Person(admin, "Admin/Operacao", "Configura empresas, embarcacoes, cameras e licencas")
  Person(obs, "Observador (Petrobras/IBAMA)", "Ve o radar de oleo de todas as empresas, so leitura")
  Person(tecnico, "Tecnico (bordo)", "Instala e ve 'Enviar video'")
  System(bordo, "PC de captura (bordo)", "Captura, comprime e publica em SRT; sem porta aberta")
  System(terra, "Lado terra (VPS)", "Recebe SRT, publica WebRTC/HLS, serve telas e API")
  System_Ext(supabase, "Supabase", "Cadastro e telemetria na nuvem (RLS + Edge Function)")
  System_Ext(gh, "GitHub Releases", "Instaladores .exe")

  Rel(cliente, terra, "assiste/opera via HTTPS")
  Rel(admin, terra, "configura via HTTPS")
  Rel(obs, terra, "assiste radar via HTTPS")
  Rel(tecnico, bordo, "instala/ativa a chave")
  Rel(bordo, terra, "SRT (video) + HTTP de saida (cadastro, saude, config, ordens)")
  Rel(terra, supabase, "cadastro/telemetria")
  Rel(gh, bordo, "instaladores")
```
Fonte: `README.md:16-28,176`, `docs/matriz-de-permissoes-0.8.0.md:8-26`. 🟢
