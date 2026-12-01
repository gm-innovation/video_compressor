# 008 — a linha do tempo ABAIXO do player e a agulha de SEGUNDO a segundo

- **Feature:** 008
- **Capacidade:** Gravações → linha do tempo (a agulha) e layout do player (DVR/NVR)
- **Rodada alvo:** 0.41.0
- **Origem:** dono, 01/12/2026 — *"o vídeo está rodando e a agulha da linha do tempo continua parada"* →
  *"na verdade está se movendo sim, mas minuto a minuto, deve ser segundo a segundo"* →
  *"a linha do tempo deve ficar abaixo do player, o player deve ter um pouco mais de zoom para que a
  agulha se mova por segundos, não por minutos"* (aprovado)

## Contexto medido (não deduzido)

Sonda em **produção** (`probe0192-agulha.py`, Chrome real, sessão de cliente, VPS `187.127.60.250:8085`),
na tela Gravações: a fita (`#ldd-fita`) tem **1316 px** para a janela padrão de **1440 min** (24 h) →
**1 px = 65,7 s** (1 s = 0,015 px). O navegador pinta o `#ldd-cursor` em pixel inteiro, então a agulha
**só podia** andar de minuto em minuto — exatamente o que o dono viu. **Não** era o `timeupdate` nem o
`currentTime` (a posição é contínua): era a **escala da fita**.

Para 1 px ≈ 1 s a janela tem de ser ≈ 1316 s ≈ 22 min. Nos botões de então (24h/2h/1h/30m), o mais fino
(30 m) dava 1 px ≈ 1,4 s — quase, mas o **padrão** continuava sendo o dia inteiro.

## Requisitos funcionais

- **RF-01** A linha do tempo (`#hd-linha-do-dia`) desenha **abaixo** do player (`#hd-trecho`), na mesma
  largura; o player continua fora dos contêineres de tela (regra da 006).
- **RF-02** A fita abre em **20 min** (1 px ≈ 0,9 s) — os degraus 24h/2h/1h/30m/20m/**5m** seguem nos
  botões.
- **RF-03** A régua ganha marca de **minuto** nos degraus finos (20 m e 5 m), senão não há onde se
  orientar dentro da janela.
- **RF-04** O relógio da agulha passa a **HH:MM:SS** (o `hhmm` prendia a leitura por 60 s).
- **RF-05** Enquanto o `<video>` ativo toca, a agulha é movida em **passo próprio** (`requestAnimationFrame`),
  não só pelo `timeupdate` (que o navegador segura com o vídeo fora de foco).
- **RF-06** A fita **não abre metade vazia** à direita do "agora": quando o dia é hoje, a janela termina no
  `agoraMin` (a agulha chega a ~85 % da fita e tem os minutos do passado à vista).
- **RF-07** O player fica **maior**: o teto do `<video>` sobe de 60 vh para **70 vh**.
- **RF-08** A 006 continua valendo (o player sai de cena fora de Gravações e a agulha acompanha o vídeo) e a
 006/007 seguem verdes.

## Decisão (D)

- **D-01** Qual o degrau **padrão** ao abrir Gravações: 20 m (1 px ≈ 0,9 s) ou 5 m (1 px ≈ 0,23 s, mas
  cobre só 5 min)? *Sem resposta do dono, fica **20 m** — foi o que o plano apresentou e ele aprovou.*

## Fora de escopo

Miniaturas na fita (filmstrip); o arquivo único no bordo (lacuna L-03); qualquer mudança no bordo
(`ground/`) — esta feature é **tela**.

## Prova

- `tests/e2e-agulha-de-segundo-e-fita-abaixo-do-player.py` — mede a **ordem no DOM**, a posição desenhada,
  o **zoom padrão de 20 m**, o teto de **70 vh**, a agulha em **px/s** e o relógio **HH:MM:SS** andando.
  Medido: **0,96 px/s** (na 0.40.0, **0,015 px/s** — a prova vermelha).
