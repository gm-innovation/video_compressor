# Plano D13 — fechar o aceite na máquina real (instalação migrada)

Base medida: `evidencia/d13-medicao-na-maquina-real-23-12.md` (2026-12-23, v0.87.2, Servidor 2 + diretório VPS).
Regra: **Reversa primeiro**; vermelho reproduzindo **instalação migrada real** (não cadastro novo inventado) antes de
qualquer código; release só depois de validado, **aceite na tela do Servidor 2**, **sem deploy na VPS**.

## F1 — Prova vermelha de instalação MIGRADA  (P0)

**Por que**: a prova verde de hoje (`tests/test-086`) cria um cadastro NOVO (`Notebook` / `Bancada testes 2` do zero).
A instalação real é migrada: o banco nasceu sem `embarcacoes.uid`, sem `equipamentos`, sem
`saude_bordo.embarcacao_uid/equipamento_uid`, e ganhou tudo na migração de boot. É esse caminho que não está provado.

**O que muda**: `tests/test-087-...py` passa a montar a base **pela ordem real** — (1) schema antigo (`embarcacoes.id`,
`saude_bordo` sem uid); (2) cadastro real `Notebook` / `Bancada testes 2` + licença `7UBN` + token; (3) **entregas
gravadas pelo bordo** ANTES da migração; (4) boot da versão nova (migração); (5) o front tem de mostrar o bordo.

**Vermelho**: rodando contra a base atual (`066b3a8`) a migração deixa o histórico em `nunca_visto` (a entrega antiga
não casa depois do uid gerado). **Verde**: depois da correção, o mesmo roteiro mostra bordo conectado com último sinal.

**Onde**: `ground/api.py` (bloco D12/RN-28, `_garantir_identidade_estavel`, `_uid_no_banco`, `_tem_saude`),
`tests/test-087-*.py`.

**Pronto quando**: vermelho e verde no MESMO arquivo, com a base migrada do zero pelo teste (A/B na base antiga), e
`test-086`/`test-085` seguem verdes.

## F2 — Empresa e escopo: ler onde o dado existe  (P0)

**Por que**: o front lê `/api/frota-resumo` no **lado terra** (`ground/front_do_terra.py:264`) e o navegador em
`10.10.100.63` não manda a prova local → `401` → `empresa=''` ("não medida"), enquanto `embarcacao='Notebook'`
(que tem fallback local, `:270`) aparece.

**O que muda**: a leitura do escopo desta instalação passa a ser feita **localmente** quando a embarcação existe no
cadastro local (e a prova local `X-LECSOR-Terra-Local` passa a ser enviada também quando quem pede é a própria tela
servida por esta instalação, não só loopback).

**Onde**: `ground/api.py:9552-9580` (`_buscar_do_lado_terra`: lista de rotas próprias + cabeçalho de prova),
`ground/front_do_terra.py:264-271` (identidade).

**Pronto quando**: na tela do Servidor 2 a empresa aparece **quando o diretório a conhece**, e quando não conhece a
tela diz *qual* leitura falhou — nunca "não medida" por efeito de `401`.

## F3 — Anel local no papel terra: CPU/disco medidos  (P1)

**Por que**: o anel (`saude/historico-da-saude.jsonl`) só é escrito pelo agente do **bordo**
(`ground/agente_de_ordens.py:1114`) → no papel terra fica vazio → "disco não medido".

**O que muda**: o papel terra passa a registrar o próprio ponto de saúde no anel (mesma função
`saude_do_bordo.registrar_historico`, no ritmo que o agente do bordo usa).

**Onde**: `ground/api.py` (boot/serviço de saúde do terra), `ground/saude_do_bordo.py`.

**Pronto quando**: `GET /api/bordo/serie` numa instalação terra devolve pontos e a tela mostra CPU/disco medidos —
e continua devolvendo `pontos: []` (sem inventar curva) se a medição falhar.

## F4 — Fuso local em todo carimbo do front  (P0)

**Por que**: `_quando` (`ground/front_do_terra.py:54-63`) imprime o ISO com offset em UTC → anúncio "três horas à
frente" (diretório: `19:14:04+00:00`; relógio local: `16:14`).

**O que muda**: todo carimbo de hora do front converte ao fuso da máquina (`astimezone()`), e o rótulo do bloco diz
o fuso usado. Nada de adivinhar: sem data, continua `''`.

**Onde**: `ground/front_do_terra.py` (`_quando`, `_ha_quanto`, `agora`).

**Pronto quando**: prova compara o texto da tela com o horário local da máquina (não com UTC) e com o instante
gravado pelo diretório; `test-085`/`test-086` seguem verdes.

## F5 — A tela diz POR QUE não há bordo + aceite na tela do Servidor 2  (P1 correção · P0 aceite)

**Por que**: "BORDO NUNCA VISTO" é o MESMO texto para "nenhuma entrega chegou" e "chegou e o casamento falhou". Na
máquina real a verdade é a primeira (diretório: 0 linhas para `Bancada testes 2`; único fluxo vivo é
`bancada`/`DESKTOP-78DSH57`/`0.74.0`).

**O que muda**: o bloco do bordo passa a mostrar a **causa medida** — nenhuma entrega recebida (última recusa, se
houver, com motivo) / entrega recebida para outro vaso / casamento por uid falhou — a partir do que o terra já tem
(`recusas`, `/api/saude.anuncio.faltando`, contagem local).

**Onde**: `ground/front_do_terra.py` (bloco bordo) e o dado que `_dados_do_terra` já monta (`ground/api.py:9529`).

**Pronto quando**: com o cadastro real do Servidor 2 a tela nomeia a causa; e o **aceite final é na tela do Servidor 2**
(bordo pareado aparecendo com estado, último sinal e versão; empresa e disco medidos; horário no fuso local) —
release só depois, **sem deploy na VPS**.

## Mapa de prova (resumo)

| fase | arquivo de prova | vermelho | verde |
|---|---|---|---|
| F1 | `tests/test-087-*.py` | base migrada (schema antigo → boot novo) em `nunca_visto` | bordo conectado após a migração |
| F2 | `tests/test-087-*.py` (bloco identidade) | `empresa` vazia com o dado disponível | empresa medida quando o diretório conhece |
| F3 | `tests/test-087-*.py` (bloco saude) | anel vazio → disco `null` | pontos no anel e disco medido |
| F4 | `tests/test-087-*.py` (bloco hora) | texto igual ao UTC do diretório | texto no fuso local |
| F5 | `tests/test-087-*.py` (bloco causa) | `nunca_visto` sem causa | causa nomeada |

## Fora de escopo

Deploy na VPS; republicar `v0.85.0`; assinatura de código (D11, decisão do dono pendente); qualquer edição em
`desktop/`, `entrada/`, `portal/`.
