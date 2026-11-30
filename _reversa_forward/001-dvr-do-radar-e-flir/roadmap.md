# Roadmap: DVR/NVR do radar de óleo e da FLIR

> Identificador: `001-dvr-do-radar-e-flir`
> Data: `2026-11-30`
> Requirements: `_reversa_forward/001-dvr-do-radar-e-flir/requirements.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA

## 1. Resumo da abordagem

O acervo de gravações do radar de óleo e da FLIR já existe no computador de captura (o HD full-time,
um bloco de 60 s por minuto) e o bordo já **publica o catálogo** com o `inicio` e o `bytes` de cada
bloco. O que faltava era a **leitura por um operador de NVR**: uma linha do tempo em que se vê o que
existe e o que falta, e em que se clica no minuto para tocar.

O delta é, por isso, **de tela**: desenhar a faixa a partir do catálogo que já chega (nada é
inventado), deixar o minuto **gravado** clicar na rota de pedido que já existe (`/api/hd/pedir`) e o
minuto **vazio** não clicar. Do lado do terra, aplica-se a regra J5 já escrita pelo dono — o gravado em
terra do cliente é apagado quando ele sai da tela, inclusive no caminho do "encerrar", que era por onde
o arquivo escapava. Nenhuma porta nova no bordo, nenhum protocolo novo: o canal de sempre.

## 2. Princípios aplicados

<!-- `_reversa_sdd/` ainda está vazia (a extração reversa não rodou); os princípios citados são os do
     pedido do dono, registrados nas decisões do produto. -->

| Princípio | Como a feature se relaciona | Status |
|-----------|------------------------------|--------|
| O terra nunca abre conexão para o bordo | a tela puxa o trecho pela rota que o bordo já consulta | respeita |
| O bordo só detecta/comprime/grava/envia | a linha do tempo é 100% terra; o bordo não mudou | respeita |
| "Nada é apagado" (trilha de auditoria imutável) | a J5 apaga o ARQUIVO e mantém a linha (`gravacoes.apagada_em`) e o registro em `auditoria_acesso` | respeita |
| Credencial de câmera nunca circula | a faixa só usa `camera_id`/arquivo/início do catálogo; nada de IP/senha | respeita |

## 3. Decisões técnicas

| ID | Decisão | Justificativa | Alternativas descartadas | Confidência |
|----|---------|----------------|--------------------------|-------------|
| D-01 | A linha do tempo é desenhada do catálogo do bordo, sem busca nova | é o dado que já chega e já foi validado (0.32.0 recusa bloco cortado) | consultar o bordo a cada desenho | 🟢 |
| D-02 | Dois níveis: DIA (24 h) e MINUTOS da hora escolhida | é a gramática de um NVR; o buraco fica visível no nível do dia | fita única de 24 h por minuto (1.440 casas) | 🟢 |
| D-03 | Clicar no minuto reusa `/api/hd/pedir` | a rota já existe, já é auditada e já trata "bloco ainda em gravação" | rota nova de `Range` (Fase 3) | 🟢 |
| D-04 | Minuto sem gravação é `disabled` (buraco) | o operador não pode pedir o que não existe | pedir e falhar | 🟢 |
| D-05 | A J5 apaga no ramo `tipo == "encerrar"` **e** no `"sair"` | a tela manda as duas saídas e o terra guarda uma por e-mail | só no `"sair"` (era o defeito) | 🟢 |
| D-06 | A faixa vive na tela de Gravações e some fora dela | não é enfeite fixo; reduz a redundância que o dono apontou | faixa global | 🟡 |

## 4. Premissas

| Premissa | Origem (`requirements.md` seção) | Risco se errada |
|----------|----------------------------------|-----------------|
| O DVR/NVR é só do radar de óleo e da FLIR | escopo fixado pelo dono (30/11/2026) | grade de câmeras comuns com acervo indevido |
| O `inicio` do catálogo está no fuso local do navegador | código medido (`gravacao_continua.py`) | minutos deslocados na faixa |

## 5. Delta arquitetural

| Componente | Mudança |
|------------|---------|
| `app/index.html` | novo bloco `#hd-linha-do-dia` (a faixa) |
| `app/app.js` | novo `desenharLinhaDoDia()` chamado por `desenharTela()`; a faixa é escondida fora de Gravações |
| `fronts/vms.css` | novas classes `.linha-do-dia` / `.ldd-*` |
| `ground/api.py` | `_executar_saida`, ramo `"encerrar"`: apaga o gravado em terra do cliente e audita |
| `ground/gravacao_continua.py`, `ground/agente_de_ordens.py` | **sem mudança** nesta feature (a entrada veio na 0.32.0) |

## 6. Risco e critério de pronto

- **Risco:** a faixa depender de o catálogo estar carregado. Mitigado porque o desenho acontece dentro
  de `desenharTela()`, depois de `carregarHd()`.
- **Pronto:** linha do tempo visível e navegável na tela de Gravações; minuto gravado toca; buraco não
  clica; J5 apaga o gravado em terra ao sair; regressão verde; dois testes novos na suíte.

## 7. Delta da rodada 0.34.0 (a tela vira um caminho só)

O dono rejeitou a 0.33.0 com a tela aberta: *"isso está muito confuso, não precisa também dessa lista no
bloco abaixo 'Gravado a bordo...', e o player continua não funcionando"*. Decisões D1–D4 fechadas:

| Componente | Mudança |
|------------|---------|
| `app/index.html` | SAI a barra `#hd-filtro` (`de…até`, hora, minuto, `#hd-filtrar`, `#hd-tudo`, os 4 atalhos); ENTRA o passo de dia (`‹` `campo date` `›`) + "hoje" |
| `app/app.js` | saem `encherSeletoresDoPeriodo`/`aplicarAtalho`/`lerPeriodo`/`montarBarraDoTempo`/`blocoDoHd`; `blocoDeTerra` → "Suas gravações"; `desenharTela` empilha só ela; `ldd-conta` avisa bloco ilegível; `desenharTrecho` explica o SPS/PPS e não oferece "pedir de novo"; a linha do tempo nomeia as embarcações |
| `fronts/vms.css` | saem `.grupo-hd`/`.faixa-hd input`/`.faixa-hd select`; entra o passo de dia |
| `ground/gravacao_continua.py` | `_avcc_do_bloco()` + `bloco_ilegivel()`; o `resumo()` publica `"bloco_ilegivel"` (D4) |

**A causa do player não era a tela:** o app INSTALADO no PC de captura não tem o `-flags +global_header`
da 0.32.0 (medido: 0 ocorrências); os 5 trechos em disco têm `avcC` de 8 bytes e não abrem em player
nenhum. O gravado antigo não tem conserto — a entrega é instalar o instalador novo no PC de captura.
