# Audit — 035 o envio que volta (e a câmera gravada transmite)

> Feature: `035-o-envio-que-volta-sozinho` · Data: `2026-12-08` · Agente: audit
> Auditoria sobre o **delta**, não sobre o repo inteiro. Toda verificação tem comando e saída.

## 1. Prova vermelha (antes da correção)

`python tests/test-o-do-gravador-e-por-camera.py`

| Árvore | rc | Saída |
|---|---|---|
| **Código de ontem** (`git stash push ground/gravacao_continua.py ground/ingestao.py`) | **1** | `TypeError: fluxo_do_relay() takes 0 positional arguments but 1 was given` (o relé nem aceita a câmera) |
| **Com o fix** (`git stash pop`) | **0** | `O-DO-GRAVADOR-E-POR-CAMERA_OK — a segunda camera gravada tambem transmite ao vivo` |

Saídas gravadas em `scratch/035-vermelho.txt` e `scratch/035-verde2.txt`.

**Limite honesto:** o vermelho é de **contrato** (a assinatura antiga não aceita a câmera), não de
comportamento observado em execução do produto. O defeito de **comportamento** está provado por OUTRA via,
mais forte: a **medição em produção** (§3).

## 2. Matriz SPEC ↔ CODE ↔ TEST

| Requisito (requirements §3) | Código | Prova | Escala |
|---|---|---|---|
| RF-04: relé **por câmera** | `ground/gravacao_continua.py`: `fluxo_do_relay(cam)`, `url_do_relay(cam)`, `destino_do_relay(cam)`; `_id_do_cadastro`, `_apelidos` | `test-o-do-gravador-e-por-camera.py` bloco A | 🟢 CONFIRMED |
| RF-04: `dono_da_camera` reconhece **qualquer** câmera gravada | `dono_da_camera()` itera `cameras_de_gravacao()` + a câmera da instância | bloco C/D | 🟢 CONFIRMED |
| RF-04: "de pé" **por câmera** | `gravador_de_pe(nome)` → `_laco_vivo(nome)` | bloco C/E | 🟢 CONFIRMED |
| RF-04: o vivo lê o relé **daquela** câmera | `ground/ingestao.py`: `_args_fonte_viva` (`:1006`) e `_rele_do_gravador` (`:1360`) passam a `camera_id` | bloco C | 🟢 CONFIRMED |
| Compatibilidade do bordo de UMA câmera | sem argumento, as três funções respondem como antes | bloco B + `test-rele-do-gravador-e-supervisor.py` (TUDO OK, com ffmpeg e mediamtx de verdade) | 🟢 CONFIRMED |
| RF-01/02/03 (retomada, D1–D3) | `limpar_vivos_mortos` + `api._limpar_e_retomar_vivos` | `test-o-envio-que-volta-sozinho.py` (16 provas) | 🟢 CONFIRMED — 0.63.0 |
| RF-05 (a agulha) | **nada tocado** | — | 🔴 **GAP** (não medido: a sonda parou no login do app) |

## 3. Medição em produção (a prova que fecha o defeito)

`saude_bordo` id 40734 (08/12/2026 17:26), do próprio PC de captura:

```
banco: cameras 5 · ingestoes_no_ar 2 · envios_mortos 29 · erros_24h 12
envios_mortos[0]: ingestao 457 · "USB Video (1)" · cam-…-37f
   motivo: "a camera nao abriu: pode estar em uso por outro envio ou desconectada
            — mande parar o outro envio e ligue de novo"   (17:12:16)
individual: Radar (454) no_ar · USB Video (2) (458) no_ar   <- a USB Video (1) SEM fluxo vivo
config_aplicada_bordo: hd_cameras = …-37f (USB Video (1)) + …-f69 (Radar)
```

Cruzado com o código: `dono_da_camera("…-37f")` comparava com `camera_id()` do processo (o radar) → `False`
→ `_rele_do_gravador()` = `""` → o vivo abria o `dshow` → dispositivo com o gravador → a morte. **Bate com
o motivo medido.**

## 4. Hipóteses alternativas e onde morreram

| Hipótese | Onde morre |
|---|---|
| "o app não foi atualizado" | `saude_bordo.versao_app = 0.63.0` (o pacote da retomada) e 2 dos 4 fluxos voltaram |
| "o reinício matou e ninguém religou" (o D1 da 035) | `limpar_vivos_mortos` retoma (0.63.0) e os fluxos 193/196 voltaram a `no_ar` |
| "a câmera está desconectada" | `dispositivos_video` lista 4, incluindo `USB Video (1)`; e ela **grava** (`gravando_medido` 1) |
| "o ao vivo está segurando o dispositivo" | `_camera_em_uso` é rótulo por PROCESSO, e quem tem o dispositivo é o gravador — que é o dono legítimo |
| "é só um rótulo velho na tela" | o rótulo é velho, mas o estado `erro` de 192 (nunca mediu) e a ausência do fluxo no retrato provam que **não voltou** |

## 5. Leitura do fluxo (o defeito "repete?")

- `ao_vivo(camera)` → `_args_fonte_viva(..., camera_id)` → `dono_da_camera(camera_id)` → agora `url_do_relay(camera_id)`.
- `parar()`/`limpar_vivos_mortos` → mesmo caminho de retomada da 0.63.0 (inalterado).
- O **mesmo defeito** existia em DOIS pontos (`_args_fonte_viva` e `_rele_do_gravador`); a prova pegou o
  segundo (a primeira rodada verde falhou nele) e os dois estão corrigidos.
- O gravador (publicação do relé) não passa por `dono_da_camera`: ele usa `destino_do_relay()` (sem
  argumento = a câmera da instância) — **inalterado**, como o `test-rele-do-gravador-e-supervisor.py` confirma.

## 6. Veredito

🟢 **CONFIRMED** para D4/RF-04 (medido em produção + prova A–E verde + regressão verde, com a prova
original do relé intacta).
🔴 **GAP** para RF-05 (a agulha da fita): **não medido**, aguardando a sonda no navegador real.

Delta do fix: 2 arquivos de produto (`ground/gravacao_continua.py`, `ground/ingestao.py`), 1 prova nova,
1 linha na regressão. **Sem** mudança de dado, contrato ou migração.
