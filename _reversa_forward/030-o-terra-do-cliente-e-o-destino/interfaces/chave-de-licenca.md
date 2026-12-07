# Interface — chave de licença (o contrato que muda)

## Antes
Chave opaca, gerada no admin (`admin/admin.js:3454-3456`), digitada no PC de captura e verificada no lado terra.

## Depois (D3)
A chave passa a **carregar o endereço do terra** daquela embarcação e continua sendo o que o bordo digita.

- **Entrada:** o endereço é configurado na embarcação (admin); a chave é gerada a partir dela.
- **Saída:** um token que o bordo lê **sem rede** e usa como destino (`LECSOR_LADO_TERRA_API` deixa de ser a fonte).
- **Erros:** chave sem endereço (gerada antes da 030) → cai no endereço padrão da instalação, sem falhar.
- **Compatibilidade:** chave antiga continua válida; o formato novo precisa ser reconhecido pelos dois lados.
- **Segurança:** a chave é assinada (não pode ser editada no bordo à mão) e o token de ingestão continua sendo
  segredo do servidor (nunca no repositório).
