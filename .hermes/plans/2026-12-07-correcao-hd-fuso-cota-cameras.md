# Plano de correção — o HD do bordo: fuso, cota, câmeras e o gravador desligado

**Rodada:** 0.59.0 (feature 026) · **Data:** 07/12/2026 · **Dono:** Alexandre
**Estado:** aguardando "aprovado" — **nada de código antes disso**

---

## 1. O problema, como o dono formulou (verbatim)

> "tem algo errado, deveria estar gravado no hd, na verdade a hora que ele está fornecendo tem um erro
> de 3h, um deve estar em utc e outro em brt, o bloco selecionado é de minutos atrás, não de horas, e
> mesmo assim, o hd tem capacidade para manter gravações por dias, inclusive estou agora com a tela admin
> aberta e não vejo forma de definir quanto do hd é reservado para as gravações e nem quais câmeras além
> do radar de óleo devem ser gravadas"

> "eu solicitei já há muito tempo essa alteração, o admin pode selecionar as câmeras que serão gravadas
> além do radar de óleo"

---

## 2. Medido (evidência, 07/12/2026)

| # | Achado | Onde foi medido |
|---|--------|-----------------|
| M1 | O bordo nomeia os blocos na hora **LOCAL**; a terra usa **UTC** → 3 h de diferença | `ground/gravacao_continua.py:1290` (`bloco-%Y%m%d-%H%M%S`) × `api.py` (`datetime.now(timezone.utc)`) |
| M2 | O fuso está no próprio retrato do bordo: `gerado_em = 2026-12-07T08:37:18-03:00` (BRT) contra `recebido_em = 2026-12-07T11:37:19+00:00` (UTC da terra) | `saude_bordo.retrato` na VPS |
| M3 | O bloco pedido era de **14 minutos**, não de horas — o dono está certo | catálogo `bloco-20261207-083600` = o minuto corrente |
| M4 | O admin **tem** os campos `hd_disco` e `hd_cota_gb` no código, mas a tela mostra "sem cota escolhida · padrão da instalação" e nota "esta máquina tem um disco só: a gravação fica nele — não há disco para escolher" | `admin/admin.js`, `api.py:1300-1317` |
| M5 | As câmeras que gravam vêm da **instalação** (`LECSOR_HD_CAMERAS`), não do admin; a variável **não existe** na VPS → só o radar | `api.py:1455`, `.env.local` da VPS |
| M6 | A gravação contínua do radar está **DESLIGADA** no app em execução | `D:\logs\gravacao-continua.log` (4×): `DESLIGADA (o admin liga com LECSOR_GRAVACAO_CONTINUA=1)` |
| M7 | A variável que liga **não existe** na configuração do app de captura | `ambiente.json` (só SUPABASE_URL/ANON_KEY/TOKEN_INGESTAO/EMBARCACAO/LADO_TERRA_API) |
| M8 | A pasta `hd` **não existe** no app instalado — e o código só a cria quando a gravação liga | `gravacao_continua.py:227` (`mkdir(parents=True, exist_ok=True)`) |
| M9 | O app em execução é o **INSTALADO**, de **19/11**, e está atrás do repo (04/12): `gravacao_continua.py` 10.365 B × 67.295 B; `api.py` 288.689 B × 479.652 B; faltam `acervo_continuo.py`, `licenca.py`, `segredo_camera.py`, `processos.py` | PID 90788 × clone do repo |
| M10 | O cartão do admin diz "gravação contínua: publicada LIGADA — o bordo: ligada", mas o app loga DESLIGADA | contradição entre o desejo publicado e o que o app lê |
| M11 | `saude_bordo.estado = problema` com `cpu_pct = 100.0`; `estado_bordo` da câmera = `parado`, `gravando = 0` | VPS |
| M12 | A pasta que o dono abriu (`...\ground\gravacoes`) está vazia; o único `.mp4` da máquina são 3 arquivos de teste (`pid20261130-*`) no clone do repo | `ls` das duas árvores |

**Não medido (falta):** de onde vieram os 1620 blocos do catálogo do terra (o resumo do bordo diz 8845),
e por que o bordo respondeu "saiu do anel" para um bloco de 14 minutos.

---

## 3. As frentes de correção

### FRENTE A — O fuso (BRT × UTC)
**A.1 (P0)** O nome do bloco e tudo que o deriva (a fita, o pedido, a janela do anel, o `de` do trecho)
precisa de **um único eixo de tempo**. Decisão a propor ao dono: o **nome** do arquivo continua em hora
local do bordo (é o que um humano reconhece no PC), e **toda** a conversão para UTC acontece na borda
(no `api.py`), num só lugar, com a hora do arquivo **carimbada junto do fuso** (`-03:00`) no catálogo.
**A.2 (P0)** Prova: o pedido de um bloco de "agora" tem de achar o bloco, e o rótulo da tela tem de bater
com o relógio do dono nos dois lados (BRT na tela, UTC no banco).
**A.3 (P1)** O `saude_bordo` passa a guardar `gerado_em` **e** `recebido_em` no mesmo eixo, e a tela do
admin mostra a hora do bordo **com o fuso**.

### FRENTE B — O admin: a cota do HD e as câmeras que gravam
**B.1 (P0)** Pôr o campo da **cota do HD (GB)** no caminho visível do admin (o input `hd_cota_gb` já
existe em `admin/admin.js`; a rota em `api.py:1300-1317` já existe) — e a tela mostrar "sem cota
escolhida · padrão da instalação" de forma acionável, não só informativa.
**B.2 (P0)** **A escolha das câmeras que gravam (além do radar de óleo) passa a ser decisão de tela no
admin** — hoje o backend lê isso da instalação (`LECSOR_HD_CAMERAS`, `api.py:1455`), e é essa a alteração
que o dono já pediu. A escolha vira uma diretriz publicada ("o bordo propõe, o admin decide") e o app de
captura obedece.
**B.3 (P1)** A tela mostra, por câmera escolhida, o estado real de gravação (`gravando = 0/1`) — a única
fonte hoje é `estado_bordo`.
**B.4 (P2)** "Escolher o disco" só aparece quando houver mais de um (hoje a nota já diz que há um só).

### FRENTE C — O gravador ligado e o pacote do bordo
**C.1 (P0)** Fechar o desencontro M6×M10: quem decide ligar a gravação **é a diretriz do admin**, não uma
variável de ambiente ausente — a variável `LECSOR_GRAVACAO_CONTINUA` sai do caminho (ou vira somente
piso de instalação) e o desejo publicado passa a mandar de fato.
**C.2 (P0)** A **pasta `hd`** passa a existir no arranque do app (não só no primeiro bloco), e a tela do
admin mostra o caminho e o espaço livre real do HD — hoje a pasta não existe porque nada nunca gravou.
**C.3 (P0)** **Alinhar o app instalado com o repo:** o que roda é o build de 19/11 (M9), com 34 arquivos
contra 60 e `gravacao_continua.py` 6× menor. Sem isso, corrigir a 026 no repo não muda nada na bancada.
**C.4 (P1)** O `cpu_pct = 100` (M11) entra como alerta com o que fazer, e a gravação precisa sobreviver
com o CPU no teto — é o candidato mais forte para bloco perdido.

### FRENTE D — O anel e o catálogo (só medir)
**D.1 (P1)** Medir o anel de verdade: quantos `bloco-*.mp4` existem, o mais antigo e o mais novo.
**D.2 (P2)** Explicar a diferença 1620 (terra) × 8845 (bordo).

---

## 4. Ordem de execução (o dono testa **antes** de fechar versão)

1. **Frente A (P0)** — o fuso, porque contamina todo o resto.
2. **Frente C.1/C.2/C.3 (P0)** — o gravador ligado e o app alinhado, senão não há o que testar.
3. **Frente B.1/B.2 (P0)** — a cota e as câmeras no admin.
4. **Provas** de cada frente (vermelho antes, verde depois), no repo.
5. **O dono testa na bancada.**
6. **Só então:** bump de versão + release + deploy.

> **Regra desta rodada (ordem do dono):** "só vamos atualizar a versão quando ela for finalizada, você faz
> as alterações, nós nem testamos e você já faz o release, isso está errado". **Nenhum bump, release ou
> deploy antes do teste do dono.**

---

## 5. Arquivos que serão tocados

| Frente | Arquivos |
|--------|----------|
| A | `ground/gravacao_continua.py` (nome do bloco), `ground/api.py` (conversão e catálogo), `app/app.js` (rótulos e fita), `admin/admin.js` (hora do bordo) |
| B | `admin/admin.js` (cota + lista de câmeras por embarcação), `ground/api.py` (rota da cota e da lista, `1455`), `app/app.js` (o bordo obedece) |
| C | `ground/entrada.py`/`gravacao_continua.py` (criar a pasta `hd` no arranque e ler a diretriz), `desktop/construir-instaladores.sh` (pacote alinhado) |
| D | só sondas em `scratch/` |

## 6. Provas que serão escritas (vermelho antes, verde depois)

- `tests/e2e-o-fuso-do-bloco-e-o-do-dono.py` — o bloco de "agora" acha e o rótulo bate nos dois eixos.
- `tests/e2e-a-cota-e-as-cameras-que-gravam-no-admin.py` — o admin escolhe a cota e as câmeras, o bordo obedece.
- `tests/e2e-a-gravacao-ligada-e-a-pasta-hd.py` — a pasta existe no arranque e a diretriz liga a gravação.
- Regressão cheia ao fim (a lista em `tools/regressao-0130.py`, hoje 102 provas).

## 7. Fora de escopo (nesta rodada)

- Miniaturas na fita (B-03) e re-encode de blocos 4:2:2 antigos — inalterado.
- O app de captura continua **congelado** para instalação em campo: o que se corrige aqui é o pacote da
  bancada, para o dono testar.
