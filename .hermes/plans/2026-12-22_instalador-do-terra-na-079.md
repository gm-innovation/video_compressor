# Plano 073 — o instalador do lado terra na 0.79.0 (Windows)

**Status: rascunho — aguardando as decisões D0…D5 e o "aprovado" do dono.**
**Pedido (dono, 22/12/2026, verbatim):** *"sim, a v0.79.0 precisa ter o instalador, isso já havia sido
determinado na v0.77.0"*.

## O que medi agora (fatos verificados, com o caminho)

| Fato | Prova |
|---|---|
| Hoje o terra Windows sai como `.zip` + script `instalar-terra.ps1` (144 linhas, PowerShell **como Administrador**, interativo). Não existe `.exe`/`.msi` de instalação em `dist/terra-windows/`. | listagem do `lecsor-terra-0.78.0-windows.zip` e de `dist/terra-windows/` |
| O terra **já teve instalador `.exe`** (NSIS): `desktop/dist/terra/LECSOR-Terra-0.2.7-x64.exe` e `LECSOR-Terra-0.2.8-x64.exe` (13 e 15/11/2026), gerados pelo `desktop/construir-instaladores.sh` com o papel `terra`. | `ls desktop/dist/terra/` |
| Os instaladores por papel **saíram de linha em 17/11/2026** ("app único"): o `desktop/construir-instaladores.sh:70` hoje só constrói `construir "LECSOR" entrada unico unico 1`. O próprio script diz que `construir` "continua aceitando os papeis antigos para a bancada de engenharia". | `desktop/construir-instaladores.sh:61-70` |
| A pendência **já estava declarada** na rodada 030: *"T010 (Windows): ainda usa o instalador NSIS único (papel `terra` gravado no pacote)... falta a variante que registra o serviço e grava o endereço como o instalador Linux faz."* | `~/.hermes/vault-arrow/20-runbooks/2026-12-07-o-instalavel-do-lado-terra-rodada-030.md:40` |
| O gerador NSIS do electron-builder já está configurado: `win.target=["nsis"]`, `nsis.oneClick=false`, `nsis.allowToChangeInstallationDirectory=true`, `artifactName=LECSOR-Pipeline-Video-${version}-${arch}.${ext}`. | `desktop/package.json:122-131` |
| O terra Linux já tem instalador próprio (`desktop/servidor-linux/instalar-terra.sh`, com `--ensaio` e 21 provas) e o pacote leva python/ffmpeg/mediamtx embutidos — o **Windows** é o lado sem instalador. | vault 030 + `desktop/construir-instalador-terra.sh` |
| A v0.78.0 foi publicada com 3 assets: o `.exe` do bordo e os dois pacotes do terra (zip/tar.gz). Nenhum instalador de terra. | API do GitHub, `releases/tags/v0.78.0` |
| O zip do terra já leva embutido `servidor/python/python.exe`, `servidor/tools/ffmpeg/ffmpeg.exe`, `servidor/tools/ffmpeg/ffprobe.exe`, `servidor/tools/mediamtx/mediamtx.exe` — não depende do que o cliente tem. | listagem do zip 0.78.0 |
| **Bloqueio de gate:** o build mora em `desktop/` (`construir-instaladores.sh`, `package.json`), que é caminho **legado fechado** (`allowLegacyEdits=false`). Esta fatia **não anda** sem liberação explícita do dono para esses caminhos. | regra do dono (067/069) + `desktop/` |

## As decisões (responder por D0…D5)

- **D0 — liberar `desktop/` (e exatamente quais arquivos) para esta fatia**, já que o instalador do terra é
  gerado por `desktop/construir-instaladores.sh` + `desktop/package.json` → **pergunto antes de tocar**.
  Alternativa, se você preferir manter o `desktop/` fechado: o build novo mora em `tools/` e **não** passa
  pelo legado (mais trabalho, caminho novo).
- **D1 — a rota do instalador:** (a) **reviver o papel `terra` do electron-builder** (`LECSOR-Terra-0.79.0-x64.exe`,
  NSIS, como a 0.2.8 fazia) — reaproveita o que já existe; ou (b) um **instalador próprio** (Inno/NSIS) que
  só instala o servidor + registra o serviço. **Recomendo (a)**, por já ter corrido em campo.
- **D2 — o instalador pergunta o endereço público e o modo de TLS** e grava no `ambiente` (como o instalador
  Linux faz), sem pedir PowerShell ao cliente → **recomendo SIM**.
- **D3 — registrar o serviço no Windows** (Tarefas Agendadas, o mesmo que o `instalar-terra.ps1` já faz),
  em vez de só copiar arquivos → **recomendo SIM** (é o T010 declarado como falta na 030).
- **D4 — o que a release v0.79.0 leva:** o `.exe` do bordo + o `.exe` do terra + o `.zip` + o `.tar.gz`
  (4 assets), **mantendo** o zip/ps1 publicado para quem já usa → **recomendo SIM**.
- **D5 — o instalador nasce com o terra `pendente`** e a chave curta de 16 caracteres digitada no
  `/admin` (o fluxo da 070), em vez de pré-gravar identidade → **recomendo SIM**.

## Fases

### Fase 1 — contrato do instalador do terra (P0)
- **T1.1** — fixar o contrato: **um arquivo único**, duplo clique, **sem PowerShell e sem console piscando**
  (`ground/sem_janela.py`, o mesmo da 027), perguntando endereço público e modo de TLS, gravando o `ambiente`
  fora do código (a regra da 030: atualizar o app não mexe na configuração do cliente).
- **T1.2** — definir o nome e o lugar do artefato (`desktop/dist/terra/LECSOR-Terra-<versao>-x64.exe`) e a
  entrada dele no `tools/publicar-releases.py` (hoje o `instaladores()` só aponta o `.exe` do bordo e os
  pacotes zip/tar.gz do terra).

### Fase 2 — o build do instalador (P0, depende de D0)
- **T2.1** — religar o papel `terra` no `desktop/construir-instaladores.sh` (ou o caminho novo, se D0 for a
  alternativa) com o `papel=terra` gravado no pacote.
- **T2.2** — o instalador herda do `instalar-terra.ps1` o que já funciona: criação da pasta, registro do
  serviço (Tarefas Agendadas), subida da API e do mediamtx, e o `LEIA-ME` de leigo.
- **T2.3** — manter o zip/ps1 e o tar.gz como estão (nada quebra para quem já instalou).

### Fase 3 — a prova (P0)
- **T3.1** — prova nova, **programática e por `arquivo:linha`**: `tests/test-o-instalador-do-terra-windows.py`
  rodando o instalador em **modo ensaio** (como o `--ensaio` do Linux) e cobrando: endereço inválido recusado
  com **nada instalado**, `ambiente` escrito com endereço/modo/porta, serviço registrado, e nenhum binário
  vindo do cliente.
- **T3.2** — a limpeza **dentro do pacote**: extrair o `.exe` e listar, cobrando 0 `.db`, 0 `.log`, 0 `.env`,
  0 `gravacoes/`, 0 `envios/`, 0 clipes (a regra do dono, 22/12/2026).
- **T3.3** — REVERSÃO declarada: a prova nasce **VERMELHA** (o `.exe` não existe) e fica verde só com o build.

### Fase 4 — empacote e publicação (P0)
- **T4.1** — bump `0.78.0 → 0.79.0` (`VERSION`, `desktop/package.json`, `tools/publicar-releases.py`), commit
  sozinho e push sozinho (a regra do gate).
- **T4.2** — construir os 4 artefatos e publicar a release **v0.79.0** com a nota das duas correções da 070 +
  o instalador do terra; reportar URL, tamanhos e sha256.
- **T4.3** — deploy do lado terra na VPS **a partir do `main`** (commit primeiro, deploy depois) e nota no
  vault.

### Fase 5 — aceite (P1, dono)
- **T5.1** — bancada: rodar o `.exe` numa máquina Windows limpa e conferir `/api/saude`, o `/admin` abrindo
  com a chave e o serviço subindo no boot, sem PowerShell à mão.

## O que NÃO muda
- O zip/ps1 e o tar.gz continuam publicados.
- O bordo (`.exe` do app único) e o fluxo da chave curta da 070 seguem como estão.
- Deploy continua saindo do `main`, nunca da árvore de trabalho.
