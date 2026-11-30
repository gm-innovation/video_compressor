# Plano — a linha do tempo do cliente vira um DVR/NVR (não uma grade de botões)

**Data:** 30/11/2026 · **Rodada proposta:** 0.37.0 · **Repo:** `lecsor-pipeline-video` (branch `main`)
**Estado:** ESPERANDO O SEU "APROVADO" (nada implementado; o plano itera até você dizer que está 100%)
**Reversa (método padrão):** feature forward `004-linha-do-tempo-dvr-nvr` —
`_reversa_forward/004-linha-do-tempo-dvr-nvr/requirements.md` (**7 `[DÚVIDA]` abertas**).
Este arquivo é o apontador do gate `.hermes/plans`.

**Maquete para olhar (os 3 modelos lado a lado, com a nossa fita):**
`_reversa_forward/004-linha-do-tempo-dvr-nvr/mockup-linha-do-tempo.html`

---

## 1. O seu pedido (verbatim)

> *"te enviei alguns modelos de linha do tempo, a que temos hoje não é o que quero"*

## 2. A medição — o que temos hoje na tela (código, não opinião)

O bloco `#hd-linha-do-dia` (`app/index.html`, desenhado por `desenharLinhaDoDia()` em `app/app.js`) é:

| Hoje | Como é |
|------|--------|
| `#ldd-horas` | **24 quadrados** (um por hora) — clica e escolhe a hora |
| `#ldd-minutos` | **60 quadradinhos** (um por minuto) — clica e toca aquele minuto |
| `#ldd-intervalo` | a faixa do intervalo (0.36.0) |

Traduzido: é uma **grade de botões**. O dono viu — e disse que não é isso.

## 3. O que os seus 3 modelos são (o alvo)

1. **DVR de 4 câmeras:** régua de **0–24 h**, os trechos em **faixa verde**, **faixas por tipo**
   (*Regular / Alarme / Movimento*) e **zoom 24h/2h/1h/30m** no canto.
2. **Player de nuvem:** **uma trilha contínua**, o trecho gravado em **azul**, **cursor rosa**, escala de
   horas embaixo e o botão **"Baixar trecho"**.
3. **Intelbras SIM Play (NVR):** régua com **faixa verde** do trecho, **marcador amarelo** da posição,
   controles de reprodução e **lista de arquivos** ao lado.

**O que muda na nossa tela:** sai a grade de botões, entra **barra contínua + régua de horas + cursor**.

## 4. As fases (com a prioridade marcada dentro de cada uma)

**Modelo escolhido pelo dono (30/11/2026): o 3 (híbrido).** E a regra nova dele: *"a gravação deve ser
contínua, mesmo que seja gravado em blocos, na linha do tempo não deve ter a divisão dos blocos"*.

### Fase 1 — a barra contínua (P0)
- **P0 —** A linha do tempo vira **uma barra** com **régua de horas** e o **trecho gravado como faixa**
  (o desenho vem do catálogo do bordo; onde não há gravação, a faixa fica **vazia** — nada de quadradinho).
- **P0 —** **A faixa não tem emenda de bloco:** os blocos de 60 s **não** aparecem como divisão (é o pedido
  do dono), e um bloco perdido **não** abre um vão no meio do trecho — só uma parada **de verdade** abre.
- **P0 —** **Cursor** com o horário escrito, movido por **clique** em qualquer ponto da barra.
- **P0 —** **Prova de tela**: com um catálogo com buraco (dois trechos), a faixa **não** pinta o vazio; e,
  dentro de um trecho, 120 blocos seguidos viram **uma** faixa (sem emenda).
- **P1 —** Marca do **"agora"** na barra.
- **P2 —** A contagem do dia ("10 h 20 min gravados") no cabeçalho.

### Fase 2 — navegar e marcar (P0/P1)
- **P0 —** **Arrastar** o cursor pela barra (não só clicar).
- **P0 —** **Marcar um trecho** arrastando (início/fim) e **baixar esse trecho** — reusa o "intervalo
  contínuo" que já juntamos num arquivo (0.36.0): o trecho marcado vira o pedido.
- **P1 —** **Assistir** do ponto marcado (o player já emenda um bloco no outro).
- **P1 —** Atalho **"ir para agora"**.
- **P2 —** Mostrar "N de M minutos já chegaram do barco" enquanto o trecho entra.

### Fase 3 — a régua de verdade (P1)
- **P0 —** **Zoom** da régua (24 h / 2 h / 1 h / 30 m), com os rótulos trocando.
- **P1 —** Quando o zoom fecha (1 h / 30 m), mostrar o **minuto** na régua, não só a hora.
- **P2 —** Arrastar a régua para o lado (pan) sem sair do dia escolhido.

### Fase 4 — o que só existe se você quiser (P2)
- **P2 —** **Faixas por tipo** (gravado / alarme / movimento) — hoje o bordo só mede "gravado"; alarme e
  movimento exigiriam o bordo passar a medir evento.
- **P2 —** **Lista de arquivos** ao lado (como no SIM Play).
- **P2 —** Escopo: manter só **radar de óleo + FLIR** ou valer para toda câmera.

## 5. Decisões — fechadas (30/11/2026)

**O dono respondeu:** *"modelo 3, mas a gravação deve ser contínua, mesmo que seja gravado em blocos, na
linha do tempo não deve ter a divisão dos blocos"*. As demais ficaram nas recomendações (D-01..D-08 do
`requirements.md`):

1. **Modelo 3 — o híbrido** (régua de 24 h + zoom + trilha contínua com trecho marcável). ✅ decidido pelo dono
2. **Fita contínua, sem a divisão dos blocos** — e um bloco perdido não abre vão no meio do trecho. ✅ decidido pelo dono
3. Uma faixa só (gravado) — alarme/movimento **fora** (o bordo não mede evento).
4. **Zoom nos 4 níveis** (24h/2h/1h/30m), com 24 h de padrão.
5. **Clique** = levar o cursor e assistir dali; **arrastar** = marcar o trecho (assistir e/ou baixar).
6. A **lista de arquivos não volta** (você mandou tirar na 0.34.0).
7. Continua **só radar de óleo + FLIR**.
8. A **grade de horas/minutos sai de vez**.

## 6. O que este plano NÃO faz

- Não mexe na regra J5 ("o gravado em terra sai quando o cliente sai da tela") nem na trilha imutável.
- Não traz áudio, "redução de ruído" nem IVS do NVR do cliente.
- Não inventa gravação: a fita desenha **só o que o catálogo do bordo tem**.
