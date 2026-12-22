# 073 — o instalador do lado terra no Windows (v0.79.0)

**Pedido (dono, 22/12/2026, verbatim):** *"o app terra continua sem instalador"* / *"sim, a v0.79.0 precisa ter o
instalador, isso já havia sido determinado na v0.77.0"*.
**Plano (aprovado com o "prossiga" do dono):** `.hermes/plans/2026-12-22_instalador-do-terra-na-079.md`.
**Rodada anterior:** 072 (pendências organizadas) · **Round:** 0.79.0.

## Estado atual, MEDIDO (antes desta rodada)

| Fato | Medição |
|---|---|
| O lado terra Windows só saía como `.zip` + `instalar-terra.ps1` (PowerShell **como Administrador**, interativo) | listagem do `lecsor-terra-0.78.0-windows.zip`: `instalar-terra.ps1` (144 linhas), sem `.exe`/`.msi` de instalação |
| O lado terra Linux sai como `.tar.gz` + `instalar-terra.sh` (systemd, tem `--ensaio`) | `desktop/servidor-linux/instalar-terra.sh`; vault `20-runbooks/2026-12-07-o-instalavel-do-lado-terra-rodada-030.md` |
| O terra **já teve instalador `.exe`** (NSIS, papel `terra`) até a 0.2.8 | `desktop/dist/terra/LECSOR-Terra-0.2.7-x64.exe` e `LECSOR-Terra-0.2.8-x64.exe` |
| Ele saiu de linha em 17/11/2026 (aplicativo único, papel `unico`) | `desktop/construir-instaladores.sh:61-70` (antes desta rodada só `construir "LECSOR" entrada unico unico 1`) |
| A pendência estava **declarada** desde a rodada 030 | vault `2026-12-07-o-instalavel-do-lado-terra-rodada-030.md:40` — *"T010 (Windows): ainda usa o instalador NSIS único (papel `terra` gravado no pacote)… falta a variante que registra o serviço e grava o endereço como o instalador Linux faz"* |
| O papel `terra` existe no produto | `desktop/papeis.json` — `"terra": {"rotulo": "Lado terra (servidor que recebe e mostra)", "base": "http://187.127.60.250:8085", "servidorLocal": {"ligado": false}}` |
| A release v0.78.0 tinha 3 assets, nenhum instalador de terra | API do GitHub, `releases/tags/v0.78.0` |
| O gate do Reversa está fechado no legado | `.reversa/reversa-config.json`: `allowLegacyEdits: false`; `allowedPaths` **não** lista `desktop/` |

## O que esta rodada entrega (escopo aprovado — inteiro, sem fatia)

1. O papel `terra` volta ao build: `desktop/construir-instaladores.sh` ganha `construir "LECSOR-Terra" terra terra terra 0`
   (produto `LECSOR-Terra`, output `desktop/dist/terra`, `LECSOR-Terra-0.79.0-x64.exe`).
2. O `.exe` do terra entra no que o processo publica: `tools/publicar-releases.py` → `instaladores()`
   (antes só o `unico` e os pacotes zip/tar.gz do terra).
3. Bump `0.78.0 → 0.79.0` (`VERSION`, `desktop/package.json`, `VERSOES_PUBLICADAS` + `NOTAS`).
4. Build dos 4 artefatos e publicação da release **v0.79.0**; limpeza conferida **dentro** de cada pacote.

## Defeito medido nesta rodada (achado no aceite de campo)

| # | defeito | medição que o sustenta | estado |
|---|---|---|---|
| D1 | O `.exe` do terra subia e **não abria nenhuma janela** (dono, 22/12/2026: *"não está abrindo o app terra"*) | rodando o `LECSOR-Terra-0.79.0-x64.exe`: `UnhandledPromiseRejectionWarning: TypeError: Cannot read properties of undefined (reading 'titulo') at abrir (…\app.asar\main.js:300:40)`; o `main.js:131` faz `config.abrirAoIniciar = [SUPERFICIE]` e a superfície `terra` **não estava** no mapa `SUPERFICIES` (só `entrada`, `bordo`, `cliente`, `admin`, `bancada`) → `SUPERFICIES['terra']` = `undefined` | **fechado com prova** — `desktop/main.js` (entrada `terra`, rota `/entrada`), prova `tests/test-079-superficie-de-cada-instalador.py` (vermelho: 4 falhas com `faltando: ['terra']`; verde: "tudo passou"), commit `39d543f`; app abre a janela `LECSOR · entrar` em `http://187.127.60.250:8085/entrada` com 0 `TypeError` (CDP `:9224`) |
| D1b | O mesmo defeito existia no instalador antigo do terra | `desktop/dist/terra/LECSOR-Terra-0.2.7/0.2.8-x64.exe` e a linha histórica do build (`git log -p -S'LECSOR-Terra"'` → `construir "LECSOR-Terra" terra terra terra 0`) | **fechado** no mesmo conserto — a superfície agora existe no mapa para qualquer build com papel `terra` |

## Aceite

- `.exe` do terra existe, com o tamanho medido, e a árvore montada dele (`win-unpacked/resources/servidor`)
  traz `ground/`, `admin/`, `bordo/`, `licenca/` sem nenhum `.db`, `.log`, `.env`, `gravacoes/`, `envios/` ou clipe.
- Zip e tar.gz seguem limpos (0 proibidos) e publicados.
- Release v0.79.0 no ar com 4 assets e a nota da versão passando o portão da nota.
- **Aceite de bancada (dono):** rodar o `.exe` numa máquina Windows limpa e conferir `/api/saude`, o `/admin`
  abrindo com a chave e o serviço subindo no boot. **Pendente — não é prova minha.**

## Fora de escopo (declarado, continua aberto)

- **T010 da rodada 030:** o instalador **perguntar o endereço público** e **registrar o serviço** sozinho
  (hoje o `.exe` instala e o `instalar-terra.ps1` faz o registro). Este pacote entrega o `.exe` que faltava.
- O `arm64` do terra Linux (rodada 040) e o canal de atualização (T012-T015 da 030).
- Caminhos legado `entrada/` e `portal/` (fechados; não tocados).

## Dúvidas

Nenhuma aberta — as decisões D0…D5 do plano foram fechadas pelo "prossiga" do dono (22/12/2026), que é a luz
verde dele para o estágio inteiro (inclusive a liberação do caminho `desktop/` para esta fatia).
