# Análise de código — Compressor de Vídeo (pipeline bordo→terra)

> Gerado pelo Archaeologist (Reversa) em 2026-11-30. Granularidade: feature (`config.toml [specs]`).
> Fonte: leitura direta do legado. Confiança 🟢 CONFIRMADO | 🟡 INFERIDO | 🔴 LACUNA.

O produto é um pipeline de vídeo de embarcações: o **bordo** (PC de captura) comprime as câmeras e publica
em SRT; o **terra** (VPS/cliente) recebe, publica WebRTC/HLS e serve as telas de admin e cliente. O bordo
**nunca abre porta** — ele é quem pergunta ao terra (`ground/agente_de_ordens.py:1`, `README.md:176`). 🟢

## 1. Superfície de código

| Área | Arquivo | Papel | Conf. |
|---|---|---|---|
| API/banco (terra) | `ground/api.py` (7.209 linhas) | servidor HTTP único: banco, sessão, permissão, vídeo, licença, saude, ordens | 🟢 |
| Captura/ingestão | `ground/ingestao.py` (1.555 l.) | liga/desliga câmera, ffmpeg, anúncio do cadastro | 🟢 |
| Repasse ao terra | `ground/repasse.py` | `runOnReady` do mediamtx repassa o fluxo já comprimido (`-c copy`) | 🟢 |
| Gravação contínua (HD do radar) | `ground/gravacao_continua.py` (940 l.) | ffmpeg próprio gravando blocos de 60 s, retenção em anel | 🟢 |
| Gravação em terra | `ground/gravacao.py` | grava o que já chegou pela rede (`-c copy`) | 🟢 |
| Agente de ordens (bordo) | `ground/agente_de_ordens.py` (847 l.) | obedece ordem e configuração publicada por terra | 🟢 |
| Trecho de 1 minuto (prova) | `ground/trecho.py` | baixa 1 min do que chega, calcula o atestado (bate/não bate) | 🟢 |
| Licença | `ground/licenca.py` | formato da chave, vínculo no bordo, fala com o terra | 🟢 |
| Ferramentas/ambiente | `ground/ferramentas.py` | ffmpeg/ffprobe/banco, `ambiente.json`, "é esta máquina?" | 🟢 |
| Produção (cards) | `ground/producao.py` | tempo real e histórico minuto-a-minuto, link SRT | 🟢 |
| Etapas (bancada) | `ground/etapas.py` | mede compressão/envio/descompressão | 🟢 |
| Entrada teórica | `ground/entrada.py` | banda bruta equivalente (W×H×fps×bpp/8) | 🟢 |
| Saúde do bordo | `ground/saude_do_bordo.py` | retrato de CPU/memória/disco/rede/dispositivos | 🟢 |
| Radar .drq | `ground/radar_drq.py` | converte radial u16 em PPI/cru (PPI/30fps) | 🟢 |
| Envio p/ VPS (bancada) | `ground/enviar_para_vps.py` | supervisor de webcam → SRT | 🟢 |
| Agente de bordo (bancada) | `board/agent.py` | codifica N câmeras + watchdog + telemetria | 🟢 |
| Analytics | `analytics/agente.py`, `detector.py`, `rastreador.py` | detecção ONNX YOLOv10n + contagem/zona | 🟢 |
| Aplicativo Windows (LEGADO) | `desktop/main.js`, `desktop/servidor.js` | Electron; substituído por bordo autônomo (board/ + bordo/) | 🟢 |
| Publicação de releases | `tools/publicar-releases.py` (803 l.) | publica instaladores no GitHub | 🟢 |
| Smoke | `tools/smoke/*.py` | jornadas J1–J10 com medida real | 🟢 |

## 2. Fluxo de controle (macro)

1. Boot do terra: `ground/api.py:inicializar()` (`api.py:2510`) aplica `db/schema*.sql`, migra papel
   (`db/migracao-tecnico.sql`, `db/migracao-observador.sql`) e sobe threads (`vigiar_transmissoes`,
   `_gravador_em_loop`, `api.py:2471`/`:2481`). 🟢
2. Boot do bordo: o agente `board/agent.py` sobe `ground/api.py` local + mediamtx; o app
   varre os dispositivos e publica o cadastro (`ground/repasse.py:237 publicar_cadastro`). 🟢
3. Cliente pede transmissão em `/app` → terra enfileira ordem (`api.py:659 enfileirar_ordem`,
   tabela `ordens_do_bordo` em `db/schema-transmissao.sql:38`). 🟢
4. Bordo pergunta e obedece (`ground/agente_de_ordens.py:162 atender` → `/api/cameras/ligar`). 🟢
5. Vídeo comprimido sobe por SRT; terra publica WebRTC/HLS/RTSP (`README.md:9`). 🟢

## 3. Algoritmos e regras não-triviais

- **Banda bruta equivalente**: `W×H×fps×bits-por-pixel/8`; 4:2:0 8 bits = 12 bpp
  (`ground/entrada.py:14-30`). 🟢
- **Chave de licença**: alfabeto Crockford sem `I`/`O` (34 símbolos), 4×4, 34^16 ≈ 2^81
  (`ground/licenca.py:35-38`); pegada = sha256 curto (`licenca.py:77`). 🟢
- **Identidade de processo**: par `(pid, pid_criado_em)`, nunca o pid sozinho
  (`db/schema-ingestao.sql:18-20`, `ground/gravacao_continua.py:248-256`). 🟢
- **Retenção em anel do HD**: apaga o bloco mais antigo quando o volume enche e não para
  (`ground/gravacao_continua.py:1`). 🟢
- **Atestado do trecho**: número calculado (bytes×8/segundos) ao lado do declarado, com veredito
  `bate: sim|nao` e tolerância ±15 % (`ground/trecho.py:1`, `trecho.py:33`). 🟢
- **Radar .drq**: 1.024 amostras u16 por radial; PPI desenha a última radial de cada direção
  (`ground/radar_drq.py:1-17`). 🟢

## 4. Estruturas de dados

Ver `data-dictionary.md` (25 tabelas SQLite em `db/` + 2 migrações Supabase). 🟢

## 5. Metadados e configuração

Variáveis de ambiente com prefixo `LECSOR_*` (`LECSOR_BANCO`, `LECSOR_FFMPEG`, `LECSOR_DESTINO_SRT`,
`LECSOR_TOKEN_INGESTAO`, `LECSOR_EMBARCACAO`, `LECSOR_HD_DIR`, `LECSOR_GRAVACAO_CONTINUA`,
`LECSOR_TETO_DO_BORDO`, `LECSOR_PORTA_API`, `LECSOR_SEM_AMBIENTE`) — centralizadas em
`ground/ferramentas.py:20-22` e `ground/licenca.py:39`. 🟢
