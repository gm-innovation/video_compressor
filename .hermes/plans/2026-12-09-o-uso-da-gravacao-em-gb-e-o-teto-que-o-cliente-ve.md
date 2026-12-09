# Plano — o uso da gravação em GB e o teto que o cliente vê (rodada 041)

**Status: APROVADO e EXECUTADO (09/12/2026)** — Fases 1 e 2 implementadas, provadas (vermelho→verde em
`tests/test-o-uso-da-gravacao-e-o-teto-do-cliente.py`, A–F) e medidas na tela do admin/de saúde.
Rastreio: `_reversa_forward/041-o-uso-da-gravacao-em-gb-e-o-teto-que-o-cliente-ve/`.

## Os dois pedidos (dono, verbatim, 09/12/2026)

1. *"na minha área administrativa 'Empresas e configuração', preciso saber quanto está sendo utilizado
   pela gravação, não apenas em porcentagem, mas também em GB"*
2. *"o teto da transmissão está configurado para 15 minutos, mas na tela de transmissão do cliente está
   em 30 minutos"*

## O que foi medido (VPS 187.127.60.250, banco `/opt/pipeline/app/db/pipeline.db`)

### Pedido 1 — o número que a tela mostra é o DISCO, não a GRAVAÇÃO

- O selo do painel de saúde da embarcação mostra só porcentagem:
  `admin/admin.js:3067` → `seloDe('neutro', 'HD do radar ' + num(s.hd_radar_usado_pct, '% usado'))`.
- Esse `hd_radar_usado_pct` é do **disco inteiro**: no retrato do bordo
  (`saude_bordo.retrato.discos[0]`) → `total_gb 254,0 · livre_gb 85,9 · usado_pct 66,2` (o `C:\`).
- A **gravação** tem a própria medida, pronta no mesmo retrato, e ela **não chega à tela**:
  `bytes 12.456.811.677` (≈ **11,6 GB**) e `cota_gb 50` — isto é, **11,6 GB de 50 GB ≈ 23%**.
- A API até expõe `hd_radar_usado_pct/livre_gb/total_gb` e `hd_escolha_cota_gb` (`ground/api.py:1965-1967`),
  mas **não expõe o `bytes`** da pasta da gravação (ele fica só na lista `discos`, `api.py:1964`).

### Pedido 2 — são DOIS parâmetros diferentes, e a tela do cliente lê o outro

| Onde | O que é | Valor medido (embarcação `bancada`) |
|---|---|---|
| Admin → "Empresas e configuração" → cartão da embarcação, campo *"Teto de transmissão (minutos)"* | `teto_s` publicado (`config_bordo`), aplicado **pelo bordo** | **900 s = 15 min** (`config_bordo`, versão 1, 25/11) |
| Admin → tela "Envios" → *"teto do produto"* | `configs_do_produto.tempo_maximo_do_produto` (teto de TODOS os clientes) | **vazio = "sem teto"** |
| Cliente → duração da transmissão | `configs_do_cliente.tempo_maximo_s` (por usuário) | **1800 s = 30 min** (`cliente-lecsor`) |

**Confirmado pelo dono (09/12/2026):** *"não tem tempo do próprio cliente, quem define o tempo é o admin"*
— e o print da tela do cliente traz o cronômetro abrindo em **29:59**.

**O caminho exato do defeito** (`ground/api.py`, no `POST /api/transmissao/iniciar`):

```
seg_bruto = d.get("segundos_max")
seg = self._tempo_do_cliente(u["id"]) if seg_bruto in (None, "") else seg_bruto   # <- 1800 do cadastro orfao
if seg not in TEMPOS_DE_TRANSMISSAO: 422
seg, cortado = aplicar_teto_do_produto(seg)   # teto do PRODUTO — vazio = sem corte
fixado = tempo_maximo_do_produto()
if fixado: seg = fixado                       # fixado = 0 -> nao entra
```

- A duração da sessão nasce do **cadastro do cliente** (`configs_do_cliente.tempo_maximo_s` = 1800) e só
  seria cortada pelo **teto do produto**, que está **vazio**.
- O `teto_s` de 15 min (o campo do cartão da embarcação) **não é lido em lugar nenhum deste caminho** — ele
  só é aplicado **no bordo** (`config_aplicada_bordo`: *"teto local do bordo em 900 s"*).
- Por isso: `termina_em` = agora + **1800 s** → o cronômetro da tela do cliente abre em **29:59** e o
  `teto_s` de 15 min nunca aparece na tela dele. **A causa é uma linha só.**

## Fase 1 — o uso da GRAVAÇÃO em GB (P0)

| # | Ação | Onde | Prioridade |
|---|---|---|---|
| 1.1 | expor o `bytes` da pasta da gravação como `hd_radar_bytes` (e a cota como `hd_radar_cota_gb`) na saúde do item da embarcação | `ground/api.py:1965-1967, 2089-2100` | **P0** |
| 1.2 | o selo do painel passa a dizer o **usado da gravação em GB e % da cota** — ex.: `gravação 11,6 GB de 50 GB (23%)` — mantendo o disco em `linhaDoDisco` | `admin/admin.js:3067` | **P0** |
| 1.3 | sem medida continua "sem medida" (nunca zero); sem cota escolhida, mostra os GB sem a fração | `admin/admin.js` | P1 |
| 1.4 | prova em `tests/` (o selo com GB e %) vermelho→verde | `tests/` | **P0** |

## Fase 2 — o teto que o cliente vê (P0)

**Decidido pelo dono (09/12/2026):** *"não tem tempo do próprio cliente, quem define o tempo é o admin"* →
o `tempo_maximo_s` por cliente **sai de cena**; quem manda é o `teto_s` publicado no cartão da embarcação.

| # | Ação | Onde | Prioridade |
|---|---|---|---|
| 2.1 | a duração da sessão passa a ser o **`teto_s` da embarcação** (o que o admin publicou), com o teto do produto como limite superior e o cadastro do cliente só como último recurso | `ground/api.py` (`/api/transmissao/iniciar`) | **P0** |
| 2.2 | a MESMA fonte alimenta a tela do cliente (o cronômetro abre em 15:00, não 29:59) | `ground/api.py` (`/api/transmissao`) + `app/app.js` | **P0** |
| 2.3 | o `tempo_maximo_s` órfão do cliente (`cliente-lecsor` = 1800) deixa de ser a fonte; a linha pode ficar no banco, mas não decide mais nada | `configs_do_cliente` | P1 |
| 2.4 | prova: a sessão criada termina em 900 s e o cliente vê 15:00 (vermelho→verde) | `tests/` | **P0** |
| 2.5 | o bordo continua cortando pelo `teto_s` — as duas pontas passam a concordar (hoje discordam) | `ground/` (sem mudança esperada) | P1 |

## Fase 3 — fechamento (P1)

| # | Ação | Onde | Prioridade |
|---|---|---|---|
| 3.1 | fechar pelo Reversa (`requirements → clarify → plan → to-do → coding → audit → sync`) | `_reversa_forward/041-...` | P1 |
| 3.2 | deploy na VPS + nota no vault + index | VPS/vault | P1 |
| 3.3 | registrar a lição: **um teto, uma fonte** (o que o admin configura é o que o cliente vê) | skill `pipeline-video-bordo-terra` | P1 |

## Sem pendência de decisão

A única dúvida (o tempo do cliente) foi respondida pelo dono em 09/12/2026: **quem define o tempo é o
admin**. O plano está fechado; falta só o "aprovado" para codar.
