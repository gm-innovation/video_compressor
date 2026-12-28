# 074 — clarify (regras e decisões)

## RN-01 — A cota é do TOTAL da pasta escolhida (dono, 28/12/2026)

*"Cota é do TOTAL gravado na pasta escolhida, somando todas as câmeras, e o painel mostra o total contra a cota.
Duas câmeras com cota de 50 GB nunca podem somar 95 GB."*
(a) A conta é uma só: `Σ bytes` de **todas** as câmeras sob a pasta escolhida contra a cota do admin.
(b) O painel (bordo e admin) mostra o **total** e a cota — a linha por câmera continua existindo como detalhe,
nunca como a régua.
(c) O anel (`manter_anel`) apaga pela régua **total**, não pela câmera.

## RN-02 — Trocar de pasta não abandona acervo (dono, 28/12/2026)

*"Trocar a pasta de gravação não abandona acervo antigo em silêncio: ou migra, ou expurga com registro, ou alerta
no painel/admin com tamanho e caminho até o dono decidir. Acervo fora da cota nunca pode lotar o disco sem aviso."*
(a) Nada de expurgo silencioso: o que sobra é **nomeado** (tamanho + caminho) na tela.
(b) A migração já existente (0.34.0 e anterior) continua; a pasta abandonada passa a ser rastreada.

## RN-03 — Disco enchendo avisa antes de lotar (dono, 28/12/2026)

*"Disco enchendo gera alerta antes de lotar (painel do bordo + admin, por embarcação), e o anel de retenção
acompanha o ritmo de escrita: apagar um bloco por chamada não basta se a escrita é mais rápida."*
(a) Alerta em faixas (ex.: 90% e 97%), nomeando o que ocupa (cota, acervo abandonado, fora da cota).
(b) O anel apaga até o alvo caber, no mesmo passo — nunca um único bloco por chamada.

## RN-04 — Gravador não fragmenta nem morre calado (dono, 28/12/2026)

*"Gravador com disco cheio ou SRT recusando não gera milhares de fragmentos nem morre calado: freio com backoff,
erro nomeado na tela e no log, e falha de um destino do tee não pode matar a gravação local sem declarar."*
(a) Saída precoce do ffmpeg = **falha declarada** com o motivo lido do erro (disco cheio, SRT recusando, saída sem
espaço) — e backoff crescente entre tentativas, com contador visível.
(b) Destino do `tee` que falha é declarado por destino; a gravação local (primeiro destino) não morre por causa do
segundo.

## RN-05 — `/api/bordo` em tempo de tela (dono, 28/12/2026)

*"/api/bordo responde em tempo de tela (meta: menos de 2 s nesta máquina com o acervo atual), sem varredura
repetida por câmera a cada chamada. Prova com acervo grande simulado, não só com pasta vazia."*
(a) Uma varredura por requisição (no máximo), compartilhada por `_processos_do_bordo`, `_gravacao_do_bordo` e
`_gravacoes_do_bordo` — hoje são 3 `resumo()` com 2 câmeras (12 `blocos()`).
(b) Meta medida na bancada com o acervo grande simulado; sem medida não vale.

## RN-06 — O que já está corrigido não se corrige de novo (dono, 28/12/2026)

*"A tela voltou OPERANDO, 2 de 2 câmeras gravando, mas diz 'Sem medidas de saúde ainda' — confere se isso já está
corrigido no main atual (D14, 0.87.3) e a bancada só está velha na 0.74.0, ou se o defeito segue vivo. Não corrige
de novo o que já está corrigido; declara com evidência."*
(a) Medido: `v0.74.0` não tem `idadeTexto` no front do bordo e o `_resumo_do_bordo` dele não classifica; o `main`
tem os dois (D14, `api.py:9970-9985`) e a prova está verde no `test-088`.
(b) A bancada recebe a versão nova; **nada** de código novo para este item.

## RN-07 — A grade pede só o que existe e está publicado (dono, 28/12/2026)

*"Corrige o alinhamento de IDs terra×bordo (IDLO) para a grade pedir só câmera que existe e está publicada,
divergência aparecer nomeada na tela do terra antes do timer, e 'conectando' nunca contar sessão sem vivo medido
no mediamtx."*
(a) A lista `publicadas` da varredura é a fonte da grade do terra (hoje ela só aparece no front do bordo).
(b) Divergência de ID aparece **nomeada na tela do terra** antes do timer (o agente já a declara: `TTL_DIVERGENCIA_S`
= 600 s).
(c) Sessão só conta como viva com **vivo medido** no mediamtx — "conectando" não conta sessão.

## RN-08 — Processo (dono, 28/12/2026)

*"Reversa primeiro … um executor só (você), Muse revisa/prova … Release só depois de validado nos testes, no
GitHub, nunca instalador solto. Commit sozinho, depois push sozinho. Escopo aprovado não se fatia sem palavra do
Alexandre … No relatório, separa o que está provado na máquina, provado em teste, existe em código e não existe.
Sem 'corrigido' por deploy."*
(a) **Checkpoint do dono antes de qualquer código de produção.**
(b) A limpeza já feita por Muse (21.650 arquivos até 25/12 + 85,74 GB do acervo antigo + 24.012 fragmentos) **não**
se refaz.
(c) Não misturar com a **D15** (token), que segue aguardando `aprovado` separado.
