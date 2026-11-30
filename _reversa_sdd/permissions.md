# Permissões (RBAC/ACL)

Fonte autoritativa: `docs/matriz-de-permissoes-0.8.0.md` e `ground/api.py`. Papéis:
`cliente | observador | operador | admin | tecnico` (`db/schema-fase4.sql:54`). 🟢

| Ação | cliente | observador | tecnico | operador | admin |
|---|---|---|---|---|---|
| Cadastrar usuário | não | não | não | não | sim |
| Conceder/revogar embarcação por usuário | não | não | não | não | sim |
| Cadastrar câmera (remoto) | não | não | não | sim | sim |
| Cadastrar câmera (própria máquina) | não | não | sim | sim | sim |
| Varrer dispositivos (`POST /api/varredura`) | não | não | sim (local) | sim | sim |
| Publicar config do bordo (`/api/config`) | não | não | não | sim | sim |
| Ver o próprio vídeo | sim | não | não | sim | sim |
| Ver radar de todas as empresas | não | sim | não | não | sim |
| Operar (ligar/desligar, transmitir) | não | não | só nesta máquina | sim | sim |
| Exportar relatório PDF | não | não | não | não | sim |
| Ler a auditoria | não | não | não | não | sim |

Fonte da tabela: `docs/matriz-de-permissoes-0.8.0.md:8-26`. 🟢

## Regra única de visão
`pode_ver_embarcacao` (`ground/api.py:435`): operador/admin veem tudo; o `observador` vê tudo e **não opera**
(as rotas de escrita checam `admin`); o cliente vê o que tem vínculo em `usuario_embarcacoes`
(`db/schema-fase6.sql:9`) ou, sem vínculo, todas as da própria empresa (`docs/matriz-de-permissoes-0.8.0.md:42-44`). 🟢
- Tipos de cliente: 1 (uma), 2 (algumas), 3 (empresa inteira), 4 (Petrobras/observador)
  (`docs/matriz-de-permissoes-0.8.0.md:28-35`). 🟢
- Observador vê por **tipo** de câmera (radar/flir): `pode_o_observador_ver` (`ground/api.py:497`),
  `tipo_da_camera` (`api.py:469`). 🟢
- "Local" = pedido vindo de `127.0.0.1`/`::1` libera cadastro e varredura ao usuário de captura
  (`docs/matriz-de-permissoes-0.8.0.md:45-49`). 🟢
- A interface não decide permissão — o servidor decide e a tela obedece (`docs/matriz-de-permissoes-0.8.0.md:39-41`). 🟢

## Supabase (RLS)
Políticas por `papel_do_usuario()`/`cliente_do_usuario()`; cliente não lê `ip`/`porta`;
escrita de telemetria só pela Edge Function (`supabase/migrations/20261109140000_pipeline_telemetria.sql:131-196`). 🟢
