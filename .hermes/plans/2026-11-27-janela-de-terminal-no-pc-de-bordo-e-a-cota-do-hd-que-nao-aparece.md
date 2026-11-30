# 0.31.0 — a janela de terminal que reabre no PC de bordo · e a cota do HD que não aparece

**Dono, 27/11/2026 (verbatim):**
> "depois dessa última atualização, fica um terminal aberto no pc de bordo, eu fecho e ele abre novamente.
> onde eu defino quanto do hd fica disponível pra gravação?"

**Estado:** plano — **nada implementado**. Aguarda `aprovado`.

---

## O que está medido no código (não é hipótese)

### O terminal que reabre — TRÊS caminhos, todos do produto

**(1) `desktop/servidor.js` — a causa principal.**
`subir()` sobe os filhos do app com
`spawn(comando, args, { cwd, env, shell: false })` (linhas 171 e 191) e **não usa `windowsHide`**
(`grep windowsHide desktop/` → **0 ocorrências**). O app é Electron = processo **GUI, sem console**;
no Windows, todo filho de subsistema *console* (`python.exe`, `mediamtx.exe`) ganha um **console NOVO e
VISÍVEL**. Os filhos são: `mediamtx`, `api.py`, `agente_de_ordens.py`, `analytics/agente.py` e —
o que interessa — **`gravacao_continua.py`** (linha 255, `item('gravacao-continua', python, ['-u', gravador], repo, env)`).
E o próprio arquivo **ressuscita** o filho que morre: `p.on('exit')` → `spawn` de novo a cada 3 s, até 3 tentativas
(linhas 175–196). **É exatamente o relato: fecho a janela → ela volta.**

**(2) `ground/gravacao_continua.py` — o caminho do supervisor (mesma classe).**
`_subir_gravador()` (linha 292) usa
`creationflags=(0x00000008 | 0x00000200)` = **`DETACHED_PROCESS`** | `CREATE_NEW_PROCESS_GROUP`.
`DETACHED_PROCESS` = o laço nasce **sem console nenhum**; logo o `ffmpeg` que ele sobe
(`gravacao_continua.py:862`, `subprocess.Popen(comando_do_gravador(), ...)`, **sem flags**) é um app de
console num processo sem console → **o Windows aloca um console novo e visível**. O supervisor
`_gravador_em_loop` (20 s) mantém o laço de pé, então a janela **volta** toda vez que o ffmpeg cai.
Esse caminho existe desde a 0.29.0, mas **só passou a doer na 0.30.0**: antes o laço morria sozinho
(o `os.kill(pid,0)` que matava); agora ele **sobrevive** — e a janela com ele.

**(3) Os mesmos Popen, os mesmos sintomas.** `_parar_gravador()` (`taskkill`, linha 319) e o
`ingestao.py:344` (`Popen(cmd, ...)` do ffmpeg do ao vivo) também não pedem janela nenhuma.

### A cota do HD — hoje NÃO DÁ para definir em máquina de um disco só

A cota é gravada por `gravacao_continua.definir_escolha(disco, cota_gb)` e chega pelo
`POST /api/hd/escolher` (`ground/api.py:5887`). Está tudo pronto **no produto** — falta **a tela**:

`admin/admin.js:3248`:
```js
if (discosDoBordo.length <= 1) {
  cd.appendChild(notaDe(... 'esta máquina tem um disco só: a gravação fica nele — não há disco para escolher.'));
} else if (A.usuario.papel === 'admin') {
  /* SÓ AQUI nascem o <select> do disco, o <input id="hd-cota-…"> e o botão "aplicar no PC de captura" */
```
Ou seja: **o campo da cota e o botão "aplicar" só existem quando há 2+ discos.** O PC de bordo tem **um
disco só** (`C:\` — 194,5 GB livres de 254,0 GB, o próprio retrato da tela dele) → cai no ramo do
`notaDe` e **não há onde digitar a cota**. Foi por isso que ele nunca achou. Não é falta de recurso;
é o campo escondido.

`definir_escolha` aceita `disco=""` (grava na pasta do aplicativo) **ou** um caminho existente — os dois
servem; com um disco só, o correto é mandar o caminho do disco em uso (fica explícito na trilha).

---

## Correção — FASES

### Fase 1 — a janela não aparece mais (P0)
1. **`ground/processos.py`**: um único lugar decide as flags — `sem_janela()` → `CREATE_NO_WINDOW`
   (`0x08000000`) em `nt`, `0` fora; e `desacoplado()` → `sem_janela() | CREATE_NEW_PROCESS_GROUP`
   (`0x00000200`). Nada de número mágico espalhado.
2. **`gravacao_continua.py`**: `_subir_gravador()` troca `DETACHED_PROCESS` por `desacoplado()`
   (o laço continua **independente do servidor** — `CREATE_NO_WINDOW` não amarra processo nenhum; só
   esconde o console — e agora o filho `ffmpeg` **herda o console oculto** em vez de abrir um novo);
   `gravar()` (linha 862) e o `taskkill` de `_parar_gravador()` recebem `sem_janela()`.
3. **`ingestao.py:344`**: o `Popen` do ffmpeg do ao vivo recebe `sem_janela()`.
4. **`desktop/servidor.js`**: `windowsHide: true` nos **quatro** `spawn`/`spawnSync` (linhas 138, 171,
   191, 268). É o conserto de raiz do app: nenhum filho do app abre janela.
   (Sem isso, o problema volta na próxima vez que alguém subir o gravador pelo app.)

### Fase 2 — a cota do HD na tela (P0)
5. **`admin/admin.js`**: o `if (discosDoBordo.length <= 1)` deixa de **engolir** o bloco do admin. Passa a:
   - **sempre** (papel `admin`): `<input id="hd-cota-…">` + botão *aplicar no PC de captura*;
   - `<select>` do disco **só** com 2+ discos; com 1, o rótulo continua dizendo "um disco só: a gravação
     fica nele" e o `disco` enviado é o **disco em uso** (`emUso.caminho`), não `''`;
   - sem retrato de saúde (0 discos): o campo continua **de pé** (a cota vale mesmo antes da varredura),
     com a nota explicando que os discos aparecem quando o bordo medir.
6. **Rótulo do campo**: dizer o **efeito** — "quanto do disco a gravação pode usar (GB); ao bater, o
   trecho mais antigo sai" — e mostrar, ao lado, a medida viva (`194,5 GB livres`), que a tela já tem.

### Fase 3 — prova (P0)
7. `tests/test-sem-janela-nos-filhos.py` (novo): varre `ground/*.py` e **falha** se achar `Popen`/`run`
   de `ffmpeg`/`taskkill`/`tasklist`/`powershell` — ou o `_subir_gravador` — sem `sem_janela()`/
   `creationflags`; e confere que `processos.sem_janela()` devolve `CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP`
   no `nt`. (Prova de **código**; a de campo é a Fase 5.)
8. `tests/e2e-cota-do-hd-em-maquina-de-um-disco.py` (novo, Playwright): retrato de saúde com **um** disco
   → existe `#hd-cota-<id>` e o botão; clicar → `POST /api/hd/escolher` com o caminho do disco; com
   **dois** discos → existe o `<select>`; com **zero** → o campo de cota continua de pé.
9. `tests/test-escolha-do-disco-e-cota-do-hd.py`: caso novo — `definir_escolha(<disco em uso>, '50')`
   grava `cota_gb=50` e a escolha **sobrevive** (já coberto pela 0.30.0; aqui com disco único).
10. `tools/regressao-0130.py`: bloco **RODADA 0.31.0** (as duas provas novas).

### Fase 4 — publicar (P1)
11. `VERSION`/`package.json` → **0.31.0**; commit; deploy na VPS (`deploy-0310.sh`, mesmo rito da 0.30.0);
    release `v0.31.0` com o instalador; push; nota no vault.

### Fase 5 — prova de CAMPO no PC de bordo (P0, só ele fecha)
12. Instalar a 0.31.0 no `DESKTOP-78DSH57` (usuário `HAVOX`) e medir:
    - **nenhuma janela de console** aparece; fechar o app e reabrir → **nenhuma**;
    - o gravador continua gravando (`D:\gravacao-continua.log` crescendo, `gravador.log` sem `signal 15`);
    - definir a cota na tela do admin → o bordo aplica (aparece "o bordo aplicou"), o gravador reinicia
      **uma** vez e passa a respeitar a cota; o que já estava gravado **não é movido nem apagado** (D3).

---

## Fora de escopo (não esconder)
- **J5** (o ramo `encerrar` fecha a sessão sem apagar/auditar a gravação) continua **aberta** — é outra rodada.
- O `mediainfo`/janelas de `ffmpeg` do **lado terra** (VPS é systemd, não tem console) não entram aqui.

## Arquivos
`ground/processos.py` · `ground/gravacao_continua.py` · `ground/ingestao.py` · `desktop/servidor.js` ·
`admin/admin.js` · `tests/test-sem-janela-nos-filhos.py` (novo) ·
`tests/e2e-cota-do-hd-em-maquina-de-um-disco.py` (novo) · `tests/test-escolha-do-disco-e-cota-do-hd.py` ·
`tools/regressao-0130.py` · `VERSION` · `desktop/package.json`
