# Plano — a banda medida e o "ninguém acompanhando" valem no HD (feature 018 / rodada 0.51.0)

**Dono (03/12/2026, verbatim):** *"quando estou vendo as gravações do HD não estou tendo a medição da banda
utilizada e também não está seguindo as regras de parar a transmissão quando não tiver ninguém acompanhando,
da mesma forma que as câmeras ao vivo"*

Duas coisas que valem no **ao vivo** e **não valem** no **HD** (o trecho do acervo do bordo). O pedido é
estender as duas, sem afrouxar nenhuma das regras já provadas.

---

## Causa raiz (medida no código publicado — não é suposição)

**1. Não existe "estou aqui" para o HD.**
- `app/app.js` → `baterPonto()` (l. 2646): a primeira linha é
  `if (S.tela !== 'visualizar' || document.visibilityState !== 'visible') return;` — o batimento **nunca sai**
  da tela de Gravações.
- `ground/api.py` → o endpoint `…/batimento` (l. 5920) só existe no recurso `/api/transmissao/<id>` (o fluxo
  ao vivo); `sessoes_vivas()` (l. 685) conta **só** `transmissoes`; e o vigia `_vigiar_uma_vez()` (l. 2376)
  varre **só** `transmissoes` para "sem batimento".
- O pedido do HD (`hd_pedidos`) é fechado **só** por `fechar_pedidos_do_hd_sem_resposta()` (l. 1047) — o
  critério é *"o bordo não respondeu em 10 min"*, **não** *"ninguém estava vendo"*. Por isso um trecho do HD
  que o cliente deixou de acompanhar continua sendo puxado do bordo (e consumindo Starlink) até o prazo.

**2. Não existe medição de banda do HD.**
- A banda do ao vivo vem do bordo (`kbps_agora`, `rede_envio_mbps`) e é mostrada na tela de Visualizar.
- O pedido do HD guarda `bytes`, `criado_em` e `pronto_em` (a matéria-prima da conta existe), mas **nenhuma
  tela e nenhuma rota expõem** a banda do trecho — a conta que já existe para o bloco gravado
  (`kbpsDoBloco()`, `app.js` l. 1074) não é usada no pedido do HD.

---

## Fases (prioridade dentro de cada fase)

### Fase 1 — a presença do HD (P0)
- **P0** `hd_pedidos` ganha `batimento_em` (coluna nova pela migração do banco que já roda no serviço — sem
  passo manual). Pedido antigo nasce com `batimento_em = criado_em`.
- **P0** O app manda o "estou aqui" **também** na tela de Gravações para o pedido do HD que estiver aberto:
  `baterPonto()` deixa de sair cedo e bate no recurso do HD (`POST /api/hd/pedido/<id>/batimento`), com a
  mesma janela de **60 s** (`SEGUNDOS_SEM_BATIMENTO`) e a mesma carência de recarga (o `cancelar_saida` já
  existe — o F5 não pode mais encerrar o pedido do que encerra a transmissão ao vivo).
- **P0** `_vigiar_uma_vez()` varre os pedidos do HD vivos (`pedido`/`enviando`/`enviado`) com
  `batimento_em` velho e os manda para **`encerrado`** com o motivo *"você saiu da tela de Gravações por mais
  de 60 s (ou a tela foi fechada) — o envio do trecho foi encerrado"* (grava auditoria, como todo o resto).
- **P1** A tela de Gravações mostra, no próprio pedido, que ele **vai** expirar (o mesmo aviso de 60 s que a
  tela ao vivo tem), para o cliente não ser surpreendido.

### Fase 2 — a banda medida do HD (P0)
- **P0** O terra passa a medir o que o trecho do HD consome: `bytes` do arquivo em terra ÷ o tempo entre
  `criado_em` e agora (a MESMA conta do `kbpsDoBloco`, sobre o que chegou) e o `kbps_agora` (janela curta,
  para o número subir/descer enquanto o arquivo cresce).
- **P0** A lista do HD (`GET /api/hd…`) leva `bytes`, `segundos`, `kbps_medio` e `kbps_agora` do pedido; a
  tela de Gravações mostra a **banda utilizada** do trecho que está tocando/chegando (hoje não mostra
  nenhuma). Nada estimado pelo alvo: a conta é sobre os bytes que chegaram.
- **P1** O valor medido entra no `…/atestado` que já existe (o comparativo declarado × medido continua sendo
  só da operação/admin, como o dono decidiu em 16/11/2026).

### Fase 3 — o encerramento não deixa rastro em terra (P0)
- **P0** Pedido encerrado por "ninguém acompanhando" **não** fica com cópia em terra: o parcial que já chegou
  é apagado, como manda a regra do dono (*"quando ele desligar o sistema ou sair da tela os arquivos serão
  apagados"*). Antes de apagar, a tela avisa (o cliente pode baixar).
- **P0** Decisão explicitada para o dono confirmar (**D-1**): *o trecho do HD que já chegou em terra sai
  quando o cliente sai da tela* — **padrão = sai** (é a regra vigente); se ele quiser que fique, é uma linha.

### Fase 4 — o bordo para de enviar (P0 medir / P1 se não parar)
- **P0 (medir primeiro, não supor)** De onde o bordo tira o que enviar: hoje `pedidos_do_hd()`
  (api.py l. 981) só oferece os pedidos em `estado='pedido'`. **Medir** se, com o pedido fora de `pedido`
  (encerrado), o app de captura **interrompe um envio em curso** ou termina o arquivo. A resposta medida
  entra no `roadmap`/`audit` — nada de afirmar sem ver.
- **P0** Se o bordo **não** interromper (provável: o app de captura está **congelado** até a ida presencial),
  o terra para de aceitar o resto: a rota do trecho recusa bytes de pedido encerrado e o vigia confirma o
  encerramento. O item "o bordo interrompe o envio no meio" vira **GAP declarado** e vai para a **ida
  presencial** (junto com o SPS/PPS) — sem prometer no que não foi medido.
- **P0** O encerramento é registrado na linha de auditoria imutável (quem saiu, quando, qual trecho).

### Fase 5 — a prova e a conferência do dono
- **P0** Prova nova (`tests/e2e-a-banda-e-o-ninguem-acompanhando-no-hd.py`), **vermelha antes** e verde depois:
  1. com a tela de Gravações dada por saída e sem voltar em 60 s, o pedido do HD vira `encerrado` e o terra
     para de crescer o arquivo;
  2. o `kbps` do HD é exatamente `bytes × 8 ÷ segundos` (o número da tela é o medido, não o declarado);
  3. o parcial em terra sai depois do encerramento (ou fica, conforme **D-1**);
  4. o ao vivo **não mudou**: a sessão das câmeras continua expirando pelo batimento como antes.
- **P0** A regressão inteira (**93 provas**) fecha verde; nenhuma prova antiga é afrouxada.
- **P1** O dono abre a tela de Gravações, vê a banda do trecho e sai da tela — a conferência dele fecha a
  rodada.

---

## O que NÃO muda (para não repetir o que já está provado)

- A regra de ouro do ao vivo (60 s sem batimento → sessão encerra e o bordo para) fica **como está**.
- O terra continua **nunca** abrindo conexão para o bordo: o encerramento é o **bordo** deixando de ver o
  pedido na lista que ele já consulta.
- A identificação do trecho, o "baixar o trecho", a fita e a linha do tempo do player (017) não são tocados.
- **Só o lado terra muda** (app + `ground/api.py`); o **app de captura segue congelado**.
