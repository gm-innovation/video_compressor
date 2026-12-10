# 052 — audit

## Prova vermelha (o defeito medido, não deduzido)

`git stash push -- admin/admin.js fronts/admin.css` → `python tests/e2e-o-escopo-dos-usuarios.py` →
**RC_VERMELHO=1**, `RESULTADO: 4 falha(s)`:

```
FALHA — o aviso aparece FIXO e dentro da área visível (não no topo da página)  [None]
FALHA — com a SENHA NOVA legível (e o texto diz que aparece uma única vez)
FALHA — e ele SOBREVIVE ao redesenho da tela (a tela foi redesenhada e ele ficou)
FALHA — desativar também responde na hora (e diz que a sessão cai)
```

Sonda (código antigo, `scratch/mede-051b-senha.py`): `POST /api/usuarios/cli-2/senha` → **200**, e o único
`.recado` no DOM era o do topo (*"Quem cadastra usuários…"*, y≈112) — **a senha nova não existia em lugar
nenhum**. É o relato do dono, reproduzido.

## Prova verde

`python tests/e2e-o-escopo-dos-usuarios.py` → **rc=0**, `37` checagens `ok`, `RESULTADO: tudo passou`.

| checagem nova (grupo G) | medido |
|---|---|
| o aviso aparece **FIXO** e dentro da área visível | `position:fixed`, `top≈78`, `bottom<900` |
| a **senha nova** legível, "uma única vez" | `<code>` com a senha (12 chars) + botão copiar |
| **sobrevive ao redesenho** | 1 aviso no DOM, `#tela` redesenhada (recado do topo recriado, tabela presente) |
| "fechar" tira o aviso | 0 após o clique |
| desativar responde na hora | *"Usuário DESATIVADO … a sessão dele cai na hora"* |
| e a linha passa a "não" em Ativo | célula 4 = `não` |

## Regressão (0 falhas)

`test-app-unico-por-papel` · `test-cadastro-so-pelo-admin` · `test-escopos-de-acesso` ·
`e2e-admin-unificado` · `test_captura_no_admin`.

## Escala

🟢 **CONFIRMED** — defeito reproduzido no navegador real e na VPS (print do dono), corrigido, prova vermelha
nomeada e prova verde com 37 checagens.

## GAP honesto

- A senha nova é **mostrada uma única vez**: se o admin fechar o aviso sem anotar, a senha se perde — é o desenho
  do servidor (`POST …/senha` devolve a senha e não guarda em claro), não um defeito. O texto do aviso diz isso.
- Na VPS o caminho feliz depende da **chave de serviço do Supabase** (`sem_chave_servico` = aviso vermelho).
  A sonda local roda sem Supabase e por isso exercita o caminho **vermelho**; o verde é o mesmo código.
- O aviso **não** aparece para o cliente (a tela é do admin).
