# 065 — Clarify (as duas dúvidas do requirements)

**Dono:** Alexandre · **Data:** 15/12/2026 · **Estado:** `clarify` — as 2 dúvidas **respondidas por medição**
(o dono não respondeu porque não precisou: são perguntas técnicas, e a regra é medir antes de perguntar).

## D1 — A porta local do bordo é fixa em 8765? A correção é (a) o agente assumir 8765, ou (b) o `ambiente.json` trazer `LECSOR_PORTA_LOCAL=8765`?

**MEDIDO (15/12/2026):**

- **8765 é o padrão do PRÓPRIO servidor**, não uma escolha do pacote: `ground/ferramentas.py:144-165`
  (`minha_porta()`) resolve `LECSOR_PORTA_API` → o argumento (`api.py 8765`) → **8765**.
- O bordo sobe a API **com o argumento**: `Get-CimInstance` → `python.exe …\resources\servidor\ground\api.py 8765`
  (pid 3020); `netstat` → `TCP 127.0.0.1:8765 LISTENING`.
- O `ambiente.json` do bordo **não traz** `LECSOR_PORTA_API` nem `LECSOR_PORTA_LOCAL` (5 chaves; só
  `LECSOR_LADO_TERRA_API=http://187.127.60.250:8085`) — logo o servidor cai no default 8765.
- O agente usa **8085** (`ground/agente_de_ordens.py:135-137`, `base_local()`) — que é o padrão do **lado terra**
  (`LECSOR_PORTA_API` do terra), não do bordo.
- Prova direta no bordo, agora: `curl http://127.0.0.1:8765/api/saude` → **200**; `curl http://127.0.0.1:8085/api/saude`
  → **000** (nada escutando).

**Resposta: (a) — o agente assume a MESMA fonte (`minha_porta()` → 8765).** Não é "8765 fixo": é o agente
deixar de ter uma **segunda constante** (8085) e passar a resolver a porta local pela mesma função do servidor.
Assim, se algum dia o `api.py` subir em outra porta, as duas pontas seguem juntas. A opção (b) sozinha
(`LECSOR_PORTA_LOCAL` no `ambiente.json`) também funciona hoje, mas deixa duas fontes de verdade — o defeito
volta no dia em que alguém subir o `api.py` com outro argumento.

## D2 — O vivo `cam-…` que não aparece no `mediamtx` é a MESMA causa ou um segundo defeito?

**MEDIDO (15/12/2026):**

- Quem manda o `iniciar` do vivo é o `aplicar_flag` — `ground/agente_de_ordens.py:372`:
  `s, r = _chamar_local(local, "iniciar", cam_id)` — e o `local` é o `base_local()` = **8085 morto** (D1).
  Ou seja: **o vivo nunca sobe por ordem do agente** (a chamada bate numa porta onde não há nada).
- O mesmo vale para o `_reconciliar` (064, `:471`): ele também chama o `local` → mesma porta morta → **não reabre**.
- O `mediamtx` do bordo, agora: `curl http://127.0.0.1:9997/v3/paths/list` → `itemCount: 2`, só as paths
  `gravador-cam-…-345f` e `gravador-cam-…-534d-37f` (`ready` 09:25); **nenhuma** `cam-…`.
- O vivo **tenta** subir por outro caminho (o `repasse`): os logs `ground/envios/log/repasse-…-253 / -345f / -37f`
  escrevem "cadastro publicado no lado terra" a cada ~5 min (o último 10:15:41) — mas isso é o **cadastro**, não
  a publicação de vídeo no `mediamtx`.

**Resposta: é a MESMA causa na parte que importa (ABRIR o vivo).** O agente não consegue mandar `iniciar` para
a API local (D1) → o vivo não sobe → nenhuma path `cam-…` aparece. A **morte** de um vivo que já estava aberto
(o `ligados.json` de 14/12 17:28) é a lacuna já declarada na 064 ("a CAUSA de o vivo morrer") — continua fora
desta rodada.

## Fato novo (a registrar): o `URLError` do log NÃO é o terra fora do ar

O `agente-de-ordens.log` acumula `URLError: WinError 10060/10065` na rodada (07:21–07:26 no arquivo lido).
Medido **agora**, o terra está de pé e alcançável do bordo: `pipeline-api` `active`, `LISTEN 0.0.0.0:8085`
(python3 pid 2073743), `curl http://187.127.60.250:8085/api/saude` do bordo → **200** (0,47 s), `ping` 0% de
perda, Tailscale `srv1918673` `active`. Então o erro da rodada ou é de uma **janela** (07:21–07:26) ou é a
própria chamada local (D1) — a distinguir na Fase de diagnóstico do `plan`.

## Fontes

- Medições de 15/12/2026 no bordo `DESKTOP-78DSH57` (via Tailscale) e no terra (`187.127.60.250`); leitura do
  código (`ground/agente_de_ordens.py:135-137,372,457-482`, `ground/ferramentas.py:144-165`).

## Estado do Reversa

- `requirements` fechado · **`clarify` fechado** (D1 decidida por medição: opção **a**; D2 medida: mesma causa)
  · **próximo:** `plan` (o `roadmap.md`) → `to-do` (`actions.md`) → só então código, com o `aprova`/`CONTINUAR`.


---

# REESCRITA (15/12/2026) — depois da ERRATA do `requirements.md`

## Por que a feature mudou de assunto

A premissa original (o agente falava com a API local em **8085**) foi **refutada por medição** (ver a ERRATA):
- `…\desktop-logs\agente-ordens.log`: `API local http://127.0.0.1:8765` em **14/12 16:42:50** e **15/12 09:24:58**.
- `desktop/servidor.js:241` sobe o agente com `LECSOR_PORTA_LOCAL = servidorLocal.portaApi || 8765` (desde a
  **0.6.10**); o `config.json` do bordo traz `portaApi: 8765` → o default `"8085"` **nunca** foi exercido.
- O `URLError 10060/10065` é a rodada ao **LADO TERRA**, não a API local.

Logo: **a 065, como escrita, não corrige defeito** — o default `8765` é robustez. O defeito de campo
("o vivo `cam-…` fora do `mediamtx`") segue **sem correção instalada**.

## O que a medição nova (15/12 10:36) mostra

- `ligados.json` = `{}` e **nenhum** `ffmpeg` de vivo: agora não há vivo pedido — o defeito **não é reprodutível**
  sem o dono mandar `LIGAR`. Os 2 `ffmpeg` que rodam são os GRAVADORES (`-f tee` → bloco + SRT `gravador-…`).
- `ground/mediamtx.yml`: `"~^gravador-": {}` + `all_others: runOnAvailable: python ground/repasse.py $MTX_PATH`
  — o `cam-…` **é aceito** (cai no `all_others`) e o repasse sobe ao terra. A config do `mediamtx` **não** é o bloqueio.
- **Candidato MEDIDO à causa real:** `…\desktop-logs\api-erro.log` (14/12 17:30:12):
  `Exception in thread Thread-2543 (_bombear)` → `File "…\ground\ingestao.py", line 665, in _bombear` →
  `sqlite3.OperationalError: database is locked`. O `with conexao()` de `ingestao.py:661-668` **não** trata o
  `OperationalError`: ele sobe, o `finally` roda `proc.wait()` e o thread **morre**. É o único erro medido no
  caminho do vivo. **Não provado como a causa** — mas é o único candidato com medição.

## Respostas (medidas, não inferidas)

- **D1 (a porta local):** o agente **já** usava 8765 — a dúvida morre aqui.
- **D2 (o vivo é a mesma causa?):** **NÃO.** O vivo não publica por outro caminho; o candidato é o
  `database is locked` matando o `_bombear` do envio (`ingestao.py:665`), **não** a API local.

## Escopo corrigido (para o dono decidir)

O defeito real é **"o envio ao vivo morre e não volta"**, com 2 partes:
1. **`_bombear` à prova de lock** — o `UPDATE` de `ingestao.py:661-668` passa a tratar `OperationalError`
   (retry + `busy_timeout`) para o thread do vivo não morrer.
2. **A reabertura** (064, `_reconciliar`) — já codada no `main` local, **não instalada** no bordo.
