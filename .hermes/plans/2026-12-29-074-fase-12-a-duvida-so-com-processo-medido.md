# Plano — 074 Fase 12: a dúvida só existe com processo MEDIDO (e o irmão da mesma versão não é órfão)

**Rodada:** 074 (o disco que lota e o vivo que não sobe) · **Fase:** 12 · **Aberto:** 29/12/2026
**Aceite reprovado:** 0.92.0 na bancada, 29/12 09:49, medido por Muse e confirmado nas fotos do dono — o defeito original (o neto órfão) foi **corrigido** e a operação **piorou na camada seguinte**.
**Regras da ordem:** pelo **Reversa**; commit sozinho; push sozinho; release nova pelo GitHub **só validada**; aceite refeito na bancada por Muse. **Não mistura** com D15 nem com as dívidas D-074-*. A bancada fica **como está**, salvo ordem do dono.
**Status:** `aprovado` (números do dono: re-medição 30 s / teto 10 min) e **F12.1–F12.5 implementadas e provadas** em 29/12/2026 — provas em `29-12-fase-12-a-duvida-so-com-processo-medido.md`. **F12.6 (bump 0.93.0, build, release só validada e aceite por Muse) em andamento.**

---

## 1. O aceite da 0.92.0 (verbatim do relato, 29/12 09:49)

**O que passou:** instalador encerrou **14 processos** da árvore, **0 ainda vivos**; os ffmpeg órfãos (pids **40332** e **38332**) **não existem mais**; **acervo preservado, 2.214 blocos**.

**O que reprovou:**
- **Nenhum ffmpeg de pé e o gravador novo não subiu.** Estado **GRAVAÇÃO INCERTA**, `órfãos-em-dúvida`, com **pid VAZIO no texto** — dúvida declarada **sem processo nenhum** segurando dispositivo. Cam1 e Radar **parados na API**, **só um path** no mediamtx, blocos novos **pequenos e irregulares só da Cam1**, radar **sem bloco novo**. *"A dúvida falsa travou a gravação que os órfãos mantinham."*
- **Os cards novos** (acervo preservado, gravação incerta, órfãos) **estouram texto para fora da grade** nas fotos do dono — texto **cortado e sobreposto ao card vizinho**. *"Prova visual no pacote instalado, não marca no HTML."*

## 2. Causa medida nesta máquina (não a olho — sondas com processos de verdade)

`$LOCALAPPDATA/hermes/cache/scratch/f12-diagnostico.py` (acervo isolado, um "gravador irmão" VIVO com o pidfile do produto e um **ffmpeg real** de 600 s citando `blocos/cam1`), rodada em 29/12 09:56:

| # | medida | onde |
|---|---|---|
| 1 | O ffmpeg do **irmão (mesma versão)** foi classificado como **prova** e **ENCERRADO**: `provados: [(62568, 62516, {pai_registrado: True, pasta_de_blocos: True, ...})]` → log `1 ffmpeg neto(s) da versao anterior encerrado(s) (pid 62568)`. **O gravador de uma câmera mata o encoder da outra.** | `ground/gravacao_continua.py:1101-1105` (prova = dono confere + **qualquer** sinal) |
| 2 | Não existe **nenhuma** verificação de VERSÃO nem de "é o app de agora": o casamento só olha pidfile, hora de criação e pasta. `_versao_anterior()` é lido **apenas para o texto** (`:1223`). O **irmão da MESMA versão** entra como órfão da versão anterior. | `orfaos_de_outra_versao()` `:1130-1165`; `orfaos_de_ffmpeg()` `:1037-1108` |
| 3 | `pasta_de_blocos` do radar é `diretorio()` (pasta **plana**), que é **prefixo** de `diretorio()/blocos/cam1` — o encoder da Cam1 casa o sinal do radar mesmo sendo **outra câmera**. | `pasta_dos_blocos()` `:1440-1459` + `:1090` |
| 4 | `segura_o_dispositivo` fica **True por processo já PROVADO e ENCERRADO**: `segura = any(x.get("segura_o_dispositivo") for x in (ff["duvidas"] + **ff["orfaos"]**))` — `ff["orfaos"]` são os que **acabaram de morrer**. | `:1218-1219` |
| 5 | O texto sai com **pid vazio** — `presos` (`:1220-1222`) lista teimosos + dúvidas **mas não os provados/encerrados**, então `"ORFAOS EM DUVIDA segurando o dispositivo (pid )"`. | `:1232-1240` |
| 6 | Com **zero** ffmpeg vivo (`ffmpeg vivos depois: []`), o gate `segura_o_dispositivo or teimosos or duvidas` = **True** → `estado="incerto"`, `motivo="orfaos-em-duvida"` e **`return 3`: o gravador NÃO sobe**. Medido: `GATE da subida: True`. | `:2505-2514` |
| 7 | A dúvida **nunca expira**: não há re-medição nem recuperação — `incerto` é terminal até o app reiniciar. | `:2505-2514` (não há laço de re-medida) |
| 8 | **Painel:** `.painel` é `grid-template-columns: repeat(auto-fit, minmax(190px, 1fr))` e o card (`.dash-kpi`) é `display:flex` **sem `min-width:0`**; o pé do card carrega **caminho longo sem espaço** (`acervoPreservado.para`) e **lista de pids** → o item de grade não encolhe abaixo do `min-content` → **estoura a coluna e cobre o vizinho**. | `bordo/index.html:79`, `fronts/dashboard.css:35-36`, pés em `bordo/index.html:1168-1172`, `:1194-1195`, `:1212-1216` |

> O vermelho do aceite **não** é o mesmo da F11: a F11 fez o app **enxergar** o ffmpeg (o que era o pedido) e o efeito foi o app **enxergar o irmão** e **recusar a subir** depois de já ter encerrado o que provou.

## 3. Correção pedida (verbatim do dono, pelo Reversa)

1. *"Dúvida só com processo medido: pid, hora de criação e sinal que gerou a dúvida. Sem processo, não há dúvida e o gravador sobe. Se a dúvida nasceu de registro/marcador da instalação anterior e não de processo vivo, ela expira com a medição de zero processo e isso fica declarado no log."*
2. *"Estado INCERTO não pode ser permanente sem re-medição: re-medir em ciclo curto e subir o gravador assim que o dispositivo estiver livre, declarando a transição."*
3. *"Prova real na bancada: instalar por cima com Cam1 e Radar gravando e medir zero órfão, gravador no ar sem freio nem incerteza, paths das duas câmeras ready, blocos novos regulares das duas gerados pelo app novo. Vermelho na 0.92.0 atual, verde na corrigida."*
4. *"Cards sem estouro de texto na grade, com foto do painel no pacote instalado como prova."*

---

## 4. Fases (P0/P1/P2 dentro de cada fase)

### Fase 12.1 — a dúvida só existe com processo MEDIDO (P0)
- **P0** — `ground/gravacao_continua.py`: todo item que entra em `duvidas` (e todo `incerto` que dele nasce) passa a exigir **pid > 0 + processo VIVO + hora de criação MEDIDA** (psutil `create_time`) + o **sinal que gerou a dúvida** nomeado no item (`sinais` + `motivo`). Sem processo vivo, o item **não entra** — não há dúvida.
- **P0** — dúvida nascida de **registro/marcador** da instalação anterior (pidfile, `arvore-encerrada.json`, `orfaos-da-atualizacao.json` anterior) e **não** de processo vivo: **expira** com a medição de zero processo e isso fica **declarado no log** (`"duvida de registro expirada: 0 processo medido"`), com o arquivo da dúvida **reescrito** no mesmo passo (senão o painel segue lendo o estado velho).
- **P0** — o texto nunca sai com pid vazio: sem pid medido, escreve **`nenhum processo medido`**; cada pid citado é o de um processo **vivo e reconferido** no instante da escrita.
- **P1** — `ground/api.py`: `_gravacoes_do_bordo` publica, por câmera, `duvidas` com **pid, hora e sinal** (o painel deixa de mostrar o motivo sem lastro).

### Fase 12.2 — o irmão da mesma versão nunca é órfão (P0)
- **P0** — **identidade de INSTALAÇÃO + VERSÃO**: além de dono e sinais, o casamento exige que o processo **não pertença à instalação VIVA de agora** — ficam fora: (a) o pid do gravador **irmão** registrado nos pidfiles desta instalação **com o registro ainda válido**, (b) o pai/mãe do processo de agora e seus descendentes (a árvore do app que está subindo), (c) qualquer processo cujo pidfile do pai tenha sido escrito por **esta** subida.
- **P0** — **escopo por CÂMERA no sinal `pasta_de_blocos`**: o radar (pasta plana) **não** pode casar a pasta de outra câmera — o sinal passa a comparar o **diretório de blocos declarado daquela câmera** (o `blocos/<camera>/` quando existe) e não o prefixo da pasta-raiz. O ffmpeg de outra câmera **da mesma instalação** é declarado como `irmao` e **não** é encerrado.
- **P0** — `segura_o_dispositivo` só é **True** por processo **vivo** (teimosos/dúvidas medidas) — nunca por processo que a própria subida **já encerrou** (o defeito 4 da §2).
- **P1** — `presos` lista **todo** pid que sustenta a decisão (inclusive os provados **antes** de encerrar, com a marca `encerrado`), para o texto e o log contarem a mesma história.

### Fase 12.3 — INCERTO não é terminal: re-medição em ciclo curto (P0)
- **P0** — quando a subida não puder abrir o gravador (dúvida medida), **não sai**: entra em **re-medição em ciclo curto**, declara cada ciclo no log e **sobe o gravador assim que a medição der zero processo** segurando o dispositivo — com a **transição declarada** (log + estado + painel).
- **P0** — a transição `incerto → gravando` (e `incerto → freio`, se a subida falhar) é **escrita no estado por câmera** e publicada na API; nada de estado velho no painel depois da recuperação.
- **P2** — teto de tentativas com **motivo nomeado** e saída declarada (não pode virar laço infinito silencioso).

### Fase 12.4 — o painel não estoura a grade (P1)
- **P1** — `fronts/dashboard.css`: `.dash-kpi` ganha `min-width: 0` (item de grade) e o pé/rótulo ganha quebra (`overflow-wrap: anywhere`); **sem quebrar** o dashboard do admin (que usa o mesmo `.dash-kpi`).
- **P1** — `bordo/index.html`: o pé longo (caminho do acervo, lista de pids) passa a usar um elemento próprio com a quebra declarada; nada de texto cortado nem sobreposto.
- **P0** — **prova**: **foto do painel no pacote instalado** (não marca no HTML) com os três cards (acervo preservado, gravação incerta, órfãos) **dentro da grade**, medida também no DOM (largura do card × coluna, `scrollWidth <= clientWidth`).

### Fase 12.5 — provas (P0)
- **P0** — **prova vermelha nova** (a que mede o defeito da camada nova, com **dois** gravadores de verdade): `tests/test-104-...`: (a) o ffmpeg do **irmão vivo** da mesma instalação **não** é encerrado; (b) um **ffmpeg órfão de verdade** (pai morto, de outra instalação/versão) **é** encerrado; (c) o irmão gravador registrado **não** é encerrado; (d) **sem** processo vivo, **nenhuma** dúvida nasce e o gravador **sobe**; (e) com o dispositivo livre depois da re-medição, o estado sai de `incerto` para `gravando` e a transição fica declarada. Vermelho na 0.92.0, verde na corrigida.
- **P0** — **negativos rodando**: ffmpeg de **outra instalação** e de **outro usuário** seguem vivos; ffmpeg **sem sinal** não é tocado nem declarado.
- **P1** — regressão da área (`test-100`, `test-101`, `test-102`, `test-103`) verde no runner do repo (`LECSOR_SUITE_APENAS`).
- **P1** — prova de tela do painel **no pacote instalado** (foto) — Fase 12.4.

### Fase 12.6 — release só validada + aceite (P0)
- **P0** — `VERSION`/`desktop/package.json` → **0.93.0**; commit no `main` **primeiro**, build depois; verificação **dentro do pacote** (marcas do fix novo somadas às anteriores); **release GitHub só depois das provas verdes**.
- **P0** — aceite refeito na bancada por **Muse**: instalar por cima com **Cam1 e Radar gravando** e medir **zero órfão**, gravador **no ar sem freio nem incerteza**, **paths das duas câmeras ready** e **blocos novos regulares das duas** gerados pelo app novo; **foto do painel no pacote instalado**.

---

## 5. Critério de pronto (numérico — os números são do dono)

1. Instalar por cima com Cam1 e Radar gravando: **0** processo da versão anterior (incl. ffmpeg) e **0** processo **da própria instalação** encerrado pela subida.
2. Gravador **no ar** (estado `gravando`) nas **duas** câmeras, **sem** freio e **sem** incerto no fim do aceite.
3. **2** paths **ready** no mediamtx; blocos novos **regulares** das **duas** câmeras, gerados pelo **app novo**.
4. `incerto` **sem** processo vivo: **0** ocorrências — e quando ocorrer, sai dele em **≤ N s** (N = **proposta minha: 60 s**, a fechar pelo dono) com a transição declarada.
5. Nenhum texto do painel **fora** do card (`scrollWidth <= clientWidth` em **todos** os cards da grade) + **foto** do painel no pacote instalado.
6. Release **v0.93.0** publicada **só validada** (o vermelho conhecido **para** a release).

## 6. O que depende do dono antes do código

- **`aprovado`** nesta fase.
- **Números do §5** (o ciclo curto da re-medição e o teto) — proposta acima, fecho verbatim.
- **Liberação de gate** (ato do dono; hoje `allowLegacyEdits: false` e `allowedPaths` **não** inclui estes): `ground/gravacao_continua.py`, `fronts/dashboard.css`, `bordo/index.html`, `tests/test-104-*.py` (`ground/api.py` **já está** liberado).
- **Confirmação da bancada**: segue como está (os órfãos já não existem; o que está travado é a gravação) até a corrigida chegar.
