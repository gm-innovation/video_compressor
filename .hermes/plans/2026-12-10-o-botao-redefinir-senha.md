# Plano — 052: o botão "redefinir senha" responde onde o admin está olhando

**Status:** aprovado por relato do dono (10/12/2026: *"estou clicando em redefinir senha e não consigo, nada
acontece"*, com print da tela real da VPS). É a correção de um defeito **introduzido na 051**, na mesma tela.
**Dono:** Alexandre · **Alvo:** `admin/admin.js` + `fronts/admin.css` (nenhuma mudança de servidor).

## O defeito (medido, não deduzido)

Sonda `scratch/mede-051b-senha.py` — navegador real 1440×900, banco próprio, linha `operacao@…` clicada:

| # | medido |
|---|---|
| M1 | o `POST /api/usuarios/<id>/senha` responde **200** — a senha **é** redefinida |
| M2 | mas a resposta era escrita com `mostrarRecado`, que põe o texto no **TOPO** de `#tela` — a **y≈112**, com o admin olhando a tabela em **y≈729**: a resposta nasce **fora da vista** |
| M3 | e o `await atualizar()` (que vinha **depois**) redesenha `#tela` inteira e **apaga** o recado: no DOM, nenhum `.recado` com a senha |
| M4 | logo: **"nada acontece"** — o pior dos mundos: a ação funciona e a senha nova se perde |

O mesmo valia para **desativar/ativar** (o antigo só fazia `alert` quando *falhava*) e para **salvar escopo**
(resposta no topo, longe da linha).

## A correção

`avisoFlutuante(texto, erro, senha)` — um aviso **FIXO** no canto superior direito (`position:fixed`,
`z-index:9999`), que **não** é apagado pelo redesenho e só sai quando o admin clicar em **fechar**. Ele traz a
senha num `<code>` com botão **copiar** (a senha aparece **uma única vez** — se fechar sem anotar, tem de
redefinir de novo). Em todas as três ações da linha o redesenho passa a vir **ANTES** do aviso:

```
const r = await api(...);
await atualizar();          // primeiro o redesenho, que limpa o topo da tela
if (!r.ok) { avisoFlutuante('não deu para redefinir a senha de ' + l.email + ': ' + JSON.stringify(r.corpo), true); return; }
avisoFlutuante('Senha nova de ' + r.corpo.email + ' — anote agora: ela aparece uma única vez.', ruim, r.corpo.senha_nova);
```

O aviso de senha também **avisa quando o Supabase não recebeu a credencial** (`sem_chave_servico` / `falhou…`),
porque nesse caso o login do usuário pode falhar mesmo com a senha nova na mão.

## As fases

**Fase 1 — P0 — o aviso flutuante (fazer agora)**
- `avisoFlutuante()` em `admin/admin.js`, ao lado do `mostrarRecado`; CSS `.aviso-flutuante` / `.senha-once` em
  `fronts/admin.css`.
- as três ações da linha (redefinir senha · ativar/desativar · salvar escopo) e o **cadastro** passam a avisar
  ali; ordem `atualizar()` → aviso.
- prova: grupo **G** em `tests/e2e-o-escopo-dos-usuarios.py` (4 checagens novas) com **prova vermelha** medida.

**Fase 2 — P1 — o resto da tela**
- o mesmo aviso para o **"verificar credenciais no Supabase"** (hoje escreve no topo).
- **Fase 3 — P2** — o aviso não some sozinho (decisão: senha tem de ser copiada; se o dono preferir, some em
  60 s).

## O que NÃO muda

Nenhuma rota, nenhum papel, nenhuma regra de autorização (`pode_ver_embarcacao`, `PAPEIS_VE_TUDO`,
`PAPEL_ADMIN`, `PAPEL_CONFIGURA`) e nenhum campo do banco. O `GET /api/usuarios` continua **só de leitura**.
