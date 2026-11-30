# Code/Spec Matrix

| Arquivo do legado | Unit correspondente | Cobertura |
|---|---|---|
| `ground/repasse.py` | `repasse/` | 🟢 |
| `ground/ingestao.py` | `envios/` | 🟢 |
| `ground/etapas.py` | `envios/` | 🟢 |
| `ground/enviar_para_vps.py` | `envios/` | 🟢 |
| `ground/entrada.py` | `envios/`, `medicoes-hd/` | 🟢 |
| `ground/gravacao.py` | `gravacoes/` | 🟢 |
| `ground/gravacao_continua.py` | `hd/` | 🟢 |
| `ground/trecho.py` | `trechos/` | 🟢 |
| `ground/agente_de_ordens.py` | `ordens/` | 🟢 |
| `ground/licenca.py` | `ordens/`, `repasse/` (transversal: `adrs/0002`) | 🟡 |
| `ground/ferramentas.py` | `ffmpeg/`, `python/` | 🟢 |
| `ground/producao.py` | `medicoes-hd/` | 🟢 |
| `ground/saude_do_bordo.py` | `medicoes-hd/` | 🟢 |
| `ground/radar_drq.py` | `hd/` | 🟡 |
| `ground/api.py` | `ordens/`, `gravacoes/`, `hd/`, `trechos/`, `medicoes-hd/` | 🟢 |
| `ground/gerar-relatorio-cenario2.py` | `relatorio-cenario2/` | 🟡 |
| `board/agent.py` | `envios/` | 🟡 |
| `analytics/agente.py`, `detector.py`, `rastreador.py` | n/a (Fase 5, fora do plano de features) | n/a |
| `desktop/main.js`, `servidor.js` | n/a (aplicativo Windows) | n/a |
| `tools/publicar-releases.py` | `smoke/` (deploy/releases) | 🟡 |
| `tools/smoke/*` | `smoke/` | 🟢 |
| `tools/ffmpeg/*` | `ffmpeg/` | 🟢 |
| `tools/mediamtx/*` | `mediamtx/` | 🟢 |
| `tools/python/*` | `python/` | 🟢 |
| `db/schema*.sql`, `db/migracao-*.sql` | transversal (`data-dictionary.md`, `erd-complete.md`) | 🟢 |
| `supabase/migrations/*` | transversal (`medicoes-hd/`) | 🟢 |
| `tests/*` | `smoke/` | 🟡 |

Arquivos com `n/a` sao candidatos a analise adicional (Fase 5 analytics, aplicativo Electron). 🟡
