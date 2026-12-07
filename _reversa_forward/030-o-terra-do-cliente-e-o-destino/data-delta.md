# Data delta — 030

| Objeto | Hoje | Depois | Motivo |
|---|---|---|---|
| `embarcacoes` | sem endereço | coluna `terra_url` (texto, vazio = terra padrão da instalação) | D1 + D3 |
| `licencas` (a chave) | chave opaca | chave que **carrega** o endereço da embarcação, assinada | D3 |
| `config_aplicada_bordo` | por (embarcação, câmera, chave, máquina) | sem mudança | — |
| Vínculo de administração | não existe | registro do terra do cliente (URL + identificação) para o nosso admin | D4 |

**Migração:** só adição de coluna e campo no payload da chave; chave antiga continua válida (endereço cai no
padrão da instalação). Nada é apagado.
