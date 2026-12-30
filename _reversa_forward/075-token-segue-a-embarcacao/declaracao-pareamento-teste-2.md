# Declaração de pareamento para o TESTE 2 (correção do dono, 30/12 09:12–09:14)

**Medido em 30/12/2026, antes de qualquer troca de chave.** Nenhuma chave foi trocada.

## 1. Bordo do notebook (Engenharia01, `10.10.100.58`) — o que se conseguiu medir

- No diretório (central), a **última saúde publicada por `Engenharia01`**: **22/12/2026 16:57**,
  `versao_app = 0.85.0`, `embarcacao_id = bancada`, `embarcacao_uid = bancada`, **equipamento vazio**,
  estado `atencao` (tabela `saude_bordo`, 572 linhas, 3 versões vistas: vazio, 0.75.0, 0.85.0).
- Licença do notebook: `lic-be16a59b23eb`, embarcação **`Bancada testes 2`** (nome cadastrado **Notebook**),
  chave `…7UBN`, `maquinas_max = 1`, **último uso 29/12/2026 20:41** — nada medido depois disso.
- Na tabela `equipamentos` **não existe** linha do notebook; todas as linhas são `DESKTOP-78DSH57`
  (embarcação `bancada`, de 0.90.0 a 0.95.0, último sinal 29/12 18:53).
- **Não foi possível ler o notebook em rede:** `10.10.100.58:8765` fechado, `:22` fechado, `:3389` fechado;
  apenas `:445` (SMB) aberto, sem credencial. Logo **não sei** — e declaro como não medido — qual chave o
  bordo do notebook carrega agora e qual versão está rodando ali (0.85.0 era a de 22/12).

## 2. Terra do Servidor 2 (`10.10.100.25:8765`) — medido agora

- `GET /api/saude` 200: `versao = 0.100.0`, `banco = …\AppData\Roaming\LECSOR-Terra\pipeline.db`,
  `anuncio.de_pe = true`, `anuncio.embarcacao = bancada`, `anuncio.sou_o_lado_terra = true`,
  `anuncio.lado_terra = http://187.127.60.250:8085`.
- `GET /api/licenca` 200: chave `R8B2-78NM-C11Z-VR9U` (`…VR9U`), `embarcacao_id = bancada`,
  `terra_id_da_chave = vps-principal`, `maquina = DESKTOP-83326N1-50f06fba`, `endereco = http://10.10.100.25:8765`.
- `GET /api/bordo` 200: `entrega_saude.medido = false` (nenhuma entrega de bordo recebida),
  `varredura.vistos = 0`, `agente.no_ar = false`, `app.versao_app = 0.100.0`.
- Conclusão medida: **o terra do Servidor 2 carrega a chave da BANCADA (`…VR9U`)**, não a do notebook —
  é por isso que ele espera o `DESKTOP-78DSH57`.

## 3. Cadastro do diretório (central, `/opt/pipeline/app/db/pipeline.db`)

- `licencas`: `…VR9U` → embarcação `bancada`; `…7UBN` → embarcação `Bancada testes 2` (nome **Notebook**).
- `terras`: **`vps-principal`** (`tipo vps`, `endereco = http://10.10.100.25:8765`, anunciado 30/12 12:08) e
  **`servidor-2`** (`tipo fisico`, mesmo endereço, anunciado 29/12 18:53) — **divergência medida**: a linha
  `vps-principal` anuncia o endereço do Servidor 2.
- `vinculos_terra`: **vazio**.
- `embarcacoes`: `bancada` (uid `bancada`) e `Bancada testes 2` (uid `Bancada testes 2`, nome Notebook).

## 4. Pareamento que fecha o TESTE 2 sem quebrar o TESTE 1 (derivado do cadastro; NÃO executado)

| teste | bordo | embarcação / chave | terra |
|---|---|---|---|
| 1 | bancada de testes (PC de bordo) | `bancada` / `…VR9U` | VPS (central) |
| 2 | notebook Engenharia01 | `Bancada testes 2` (Notebook) / `…7UBN` | Servidor 2 (`10.10.100.25:8765`) |

O teste 2 exige o terra do Servidor 2 com a chave `…7UBN` (embarcação `Bancada testes 2`); o teste 1 segue com
`…VR9U` na VPS. Como cada máquina carrega **uma** chave (`maquinas_max = 1`), a troca no Servidor 2 desfaz o
pareamento do teste 1 **naquela máquina**. **Troca de chave pendente de aprovação do dono — não executada.**

## 5. Defeito do cabeçalho — medido em código (arquivo:linha)

- Terra **estampa** a versão: `ground/front_do_terra.py:410-414` (o `<header class="topo">`) e `:439`
  `S('versao').textContent = 'v' + sa.versao`; `:534` `linha('Versão instalada', …)`.
- Bordo **não estampa**: `bordo/index.html:211` (o `div#dash-topo`) é montado por
  `pintarDashboardDoBordo()` (`:958-1000`) e **não escreve versão**; a versão só aparece no cartão de
  diagnóstico (`:659`, `['App deste PC', 'v' + d.app.versao_app]`).
- Instalação por cima no notebook (executável trocado ou app antigo segurando): **não medido** — sem acesso à máquina.
