# 070 — Roadmap: lado terra plug & play

Decisões fechadas no clarify (2026-12-21): Q1 três caminhos com detecção (porta liberada → encontro temporário + direto → túnel reserva); Q2 diretório na VPS atual por enquanto; Q3 migração explícita para "VPS principal" com relatório.

Princípio de ordem: identidade e cadastro primeiro (sem mudar caminho de rede), resolução depois, caminhos de rede por último e um de cada vez, cada fase com prova antes da seguinte. Nada de produção sem OK de Alexandre por bloco; commit antes de deploy; JEV confere o entregue contra este plano.

## Fase 1 — Lista de terras e migração (cadastro, sem rede nova)
- Entidade terra: nome, tipo (VPS/físico), endereço alcançável opcional, estado (pendente/anunciado/ativo), credencial própria.
- Embarcação e empresa apontam para terra da lista (seleção); texto livre `terra_url` sai da tela.
- Migração: `terra_url` existente vira item da lista; sem endereço vira "VPS principal" explícita; relatório do migrado.
- Tela: pendente visível como pendência, nunca vazio silencioso.
- Gate G1: cadastro atual migrado sem mudar para onde cada embarcação aponta; relatório conferido por Alexandre; testes de seleção/pendente verdes.

## Fase 2 — Identidade no token e conferência dos dois lados
- Chave/token carrega empresa, embarcação e terra esperado (id), independente de endereço; gerar chave com endereço pendente permitido.
- Terra só aceita token de embarcação cadastrada nele; bordo só aceita terra com identidade esperada; recusa explícita e auditada.
- Gate G2: teste negativo — bordo A apontado manualmente ao terra B é recusado dos dois lados e registrado; operação atual (VPS principal) intacta.

## Fase 3 — Diretório de resolução na VPS atual
- Serviço mínimo: anúncio autenticado do terra (endereço alcançável), resolução autenticada pelo token (só o terra daquela embarcação, ou pendente), auditoria de anúncio/resolução/recusa.
- Bordo: resolve antes de conectar, cache do último endereço válido, segue operando sem diretório com cache; sem cache = pendente explícito, gravação local intacta.
- Gate G3: terra físico de bancada anuncia endereço, bordo pendente resolve e conecta sem toque; diretório derrubado com cache não interrompe; token de A não revela terra de B.

## Fase 4 — Caminho direto com porta liberada (preferencial)
- Endereço alcançável cadastrado/anunciado é usado direto, sem VPS no tráfego.
- Saúde mostra caminho em uso por embarcação.
- Gate G4: instalação com porta liberada conecta direto; tela de saúde declara "direto (porta liberada)"; nenhum tráfego de vídeo pela VPS medido.

## Fase 5 — Encontro temporário + hole punching
- Diretório apresenta bordo e terra (endereços observados), os dois discam simultaneamente, conexão direta estabelecida, VPS fora do tráfego.
- Reencontro automático em queda/troca de IP dos dois lados.
- Gate G5: bordo e terra atrás de NATs distintos conectam direto após encontro; troca de IP de um lado reconecta sem toque; banda da VPS só no encontro.

## Fase 6 — Túnel reverso como reserva
- Terra mantém conexão de saída para a VPS quando direto é impossível; bordo chega pelo túnel; detecção automática de impossibilidade do direto antes de cair para o túnel.
- Saúde declara "túnel via VPS" e consumo de banda por embarcação nesse caminho.
- Gate G6: rede fechada simulada (sem hole punching) conecta pelo túnel; ao abrir caminho direto, migra de volta sozinho; relatório de banda por instalação em túnel.

## Fase 7 — Aceite plug & play de bancada
- Fluxo completo: cadastrar empresa/embarcação com terra físico pendente, gerar chave, configurar bordo+terra na bancada, desligar, ligar os dois em redes diferentes sem toque.
- Cenário das três embarcações simultâneas (A pendente, B no ar, C em túnel) sem adoção cruzada.
- Gate G7: aceite de Alexandre no fluxo completo; só então produção/cliente.

## Riscos registrados
- Endereço da VPS gravado nos equipamentos (Q2): trocar de VPS exige reconfigurar ou manter endereço.
- Hole punching não funciona em todo CGNAT: fase 6 é a garantia, não opcional para plug & play em rede desconhecida.
- Banda da VPS no túnel: monitorar por embarcação desde a fase 6.
- Escopo aprovado não se fatia sem palavra do dono; fases são ordem de prova, não autorização de cortar fase.
