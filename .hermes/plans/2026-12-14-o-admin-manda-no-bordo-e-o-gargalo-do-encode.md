# 063 — O admin manda no bordo (fps, bitrate, tempo, câmeras) e o gargalo do encode

Status: **APONTADOR do Reversa** — o artefato canônico é
`_reversa_forward/063-o-admin-manda-no-bordo-e-o-gargalo-do-encode/requirements.md`
(estágio atual: `requirements`). Este arquivo é a versão de trabalho do gate do dono; a 062 foi pausada em
`paused-features` (publicada na v0.68.0, aberta só no teste do dono). **Nada de código antes do `CONTINUAR`.**

## O pedido (dono, 14/12/2026, verbatim)

- *"precisamos garantir que o que o admin definir será aplicado no bordo, tanto fps, quanto bitrate, tempo de transmissão, qual câmera precisa gravar, etc..."*
- *"hoje testamos apenas com o radar de óleo e uma câmera gravando, se colocarmos mais duas câmeras gravando e transmitindo junto com o radar de óleo, provavelmente vai travar tudo, precisamos resolver esse gargalo"*

## A regra de ouro (o que o produto já é)

O terra **não** abre conexão para o bordo: o bordo **olha**. O caminho é sempre o mesmo, e é ele que tem
de valer para toda chave:

1. o admin publica no terra → `config_bordo` (com `versao`);
2. o bordo **olha** (`ground/agente_de_ordens.py` → `aplicar_config`, `:655`) e **aplica** localmente
   (`POST /api/config/aplicar` → `ground/api.py` → `aplicar_config_local`, `:1823`);
3. o bordo **conta o resultado** ao terra (`guardar_config_aplicada` → `config_aplicada_bordo`, `:1945`).

**Nada que o admin publica pode ficar sem aplicação nem sem prova.**

## O que JÁ é do admin (medido)

| Chave | Lista | Onde aplica |
|---|---|---|
| `alvo_kbps` (bitrate) | `api.py:1365` | `aplicar_config_local` → `_alvo_do_cadastro()` → `perfil()` do gravador |
| `teto_s` (tempo de transmissão) | idem | `api.py:766` (`teto_do_adm`) — o teto da sessão da câmera |
| `hd_cameras` (quais câmeras gravam) | idem | `aplicar_hd_cameras` (`:1793`) → `cameras_de_gravacao()` |
| `gravacao_continua`, `transmitir`, `rotulo`, `varrer`, `hd_disco`, `hd_cota_gb` | idem | idem |

`CHAVES_DE_CONFIG` = `("alvo_kbps", "teto_s", "gravacao_continua", "transmitir", "rotulo", "varrer", "hd_disco", "hd_cota_gb", "hd_cameras")` — `ground/api.py:1365`.

## O buraco (medido)

**`fps` e `resolucao` NÃO estão em `CHAVES_DE_CONFIG`.** Hoje:

- o **gravador** lê `LECSOR_HD_FPS` / `LECSOR_HD_RESOLUCAO` do **ambiente** (`ground/gravacao_continua.py`,
  `perfil()` — padrão **30** / **1280x720**), e o bitrate do cadastro do admin;
- o **envio ao vivo** lê `fps`/`resolucao` do **pedido** (`ground/api.py:6025`, `:6080`, `:6104` — default 30/1920x1080).

Ou seja: **a tela do admin não tem onde escolher fps nem resolução** — e é exatamente o que o dono pediu
("tanto fps, quanto bitrate, tempo de transmissão, qual câmera precisa gravar, etc...").

## O gargalo (medido)

- Bordo = **Intel Celeron N5095** (4c/4t, PassMark CPU Mark **4.000**, single **1.491**), 7,8 GB RAM.
- O encode é **software**: `-c:v libx264` em `ground/gravacao_continua.py:1488` (gravador) e
  `ground/ingestao.py:189` (`ajuste_encode`, envio ao vivo).
- CPU medida no bordo: **100%** com 3 envios + gravação; **49–76%** com 1 `ffmpeg` + 2 `python` de pé.
- Cenário de hoje: 1 gravador (radar de óleo) + 1 envio. Cenário pedido: radar + **2 câmeras gravando e
  transmitindo** — 4+ `ffmpeg` no mesmo N5095.

## Fases

### Fase 1 — Medir o teto do bordo (a verdade antes de mudar)
- **P0** — Medir, no próprio bordo, quantos `ffmpeg` de **1920x1080@30** ele aguenta antes de estourar
  (CPU, fps caindo, deriva de relógio), e repetir em **1280x720@30** e **640x480@15**.
- **P0** — Medir o custo de cada peça separada: 1 gravador (`libx264 veryfast`) + N envios; anotar
  `cpu_pct` e o fps real de cada fluxo por combinação.
- **P1** — Medir **`h264_qsv`** (QuickSync do UHD Graphics) no mesmo cenário: CPU e qualidade
  (SSIM/bitrate) contra o `libx264`.
- **P2** — Gravar os números no `roadmap.md` da 063 (é o que fecha a Fase 1).

### Fase 2 — O admin manda em fps e resolução (a chave que falta)
- **P0** — Somar `fps` e `resolucao` a `CHAVES_DE_CONFIG` (`api.py:1365`), por câmera, com a faixa do
  produto validada na borda (como o `teto_s` já faz).
- **P0** — `aplicar_config_local`: aplicar de verdade (gravar no cadastro da câmera desta máquina) e
  devolver a prova — sem "ok" sem efeito.
- **P0** — O gravador: `perfil()` passa a ler o **cadastro do admin**; a variável de ambiente vira só o
  padrão de fábrica, nunca a fonte.
- **P1** — O envio ao vivo: `fps`/`resolucao` vindos do que o admin publicou, não de um "30" fixo.
- **P1** — A tela do admin: o campo de fps e o de resolução por câmera, mostrando "aplicado em <máquina>
  em <data>" (o mesmo padrão do `config_aplicada_bordo`).
- **P2** — Teste no padrão da suíte (`test-062-*`): publicar → aplicar → a prova na `config_aplicada_bordo`.

### Fase 3 — O orçamento de carga (recusar em vez de travar)
- **P0** — Um **teto de carga** por bordo (nº de streams simultâneos) nascido da medição da Fase 1:
  acima dele o bordo **recusa** o envio novo com o motivo, em vez de derrubar os que já estão no ar.
- **P0** — Prioridade explícita: a **gravação (HD)** não pode ser sacrificada por um envio ao vivo extra.
- **P1** — Avisar no admin (o canal dos "avisos que falam").
- **P2** — Fila/vaga: o envio excedente espera a vaga em vez de nascer morto.

### Fase 4 — O encode por hardware (`h264_qsv`) — o ganho real de CPU
- **P0** — Trocar a cadeia de encode para `h264_qsv` (com o upload de superfície) nos **dois** caminhos,
  com **fallback** para `libx264` quando o QSV não estiver disponível.
- **P0** — Prova de qualidade: SSIM/bitrate do QSV contra o `libx264` no mesmo cenário medido.
- **P1** — No caminho QSV, `-preset`/`-tune` do x264 saem (não se aplicam).
- **P2** — Registrar o ganho de CPU no roadmap.

### Fase 5 — O fecho (o que a 062 deixou aberto)
- **P0** — Suíte da 063 verde (publicar → aplicar → provar) + a suíte da 062 sem regressão.
- **P0** — Rodada Reversa: `audit` → `sync`.
- **P1** — Release (bump + nota) e a instalação no bordo (`DESKTOP-78DSH57`).
- **P2** — O teste do dono: **radar + 2 câmeras gravando E transmitindo, sem travar.**

## Reversão (dono, 14/12/2026: *"caso haja algum problema, precisamos poder retornar à versão anterior"*)

O caminho de volta tem de existir **antes** de a mudança entrar. Medido:

1. **A versão anterior está publicada E no disco:** a release **`v0.67.0`** está no ar com os 4 arquivos
   (`LECSOR-0.67.0-x64.exe` = **172.030.379 B**) e o instalador ainda está em `desktop/dist/unico/`.
   Voltar = instalar o `.exe` anterior **por cima**.
2. **Os dados do bordo sobrevivem:** o manual do próprio produto (`INSTALAR-PC-DE-CAPTURA.md:71`) diz que
   o banco `pipeline.db` **"sobrevive a atualizar o aplicativo"**, e (`:128`) que **"Desinstalar não limpa
   essa pasta"**.
3. **O encoder tem de ser trocável SEM reinstalar:** o `libx264` fica como **fallback** — a troca para o
   QSV é um caminho **novo**, não um substituto — então, se o QSV falhar em campo, o bordo volta sozinho
   ao software sem depender de uma release nova.
4. **A prova de ida-e-volta é entrega (P0), não enfeite:** instalar o novo → verificar → **voltar para o
   0.67.0** → conferir que o bordo volta a gravar e a transmitir; só então a 063 fecha.

## Regressão aberta (não é desta rodada)

`tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` já falhava no HEAD (registrado na 062) —
`"mas uma CAMERA COMUM e' RECUSADA (403) — o limite e' de tipo, nao de papel"`.
