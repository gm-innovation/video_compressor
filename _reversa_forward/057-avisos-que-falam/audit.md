# 057 — avisos que falam (e não piscam) — auditoria

Escala: 🟢 CONFIRMED (medido por execução) · 🟡 INFERRED · 🔴 GAP.

## 🟢 CONFIRMED

- **A grade usa o estado do bordo.** `cameras[]` do nível 3 traz `estado`/`motivo`; a prova HTTP lê
  `parado`/`erro`/`sem_entrada` e `ativo=false` por câmera. A prova visual mostra "Parada" e "Desativada"
  em tom **neutro** e só "Erro"/"Sem entrada" como **Crítico** — nenhuma câmera sai Crítico por não estar
  ao vivo. Medido por `tests/test-avisos-que-falam-057.py` (16/16) e `scratch/prova-visual-057.py`.
- **O cartão de causa diz QUAL.** A prova visual lê `"1 alerta · CPU 80%"` no cartão de equipamento e
  `"0 — nada a corrigir"` nos outros dois; a unidade (`%`) sobe no alerta.
- **O alerta não pisca.** Com o retrato mais novo em CPU 20 (ok) e um de 2 min atrás em CPU 80 (atenção), o
  alerta do CPU **continua** (`valor == 80`, `estado == "atencao"`) e o estado da embarcação é
  `"atencao"` — enquanto o **KPI numérico é o do retrato mais novo** (20). Medido por HTTP.
- **Sem regressão.** `tests/test-monitoramento-por-nivel-056.py` e `tests/test-monitoramento-da-frota-055.py`
  seguem verdes; `node --check`/`py_compile` OK; a tela não cuspiu erro de console.

## 🟡 INFERRED

- O `disco_pct` sai **um por volume**; a janela casa por `nome#índice` (a ordem dos discos no retrato é
  estável). Trocada a ordem dos volumes entre retratos, um volume poderia trocar de posição — inferido,
  não há caso dedicado.
- A fundição da janela vale para o **painel** (`_saude_resumida`); a página `saude_de`/`/api/saude-do-bordo`
  segue com o retrato único. Inferido do uso (o pedido é do painel).

## 🔴 GAP (declarado, NÃO escondido)

- **A tela não mostra o vídeo ao vivo** na grade do nível 3 (só o catálogo) — melhoria nomeada da 050.
- **O alerta ainda não sai da tela** (e-mail/WhatsApp) — D2 da 055: "por enquanto alerta na tela".
- **A telemetria de reinício do bordo continua sem subir ao terra** (056) — a auto-correção do recorte mede
  a queda de envio.

## Restrições respeitadas

- Sem release/bump (VERSION segue 0.66.0).
- Nenhum IP/senha de câmera no lado terra.
