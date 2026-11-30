# Melhorias e Correções — Compressor de Vídeo (pipeline bordo→terra)

> Projeto: `lecsor-pipeline-video` (repo `gm-innovation/video_compressor`) · versão `0.33.0` (`VERSION:1`)
> · HEAD `7caaecb`, branch `main` · gerado a partir do Discovery do Reversa v1.3.6 (`_reversa_sdd/`).
> Times aplicados: **Code Quality** (`reversa-refactor`/`reversa-quality`) e **Bug** (`reversa-debugger`),
> com leitura de `gaps.md`, `code-analysis.md`, `architecture.md`, `domain.md`, `permissions.md`,
> `state-machines.md`, `data-dictionary.md` e do código do legado.
> Confiança: 🟢 CONFIRMADO (arquivo/linha) · 🟡 INFERIDO · 🔴 LACUNA.
> Este documento **não altera o código do projeto** — é só diagnóstico (reversa-audit: leitor estrito).

---

## 1. Resumo

- **Base avaliada:** servidor HTTP único `ground/api.py` (7.209 linhas, 81 despachos `rota ==`),
  17.102 linhas de `.py` em `ground/`, 132 entradas em `tests/`, app Electron (`desktop/`) e o pacote
  de mídia (`tools/ffmpeg`, `tools/mediamtx`, `tools/python`). 🟢
- **Postura de segurança madura:** CORS por allowlist (`api.py:3168-3183`), token do bordo com
  `hmac.compare_digest` (`api.py:3214-3220`), senha PBKDF2-SHA256 200k iterações (`api.py:259-264`),
  sessão `secrets.token_urlsafe(32)` (`api.py:268`), RBAC por papel (`api.py:435-508`). 🟢
- **Principais dívidas:** monólito de API (arquitetura), tratamento de erro genérico em massa
  (289 `except ...:` em `ground/`) e `print()` como log (118 ocorrências), ausência de `requirements.txt`
  para o app principal e de CI. 🟢
- **Defeitos de risco:** segredo de ingestão em claro no diretório de trabalho (`.env`, não versionado),
  IP público fixo embutido nas origens CORS (`api.py:87`) e referência de build a pasta inexistente
  (`desktop/package.json:33`). 🟡/🟢
- **Lacunas que travam correção:** radar por HDMI real, Starlink real e deploy da VPS — vêm de
  `gaps.md` e `docs/smoke.md` (ver §4). 🔴
- **Totais:** 18 melhorias (P0 4 · P1 8 · P2 6) e 8 correções (P0 1 · P1 4 · P2 3); 7 lacunas. 🟢

---

## 2. MELHORIAS (em fases, com prioridade P0/P1/P2)

### Fase 1 — Fundação: segurança e configuração (curto prazo)

**P0**
- **M-F1-01 · [segurança/licença]** Externalizar o IP público embutido nas origens CORS para a variável
  `LECSOR_CORS_ORIGENS` (já lida em `api.py:91-95`), eliminando o valor de um único deploy no código.
  Evidência: `api.py:87-88`. 🟢
- **M-F1-02 · [dados/configuração]** Adotar injeção de segredos por ambiente do processo (o app Electron já
  usa `amb()` em `desktop/servidor.js`), tirando o token de ingestão de arquivo em disco.
  Evidência: `.env` na raiz (não versionado, `git ls-files` não o lista); `.gitignore:1`. 🟢

**P1**
- **M-F1-03 · [segurança/licença]** Manter `auto.key`/`auto.crt` fora da árvore de trabalho (já ignorados
  por `.gitignore:32-33`, mas presentes em disco). Evidência: `auto.key:1` (`BEGIN EC PRIVATE KEY`). 🟢
- **M-F1-04 · [dados/configuração]** Criar `requirements.txt` (ou `pyproject`) pinado para o app principal;
  hoje só existe `analytics/requirements.txt:1-3` (numpy/onnxruntime/av). Evidência: `find` só achou o do
  analytics. 🟢

**P2**
- **M-F1-05 · [documentação]** Registrar política de rotação do `LECSOR_TOKEN_INGESTAO` e do par TLS,
  hoje ausente (o README trata o token só como variável de uso). 🟡

### Fase 2 — Arquitetura e manutenibilidade (médio prazo)

**P0**
- **M-F2-01 · [arquitetura]** Quebrar `ground/api.py` em módulos por domínio (rotas/HTTP, acesso a banco,
  sessão/permissão, vídeo), reduzindo o arquivo de 7.209 linhas e os 81 `rota ==` de um único despacho.
  Evidência: `api.py:1`; `api.py:3539+` (despacho `do_GET`); `architecture.md:24`. 🟢

**P1**
- **M-F2-02 · [código/refatoração]** Reduzir `except Exception` genéricos (289 linhas `except ...:` em
  `ground/*.py`) a exceções específicas quando a recuperação for conhecida. Evidência: `api.py:179,305,329`;
  `agente_de_ordens.py:71,108,288`. 🟢
- **M-F2-03 · [código/refatoração]** Trocar `print(...)` por `logging` com níveis (118 `print(` em
  `ground/*.py`). Evidência: `api.py:3434`. 🟢

**P2**
- **M-F2-04 · [código/refatoração]** Isolar o SQL com nomes de tabela/coluna interpolados
  (`renomear_identificador`) atrás de uma allowlist explícita. Evidência: `api.py:210-222`, `api.py:187,215`. 🟡

### Fase 3 — Dados, operação e configuração

**P1**
- **M-F3-01 · [dados/configuração]** Versionar as migrações SQLite (`db/schema*.sql`, `db/migracao-*.sql`)
  com uma tabela de versão aplicada — hoje a ordem é implícita no boot (`api.py:2510 inicializar()`).
  Evidência: `db/` (9 `.sql`), `code-analysis.md:37`. 🟡
- **M-F3-02 · [arquitetura]** Separar módulos de bancada (`ground/etapas.py`, `ground/enviar_para_vps.py`)
  do caminho de produção. Evidência: `architecture.md:25`; `code-spec-matrix.md:7-8`. 🟢

**P2**
- **M-F3-03 · [dados/configuração]** Mover artefatos de evidência versionados (`ground/EVIDENCIA-*.md`,
  `bench/saida/`) para fora da árvore principal. Evidência: `architecture.md:26`. 🟢

### Fase 4 — Testes, smoke e documentação

**P0**
- **M-F4-01 · [testes/smoke]** Medir o radar por HDMI real e o link Starlink Maritime real — hoje o smoke
  só prova a cadeia, não o quadro nem a latência de campo. Evidência: `gaps.md:7`; `docs/smoke.md:50,58-61`. 🔴

**P1**
- **M-F4-02 · [testes/smoke]** Migrar de `unittest` para um runner com cobertura e limiar (gate) — a suíte
  já tem 132 entradas em `tests/`. Evidência: `inventory.md:45` (framework `unittest`); `tests/` (132). 🟢
- **M-F4-03 · [testes/smoke]** Adicionar integração contínua (não há `.github/` nem config de lint). Evidência:
  ausência de `.github`, `pyproject`, `pytest.ini`, `ruff`/`mypy` (busca em `ls`). 🟢

**P2**
- **M-F4-04 · [documentação]** Fragmentar o `README.md` (37.912 bytes) e documentar o passo a passo de
  deploy da VPS. Evidência: `wc -c README.md` = 37.912; `gaps.md:8`. 🟢/🔴

---

## 3. CORREÇÕES (defeitos, em fases, com prioridade P0/P1/P2)

Formato por item: **severidade · evidência `arquivo:linha` · impacto · correção proposta**.

### Fase 1 — Correções críticas

**P0**
- **C-F1-01 · [segurança/licença] 🟡** Segredo de ingestão em claro no diretório de trabalho.
  - Evidência: `.env` (raiz) contém `LECSOR_TOKEN_INGESTAO=…`; `git ls-files` **não** o rastreia (fora do
    versionamento), mas o arquivo existe em disco ao lado do código.
  - Impacto: cópia de backup/imagem da máquina vaza um token que autoriza escrita no lado terra
    (`api.py:3214-3220`).
  - Correção: rotacionar o token e injetá-lo por variável de ambiente do processo (não por arquivo no
    diretório do projeto).

**P1**
- **C-F1-02 · [dados/configuração] 🟢** IP público fixo embutido nas origens CORS.
  - Evidência: `api.py:87-88` (`ORIGENS_CAPTURA_PADRAO = ("http://187.127.60.250:8085", …)`).
  - Impacto: amarra o produto a um único endereço de lado terra; em outro deploy a ponte Admin↔captura
    fica sem cabeçalho CORS e o navegador bloqueia (`api.py:3175-3183`).
  - Correção: remover o IP do código e usar `LECSOR_CORS_ORIGENS` (`api.py:91-95`).

**P2**
- **C-F1-03 · [código] 🟡** Configuração de build referencia pasta inexistente.
  - Evidência: `desktop/package.json:33` lista `"janelas/**"` em `build.files`, mas `desktop/janelas`
    não existe (`ls desktop/janelas` → *No such file or directory*).
  - Impacto: o empacotamento ignora a entrada silenciosamente; risco de janela não embarcada em release
    futura.
  - Correção: remover a entrada ou criar a pasta antes do `electron-builder`.
- **C-F1-04 · [segurança/licença] 🟢** Chave privada TLS presente no diretório de trabalho.
  - Evidência: `auto.key:1` (`BEGIN EC PRIVATE KEY`); `auto.crt` ao lado; ambos em `.gitignore:32-33`.
  - Impacto: não vaza por git, mas fica em disco junto do código (risco em cópia/backup).
  - Correção: gerar/guardar o par fora da árvore do projeto.

### Fase 2 — Correções de robustez e código

**P1**
- **C-F2-01 · [código] 🟢** Tratamento de erro que engole a falha (`except Exception: pass`).
  - Evidência: `api.py:3514-3515`; `gravacao_continua.py:301-302,314-315,326-327`.
  - Impacto: falha de escrita/limpeza fica invisível — dificulta o diagnóstico que a própria cultura do
    projeto exige (veredito só com medida, `docs/smoke.md:40`).
  - Correção: registrar a exceção (ao menos `_log(...)`) antes de seguir.

**P2**
- **C-F2-02 · [código] 🟡** SQL com f-string em nomes de tabela/coluna.
  - Evidência: `api.py:187` (`PRAGMA foreign_key_list('{t}')`), `api.py:215` (`PRAGMA table_info({tabela})`),
    `api.py:221-222` (`UPDATE {t} SET {col}=? …`).
  - Impacto: hoje seguro (só chamado com literais `"clientes"`/`"embarcacoes"` em `api.py:5212,5253` e o id
    novo é validado por regex em `api.py:205`), mas é superfície de injeção se o chamador mudar.
  - Correção: allowlist explícita de tabelas/colunas antes do `execute`.

### Fase 3 — Correções de campo (medição)

**P1**
- **C-F3-01 · [testes/smoke] 🟢** J2 falha no host carregado.
  - Evidência: `docs/smoke.md:55-57` (26,4 fps com o host ocupado vs. piso 27; isolado 30,0 fps);
    `docs/smoke.md:409` (`9/10 OK`, só a J2 falha).
  - Impacto: o número de fps de campo depende da carga da máquina de bancada — não do produto.
  - Correção: fixar a rodada da J2 em PC de captura ocioso e registrar a carga junto da medida.

**P2**
- **C-F3-02 · [testes/smoke] 🔴** Radar por HDMI não entrega quadro na bancada.
  - Evidência: `docs/smoke.md:58-61` (`ffmpeg -f dshow … -t 3` = 0 quadro).
  - Impacto: a J6 prova só a cadeia (gravou → catálogo → pedido → bordo enviou → cliente baixou), não a
    imagem real do radar.
  - Correção: medir com o radar físico no HDMI (depende de hardware — ver §4).

---

## 4. Lacunas que impedem correção (de `gaps.md` e `docs/smoke.md`)

Estas lacunas 🔴 bloqueiam a correção/melhoria correspondente até haver validação humana ou hardware.

| # | Lacuna | Fonte | Bloqueia |
|---|---|---|---|
| L1 | Radar por **HDMI real** não medido (dispositivo abre, não entrega quadro) | `gaps.md:7`; `docs/smoke.md:58-61` | C-F3-02, M-F4-01 |
| L2 | Link **Starlink Maritime real** (RTT, perda, chuva) não medido | `gaps.md:7`; `docs/smoke.md:50` | M-F4-01 |
| L3 | Passo de **deploy na VPS** não documentado no repo | `gaps.md:8`; `NOTA-TECNICA.md:141-142,170` | M-F4-04 |
| L4 | **Analytics (Fase 5)** sem unit dedicada; escopo (produto ou protótipo?) indefinido | `gaps.md:3`; `questions.md:1`; `code-spec-matrix.md:22` | M-F2-01 (fronteira) |
| L5 | **Aplicativo Electron** (`desktop/`) sem unit dedicada | `gaps.md:4`; `questions.md:3`; `code-spec-matrix.md:23` | C-F1-03, M-F2-01 |
| L6 | **`radar_drq.py`** mapeado mas não detalhado linha a linha | `gaps.md:5`; `code-spec-matrix.md:18` | revisão de `hd/` |
| L7 | **OpenAPI** reconstruído por grep, não exaustivo | `gaps.md:6`; `NOTA-TECNICA.md:168` | auditoria de contrato de rotas |

---

## 5. Contagem por prioridade

| Conjunto | P0 | P1 | P2 | Total |
|---|---|---|---|---|
| Melhorias | 4 | 8 | 6 | 18 |
| Correções | 1 | 4 | 3 | 8 |
| **Total** | **5** | **12** | **9** | **26** |

Lacunas que impedem correção: **7** (L1–L7).
