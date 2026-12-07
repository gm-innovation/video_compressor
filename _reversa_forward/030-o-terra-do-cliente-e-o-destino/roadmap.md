# Roadmap — 030 o terra do cliente e o destino

> Delta sobre o legado. Nada aqui redesenha a arquitetura: o que já existe (`ground/`, `admin/`, `app/`, `db/`,
> `fronts/`, o `mediamtx` e o serviço do sistema) vira **o pacote** que se instala no cliente.

## 1. Resumo da abordagem

Três peças, na ordem de dependência: **(a)** o **instalável do terra** (Linux e Windows — D2) com serviço que sobe
sozinho, carregando o que o repositório já manda para dentro do pacote (`desktop/package.json:57-113`); **(b)** o
**endereço do terra na embarcação** (D1) e a **chave de licença levando o endereço** (D3); **(c)** o **vínculo de
administração** (D4), para a nossa operação continuar entrando no terra do cliente.

## 2. Princípios aplicados

- **O bordo não abre porta** (`docs/instalacao-transmissao-a-pedido.md:39-41`): o endereço **não pode** ser
  publicado pelo terra (o bordo tem de saber o destino ANTES do primeiro contato) → por isso ele viaja na chave. 🟢
- **Credencial só em arquivo de ambiente do serviço** (`docs/instalacao-transmissao-a-pedido.md:88-94`): o
  instalador nunca pede senha em formulário e nunca grava segredo no repositório. 🟢
- **A instalação que existe não muda de comportamento**: a nossa VPS vira "mais um terra". 🟢

## 3. Decisões técnicas

| # | Decisão | Confidência |
|---|---|---|
| D-a | O pacote reusa a lista que o instalador atual já embute (`ground/`, `admin/`, `app/`, `db/`, `fronts/`, `tools/mediamtx`, `tools/python`). | 🟢 |
| D-b | Serviço: `systemd` no Linux (mesmo desenho do `pipeline-api` medido) e Serviço do Windows no Windows; um só conjunto de arquivos de configuração. | 🟡 |
| D-c | O `mediamtx` vai **dentro** do pacote e é subido pelo serviço (na VPS de hoje ele roda em Docker — medido; o pacote não depende disso). | 🟡 |
| D-d | A chave de licença passa a ser um **token assinado que carrega o endereço do terra** daquela embarcação; o bordo lê sem rede. | 🟢 |
| D-e | O vínculo de administração (D4): o terra do cliente **publica o vínculo no nosso** (o nosso admin guarda a URL dele e o acesso é redirecionado), sem que o nosso VPS precise alcançar a rede do cliente. | 🟡 |
| D-g | **Estado (D4 ampliada):** pelo mesmo vínculo o terra publica **o estado dele e o do bordo** (o bordo continua só enviando); a nossa operação vê os dois sem abrir porta na rede do cliente. | 🟡 |
| D-h | **Atualização do terra (D4 ampliada):** nós **enviamos** a atualização; o **app do cliente autoriza** antes de instalar — sem autorização, não instala e o terra segue como está. | 🟢 |
| D-f | TLS: como não há proxy na VPS de hoje (medido), o instalador pergunta o domínio e sobe com HTTPS (proxy embutido) — ou aceita HTTP declarando o risco. | 🟡 |

## 4. Delta arquitetural

Nenhum componente novo no caminho do vídeo: o delta é **de empacotamento** (o que hoje é deploy manual nosso passa a
instalador) e **de provisionamento** (o endereço sai da instalação do bordo e passa a vir da chave).

## 5. Delta de dados

Ver `data-delta.md`: um campo na embarcação (`terra_url`) e o conteúdo da chave de licença.

## 6. Delta de contratos

Ver `interfaces/chave-de-licenca.md`: a chave deixa de ser opaca e passa a carregar o endereço (com assinatura).

## 7. Plano de migração

1. Campo novo na embarcação + geração da chave com endereço (compatível: chave antiga sem endereço continua válida
   e o endereço cai no padrão da instalação).
2. O instalador do terra entra em cena sem tocar na VPS de hoje.
3. Nenhuma migração destrutiva: o `db/` só ganha coluna.

## 8. Riscos

- **O vínculo de administração é a peça mais frágil** (D-e): depende de o terra do cliente poder alcançar o nosso.
- **Empacotar o `mediamtx`** para Windows e Linux tem de sair do Docker (medido na VPS) — risco de diferença de comportamento.
- **A nossa VPS não pode ser ponto único** para o cliente: se ele cai, o cliente dele tem de continuar (RF-07).
- **A atualização do terra é um caminho de escrita na máquina do cliente**: se a autorização do app do cliente falhar, o estado é o de antes (nada pela metade) e a tentativa fica registrada na trilha.
- **"Sempre saber se está tudo funcionando"** sem a nossa VPS no caminho exige o terra publicar o estado e o nosso lado aceitar isso como último-sinal-conhecido (a mesma regra do bordo).

## 9. Dependências e ordem de execução

`instalável` (Fases 3/4) depende da decisão de serviço por sistema (D-b/D-c); `chave com endereço` (Fase 2) não
depende do instalável e pode andar em paralelo; o `vínculo de administração` (D-e) só faz sentido com o instalável pronto.

## 10. Critério de pronto

- [ ] Máquina limpa (Linux **e** Windows) → `/app`, `/admin` e o SRT no ar; reiniciar a máquina traz tudo.
- [ ] Bordo apontado por chave entrega no terra do cliente; o admin daquele terra o vê.
- [ ] A nossa administração acessa o terra **e o bordo** e vê o estado dos dois (D4 ampliada).
- [ ] Nós enviamos uma atualização ao terra e ela **só instala após o app do cliente autorizar** (D4 ampliada).
- [ ] A prova roda com a nossa VPS fora do caminho.
- [ ] Regressão do repo sem vermelho novo e a prova nova dentro do harness.
