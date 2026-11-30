# Roadmap: O intervalo contínuo (baixar o período em UM arquivo)

> Identificador: `003-intervalo-continuo`
> Data: `2026-11-30` · Rodada: **0.36.0**
> Requirements: `_reversa_forward/003-intervalo-continuo/requirements.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA

## 1. Resumo da abordagem

O bordo **não muda**: ele continua entregando **um bloco de 60 s por pedido**. O que muda é o lado do
terra. Em vez de o cliente clicar 10 vezes, o terra:

1. lê o **catálogo** (que ele já tem, com todos os blocos do dia desde a `002`) e separa os blocos que
   caem em `[de, de+minutos)` — `_blocos_do_intervalo()`;
2. pede cada bloco pelo **canal que já existe** (`hd_pedidos`, via `pedir_trecho_do_hd`) — nenhuma porta
   nova, nenhum comando terra→bordo;
3. quando **todos** os trechos chegam, junta-os com **`ffmpeg -f concat -c copy`** (sem recodificar) num
   arquivo só e devolve o link (`GET /api/hd/intervalo?chave=…`).

Enquanto não chegam, a mesma chamada devolve a conta ("N de M minutos chegaram") e a tela se atualiza
sozinha pelo ciclo de 15 s que já existe. **Faltando** um trecho, o intervalo diz o que faltou — não vira
um arquivo silenciosamente furado.

Na tela, a faixa "Baixar o intervalo contínuo a partir de HH:MM" nasce **dentro da hora escolhida na fita**
(só aparece quando aquela hora tem bloco), com o seletor 5/10/15/30/60 minutos e o estado ao lado.

## 2. Princípios aplicados

| Princípio | Como a feature se relaciona | Status |
|-----------|------------------------------|--------|
| O terra nunca abre conexão para o bordo | a junção é no terra; o bordo só entrega o que já entrega | respeita |
| O bordo só detecta/comprime/grava/envia | **nenhuma** linha do bordo mudou nesta feature | respeita |
| Credencial de câmera nunca circula | o pedido leva `camera_id` + nome do arquivo (nada de IP/senha) | respeita |
| "Nada é apagado" (trilha imutável) | os trechos do bordo não são apagados pela junção — ela LÊ e copia | respeita |
| A regra do cliente: "só mantém na VPS o que for gravado" | o arquivo juntado em terra entra na mesma regra de saída da tela (J5) | respeita |

## 3. Decisões técnicas

| ID | Decisão | Justificativa | Alternativas descartadas | Confidência |
|----|---------|----------------|--------------------------|-------------|
| D-01 | A junção é feita **no terra** | o bordo não pode receber ordem (o terra nunca abre conexão para o bordo) e `-c copy` é barato | juntar no bordo e enviar um arquivo grande pela Starlink | 🟢 |
| D-02 | O terra usa o **catálogo** para saber os blocos do período | o catálogo já tem todos os blocos do dia; não é preciso perguntar ao bordo | pedir a lista ao bordo (exige tipo novo na fila) | 🟢 |
| D-03 | Reusar o canal `hd_pedidos` (um pedido por bloco) | nenhuma porta/serviço novo em campo; a fila, o timeout e a auditoria já existem | endpoint novo de "intervalo" no bordo | 🟢 |
| D-04 | O intervalo **espera** o período completo e **diz** o que faltou | fidelidade: o cliente não pode receber um arquivo com um buraco silencioso | entregar parcial (esconde buraco) | 🟢 |
| D-05 | `INTERVALO_MAX_MINUTOS = 120` | um intervalo grande = 120 pedidos na fila do bordo; 2 h é o teto operacional | sem teto (risco de centenas de pedidos) | 🟡 |
| D-06 | O arquivo juntado fica em cache por `chave` (`camera|de|minutos`) | repetir a chamada reaproveita o arquivo; a chave estável evita re-junção | juntar a cada chamada (desperdício) | 🟢 |
| D-07 | O intervalo começa no **primeiro bloco gravado** da hora escolhida | é o que a fita mostra; a hora cheia cairia num buraco quando a gravação começa depois | minuto 00 da hora | 🟢 |
| D-08 | A faixa do intervalo só aparece na **hora que tem bloco** | não se oferece baixar o que não existe | mostrar sempre (gera pedido vazio) | 🟡 |

## 4. Premissas

| Premissa | Origem | Risco se errada |
|----------|--------|-----------------|
| O `ffmpeg` existe no terra e sabe fazer `-f concat -c copy` | medido na VPS: `which ffmpeg ffprobe` (2026-11-30) | a junção falharia e o intervalo diria o motivo (`erro_de_juncao`) |
| Os blocos são fragmentados com `+global_header` (SPS/PPS) | `0.32.0` (o `avcC` vazio era o player preto) | o arquivo juntado não abriria |
| O catálogo do dia tem os blocos que a fita mostra | `002` (índice + lista) | o intervalo não acharia os blocos |

## 5. Delta arquitetural

| Componente | Mudança |
|------------|---------|
| `ground/api.py` | `INTERVALO_MAX_MINUTOS`, `_hora_do_bloco()`, `_intervalo_chave()`, `_blocos_do_intervalo()`, `_juntar_intervalo()`, `intervalo_do_hd()` + rota `POST/GET /api/hd/intervalo` |
| `app/app.js` | a faixa `#ldd-intervalo` (seletor de minutos + botão + estado); `pedirIntervalo()`, `atualizarIntervalo()`; o ciclo de 15 s passa a acompanhar o intervalo em voo |
| `app/index.html` | o nó `#ldd-intervalo` na linha do tempo |
| `fronts/vms.css` | o estilo da faixa (`.ldd-intervalo`, `.ldd-int-*`) |
| `ground/agente_de_ordens.py` | **sem mudança** (o bordo continua entregando um bloco por pedido) |

## 6. Risco e critério de pronto

- **Risco 1:** a junção falhar por um trecho corrompido. Mitigado: o erro é devolvido
  (`erro_de_juncao`) e o arquivo parcial é apagado; a tela mostra o motivo.
- **Risco 2:** 120 pedidos de uma vez pressionarem a fila do bordo. Mitigado: o teto de 120 min e o
  acompanhamento por chamada (idempotente) — o bordo drena no ritmo dele.
- **Pronto:** o terra junta os blocos de um período num MP4 que **abre** (ffprobe), diz a conta enquanto
  não chega, diz o que faltou, recusa acima do teto, e a faixa funciona na tela (e2e §9) — com a
  regressão verde.

## 7. Fora do escopo (declarado)

| Item | Por quê |
|------|---------|
| Gravar num arquivo único no bordo (o "contínuo" de gravação) | o bloco de 60 s continua sendo a unidade; "contínuo" aqui é a leitura |
| Miniaturas na fita | herdado da Fase 4 P2 |
| Lista de um dia antigo sob demanda | herdado da `002` (B-01) |
| Recuperar os 3.998 blocos apagados | os arquivos não existem mais |
