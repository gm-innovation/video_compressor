# Perguntas para validacao humana (🔴)

Responder e reprocessar. Formato: pergunta → resposta.

1. **Fase 5 (analytics)**: `analytics/` (detector ONNX, rastreador) faz parte do escopo documentado
   ou e prototipo? Fonte: `analytics/agente.py:1`, `code-spec-matrix.md` (n/a). 🔴
2. **`relatorio-cenario2`**: o gerador tem uso recorrente ou foi artefato de uma rodada?
   Fonte: `ground/gerar-relatorio-cenario2.py`. 🔴
3. **Aplicativo Electron** (`desktop/main.js`, `servidor.js`): entra como unit propria na proxima
   rodada? Fonte: `desktop/main.js:1`. 🔴
4. **Radar fisico**: o quadro real por HDMI foi provado em campo? `docs/smoke.md:58-61` diz que nao. 🔴
