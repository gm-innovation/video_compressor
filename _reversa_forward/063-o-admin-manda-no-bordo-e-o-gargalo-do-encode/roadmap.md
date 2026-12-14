# 063 — Roadmap

## O que a medição provou e o que cada item exige

| # | Item (o que o dono viu / pediu) | Prova (`arquivo:linha` / medição) | Onde muda |
|---|---|---|---|
| 1 | "garantir que o que o admin definir será aplicado no bordo, **tanto fps**..." | `CHAVES_DE_CONFIG` (`ground/api.py:1365-1366`) **não tem `fps` nem `resolucao`**; o gravador lê `LECSOR_HD_FPS`/`LECSOR_HD_RESOLUCAO` do **ambiente** (`ground/gravacao_continua.py` → `perfil()`, padrão 30/1280x720) e o vivo lê o `fps` do **pedido** (`ground/api.py:6025`) | **Fase 2** — `api.py` + `gravacao_continua.py` + `ingestao.py` + a tela do admin |
| 2 | "se colocarmos mais duas câmeras gravando e transmitindo... **vai travar tudo**" | o encode é **software** (`-c:v libx264` em `gravacao_continua.py:1488` e `ingestao.py:189`); o bordo é um **Celeron N5095** e já mediu **CPU 100%** com 3 envios + gravação | **Fase 3** (teto de carga) + **Fase 4** (`qsv`) |
| 3 | "precisamos **resolver esse gargalo**" | `h264_qsv` **funciona** neste bordo (ffmpeg 9.0.2, hwaccel `qsv`, Intel UHD Graphics) e, com **imagem CRUA** capturada da câmera (10 s de `rawvideo` 1280x720@30), cortou **−66% de CPU** (6,61 s → 2,22 s) | **Fase 4** |
| 4 | a mesma câmera paga o encode **duas vezes** | o vivo lê o relé do gravador (`ingestao.py`, `_args_fonte_viva`) e **re-codifica**; o `copiar` só existe no caminho de arquivo (`ingestao.py:201,226`) | **Fase 4** (P1) |
| 5 | "caso haja algum problema, precisamos poder **retornar à versão anterior**" | a release **`v0.67.0`** está publicada com os 4 arquivos (`LECSOR-0.67.0-x64.exe` = 172.030.379 B) e o banco do bordo **"sobrevive a atualizar o aplicativo"** (`INSTALAR-PC-DE-CAPTURA.md:71`) | **Fase 5** — a ida-e-volta |

## Fases

### Fase 1 — Medir o teto do bordo (a verdade antes de mudar)
- **P0** — Quantos `ffmpeg` de 1280x720@30 o N5095 aguenta em `libx264` e em `h264_qsv` antes de o fps de
  cada fluxo cair (o número que dimensiona o teto de carga).
- **P0** — O custo da combinação real do produto: 1 gravador + N envios, medindo `cpu_pct` por combinação.
- **P1** — A qualidade do `qsv` no mesmo **tamanho** (não só no mesmo alvo): ele gastou 45% mais bytes para o
  mesmo SSIM, então falta o ajuste do bitrate para comparar no mesmo arquivo.
- **P2** — Registrar os números no fim deste roadmap.

### Fase 2 — O admin manda em `fps` e `resolucao` (a chave que falta)
- **P0** — Somar `fps` e `resolucao` a `CHAVES_DE_CONFIG` (`api.py:1365`), **por câmera**, com a faixa do
  produto validada na borda (fps 1–30; 640x480/1280x720/1920x1080), igual ao que o `teto_s` já faz.
- **P0** — `aplicar_config_local` (`api.py:1823`) grava no cadastro da câmera **desta máquina** e devolve a
  prova — nunca um "ok" sem efeito.
- **P0** — `gravacao_continua.perfil()` passa a ler o **cadastro do admin**; a variável de ambiente vira só o
  padrão de fábrica.
- **P1** — O envio ao vivo (`api.py:6025`): `fps`/`resolucao` vindos do que o admin publicou, não do "30" fixo.
- **P1** — A tela do admin: o campo de fps e o de resolução por câmera, com "aplicado em <máquina> em <data>"
  (o mesmo padrão do `config_aplicada_bordo`).
- **P2** — O teste no padrão da suíte: publicar → aplicar → a prova no `config_aplicada_bordo`.

### Fase 3 — O orçamento de carga (recusar em vez de travar)
- **P0** — Um **teto de streams simultâneos** por bordo, nascido da medição da Fase 1: acima dele o bordo
  **recusa** o envio novo com o motivo, em vez de derrubar os que já estão no ar.
- **P0** — Prioridade explícita: a **gravação (HD)** não é sacrificada por um envio ao vivo extra.
- **P1** — Avisar no admin (o canal dos avisos que falam, `057`).
- **P2** — A fila/vaga: o envio excedente espera a vaga em vez de nascer morto.

### Fase 4 — O encode por hardware (`h264_qsv`) e o fim do encode duplicado
- **P0** — `h264_qsv` nos **dois** caminhos (`gravacao_continua.py:1488`, `ingestao.py:189`), com **fallback
  automático** para o `libx264` e o motivo registrado.
- **P0** — A prova: CPU **e** qualidade (SSIM) no mesmo cenário, antes e depois, com a imagem CRUA.
- **P1** — O `-c:v copy` no vivo quando o perfil pedido é o mesmo que o gravador já publica no relé (o fim do
  encode duplicado).
- **P2** — Registrar o ganho no fim deste roadmap.

### Fase 5 — O fecho
- **P0** — A suíte da 063 verde **e** a suíte da 062 sem regressão.
- **P0** — A **ida-e-volta** (a emenda do dono): instalar o novo → conferir → **voltar para o 0.67.0** →
  conferir que o bordo volta a gravar e a transmitir.
- **P1** — O `audit` → `sync` e a release (bump + nota), com a instalação no bordo.
- **P2** — O teste do dono: **radar + 2 câmeras gravando E transmitindo, sem travar.**

## Regressão aberta (não é desta rodada)

`tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` já falhava no HEAD (registrado na 062).
