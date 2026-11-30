# Lacunas (doc_level = completo)

- **Analytics (Fase 5)** nao coberto por unit (`analytics/*.py` → n/a). 🟡
- **Aplicativo Electron** (`desktop/`) sem unit dedicada. 🟡
- **`radar_drq.py`** mapeado em `hd/` mas nao detalhado linha a linha. 🟡
- **Rotas HTTP**: contrato OpenAPI reconstruido por grep, nao exaustivo (`openapi/pipeline.yaml`). 🟡
- **Radar por HDMI real** e **Starlink Maritime real** nao medidos (`docs/smoke.md:50,58`). 🔴
- **`tools/publicar-releases.py`** cobre releases; processo de deploy na VPS nao documentado aqui. 🔴
