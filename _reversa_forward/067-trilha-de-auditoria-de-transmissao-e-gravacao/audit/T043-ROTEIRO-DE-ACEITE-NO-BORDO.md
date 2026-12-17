# T043 — Roteiro do aceite no BORDO REAL (30 min, com o dono)

Este é o **último item aberto da 067**. Tudo o que dava para medir em bancada foi medido
(`audit/T005-prova-da-fase-5-20261217.txt`). O que falta é a trilha nascer da **operação de verdade**,
no bordo, com o dono olhando — porque **deploy não é prova; o aceite é no bordo/painel real**.

## Antes de começar (5 min)

1. O PC de captura precisa estar com a versão que tem a 067. Para isso o código tem de sair do
   local — **é o passo que pede a sua liberação** (branch + publicação da versão; nada foi
   empurrado até agora: `origin/main` = `611bc53`, os commits da 067 são locais).
2. Com o sistema no ar no bordo, abra a API local e rode o **retrato "antes"**:

   ```
   python coletar-prova-t043.py --url http://127.0.0.1:8765 --rotulo antes
   ```

   Ele grava `audit/T043-aceite-no-bordo-<data>.txt` com: cadeia íntegra ou quebrada, quantos
   eventos, alertas por severidade e as famílias que ainda não apareceram.

## A sessão (20 min) — a operação normal, sem nada de especial

Faça o que você faria num dia de trabalho, e nada mais:

1. **Pedir uma transmissão** de uma câmera pelo `/admin` (ou pelo app do cliente).
2. Esperar ela **entrar no ar** (o vídeo aparecendo).
3. Deixar o **gravador trabalhar** um ou dois minutos (gravação iniciando e fechando o bloco).
4. Usar o **ligar/desligar** de uma câmera e **publicar uma configuração** (ex.: alvo de banda).
5. **Encerrar** a transmissão pela tela.
6. Abrir o `/admin`, entrar em **"Trilha de auditoria"** e olhar: selo de integridade, os eventos
   da sua operação na tabela (transmissão pedida / no ar / encerrada, gravação iniciada e pronta,
   ordem pedida e atendida, desejo, config publicada) e **nenhum alerta**.
7. Se quiser ver o alarme funcionando: clique **"Reparar cadeia"** com a cadeia íntegra — deve
   responder que não havia nada a reparar (não inventa reparo).

## O retrato "depois" (5 min)

```
python coletar-prova-t043.py --url http://127.0.0.1:8765 --rotulo depois
```

## Critério de aceite (o que tem de estar no arquivo de evidência)

- `cadeia integra: True` nos dois retratos;
- `alertas ativos: 0` (ou os alertas explicados, se houver lacuna real no meio);
- as famílias `transmissao.pedida`, `transmissao.no_ar`, `transmissao.encerrada`, `gravacao.iniciada`,
  `gravacao.pronta`, `ordem.pedido`, `ordem.atendida` **presentes** no retrato "depois" — as mesmas
  que a sua operação gerou;
- nenhum evento com empresa/embarcação/câmera erradas na tabela;
- `/admin` → "Trilha de auditoria" mostrando o mesmo que a API (o número de alertas da tela é igual
  ao que `/api/trilha/alertas` responde).

## Se algo falhar

O roteiro **não** manda mexer em nada para "fazer passar": anote o retrato (ele já fica no arquivo),
me mande o texto e eu abro o defeito com a medição na mão. Um alerta aceso no meio da sessão, com a
cadeia quebrada, é o sistema funcionando — não é o teste falhando.

## Estado

- **T043: ABERTO** — depende desta sessão e da liberação do passo 1.
- Gates/rotas/tela: fechados e medidos (T005). Nada empurrado; nada em produção.
