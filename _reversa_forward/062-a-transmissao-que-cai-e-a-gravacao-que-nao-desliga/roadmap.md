# 062 — Roadmap

## O que a medição provou e o que cada defeito exige

| # | Defeito (o que o dono viu) | Prova | Onde muda |
|---|---|---|---|
| 1 | "informando que **não tem ninguém assistindo**" — o motivo genérico escondia a causa | `ground/api.py:898` (antes) e o caso 4 do `tests/test-062-*.py` **vermelho** | **FEITO:** `ground/api.py` (`_desejo_das_cameras`) — o motivo passa a nomear a última sessão encerrada |
| 2 | "se sair da tela > 60 s desliga **e** se bater o tempo também para" (D1) | casos 1–3 do `tests/test-062-*.py` — **já verdes** | nada a mudar: a regra já dispara e já nomeia qual das duas foi (provado) |
| 3 | "**para de transmitir**" / "continua gravando" — a câmera do gravador e o envio disputam o `dshow` | **MEDIDO no terra (14/12):** a escolha do admin FOI publicada (`config_bordo.hd_cameras` v5 = **só o radar**) e o bordo **APLICOU** (`config_aplicada_bordo.hd_cameras` v12 = **só o radar**, na máquina `HAVOX`) → o desmarque da Cam1 **não é** o que falha: o bordo já não devia gravar a Cam1. O que sobra é a **medição do bordo** (`resumo.gravando` do catálogo ainda via a Cam1) com o PC a **100 % de CPU**. O código do relé está certo (`gravacao_continua.py:224-248` + `ingestao.py:1230-1247`) | **Fase 4** — só falta a medição NO PC de captura: quem segura o `USB Video (1)` de cada câmera (gravador × envio × ffmpeg órfão) após o desmarque |
| 4 | o painel do admin escreve "no ar" com a tela preta | `admin/admin.js:4584-4590` (escrevia o aviso **antes** de qualquer quadro) | **FEITO:** `admin/admin.js` — o aviso só vira "no ar" no evento `playing` do vídeo; antes diz "conectando…" |

## Fases

- **Fase 1 — Medição.** FEITO o que o terra mede (o ciclo da sessão, o `motivo` real de cada encerramento,
  o `segundos_max = 900`). FALTA a medição no PC de captura (quem segura o `dshow` de cada câmera).
- **Fase 2 — Testes.** FEITO: `tests/test-062-a-transmissao-que-cai-e-a-gravacao-que-nao-desliga.py`
  (4 casos; o 1–3 já verdes, o 4 era o defeito).
- **Fase 3 — Núcleo.** FEITO: item 1 (o motivo real) e item 4 (o painel só diz "no ar" depois do 1º quadro).
- **Fase 4 — Integração.** MEDIÇÃO FEITA no PC de captura (`DESKTOP-78DSH57`, via Tailscale, 14/12). O que
  ficou provado e o que sobrou:
  - **Só existe UM dono de dispositivo na máquina:** o **gravador** (`ffmpeg` PID 11112) segura o **Radar**
    (`vid_345f`), publica no `tee` (bloco + relé `srt://127.0.0.1:8890 ... gravador-cam-...345f`); há ainda
    1 `mediamtx.exe` e 1 leitor do relé (`-rtsp_transport tcp -i rtsp://127.0.0.1...`). **Nenhum `ffmpeg`
    para a Cam1 (`...37f`) nem a Cam2 (`...253`).**
  - **O hardware está são:** as duas câmeras "USB Video" (`37f` + `253`) **abrem e transmitem juntas** — medido
    com um único `ffmpeg` lendo as duas entradas (2× 1920×1080@30). O teste com as **três** juntas falha só no
    `345f` — porque o **gravador** o está segurando (não é defeito de placa).
  - **O envio da Cam1 sobe limpo quando a máquina está ociosa:** `POST /api/ingestao/ao-vivo` da `37f`
    devolveu **201** (id 593) e, repetido logo após um `parar` (1,2 s depois), **201 de novo** (id 595) — o
    `"em uso"` **não reproduz** ocioso; ele é **contenção sob carga** (o mesmo PC que fechou a Fase 1 a
    **`cpu_pct=100`** com 3 envios + gravação). Fica para a Fase 4 a regra: **religar com espera/retry pela
    soltura do `dshow`** (o `_camera_em_uso` já enxerga o processo morto, mas o Windows ainda não soltou o
    handle UVC).
  - **DEFEITO NOVO (achado nesta Fase 4):** `ground/qualidade.py:260-270` (`_quem_segura`) devolve **qualquer**
    envio vivo como "quem segura a fonte", sem casar o `fonte`/dispositivo — por isso o `api.log` do bordo
    acusou `a fonte do fluxo "...37f" esta em uso por "Cam2"` quando a Cam2 usa o `253`. O recado da medição
    de qualidade sai **errado**; a checagem tem de casar o dispositivo (como `_camera_em_uso`,
    `ingestao.py:1413`).
  - O `config.json` do HD no bordo está **vazio** (nenhuma câmera do admin gravada) → `cameras_de_gravacao()`
    cai no padrão (o Radar). É o que mantém o relé protegendo só o Radar.
- **Fase 5 — Polimento.** ABERTO: os textos, a prova visual e o fecho do Reversa (`audit` → `sync`), **sem
  bump/release** até o teste do dono.

## Regressão encontrada (não é desta rodada)

`tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` **já falhava no HEAD** (conferido com
`git stash` da mudança): `"mas uma CAMERA COMUM e' RECUSADA (403) — o limite e' de tipo, nao de papel"`.
Vermelho anterior à 062; fica registrado para virar rodada própria.
