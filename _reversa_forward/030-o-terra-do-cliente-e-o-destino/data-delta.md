# Data delta — 030

| Objeto | Hoje | Depois | Motivo |
|---|---|---|---|
| `embarcacoes` | sem endereço | coluna `terra_url` (texto, vazio = terra padrão da instalação) | D1 + D3 |
| `licencas` (a chave) | chave opaca | chave que **carrega** o endereço da embarcação, assinada | D3 |
| `config_aplicada_bordo` | por (embarcação, câmera, chave, máquina) | sem mudança | — |
| Vínculo de administração | não existe | registro do terra do cliente (URL + identificação) para o nosso admin | D4 |
| Estado do terra e do bordo | o bordo já manda `saude_bordo` ao terra | o terra publica o estado dele **e o do bordo** no vínculo | D4 ampliada |
| Atualização do terra | só a nossa VPS, por deploy manual | registro da versão pedida, do pedido e da **autorização do app do cliente** (com trilha) | D4 ampliada |

**Migração:** só adição de coluna e campo no payload da chave; chave antiga continua válida (endereço cai no
padrão da instalação). Nada é apagado.
