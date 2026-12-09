# Plano — 037: o nome da câmera no seletor e a agulha da fita (medida)

- **Status:** aprovado por ordem direta do dono (09/12/2026: *"trabalhe nisso agora"*) — as duas lacunas que a 036 declarou fora de escopo.
- **Rodada:** 0.66.0 · **feature-dir:** `_reversa_forward/037-o-nome-da-camera-e-a-agulha`
- **Onde dói:** cliente em `/app/`, tela **Gravações**.

## Fase 1 (P0) — o nome da câmera no seletor

| # | Ação | P | Onde |
|---|------|---|------|
| 1.1 | O seletor lê o NOME do catálogo: `resumo.camera_rotulo`, depois `NOMES_DE_TIPO`, depois o tipo | **P0** | `app/app.js` — `nomeDoCatalogo()` + `preencherSeletorDeCamera` |
| 1.2 | O VALOR da opção continua o TIPO (o filtro do cliente não muda) | **P0** | `app/app.js` — `o.value = k` |
| 1.3 | A tela nunca mostra `cam-device-pnp-…` | **P0** | (a prova) |

## Fase 2 (P0) — a agulha da fita, MEDIDA

| # | Ação | P | Onde |
|---|------|---|------|
| 2.1 | B1 — a agulha do usuário (clique sem bytes) não volta ao bloco do vídeo: mede o desvio em 4 s | **P0** | prova, bloco B1 |
| 2.2 | B2 — a agulha do filme acompanha o vídeo: mede o avanço | **P0** | prova, bloco B2 |
| 2.3 | A medida vai ao `audit.md` (`MEDICAO DA AGULHA: {…}`) | **P0** | `audit.md` |

## Fase 3 (P1) — a prova na régua

| # | Ação | P | Onde |
|---|------|---|------|
| 3.1 | A prova entra na regressão | **P1** | `tools/regressao-0130.py` |
| 3.2 | Vermelho no código de antes (0.65.0) → verde com o fix | **P1** | `scratch/037-{verde,vermelho,verde2}.txt` |
| 3.3 | Deploy da tela na VPS + release 0.66.0 | **P1** | VPS `/opt/pipeline/app/app/`, `publicar-releases.sh` |

## Critério de pronto
Rótulo do seletor = `USB Video (1)` (não `cam-device-pnp-…`) · agulha medida nos dois regimes · prova vermelha/verde nos dois códigos · sem erro de JS · publicada na 0.66.0.
