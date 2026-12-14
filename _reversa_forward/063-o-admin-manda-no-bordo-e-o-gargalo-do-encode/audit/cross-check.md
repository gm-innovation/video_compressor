# 063 — Cross-check (auditoria leitora)

Compara `requirements.md`, `roadmap.md` e `actions.md` da 063 com o que o código e as medições provam.
Nada aqui é alterado pelos artefatos; as correções, se faltarem, vão para `clarify.md`.

## 1. Cobertura — item do requisito → prova

| Item do requisito | Ação que fecha | Prova | Estado |
|---|---|---|---|
| 1. "o que o admin definir será aplicado no bordo, tanto fps..." | T004–T008 | `CHAVES_DE_CONFIG` + `aplicar_config_local` (`ground/api.py`) + `perfil()` (`ground/gravacao_continua.py`) + `_publicados_do_cadastro` (`ground/ingestao.py`) | **fechado** (teste 6a–6e) |
| 1.b. a tela do admin mostra e avisa | T008, T012 | `admin/admin.js` (campos fps/resolução + a nota do publicado) | **fechado** |
| 2. "se colocarmos mais duas câmeras... vai travar tudo" | T001, T002, T010, T011 | sonda `sonda-teto-do-bordo.ps1` (N=1→51%, N=2→55%, N=4→71%, N=6→94% com a gravação rodando) + `max_envios()` | **fechado** (teste 7–7d) |
| 3. "resolver esse gargalo" | T013, T014 | `h264_qsv` nos dois caminhos, com sonda `_qsv_funciona()` | **fechado** (teste 6d) |
| 3.b. a prova antes/depois (CPU **e** SSIM, imagem crua) | T015 | medição da Fase 4 da 062 (`psqsvraw.ps1`): −66% CPU, SSIM 0,9261→0,9078, com a imagem CRUA (rawvideo 1280x720@30) | **fechado** (T015) |
| 4. o encode duplicado | T016 | `_args_fonte_viva` ainda re-codifica | **aberto** (P1) |
| 5. "retornar à versão anterior" | T018 | release v0.67.0 no ar (4 assets) + o banco sobrevive a atualizar | **em curso** |

## 2. Contradições entre artefatos

Não há contradição de conteúdo. Uma divergência de **número**, já resolvida nesta rodada:

- `actions.md:10` (T001) fala de medir o teto "antes de o fps de cada fluxo cair"; a sonda mediu a **CPU**
  por degrau (N=1/2/4/6), que é o que dimensiona a recusa. O `MAX_ENVIOS` nasceu como **4** de uma
  extrapolação de 1 fluxo e foi corrigido para **6** com o número medido de N fluxos simultâneos
  (`ground/ingestao.py` → `max_envios()`).

## 3. Lacunas

Nenhuma lacuna de requisito. As três dúvidas da abertura (D1/D2/D3) foram fechadas em `clarify.md`.

## 4. Veredito da auditoria

Requisitos e ações estão coerentes entre si e com o código no `main`. Ficam **abertos de propósito**
(declarados, não esquecidos): T015 (a prova pareada no bordo com o pacote instalado), T016 (`-c:v copy`),
T018 (a ida-e-volta) e o teste do dono (radar + 2 câmeras). Nenhum deles bloqueia o que já está no `main`.
