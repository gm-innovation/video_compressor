# Diagnóstico da suíte — rodada do D8 (22/12/2026)

Cada falha foi medida **duas vezes**: na árvore atual e na base `3a3a314` (antes do D8), em `git worktree`
separado com `tools/mediamtx` + `tools/ffmpeg` copiados. Coluna "A/B" = o que a medição mostrou.
Comando: `python tools/rodar-suites.py` (log completo em `%TEMP%/rodar-suites.log`).

## Veredito

* **Nenhuma falha da suíte é regressão do D8.** Nas 23 provas medidas em A/B, a árvore atual e a base
  falham **igual** (mesmo código de saída, mesmo motivo).
* Duas falhas eram **causadas pelo D8** e foram corrigidas na causa (abaixo).
* Uma falha era **regressão do D7** (`66b2bd1`), já commitada e publicada em 0.85.0: prova do 058 presa a
  uma string literal que o D7 reescreveu.

## Corrigidas na causa

| Prova | Falha medida | Causa (arquivo:linha / fato) | Correção |
|---|---|---|---|
| `test-080-o-terra-ativa-com-a-chave` | "o terra anunciou o proprio endereco" | a prova declarava `LECSOR_ENDERECO_PUBLICO=...:8085` enquanto o servidor subia na **8791** — ela própria anunciava onde ninguém escuta | `ENDERECO` passou a usar a `PORTA` real (RN-20) |
| `test-080-o-terra-ativa-com-a-chave` | vazamento de ambiente | a ativação provisiona o token e o grava no `ambiente.json`; rodando no repo isso escrevia `ground/ambiente.json` | a prova passou a apontar `LECSOR_AMBIENTE_ARQUIVO` para um arquivo da rodada |
| `test-anuncio-do-cadastro` | "sem token, a saude diz que o anuncio NAO esta de pe" (dizia o contrário do certo) | o `ground/ambiente.json` **vazado** (token + `emb-a` gravados às 17:32 por outra prova) era lido pelo servidor da prova | arquivo removido; prova agora usa `LECSOR_SEM_AMBIENTE=1` + `LECSOR_AMBIENTE_ARQUIVO` próprio; `tests/suite.py` isola o ambiente **de toda prova** |
| `test-radar-do-gravador-le-o-rele` | "o motivo le' `estado_bordo`" | prova do 058 presa à string literal `SELECT estado, motivo FROM estado_bordo`; o D7 (`66b2bd1`) trouxe mais colunas e a intenção continuou verdadeira | prova passou a medir a **intenção** (regex na consulta por `camera_id`) |

## Pre-existentes / de ambiente (iguais na base `3a3a314`)

| Grupo | Provas | Causa medida |
|---|---|---|
| mediamtx preso na **8892** | `test-declarado-chega-ao-lado-terra`, `test-radar-ao-vivo-tcp`, `test-radar-na-cadeia`, `test-trecho-1-minuto` | o mediamtx do **app LECSOR instalado** (PID 899812) ocupa 8892 (TCP+UDP). Reproduzido: subindo o `tools/mediamtx/mediamtx.exe` v1.21.3 com config própria, o listener UDP vai para a porta pedida e o **TCP do SRT ainda tenta `:8892`** e aborta (`srt: no` não desliga; `srtTCPAddress` é campo inválido no schema desta versão). Não é código do produto: é porta do app instalado na mesma máquina |
| Playwright | `test-a-embarcacao-e-o-endereco` (Element is not an `<input>`), `test-tela-sem-piscar-e-varredura` (Timeout 30 s no clique), `test-app-no-celular` (alvo de 21 px), `test-o-dez-segundos-atravessa-o-bloco` (carregou o bloco anterior) | bancada de UI; A/B igual |
| Esquema/ambiente | `test-a-verdade-do-no-ar` (`no such column: fonte`), `test-ponte-do-lado-terra`, `test-producao-fluxo-sem-entrada`, `test-config-endereco`, `test-licenca-de-ativacao` (acusa 2º PC, regra já revogada pelo D3), `test-o-botao-ligar-todas-a-carteira`, `test-o-endereco-do-terra-por-embarcacao-e-por-empresa`, `test-radar-por-embarcacao`, `test-bordo-sem-login-e-autonomo`, `test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo`, `test-o-bordo-envia-para-o-endereco-da-chave`, `test-camera-desativar`, `test-gravacao-continua-do-radar`, `test-transmissao-a-pedido` | A/B igual nas duas pontas |
| Hardware / concorrência | `test-agente-dshow` (câmera real "ACER HD User Facing" ocupada/permissão do Windows), `test-lado-terra-nao-captura` e `test-stand-by-do-captura` (ffmpeg de outra prova ainda vivo: "1 -> 2") | A/B igual; alternam entre rodadas |
| Lentas demais para o runner | `test-instalador-plug-and-play`, `test-gravacao-no-lado-terra` | o runner cortava em **300 s** (`tests/suite.py`); subido para **900 s**. Nas duas a falha é do limite, não do produto |

## O que o isolamento novo do `tests/suite.py` resolve

`tests/suite.py` passou a rodar **cada prova com o seu próprio `LECSOR_AMBIENTE_ARQUIVO`** (arquivo em
diretório temporário). Antes, uma prova que ativava licença gravava o token no `ground/ambiente.json` do
repositório e **todas** as provas seguintes viam um token/embarcação que não eram delas — medido: o
`ground/ambiente.json` nasceu às 17:32 com `emb-a` e derrubou `test-anuncio-do-cadastro` na rodada seguinte.
