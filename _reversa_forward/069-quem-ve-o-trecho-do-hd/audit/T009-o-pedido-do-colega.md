# T009 — o `id` do pedido entregue ao cliente tem de ser o DELE (medido 18/12/2026)

**O defeito.** A dedupe de `pedir_trecho_do_hd` reusava o pedido de QUALQUER usuário do mesmo bloco
(`camera_id` + `arquivo`), então `POST /api/hd/pedir` — e o `POST /api/hd/intervalo`, que pede bloco a bloco —
devolvia ao cliente o `id` do pedido do COLEGA. O arquivo tem UM dono (`pode_ver_trecho`): o cliente recebia um
`id` que ele não pode baixar (**403**) — um pedido que termina sem arquivo.

**O fix.** Só reusa o pedido do PRÓPRIO usuário (ou de quem opera), decidido por `_pode_reusar_pedido` —
tolerante: os chamadores internos passam um `usuario` magro e a checagem estrita (`pode_ver_trecho`, que lê
`papel`) levantava `KeyError: 'papel'` e derrubava o pedido inteiro (medido: `tests/test-intervalo-continuo.py`
`rc=1` na suíte de 18/12/2026). Para o resto, cria um pedido novo (custa uma transmissão, mas o cliente recebe o
que pediu).

## O vermelho (medido num `git worktree` em `main`, sem tocar a árvore de trabalho)

    $ git worktree add --detach .../069-wt main
    $ python tests/test-069-quem-ve-o-trecho.py
      FALHA o OBSERVADOR nao ve' o pedido de OUTRO usuario (era o defeito que abriu a 069) — medido: ['p-a1', 'p-a2', 'p-obs', 'p-b1']
      FALHA outro usuario da MESMA empresa no intervalo do colega: 403 — medido: 200
      FALHA cliente de OUTRA empresa com a camera DELE no intervalo da alfa: 403 (a chave nao amarrava a camera) — medido: 200
      FALHA o observador no intervalo de outro usuario: 403 — medido: 200
      FALHA D1 o a2 NAO recebe o pedido do colega (a dedupe so' reusa o pedido DELE) — medido: 201 {'ok': True, 'ja_tinha': True, 'id': 'p-bloco', 'recado': "este trecho ja' esta' em terra: baixe pelo historico"}
      FALHA D2 o pedido novo e' do a2 (o arquivo tem UM dono, entao o `id` do colega daria 403) — medido: ('a1@alfa.test',)

As duas últimas linhas são o T009: o `id` devolvido é `p-bloco` — o pedido do `a1@alfa.test` — para quem pediu
como `a2`.

## O verde (mesmo teste, árvore de trabalho com o fix)

    $ python tests/test-069-quem-ve-o-trecho.py
    OK — a lista e' a da empresa (e a do observador so' os proprios); o arquivo so' sai para o dono
    (22 checagens, rc=0 — medido 18/12/2026)

Rodado por `git worktree` (e não `git stash`) para não misturar a árvore de trabalho com a suíte que estava
rodando; o worktree foi removido depois (`git worktree remove --force`) e a árvore ficou intacta.
