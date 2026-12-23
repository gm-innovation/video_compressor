# D15 — o token de ingestão segue a EMBARCAÇÃO (não o arquivo que veio no pacote)

Pedido (dono, 23/12/2026): *"o bordo gera a medida e entrega, mas o terra recusa HTTP 401 por token … investigue
por arquivo:linha o token de ingestão nas instalações migradas … e por que o terra recusa o bordo da mesma licença
7UBN. Correção pelo Reversa com prova vermelha de instalação migrada com token antigo, verde com entrega aceita e
front BORDO CONECTADO. Aceite só na tela do Servidor 2"*.

Medido: o terra do Servidor 2 **aceita** o token que veio dentro do pacote (embarcação `bancada`, sha256
`7ae22f61d4bf…` → 200) e **recusa** o token do diretório da licença (`Bancada testes 2`, sha256 `c9a7df194f72…` →
401) — os dois lados com a mesma licença 7UBN. A régua é o env desta máquina (`api.py:5463-5469`) e nada
reconcilia (boot só provisiona token vazio `api.py:787-806`; arquivo só preenche chave vazia
`ferramentas.py:145`; 401 só cura o endereço `agente_de_ordens.py:1168`).

Fases: F1 token descasado é descartado e retomado pela chave (P0) · F2 401 retoma o token e re-entrega (P0) ·
F3 pacote sem token de bordo + portão no build (P0) · F4 tela nomeia a embarcação do token (P1) · F5 prova
vermelha/verde `test-089` (P0). Aceite na tela do Servidor 2; release só depois; **sem deploy na VPS**.

Plano completo: `_reversa_forward/073-instalador-do-terra-windows/plano-token-segue-a-embarcacao.md`.
Evidência: `_reversa_forward/073-instalador-do-terra-windows/evidencia/d15-token-de-ingestao-nas-instalacoes-migradas-23-12.md`.
