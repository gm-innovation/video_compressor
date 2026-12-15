# 065 — O bordo que não se ouve

**Feature:** `065-o-bordo-que-nao-se-ouve`
**Origem:** o achado **A001** do `audit` da 064 (`_reversa_forward/064-a-queda-do-ao-vivo/audit/cross-check.md`),
medido em 15/12/2026 no bordo `DESKTOP-78DSH57`.
**Dono (verbatim, 15/12/2026):** *"chame o reversa pra resolvermos isso"* — os 2 achados da medição do bordo
(o vivo `cam-…` fora do `mediamtx` e a API local fora do ar).
**Estado:** requirements (antes da primeira linha de código — regra do Reversa).
**Antecessor:** 064 (pausada nesta rodada) · **próximo:** clarify → plan → to-do.

## ERRATA — a premissa dos itens 2 e 4 foi REFUTADA por medição (15/12/2026)

A feature nasceu do achado **A001** do `audit` da 064, que **inferiu do CÓDIGO** (não mediu no runtime) que o
agente falava com a API local em 8085. A medição direta do bordo (o log do próprio agente) **refuta**:

- `…\resources\servidor\desktop-logs\agente-ordens.log`, linhas `2026-12-14 16:42:50` e `2026-12-15 09:24:58`:
  `agente de ordens no ar: embarcacao bancada · lado terra http://187.127.60.250:8085 · API local http://127.0.0.1:8765`
  — o agente **sempre** usou **8765**.
- O motivo: o app sobe o agente com `LECSOR_PORTA_LOCAL = servidorLocal.portaApi || 8765`
  (`desktop/servidor.js:241`, presente desde a **0.6.10** — `git log -S LECSOR_PORTA_LOCAL`), e o `config.json`
  do bordo traz `servidorLocal.portaApi = 8765`. Logo o default `"8085"` de `base_local()` **nunca foi exercido**.
- O `URLError 10060/10065` do log é a rodada ao **LADO TERRA** (`http://187.127.60.250:8085`) — não a API local
  (que respondia em 8765). É uma janela de rede bordo↔terra, não o defeito desta feature.

**Consequência:** o item **2** ("o agente fala com a API local em 8085") e o item **4** ("por isso a chamada
local falha") estão **REFUTADOS**; a **DÚVIDA 2** está respondida — o vivo `cam-…` fora do `mediamtx` **não** é a
mesma causa. A correção da 065 (o default `8085` → `8765` em `base_local()`) é robustez válida, mas **não
corrige defeito nenhum**: o caminho real ("o vivo `cam-…` fora do `mediamtx`") está na **064** (`_reconciliar`),
que **ainda não está instalada no bordo**. Pela regra do Reversa (achado novo que muda escopo volta ao plano),
esta feature volta ao `clarify`.


## O que foi MEDIDO (a prova de cada item — nada estimado)

| # | Item | Prova (`arquivo:linha` / medição de 15/12/2026) |
|---|---|---|
| 1 | A API local do bordo **atende em 8765**, não em 8085 | `netstat` do bordo: `TCP 127.0.0.1:8765 LISTENING` (pid 3020); `Get-CimInstance`: `python.exe …\resources\servidor\ground\api.py 8765` |
| 2 | O agente do bordo **fala com a API local em 8085** | `ground/agente_de_ordens.py:135-137` — `base_local()` → `LECSOR_PORTA_LOCAL or LECSOR_PORTA_API or "8085"` |
| 3 | O `ambiente.json` do bordo **NÃO** traz `LECSOR_PORTA_LOCAL` nem `LECSOR_PORTA_API` | `…\resources\servidor\ground\ambiente.json`: 5 chaves; a única de porta é `LECSOR_LADO_TERRA_API=http://187.127.60.250:8085` |
| 4 | Por isso a chamada local do agente **falha** | `http://127.0.0.1:8085/api/saude` → `Unable to connect to the remote server`; o `agente-de-ordens.log` acumula `URLError: WinError 10060/10065` |
| 5 | O `mediamtx` do bordo só tem as **2 paths do GRAVADOR** | `curl http://127.0.0.1:9997/v3/paths/list` → `itemCount: 2` (`gravador-…-345f`, `gravador-…-534d-37f`), `ready` 09:25; **nenhuma** `cam-…` (o vivo) |
| 6 | O vivo (repasse) **tenta** subir, mas não publica | `ground/envios/log/repasse-…-253 / -345f / -37f / -0001-a001` escrevem às 10:10 — o vivo é tentado; o `mediamtx` não recebe a path `cam-…` |
| 7 | O bordo está VIVO e com o app no ar | 4 `LECSOR.exe`, 4 `python.exe`, 1 `mediamtx.exe`, 2 `ffmpeg.exe` (os gravadores) |
| 8 | As portas do bordo: 8554, 8765, 9997 — **não há 8085** | `netstat -ano \| findstr LISTENING` (bordo, 10:10) |

## Critérios de aceite

1. **O agente acha a API local do bordo** — a porta que o agente usa é a mesma em que o bordo atende, medida
   por `netstat` e por uma chamada real que responde (não por leitura de config).
2. **O painel do bordo lê o estado do vivo** — a coluna "Transmitindo" do Radar deixa de ficar "parada" por não
   conseguir perguntar ao próprio bordo.
3. **Sem regressão** — as suítes `test-062` (7/7), `test-063` (20/20) e `test-064` (12/12) continuam verdes.

## Fontes (medidas, não inventadas)

- Medição desta sessão (15/12/2026) no bordo `DESKTOP-78DSH57`, via Tailscale: `netstat -ano`, `Get-CimInstance`
  `Win32_Process`, `curl` na API do `mediamtx`, leitura do `ambiente.json` do pacote, e leitura do código.
- O achado **A001** de `_reversa_forward/064-a-queda-do-ao-vivo/audit/cross-check.md`.

## Fora de escopo

- A **causa de o `ffmpeg` do vivo morrer** (a lacuna aberta da 064 — item "A CAUSA de o vivo morrer").
- O `bump`/release (a rodada fecha com o TESTE do dono — regra de versão do Reversa).
- O hardware do bordo.

## Dúvidas

- [DÚVIDA] A porta local do bordo é **fixa em 8765** para toda instalação, ou varia por instalação? A correção
  é (a) o agente passar a assumir 8765, ou (b) o `ambiente.json` passar a trazer `LECSOR_PORTA_LOCAL=8765`?
- [DÚVIDA] O vivo `cam-…` que não aparece no `mediamtx` é a **MESMA causa** (o agente não acha a API local) ou
  um segundo defeito?
