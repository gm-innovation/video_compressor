# 070 — Lado terra plug & play: lista de terras, endereço pendente e resolução por identidade

Origem: Alexandre, 2026-12-21. "quero enviar o servidor já configurado, plug & play, mas não terei o endereço antes de conectar na rede onde vai ficar... definir em lista o endereço, até mesmo porque podemos futuramente ter mais de uma vps. podemos deixar vazio para preencher depois, o que conecta o bordo com o terra, é o token" e "se eu tiver 3 embarcações novas para instalar, instalo o app na embarcação A e instalo o terra no cliente da embarcação B, o app da embarcação A não pode achar que o terra da embarcação B é dele".

## Problema (estado atual medido)

- Endereço do lado terra é texto livre (`terra_url`) na embarcação, com padrão na empresa; vazio = endereço da instalação onde se cadastra (hoje a VPS). Omissão silenciosa: deixar vazio aponta para a VPS sem o admin perceber.
- A chave de licença carrega o endereço para o PC de captura. Endereço desconhecido no momento do cadastro/envio (servidor físico que só ganha endereço na rede do cliente) não tem representação: ou se preenche errado, ou vazio cai na VPS.
- Não há identidade própria do lado terra nem resolução: o bordo confia no endereço gravado na chave, sem conferir se quem responde é o terra dele; o terra aceita token de embarcação cadastrada nele, mas não há amarra explícita bordo↔terra verificável dos dois lados antes do endereço existir.

## Objetivo

Enviar bordo + servidor terra físico pré-configurados (plug & play): cadastrar embarcação apontando para um terra da lista cujo endereço pode nascer pendente; ao ser instalado, o terra se anuncia, o bordo resolve o endereço pela identidade do token e conecta — sem nunca adotar o terra de outra embarcação e sem vazio significar VPS.

## Requisitos funcionais

- RF-01 🟢 Lista de lados terra cadastrados (entidade própria): nome, tipo (VPS nossa / servidor físico do cliente), endereço (pode nascer pendente), estado (pendente / anunciado / ativo). Suporta mais de uma VPS.
- RF-02 🟢 Embarcação aponta para um terra da lista (seleção, não texto livre). Empresa pode ter terra padrão da lista; embarcação pode sobrescrever.
- RF-03 🟢 Vazio/pendente é estado visível de pendência, nunca padrão silencioso para a VPS. Tela mostra "endereço pendente" onde hoje mostra o campo vazio.
- RF-04 🟢 Token/chave do bordo carrega identidade: empresa, embarcação e qual terra é o dela (id), independente de endereço. Gerar chave com endereço pendente é permitido.
- RF-05 🟢 Cada terra tem identidade/credencial própria, nascida na configuração de bancada, amarrando-o às embarcações dele.
- RF-06 🟢 Diretório de resolução mínimo (na nossa VPS): bordo apresenta token e pergunta onde está o terra dele; diretório responde só o endereço do terra amarrado àquela embarcação, ou "pendente". Diretório não carrega vídeo nem operação.
- RF-07 🟢 Terra físico se anuncia ao ligar na rede do cliente: detecta o próprio endereço alcançável, registra/atualiza no diretório com a credencial dele. Mudança de IP atualiza o registro.
- RF-08 🟢 Conferência dos dois lados: terra só aceita token de embarcação cadastrada nele; bordo só aceita terra cuja identidade confere com a que a chave dele espera. Apontar manualmente para o terra de outra embarcação resulta em recusa explícita, nunca adoção.
- RF-09 🟢 Bordo guarda o último endereço válido em cache e segue operando se o diretório estiver fora do ar; resolução nova só troca o endereço após conferência de identidade.
- RF-10 🟡 Migração do cadastro atual: `terra_url` existente vira item da lista; embarcações sem endereço viram pendentes explícitas, sem mudar para onde apontam hoje sem decisão do dono.
- RF-11 🟢 Caminho direto com porta liberada pelo cliente (Alexandre, 2026-12-21): cliente com servidor próprio pode abrir uma porta no terra; nesse modo o endereço é cadastrado/anunciado como alcançável e bordo↔terra falam direto, sem passar pela nossa VPS nem pelo túnel. É o caminho preferencial quando existe — quem tem servidor próprio normalmente libera a porta.
- RF-12 🟢 Ordem de preferência de caminho, automática e registrada: (1) direto com porta liberada/endereço alcançável; (2) direto por encontro temporário na VPS + hole punching dos dois lados, VPS fora do tráfego depois do encontro; (3) túnel reverso via VPS como reserva quando o direto é impossível. A tela de saúde mostra qual caminho cada embarcação está usando.
- RF-13 🟢 Um mesmo servidor terra (físico ou VPS) atende várias empresas, embarcações, radares e câmeras: o terra da lista é compartilhável, cada embarcação aponta para ele com token próprio, e o isolamento entre empresas/embarcações é pela identidade (RF-04/RF-08), não por servidor separado. Capacidade (banda/disco/CPU) é limite operacional a monitorar, não limite do desenho.

## Requisitos não funcionais

- RNF-01 🟢 Segurança: anúncio e resolução autenticados; token de uma embarcação não revela endereço nem existência do terra de outra. HTTPS no diretório e no anúncio.
- RNF-02 🟢 Auditoria: anúncio, resolução, recusa por identidade e troca de endereço registrados (defesa, padrão 067).
- RNF-03 🟡 Operação offline: bordo grava continuamente sem terra/diretório, como hoje; pendência de endereço não bloqueia gravação local.

## Fora de escopo

- Trocar o transporte de vídeo/repasse bordo→terra.
- Alta disponibilidade do diretório além de cache no bordo.
- Provisionamento automático de VPS nova (lista suporta, criação é manual).

## Dúvidas

- Q1 FECHADA (2026-12-21): três caminhos com detecção — porta liberada pelo cliente, encontro temporário na VPS + hole punching, túnel reverso como reserva (RF-11/RF-12).
- Q2 FECHADA (2026-12-21, decisão de Alexandre): diretório na VPS atual por enquanto, sem domínio próprio nesta fase. Risco registrado: endereço da VPS gravado nos equipamentos; trocar de VPS no futuro exige reconfigurar ou manter o endereço.
- Q3 FECHADA (2026-12-21, decisão de Alexandre): migração aponta explicitamente para "VPS principal", preservando comportamento, com relatório do migrado para conferência.

## Aceite (rascunho)

- Cadastrar embarcação com terra físico de endereço pendente, gerar chave, instalar bordo: bordo mostra pendente, grava local, não conecta em nenhum terra.
- Ligar o terra físico em outra rede: ele se anuncia, bordo resolve e conecta sem toque manual.
- Três embarcações simultâneas: bordo A nunca adota terra B/C, mesmo com B no ar e A pendente; tentativa manual de apontar A para B é recusada e registrada.
- Trocar IP do terra: bordo acompanha pela resolução, sem nova chave.
- Diretório fora do ar com endereço em cache: operação segue; sem cache e sem diretório: pendente explícito, gravação local intacta.
