# 075 D15 — Fase 9 (adendo do aceite da 0.98.0, 29/12/2026 16:46): a pendência declara idade e origem, e a limpeza do teste tem caminho nomeado

**Status:** PLANO — **aguarda `aprovado` do dono** (nada de código de produção antes disso).

## O que o dono mediu (fotos do admin 0.98.0, 16:46/16:47)
Embarcação **Notebook — Bancada testes 2**, selo "sem retorno do bordo"; `vivo-standby-1901` **marcada para
gravar** ("1 de 1 marcadas", "HD: sem medição") com a câmera **0 no ar**; varredura **pedido
2026-12-22T17:13:07+00:00 — aguardando o bordo** (4 dias); "publicada LIGADA / bordo: aguardando"; "escolha
publicada — aguardando o bordo"; "o PC de captura ainda não mediu os discos desta máquina (sem retrato de
saúde)".

**Ordem (verbatim):** *"câmera de bordo que não reporta mais não pode seguir marcada nem aguardando sem
declaração de idade e origem, e limpeza de cadastro de teste precisa de caminho nomeado com backup, como a
limpeza de 28/12."*

## Defeitos e âncoras (arquivo:linha)
- **9.1** `admin/admin.js:4512-4515` — `marcadasAgora` é DERIVADA (`escolhidas.length ? escolhidas.includes(c.id)
  : c.tipo==='radar'`) e o selo só conta "N de M marcadas"; `:2758-2771` — o `marcadas` nasce com TODAS as
  câmeras (`if (!marcadas) marcadas = new Set(cams.map((c) => c.id))`), então a tela marca sem ter publicado.
- **9.2** `admin/admin.js:4391-4395` — a nota da varredura imprime o carimbo cru (`pedidoVarrer.valor`) e
  ' — aguardando o bordo', sem idade nem origem; o pedido é da EMBARCAÇÃO (`ground/api.py:2756-2758`).
- **9.3** `admin/admin.js:4435` (chip "bordo: aguardando"), `:4628-4629` ("escolha publicada — aguardando o
  bordo"), `:3086` (selo 'sem retorno do bordo' do `tomDaCamera`), `:4156`, `:4280`, `:4892`.
- **9.4** limpeza do cadastro de teste: `tools/limpar-cameras-teste.py` (backup CONSISTENTE por
  `sqlite3.backup` → `pipeline.db.antes-limpeza`; aplica com `--aplicar`) e `tools/limpar-dados-de-teste.py`
  (seco por padrão; `--confirmar` + auditoria `dados_de_teste_apagados`); precedente de 28/12 em
  `_reversa_forward/074-.../evidencia/28-12-medicoes-do-dono-vivo-suite-e-chave.md §1`.

## Fases (P0/P1)
- **P0 — 9.A**: a marcação declara a idade e a origem; câmera sem retrato não fica marcada sem isso.
- **P0 — 9.B**: "aguardando o bordo" declara "há N dias/horas" + quem publicou, na varredura e nos chips.
- **P1 — 9.C**: o selo "sem retorno do bordo" nomeia a idade do último retrato (ou "nunca reportou").
- **P1 — 9.D**: o caminho nomeado da limpeza (roteiro + backup + auditoria), declarado na tela.

## Regras respeitadas
Reversa primeiro (plano + DÚVIDAS 12–15 antes do código); nada de código de produção sem `aprovado`; prova
vermelha de cada defeito antes do fix e verde depois; `git commit && git push` nunca na mesma chamada; release
só validada; deploy só com `aprovado`; token nunca em chat, log ou memória.
