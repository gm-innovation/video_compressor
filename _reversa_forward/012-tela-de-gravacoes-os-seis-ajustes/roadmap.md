# Roadmap: 012 — a tela de GRAVAÇÕES: os seis ajustes

> Identificador: `012-tela-de-gravacoes-os-seis-ajustes`
> Data: `2026-12-02`
> Requirements: `_reversa_forward/012-tela-de-gravacoes-os-seis-ajustes/requirements.md`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA

## 1. Resumo da abordagem

Delta no FRONT do terra (`app/`) mais uma rota nova no `ground/api.py`. A tela de Gravações ganha duas abas
acima do player — cada uma com a sua lista —, o player passa a viver dentro de uma **janela**
(`#hd-janela-player`) que leva a fita e os controles para a tela cheia, e o seletor de câmera passa a nomear o
catálogo. Nada muda no bordo (o app de captura está congelado): a rodada é 100% do lado terra.

## 2. Princípios aplicados

| Princípio | Como a feature se relaciona | Status |
|-----------|------------------------------|--------|
| O bordo propõe, o admin decide | Nenhum pedido novo vai do terra para o bordo; o que muda é a tela que LÊ o catálogo | respeita |
| Gravação só até o cliente sair | O item 6 estende a mesma regra à transmissão do HD (cancela o pedido em voo), **sem** apagar o que já veio | respeita |
| Credencial de câmera nunca circula | O seletor mostra o NOME do catálogo; IP e senha continuam só no app de captura | respeita |

## 3. Decisões técnicas

| ID | Decisão | Justificativa | Alternativas descartadas | Confidência |
|----|---------|----------------|--------------------------|-------------|
| D-01 | As câmeras comuns só entram na aba do HD se o **admin as puser no bordo** (`LECSOR_HD_CAMERAS`) | o dono: *"se o admin puser no bordo"* | habilitar todas as câmeras no terra | 🟢 |
| D-02 | A pausa é um BOTÃO NOSSO na barra do player | a barra nativa do navegador some na tela cheia | só a barra nativa | 🟢 |
| D-03 | O trecho é marcado NA FITA (o desenho de NVR) | é o gesto que o dono reconhece | lista de blocos | 🟢 |
| D-04 / RF-09 | A aba "Gravado do HD" lista os trechos tirados do HD; ficam no terra **7 dias ou até o download** | o dono respondeu "Gravadas do HD" | guarda indefinida | 🟢 |
| D-05 | O item 6 é só a **TRANSMISSÃO**: sair da tela cancela o pedido em voo e **não apaga** o trecho | o dono: *"apagar o quê? a questão é a transmissão"* | apagar o trecho ao sair | 🟢 |
| D-06 | A tela cheia é da JANELA (vídeo + fita + controles) | a tela cheia do `<video>` esconde card e avisos | tela cheia do `<video>` | 🟢 |
| D-07 | As abas e as listas ficam ACIMA do player; nada de lista abaixo dele | o dono: *"sem lista abaixo do player! as listas entram nas abas"* | lista fixa abaixo | 🟢 |

## 4. Premissas

| Premissa | Origem (`requirements.md` seção) | Risco se errada |
|----------|----------------------------------|-----------------|
| n/a — as seis dúvidas foram respondidas pelo dono em 02/12/2026 | Respostas do dono | - |

## 5. Delta arquitetural

| Componente | Arquivo de origem no legado | Tipo de mudança | Resumo |
|------------|------------------------------|-----------------|--------|
| Tela de Gravações (front terra) | `app/index.html`, `app/app.js` | regra-alterada | abas, listas dentro das abas, janela do player e controles próprios |
| Rota de pedidos do HD | `ground/api.py` (`/api/hd/*`) | contrato-novo | `POST /api/hd/cancelar` — cancela os pedidos em voo do cliente que saiu da tela |

## 6. Delta no modelo de dados

- Resumo das mudanças: nenhuma tabela nova. Passa a usar `hd_pedidos.estado = 'cancelado'` (valor que a
  tabela já previa) e grava auditoria em `auditoria`.
- Detalhe completo em: n/a.

## 7. Delta de contratos externos

| Contrato | Tipo | Arquivo de detalhe |
|----------|------|--------------------|
| `POST /api/hd/cancelar` | HTTP (JSON) | n/a — três linhas no `ground/api.py`; devolve `{ok, cancelados[]}` |

## 8. Plano de migração

n/a — nada no bordo, nada no banco.

## 9. Riscos e mitigações

| Risco | Impacto | Probabilidade | Mitigação |
|-------|---------|---------------|-----------|
| A janela nova espremer a fita para fora da tela | alto | média | o e2e `e2e-gravacoes-cabe-na-tela.py` mede em dois tamanhos de tela e já pegou o defeito |
| O cancelamento apagar o trecho já entregue | alto | baixa | a prova da 012 mede que o trecho em terra sobrevive ao cancelamento |

## 10. Critério de pronto

- [X] Todas as ações do `actions.md` marcadas `[X]`
- [X] `audit.md` sem CRITICAL nem HIGH
- [X] Regressão inteira verde (`tools/regressao-0130.py`) — **medida em 02/12/2026: TUDO VERDE, 88 provas** (a prova da 012 entrou na lista). Esta caixa esteve marcada `[X]` **antes** de a regressão rodar — defeito corrigido; e antes de fechar ela mediu **7 testes vermelhos** (`e2e-o-player-nao-vaza-de-tela`, `e2e-pagina-unica-de-gravacoes`, `e2e-tela-cheia-e-pausa`, `e2e-janela-ao-sair-da-tela`, `e2e-dashboard-de-verdade-e-card-compacto`, `e2e-tamanho-fixo-dashboards-e-telemetria`, `e2e-imagem-da-grade-nao-corta`), consertados em `2eb41ed`.
- [ ] Re-extração reversa executada (recomendado, não obrigatório)

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-02 | Versão inicial (retroativa, para registrar a rodada no Reversa) | Hermes |
