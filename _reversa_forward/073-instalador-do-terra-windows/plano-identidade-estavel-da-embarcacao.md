# Plano — identidade estável da embarcação e do equipamento (073 D12)

Entrada (dono, 23/12/2026, verbatim): *"defeito medido com foto do cadastro real: embarcação Notebook,
identificador renomeável 'Bancada testes 2', 'sem retorno do bordo', terra Servidor 2 em 10.10.100.63:8765,
máquinas em 0.87.1 e front em nunca_visto. Causa: casamento de sinal por identificador renomeável. Correção pelo
Reversa: identidade estável e imutável da embarcação separada de nome/identificador exibido; identidade estável
por equipamento/app bordo, porque uma embarcação pode ter mais de um equipamento e mais de um app bordo; entrega
grava sinal por equipamento; front lista equipamentos com estado, último sinal e versão de cada um, com resumo da
embarcação; licença segue da embarcação, mesma chave em todos. Prova vermelha com o cadastro real Notebook/Bancada
testes 2 e dois equipamentos na mesma embarcação, depois verde. Release só validado, sem deploy VPS sem aceite."*

**Status:** proposto — **aguardando "aprovado"**. Nenhuma linha de código de produção antes disso.

---

## 1. Causa raiz (medida no código, por `arquivo:linha`)

1. **A chave da embarcação É o identificador renomeável.** O `id` de `embarcacoes` é `TEXT PRIMARY KEY`
   (`db/schema-fase4.sql:20`) e o mesmo campo é o **identificador exibido**, editável: a rota de edição chama
   `renomear_identificador("embarcacoes", eid, id_novo)` (`ground/api.py:7734`), que por sua vez troca o `id` e
   propaga para os filhos que declaram `REFERENCES` (`ground/api.py:289` — `_filhos_de` descobre os filhos por
   `PRAGMA`).
2. **O sinal é casado por esse mesmo valor.** O bordo envia `{"embarcacao_id": emb, "retrato": retrato}`
   (`ground/agente_de_ordens.py:1074`), onde `emb = licenca.embarcacao()` → `licenca["embarcacao_id"]`
   (`ground/licenca.py:410-420`). O terra grava em `saude_bordo(embarcacao_id, recebido_em, maquina, versao_app,
   estado, retrato)` (`db/schema-transmissao.sql:163`) — **sem `REFERENCES`**, logo o sinal antigo **não** acompanha
   o renomeio.
3. **Resultado medido no campo:** renomear a embarcação no cadastro (`id` velho → `Bancada testes 2`) deixa a
   **licença do bordo** com o valor antigo e a série de `saude_bordo` no valor antigo; o front procura pelo id novo
   e não acha nada → **`nunca_visto` / "sem retorno do bordo"** apesar de as entregas estarem chegando (máquinas em
   0.87.1; terra de pé em `10.10.100.63:8765`).
4. **Além disso não existe identidade de equipamento:** a série é **uma por embarcação**
   (`idx_saude_bordo_emb(embarcacao_id, recebido_em)`), e o retrato só traz `maquina = socket.gethostname()`
   (`ground/saude_do_bordo.py:479`) e `versao_app` (`:481`) — sem chave estável. Duas máquinas (ou dois apps do
   bordo) na mesma embarcação **se sobrescrevem** na mesma série: a que entregou por último apaga a leitura da
   outra na tela.

## 2. Modelo corrigido (o que muda)

| Conceito | Hoje | Depois |
| --- | --- | --- |
| Identidade da embarcação | `embarcacoes.id` (renomeável) | **`embarcacoes.uid`** — imutável, gerado na criação, **nunca** tocado por edição/renomeio; o `id` continua sendo o **identificador exibido/renomeável** |
| Sinal do bordo | série única por `embarcacao_id` | **série por equipamento**: `(embarcacao_uid, equipamento_uid, recebido_em, estado, retrato)` |
| Identidade do equipamento | `maquina` (hostname) solta no retrato | **`equipamento_uid`** gerado no bordo no primeiro boot e guardado no estado local (hostname **não** serve: muda) + `maquina`, `app` (`bordo`/`terra`), `versao_app` |
| Licença | guarda o identificador renomeável | guarda o **uid** da embarcação — a licença segue sendo **da embarcação**, com a **mesma chave** para todos os equipamentos dela |
| Front (`/terra/dados`) | um bloco de bordo | **lista de equipamentos** (estado, último sinal, versão, máquina, app) + **resumo da embarcação** (pior estado, quantos conectados/mudos, último sinal geral) |

Regras do modelo:
- **Um uid, um dono:** renomear o identificador ou o nome exibido **não** muda o uid; a ligação do sinal é sempre
  pelo uid (não pelo nome, não pelo hostname, não pela chave do app).
- **Uma embarcação, N equipamentos, N apps:** cada equipamento entrega o **seu** sinal; a tela soma tudo sob a
  embarcação, sem apagar leitura de um com a chegada do outro.
- **Honestidade:** equipamento sem entrega recente aparece **mudo** com o **seu** último sinal (quando houver) —
  nunca "conectado" sem sinal.
- **Retrocompatível:** bordo antigo (0.87.x) que só manda `embarcacao_id` continua aceito: o terra resolve o uid
  pelo identificador legado **enquanto** o bordo não atualiza, e migra sozinho na primeira rodada com uid. Nada de
  duas réguas em definitivo: a legada é uma ponte com prazo, registrada na entrega.
- **Migração de dados existentes:** backfill determinístico (`uid = id` atual, uma vez, com registro em auditoria);
  as séries de `saude_bordo` já gravadas são reatadas ao uid por esse mesmo mapeamento.

## 3. Prova (vermelha antes, verde depois)

Arquivo novo: **`tests/test-086-o-sinal-casa-pelo-uid-e-nao-pelo-identificador.py`**, com o **cadastro real** do
dono (**Notebook**, identificador **`Bancada testes 2`**) e **dois equipamentos na mesma embarcação**
(ex.: `Engenharia01` e um segundo PC), os dois entregando com a **mesma chave** da embarcação.

- **Vermelho (na base atual):** renomear o identificador da embarcação → o front passa a **`nunca_visto`**/"sem
  retorno do bordo" com as entregas chegando (HTTP 200 gravado), e os **dois** equipamentos **não** aparecem
  separados na tela. É a foto do defeito do dono, reproduzida.
- **Verde (depois):** renomear **não** perde sinal (`BORDO CONECTADO` para cada equipamento que entregou), a lista
  mostra **os dois** equipamentos com **estado, último sinal e versão** próprios, o **resumo da embarcação** fecha
  com o pior estado, e um equipamento sem entrega aparece mudo — não conectado.

## 4. Fases (prioridade dentro de cada fase)

### Fase 1 — Prova vermelha com o cadastro real (P0)
- **T115 (P0)** — `tests/test-086-...py` com Notebook / `Bancada testes 2` + **dois equipamentos** na mesma
  embarcação; medir o vermelho na base atual (`nunca_visto` após renomear + equipamentos misturados).

### Fase 2 — Identidade estável (P0)
- **T116 (P0)** — `embarcacoes.uid TEXT UNIQUE` (imutável) + backfill determinístico do `id` atual, com registro;
  `renomear_identificador` e a edição de embarcação **não** tocam o uid; unicidade por (`cliente_id`, `nome`)?
  **não** — a identidade é o uid.
- **T117 (P0)** — tabela `equipamentos` (lado terra): `uid` (PK, imutável), `embarcacao_uid`, `maquina`, `app`,
  `primeira_vez_em`, `ultimo_sinal_em`, `versao_app`.
- **T118 (P0)** — licença passa a guardar/levar o **uid** da embarcação (mesma chave para todos os equipamentos);
  instalação já ativada se cura no boot (a ponte legada cobre o intervalo).

### Fase 3 — Entrega por equipamento (P0)
- **T119 (P0)** — bordo gera e guarda o `equipamento_uid` no primeiro boot (estado local), manda
  `embarcacao_uid` + `equipamento_uid` + `maquina` + `app` + `versao_app` + retrato.
- **T120 (P0)** — terra grava o sinal **por equipamento** (`saude_bordo` ganha `equipamento_uid` ou nova tabela
  `sinal_equipamento`), mantendo a **ponte legada** para bordo antigo (resolve o uid pelo identificador da licença
  e marca a linha como legada).

### Fase 4 — Front por equipamento + resumo (P0)
- **T121 (P0)** — `/terra/dados`: lista de equipamentos (estado, último sinal, versão, máquina, app) e **resumo da
  embarcação** (pior estado, conectados/mudos, último sinal geral); nome exibido vem do cadastro.
- **T122 (P0)** — `test-085` (D10) revisado para o novo formato: entregar sem identificador na licença continua
  funcionando e agora mostra **por equipamento**.

### Fase 5 — Cadastro e administração (P1)
- **T123 (P1)** — tela de embarcação: renomear identificador/nome com trilha e aviso de que **o sinal não se
  perde**; tela mostra o uid (somente leitura) para suporte.
- **T124 (P1)** — auditoria: renomear, aprender equipamento novo, equipamento mudo há N dias.

### Fase 6 — Nuvem e relatórios (P1/P2)
- **T125 (P1)** — revisar `embarcacoes_supabase` (slug↔uuid, `ground/supabase_escrita.py:89`) para o novo uid: o
  espelho não pode recriar embarcação ao renomear.
- **T126 (P2)** — frota/relatórios por equipamento (uptime por máquina, versão por máquina).

## 5. Regras herdadas
- Release **só depois de validado**; **deploy da VPS só depois do aceite** (RN-23).
- Prova **programática** por `arquivo:linha`/campo, nunca a olho; vermelho antes, verde depois.
- Escopo aprovado não se fatia; commit no `main` antes de qualquer deploy; nada sem passar pelo Reversa.
