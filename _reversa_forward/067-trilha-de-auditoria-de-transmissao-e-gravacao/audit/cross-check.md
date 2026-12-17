# 067 — Auditoria (cross-check)

Data: 2026-12-17. Artefatos: requirements.md, roadmap.md, actions.md (T001–T038).
Auditoria estritamente leitora: nenhum dos três artefatos foi alterado.

## Resumo
- CRITICAL: 0
- HIGH: 6
- MEDIUM: 7
- LOW: 3

| ID | Severidade | Eixo | Descrição | Onde está |
|---|---|---|---|---|
| A001 | HIGH | Coerência | Painel é por empresa→embarcação, mas a divergência de IDs terra×bordo (IDLO) segue sem dono e sem consumidor do campo `divergencia`; nenhuma ação alinha IDs. Painel pode mostrar saúde na embarcação errada. | requirements 9; actions T019–T021 (sem dependência de alinhamento) |
| A002 | HIGH | Cobertura | Expurgo por retenção × append-only/hash chain: apagar prefixo antigo quebra a verificação da cadeia; não há desenho de checkpoint/hash de corte. | requirements 4,5; roadmap Fase 6; T014 |
| A003 | HIGH | Consistência | Canal de sincronização/telemetria reusa "canal existente" sem especificar autenticação da identidade do bordo, limite de payload nem proteção contra evento forjado entrando na trilha de defesa. | roadmap decisões 3, Fase 8; T010, T015, T017 |
| A004 | HIGH | Cobertura | Watchdog de processo filho (T030) não diz onde roda, quem vigia o vigia, nem como reinicia filhos do LECSOR.exe sem virar segundo supervisor brigando com o app. | requirements 15; T030 |
| A005 | HIGH | Consistência | HTTPS (T025) é pré-requisito para a Fase 9 ir ao ar no roadmap, mas T020–T024 não dependem de T025 e Alexandre adiou o tema em 2026-12-17. O plano permite subir painel com IP/provedor em HTTP puro sem registrar essa aceitação de risco. | roadmap Fase 9/risco; actions T020–T025 |
| A006 | HIGH | Cobertura | IP público/provedor dependem de serviço externo de echo (api.ipify.org na sonda) e de resolução ASN no terra, sem fonte, limite de uso, custo ou comportamento offline definidos para produto. | requirements 10,11; T015, T017 |
| A007 | MEDIUM | Consistência | Aceite "alerta em até 1 min" × telemetria resumo de 1 min + lote de sync sem intervalo definido: o desenho pode estourar o aceite por construção. | requirements 10, aceite 6; T010, T015 |
| A008 | MEDIUM | Cobertura | Limiares de alerta só têm um default (bordo mudo 5 min, e só na proposta); disco, latência, link degradado e rota sem voltar não têm número no requirements. | requirements 12–14; T022 |
| A009 | MEDIUM | Consistência | Anti-ruído agrupa repetição, mas autoreparo exige cada tentativa como evento; falta regra de resumo com contagem sem perder prova (roadmap cita, actions não têm tarefa). | requirements 14,17; roadmap riscos; T026 |
| A010 | MEDIUM | Sanidade | Marcadores `[//]` com arquivo alvo vago (`ground/`, `bordo/`) podem colidir: T026, T029, T033 e vizinhas tocam áreas sobrepostas. | actions Fase 8–10 |
| A011 | MEDIUM | Cobertura | Gate de custo ≤1% CPU do bordo está no roadmap e não virou ação de medição. | roadmap decisão 6; actions (ausente) |
| A012 | MEDIUM | Coerência | SENS é 🔴 e "não bloqueia a trilha", mas T038 (aceite final) depende de T028→T008: o aceite completo fica refém de frente não aprovada. Separar aceite sem SENS. | T008, T028, T038 |
| A013 | MEDIUM | Coerência | Estado conhecido "Cam2 sem gravador próprio" não está tratado: painel/alerta de gravador parado pode gerar falso crítico permanente para câmera sem gravador por desenho. | requirements 9,12; T021, T022 |
| A014 | LOW | Consistência | Numeração de fases fora de ordem (7 vira 7+11 no fim) e maior cadeia declarada errada (T003 não é dependência de T005). | roadmap; actions resumo |
| A015 | LOW | Consistência | Seção [DÚVIDA] do requirements segue listando defaults já aceitos em 2026-12-16 como se abertos. | requirements fim da parte original |
| A016 | LOW | Cobertura | Geração de PDF no terra sem biblioteca/rota definida. | T014 |

## Impacto dos HIGH e direção de correção (humano/Reversa, não esta auditoria)
- A001: antes do painel, ação de alinhamento de IDs com dono (cadastro do terra) ou
  chave estável empresa/embarcação independente dos IDs divergentes. Sem isso, alerta
  com empresa+embarcação — o pedido central — pode nomear a embarcação errada.
- A002: desenhar expurgo com registro de corte (hash do último expurgado + evento de
  expurgo) para a cadeia continuar verificável.
- A003: especificar identidade/autenticação do bordo no canal e limites; trilha de
  defesa que aceita evento forjado perde o valor probatório.
- A004: definir supervisor único (quem sobe quem) antes de codificar watchdog.
- A005: registrar aceitação explícita de risco ou amarrar T020–T024 a T025; hoje os
  documentos dizem uma coisa e as dependências outra.
- A006: escolher fonte de IP público/ASN de produto (própria no terra é possível: o
  terra já vê o IP de origem da conexão do bordo) em vez de depender de echo externo.

## Verificado e OK
- Cobertura: requisitos 1–18 têm fase correspondente; fases 1–11 têm ações.
- Dependências apontam para IDs existentes; sem ciclo.
- Termos consistentes (embarcação, bordo, terra, autoreparo, ack) nos três artefatos.
- Proibidos sem aprovação (reboot PC, reset USB, apagar gravação, config cliente)
  aparecem em requirements e viraram T033.
- Alertas só no admin, nada no /app do cliente, consistente nos três.
