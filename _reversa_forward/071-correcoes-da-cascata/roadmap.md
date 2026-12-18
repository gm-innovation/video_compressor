# 071 — roadmap (o plano de correções, em fases com prioridade)

## 1. Pedido

Corrigir o que a cascata promete e não entrega, **com prova**: a fita abrir ao escolher a empresa (C1), a prova velha não mentir (C2), a espera do pedido ser honesta (C3) — e registrar o que é de fora (C4 bordo, C5 processo, C6 gate).

## 2. Estado medido

Ver `requirements.md` §1 (tabela com o defeito, a medição e o estado de cada um). Nada aqui é suposição: cada linha cita prova, arquivo ou medição do VPS.

## 3. Fases

### Fase 1 — P0 · a fita abre com a empresa (C1) — *código já saiu, prova falta*
- **P0** Estender `tests/e2e-a-cascata-da-linha-do-tempo.py` para o papel **observador** (hoje o harness semeia só o cliente): empresa com UMA embarcação → `S.embarcacaoDoHd` preenchido e a fita desenhando **sem clique na lateral**. *(Se o harness não tiver observador: criar um no próprio teste — a senha sai de `LECSOR_SENHA_DEMO`.)*
- **P0** Deixar no arquivo a regra do observador x cliente (uma via por papel), para a prova dizer qual papel mediu.

### Fase 2 — P0 · a espera da agulha dizer a verdade (C3)
- **P0** `pedindo o trecho ao computador de captura…` ganha **tempo decorrido** e **limite** (o que o produto já sabe do pedido: `criado_em`, `estado`), com o desfecho visível (chegou / erro / passou do limite).
- **P0** Prova: um pedido real contra o VPS (ou o `hd_pedidos` semeado no harness) mostrando o texto mudar de "pedindo" → "pronto" e o tempo na tela.
- **P1** Medir de novo a latência do bordo (3–11 s nos 4 últimos pedidos) e declarar o número no aceite — para o dono saber o que é normal.

### Fase 3 — P0 · a prova 014 parar de mentir (C2)
- **P0** Atualizar `tests/e2e-a-tela-de-gravacoes-como-o-dono-pediu.py` às checagens 1 e 2: com **uma** câmera o seletor **não** aparece (regra de 18/12/2026), com o comentário citando as palavras do dono e a data da superação.
- **P0** Rodar a prova inteira e declarar o número de falhas antes x depois.

### Fase 4 — P1 · os registros de fora (C4/C5/C6)
- **P1** C4: abrir o item do bordo (bancada não acha câmera — `ffmpeg nao encontrou camera nesta maquina`) com a linha do log e o dono do assunto (bordo/bancada).
- **P1** C5: a regra de processo entra no `requirements.md` da 070 (já declarada) e vale daqui em diante: **forward antes do código**.
- **P1** C6: D1/D2 do gate já estão no `PLANO.md` do plugin; aqui só o ponteiro, sem mexer no plugin agora.

## 10. Critério de pronto

- [ ] MEDIDO — fita abre com a empresa escolhida **no papel observador** (prova, não olho).
- [ ] MEDIDO — a tela da espera mostra tempo e limite, com desfecho (chegou / falhou).
- [ ] MEDIDO — prova 014 atualizada e verde (falhas antes x depois declaradas).
- [ ] MEDIDO — C4 com a linha do log e o dono; C5/C6 com o ponteiro para o registro.
- [ ] ORDEM — commit no `main` antes do deploy, que sai do `main` (regra do dono, 18/12/2026).
