# 052 — actions (arquivo por arquivo)

- **`admin/admin.js`**
  - `avisoFlutuante(texto, erro, senha)` — **novo**; cria `.aviso-flutuante` fixo no canto, com a senha num
    `<code>` + botão **copiar** e botão **fechar**; remove o aviso anterior antes de criar o novo.
  - ação **redefinir senha**: `await atualizar()` **antes** do aviso (o redesenho limpa o topo da tela); sucesso →
    aviso com a senha nova e o texto *"anote agora: ela aparece uma única vez"*; `supabase` em `falhou…` /
    `sem_chave_servico` → aviso **vermelho** dizendo que o login pode falhar; recusa → aviso vermelho com o corpo.
  - ação **ativar/desativar**: o `alert` saiu; agora `await atualizar()` + aviso ("Usuário DESATIVADO — a sessão
    dele cai na hora" / "Usuário ATIVADO — já pode entrar").
  - ação **salvar escopo**: aviso flutuante no lugar do recado do topo (com a contagem de concedidas).
  - **cadastro**: passa a avisar pelo flutuante, com a **senha inicial** e o aviso do Supabase.
- **`fronts/admin.css`** — bloco `.aviso-flutuante` (+`.ruim`), `.aviso-texto`, `.senha-once`, `code`.
- **`tests/e2e-o-escopo-dos-usuarios.py`** — grupo **G** (4 checagens) + sincronização do grupo **D** por
  `.aviso-flutuante`; `esperar_aviso()` tolerante para o defeito sair como FALHA nomeada e não como exceção.
- **`.hermes/plans/2026-12-10-o-botao-redefinir-senha.md`** — este plano.
- **`scratch/mede-051b-senha.py`** + `scratch/mede-051b-final.txt` / `scratch/mede-051b-senha.png` — a sonda.
- **`scratch/run-052-verde.txt`** / `scratch/run-052-vermelho.txt` — as duas provas.
