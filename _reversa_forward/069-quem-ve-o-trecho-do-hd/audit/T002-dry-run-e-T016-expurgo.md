# 069 — T002 (dry-run de reconciliação) e T016 (expurgo) — evidência bruta

**Data:** 18/12/2026 · **Alvo:** VPS LECSOR (`187.127.60.250`), `/opt/pipeline/app`
**Regra:** Q3 (dono, 18/12/2026) — *7 dias corridos, expurgo real do arquivo; download não apaga; auditoria nunca é apagada*; **D4** — *órfãos podem ser apagados direto, é tudo teste*.
**Nada foi inventado:** todo número abaixo vem dos logs ao lado (`T002-dry-run.log.txt`, `T016-expurgo-verificacao.log.txt`, `T016-expurgo-manifest.txt`).

## 1. T002 — dry-run (somente leitura)

Comando: `scp 069-dry-run.py` → `ssh root@… 'python3 069-dry-run.py'` (lê o banco com `mode=ro`, não escreve nada).
Classificação: `arquivo × pedido × idade × dono`.

| Classe | n | bytes | % do disco |
|---|---|---|---|
| A. guardado válido (`enviado`, ≤ 7 dias) | **20** | 180.378.718 (172 MB) | 1,6% |
| B. **EXPIRADO** (`enviado`, > 7 dias) | **1029** | 11.048.154.676 (10,29 GB) | 98,4% |
| C. parcial/abandonado (`estado != enviado`) | **0** | 0 | 0% |
| D. órfão (arquivo sem pedido) | **0** | 0 | 0% |
| E. pedido **sem** arquivo (no banco) | **37** | 0 (`bytes=0`, estados `erro`/`cancelado`/`sem_resposta`) | — |
| F. `intervalos/` (arquivo juntado entregue) | **12** | 134.893.308 (128,6 MB) | 1,2% |

Fatos brutos do mesmo log:
- `hd_pedidos`: **1086** linhas — `enviado` 1049, `erro` 28, `cancelado` 7, `sem_resposta` 2; **todas** `embarcacao_id='bancada'`.
- Disco: **1049 arquivos / 11.228.533.394 B (10,46 GiB)**; **zero** arquivos de 0 byte.
- Donos com arquivo em terra: `cliente@lecsor.test` **1038** · `observador@demo.test` **11**.
- Mais antigos: **17,98 dias** (`193f193b47243eb0-bloco-20261130-104800.mp4`, e outros de 30/11). Mais novos: **0,04 dias** (18/12, do observador).
- Os 10 ids do print do dono: **todos** presentes em disco (3 do observador em 18/12, 7 do cliente em 16/12).
- **Não há órfãos nem parciais** — a divergência real é só de **idade**: 1029 arquivos com mais de 7 dias continuavam em terra.

## 2. T016 — expurgo executado (arquivo sai, banco fica)

Comando: `python3 069-expurgo.py` no VPS. Antes de apagar, grava manifesto em `/root/069-expurgo-manifest-<ts>.txt` (nome, bytes, id do pedido, dono, `criado_em`, idade). Apaga **somente** o arquivo em `ground/gravacoes/hd`.

| Medida | Antes | Depois |
|---|---|---|
| arquivos no diretório | 1049 | **20** |
| bytes | 11.228.533.394 (10,46 GiB) | **180.378.718 (172 MB)** |
| `du -sh` do diretório | 11G | **301M** |
| `/opt` (disco) | — | 50G usados de 96G, **47G livres (52%)** |
| `hd_pedidos` (banco) | 1086 | **1086** (inalterado) |
| `auditoria_acesso` (`trecho_do_hd_pedido`) | — | **1087** eventos (nenhum removido) |

- Apagados: **1029 arquivos / 11.048.154.676 B (10,29 GB)** — manifesto `T016-expurgo-manifest.txt` (1032 linhas), donos: `cliente@lecsor.test` **1021**, `observador@demo.test` **8**.
- Prova de que a auditoria fica: o pedido `00722b151b7f0890` (arquivo apagado) **continua** no banco (`linhas no banco=1`) e **tem** o evento de auditoria (`auditoria com alvo ~ …: 1`).
- Preservados: os **20** arquivos com ≤ 7 dias (15, 16 e 18/12 — inclusive os 10 do print do dono) e os **12** de `intervalos/` (**128,6 MB**), que **não** entraram no expurgo (nenhuma decisão do dono sobre o prazo deles).
- Falhas: **0**.

## 3. O que este expurgo não resolve (fica para a Fase 4 do roadmap)

1. **A guarda continua sendo rótulo.** O código não tem expurgo por idade — este foi um expurgo **manual**, medido. Enquanto a Fase 4 não entra, os arquivos voltam a acumular.
2. **Teto e alerta de disco** (T003) não existem ainda: o disco enche sem aviso.
3. **`intervalos/`** (12 arquivos, 128,6 MB) ainda não tem regra de prazo decidida.
4. **Os 37 pedidos sem arquivo** são todos `bytes=0` (nunca chegaram) — nada a apagar; ficam como registro.
