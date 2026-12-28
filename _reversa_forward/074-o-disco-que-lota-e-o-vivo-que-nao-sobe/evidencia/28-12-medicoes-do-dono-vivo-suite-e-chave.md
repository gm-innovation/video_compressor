# 074 — medições do dono (28/12/2026, 10:16–10:17): vivo, suíte, chave do host

## 1. O vivo FUNCIONOU depois da limpeza — quem falhou foi o radar
Medição do dono (log do bordo): o desejo chegou ao bordo pela VPS.
- **LIGAR Cam2 às 09:48** e **LIGAR Cam1 às 09:49**, com os IDs reais; **PARAR às 09:52** → o caminho do vivo
  funcionou para as DUAS câmeras depois da limpeza do cadastro da `bancada`.
- **Radar às 09:47: FALHOU** — ligar a câmera estourou **timeout na API local** (`/api/bordo`).
  **Consequência de fase**: a lentidão do `/api/bordo` (Fase 4) **derruba comando de verdade**, não só a tela;
  a Fase 4 sobe de prioridade dentro do P0.

## 2. Chave do host — encerrado, nada mudou na máquina
- A medição anterior (`ssh-keyscan engenharia01`) foi feita na **máquina errada**: `engenharia01` é o notebook, não
  o bordo. Nenhuma entrada do meu `known_hosts` tem a chave do bordo (`ZrHSQRxg…`): `grep -c ZrHSQRxg` = **0**.
- A chave do bordo apresentada é `SHA256:ZrHSQRxg…`, **a mesma que o dono tem guardada** — não mudou.
- A recusa era **do lado do cliente do dono** (`known_hosts` procurado em `/root/.ssh` após troca de ambiente);
  apontado para `/home/hatch/.ssh`, entrou **às 10:16**. Assunto encerrado.

## 3. Suíte — rodada da área alterada, com o vermelho comparado na base
- A suíte inteira roda cada script em sequência e **leva horas** (medido: 3 scripts em ~13 min). Foi adicionado
  a `tests/suite.py` o filtro **`LECSOR_SUITE_APENAS`** (globs), que roda um subconjunto **pelo mesmo runner**
  — o registro diz qual subconjunto rodou.
- Rodada da área alterada (074), pelo runner: `test-090` **passou**, `test-085` **passou**, `test-086` **passou**,
  `test-088` **passou**; `test-083` **falhou**.
- **Comparação com a base `829634e`** (worktree `base-090`), medido agora:

| script | árvore | base 829634e | leitura |
|---|---|---|---|
| test-083-o-pacote-instalado-cura-o-d8.py | rc=1 | rc=1 | **pré-existente / ambiente da suíte** — igual na base |
| test-a-embarcacao-e-o-endereco.py | rc=1 | rc=1 | **pré-existente** — igual na base |
| test-a-verdade-do-no-ar.py | rc=1 | rc=1 | **pré-existente** — igual na base |

- `test-083` falha na suíte e passa sozinho: causa medida = **ambiente da suíte** (o 083 compara o `md5` do
  `api.py` empacotado com o do repositório; o pacote instalado na bancada é o **0.87.3**, e este repo já está
  acima dele) — **não é regressão da 074**, e fica registrado assim.
- Portanto: **nenhuma falha nova** atribuível à Fase 1; as três vermelhas são **iguais na base**.

## 4. Item aberto (separado)
- **Servidor 2** (`10.10.100.63`, terra do dono): `/api/saude` → **http 000** e `:22` → `Connection refused`.
  Serviço do terra físico fora do ar. **Ninguém tocou lá.**
