# C4 — Componentes (Nível 3) — API do terra (`ground/api.py`)

```mermaid
C4Component
  title Componentes da API do terra
  Component(auth, "Sessao/Papel", "criar_sessao, usuario_da_sessao, pode_configurar")
  Component(perm, "Permissao de visao", "pode_ver_embarcacao, pode_ver_camera, pode_o_observador_ver, escopo_do_cliente")
  Component(tx, "Transmissao", "enfileirar_ordem, fechar_transmissao, sessoes_vivas, vigiar_transmissoes")
  Component(flag, "Desejo x Estado", "ler_desejo_e_estado, guardar_estado_real, _desejo_das_cameras")
  Component(cfg, "Configuracao do bordo", "config_publicada, publicar_config, aplicar_config_local, guardar_config_aplicada")
  Component(lic, "Licenca", "licenca_bloqueio, parar_por_licenca, conferir_licenca_do_terra, licenca_do_terra")
  Component(hd, "HD do radar", "guardar_catalogo_do_hd, pedir_trecho_do_hd, fechar_pedidos_do_hd_sem_resposta")
  Component(grav, "Gravacao terra", "registrar_gravacao_comecou/pronta, apagar_gravacoes_do_cliente, sair_da_tela")
  Component(sau, "Saude do bordo", "receber_saude_do_bordo, saude_de, classificar_saude, resumo_da_frota")
  Component(aud, "Auditoria", "auditar, auditoria_acesso")

  Rel(tx, flag, "usa")
  Rel(lic, tx, "bloqueia")
  Rel(cfg, flag, "publica")
  Rel(perm, tx, "autoriza")
  Rel(grav, aud, "registra")
  Rel(hd, aud, "registra")
```
Fonte: `ground/api.py:267,276,175,435,457,497,611,659,674,685,770,852,956,1129,1154,1415,2039,2076,2379,286`. 🟢
