# 052 — roadmap

| # | passo | onde | prova |
|---|---|---|---|
| R1 | medir o defeito no navegador real | `scratch/mede-051b-senha.py` | POST **200**; aviso em **y≈112** com o admin em **y≈729**; `.recado` com a senha **ausente** do DOM |
| R2 | criar o aviso flutuante | `admin/admin.js` (`avisoFlutuante`) + `fronts/admin.css` | `node --check` JSOK |
| R3 | redefinir senha: `atualizar()` antes do aviso; senha no aviso; aviso do Supabase | `admin/admin.js` | grupo **G** do teste |
| R4 | ativar/desativar e salvar escopo pelo mesmo aviso | `admin/admin.js` | grupo **G** (2 checagens) + D |
| R5 | cadastro também avisa (com a senha inicial) | `admin/admin.js` | regressão `test-cadastro-so-pelo-admin` |
| R6 | prova vermelha | `git stash` de `admin.js`+`admin.css` | **4 FALHAs nomeadas** |
| R7 | regressão | 5 testes da área | 0 falhas |
| R8 | deploy (só a tela) | VPS | marcadores no que o servidor entrega |

**P0 = R1–R6. P1 = R7–R8. P2 = auto-sumir o aviso (decisão do dono).**
