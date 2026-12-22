#!/usr/bin/env python3
"""Regressao curada da rodada 0.13.0 (flag de audiencia / saude-desempenho / contagem+aviso+reconectar / gravacao).

Roda cada prova num processo proprio e imprime `rc` por prova — o que o dono le' e' a lista. As 4
primeiras sao as NOVAS desta rodada; o resto e' o que a 0.12.0 ja' provava e passa pelas MESMAS rotas
que esta rodada encostou (`ground/api.py`, `ground/saude_do_bordo.py`, `admin/admin.js`, `app/app.js`,
`desktop/main.js`, `fronts/*.css`).

    python tools/regressao-0130.py
"""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
# Toda prova sobe servidor proprio: sem isto ela herdaria o lado terra (VPS), o token e o Supabase do
# `ambiente.json` que esta' no repositorio, e passaria a falar com a producao em vez de responder em casa.
os.environ["LECSOR_SEM_AMBIENTE"] = "1"
PROVAS = (
    # FEATURE 010 (F2) — O ACERVO CONTINUO: UM ARQUIVO QUE CRESCE. Dono, 01/12/2026: *"D-01 tem que manter o
    # mesmo arquivo"* — o bloco do ffmpeg continua sendo a unidade de COMPRESSAO e o armazenamento passa a ser
    # UM arquivo, com cada bloco fechado ANEXADO e apagado (`ground/acervo_continuo.py`). O relogio entre os
    # blocos tem de continuar: MEDIDO na F1 (`probe0200-continuo.py`) — os dois blocos com o relogio comecando
    # em zero dao um arquivo de **20 s** de duracao (metade) e o tempo VOLTA no meio; com o relogio continuo
    # (`-output_ts_offset`), **40 s** e monotono, as duas resolucoes no MESMO arquivo e o decodificador
    # inteiro sem erro. MEDIDO tambem (F1): o anexo custa 30,5x menos bytes e 41x menos tempo que reescrever
    # (0,20 s contra 8,19 s em 1 h de gravacao) e a busca pelo indice e' ~380x mais barata que o nome-do-bloco
    # de hoje (0,2 us contra 77-79 us). A prova usa o ffmpeg DE VERDADE: dois blocos de resolucoes diferentes
    # (1280x720 e 640x360) e mede o arquivo unico, o relogio monotono, as duas resolucoes, o indice por
    # offset, o bloco apagado, o `achar()` do instante, o `offset_ts()` do proximo processo, o ANEL
    # (`recortar` compacta e rebaseia) e a guarda contra gravar em cima de um acervo fora de sincronia.
    "tests/test-acervo-continuo-anexa.py",
    # O BORDO LIGADO (feature Reversa 010/F2): o mesmo teste do lado de DENTRO do gravador — o
    # `comando_do_gravador` desligado (mp4 + `-reset_timestamps 1`, a 0.42.0) contra ligado (TS +
    # `-reset_timestamps 0` + `-output_ts_offset` + `-segment_format mpegts`), e depois TRES processos
    # de ffmpeg de verdade viram UM arquivo (o relogio continua entre eles, a resolucao troca 1280x720
    # -> 640x360 dentro do MESMO arquivo, o mais novo nao entra, os blocos NAO sao apagados — a sombra)
    # e, desligado, o appender nao faz nada. 20 provas.
    "tests/test-acervo-continuo-no-bordo.py",
    # A ORDEM DE QUALIDADE DO ADMIN NA GRAVACAO (feature Reversa 010/F3, o item 3 do plano): com o
    # `api.py` e o `gravacao_continua.py` de verdade (servidor do bordo + banco novo), o `alvo` do
    # cadastro vira o `-b:v` do gravador, `aplicar_config_local(alvo_kbps)` grava e REINICIA o gravador
    # de pe' (a troca vale a partir de agora — D-02), com o gravador parado a ordem so' fica gravada, a
    # borda recusa alvo fora da lista e resolucao/fps seguem a lei do produto. 15 provas.
    "tests/test-alvo-do-admin-na-gravacao.py",
    # A EMENDA DE QUALIDADE NA FITA (feature Reversa 010/F3, o item 2 do plano): as funcoes REAIS do
    # `app/app.js` (`kbpsDoBloco`/`emendasDaFaixa`/`bandaDaFaixa`) rodadas no Node — a troca de banda
    # do admin NAO abre faixa nova (a fita continua UMA), mas a emenda APARECE (1 marca em 11:00, de
    # 1500 para 800 kbps) e a faixa passa a DIZER as duas bandas. 8 provas.
    "tests/test-qualidade-na-fita.py",
    # O GRAVADOR COM MAIS DE UMA CAMERA (feature Reversa 010/F4): o estado (pid, desejo, pasta dos
    # blocos) e' POR CAMERA e a camera de sempre (o radar) ficou indistinguivel do que era — sem a
    # chave nova e com os mesmos nomes de arquivo. 19 provas.
    "tests/test-gravador-com-mais-de-uma-camera.py",
    # O DISPOSITIVO DE VIDEO POR CAMERA (feature Reversa 010/F4): o `api.dispositivo_do_radar(camera)`
    # resolve pelo id/tipo/rotulo e o gravador pede o da instancia; sem nome, o radar de sempre. 11 provas.
    "tests/test-dispositivo-por-camera.py",
    # O CATALOGO PUBLICADO POR CAMERA (feature Reversa 010/F4, item 4): o agente publica um catalogo
    # por camera da instalacao, cada um com a identidade, os blocos e o indice DELA; com uma camera so'
    # e' o de sempre. 10 provas.
    "tests/test-catalogo-por-camera.py",
    # A CAMERA DA VEZ NA FITA (feature Reversa 010/F4, item 4 — a tela do cliente): a tela mostra
    # UMA camera por vez (a escolhida), sem misturar os blocos; com uma so' e' a de sempre. 9 provas.
    "tests/test-camera-na-fita.py",
    # A SEGUNDA CAMERA QUE GRAVA (Reversa 032): o interruptor do admin e' UM so' e vale para todas as
    # cameras que gravam — o id do cadastro da camera do radar volta a ser o nome `radar`, ligar escreve
    # o desejo de todas e o desligar nao deixa nenhuma orfa. 16 provas.
    "tests/test-a-segunda-camera-que-grava.py",
    # A VERDADE DO "NO AR" (Reversa 031): o medidor do bordo nao conta mais `estado='erro'` como no ar,
    # a telemetria individual e' so' a do agora e a queda grava o motivo. 13 provas.
    "tests/test-a-verdade-do-no-ar.py",
    # O SELO DO HD (Reversa 032): o retrato leva o `gravando` MEDIDO do disco da gravacao — o cartao do
    # admin dizia "parado" com o disco recebendo bloco. 8 provas.
    "tests/test-o-selo-do-hd-diz-a-verdade.py",
    # O PAINEL DO BORDO POR CAMERA (Reversa 033): o dono viu "apenas o radar gravando e 1 processo
    # ativo" no dashboard do app — a 032 ja' fazia as DUAS gravarem, mas o painel lia um
    # `gravacao_continua.resumo()` so'. Agora `_processos_do_bordo`/`gravacoes` saem POR CAMERA (com o
    # `gravando` medido e os blocos do HD de cada uma) e a tela escreve uma linha por camera. 15 provas.
    "tests/e2e-o-painel-do-bordo-mostra-as-duas-cameras.py",
    # O TRECHO VEM DA CAMERA DO PEDIDO (Reversa 034): o dono selecionou a `USB Video (1)` na tela
    # `app>Gravações` e abriu o radar. O NOME do bloco e' o relogio e existe nas duas cameras; o agente
    # procurava na pasta PLANA (a do radar) e mandava o bloco do radar. Agora a pasta e' a MESMA que
    # escreve o bloco (`pasta_dos_blocos(camera)`), com o id do cadastro traduzido. 11 provas.
    "tests/test-o-trecho-vem-da-camera-certa.py",
    # O ENVIO QUE CAIU VOLTA SOZINHO (Reversa 035): o reinicio do app marcava o fluxo como parado
    # (`limpar_vivos_mortos`) e nao religava — o dono via "a cam 1 nao transmite mais". Agora o mesmo
    # fluxo e' retomado pela receita da linha (fonte/alvo/rotulo), e o que o usuario PAROU fica
    # parado. 16 provas.
    "tests/test-o-envio-que-volta-sozinho.py",
    # O RELE' DO GRAVADOR E' POR CAMERA (Reversa 035/D4, medido no bordo em 08/12/2026): com DUAS
    # cameras no `hd_cameras` (032), o rele' — escrito para UMA — nao reconhecia a segunda; o vivo
    # dela abria o `dshow` e morria com "a camera nao abriu: pode estar em uso" (`envios_mortos` 457,
    # USB Video (1), 17:12:16). Agora cada camera gravada tem o SEU caminho de rele' e o vivo le' o
    # dele. 5 blocos de provas (A-E), incluindo a compatibilidade do bordo de UMA camera.
    "tests/test-o-do-gravador-e-por-camera.py",
    # A TROCA DE CAMERA AVISA (Reversa 036, dono 09/12/2026): trocar a camera no seletor da tela de
    # Gravacoes fechava o trecho? NAO — o quadro da camera anterior ficava na tela e nada avisava que o
    # comando estava andando. A prova mede, na tela real: a troca FECHA o trecho (nenhum <video> da camera
    # anterior sobra), o aviso de trabalho em andamento aparece com role="status" e sai sozinho, a troca nao
    # pede o catalogo, e o rotulo do seletor e' "camera" (nao "camara").
    "tests/test-a-troca-de-camera-avisa.py",
    # O NOME DA CAMERA NO SELETOR E A AGULHA DA FITA MEDIDA (Reversa 037, dono 09/12/2026 — as duas
    # lacunas que a 036 declarou fora de escopo): o seletor de camera mostrava o ID DO DISPOSITIVO
    # (`cam-device-pnp-usb-vid-534d-...`) porque lia o mapa de TIPOS, e o bordo publica o id como tipo.
    # Agora o seletor le' o NOME do catalogo (`resumo.camera_rotulo`, a mesma fonte da lista). E a AGULHA
    # da fita, que nunca tinha sido MEDIDA, e' medida nos dois regimes: B1 (a agulha do usuario nao volta
    # ao bloco do video — desvio em 4 s) e B2 (a agulha do filme acompanha o video).
    "tests/test-o-nome-da-camera-e-a-agulha.py",
    # O -10 S ATRAVESSA A BORDA DO BLOCO (Reversa 038, dono 09/12/2026: "o botao '-10s' nao esta
    # funcionando corretamente, o maximo que ele retorna e' ate o final do bloco atual"): o <video> carrega
    # UM bloco (~60 s) e o `pulo()` prendia o recuo no `Math.max(0, ...)`. O +10 s ja atravessava (o `ended`
    # do bloco emenda no proximo, `aoTerminarSlot`); o recuo nao tinha espelho. Agora o recuo do inicio do
    # bloco abre o bloco ANTERIOR e cai a `d - 7` — sem vazar do trecho nem do dia.
    "tests/test-o-dez-segundos-atravessa-o-bloco.py",
    # O TRECHO DO DIA ESCOLHIDO ABRE (dono, 09/12/2026: "selecionei o dia 08/12 … mas nao carrega" e "eu so
    # preciso que quando eu seleciono um ponto da fita pra ver, que seja carregado e comece a transmitir na
    # tela"). Trocar o dia fecha o trecho e o clique na fita APONTA o trecho para o bloco clicado (mesmo sem
    # bytes em terra: o player diz "o bordo esta' enviando" e toca quando os bytes chegam).
    "tests/test-o-trecho-do-dia-escolhido-nao-abre.py",
    # A RESPOSTA DO BORDO E POR MAQUINA (dono, 07/12/2026): o painel do HD da `bancada` mostrava o
    # "chave desconhecida" de um notebook com app antigo que anunciava como bordo da MESMA embarcacao,
    # por cima da resposta do PC de captura. As linhas de `config_aplicada_bordo` eram uma por
    # embarcacao; agora sao uma por MAQUINA (a da licenca manda, o bordo que nao se identifica so'
    # entra onde o PC de captura nao respondeu), e a tabela antiga migra sozinha no boot.
    "tests/test-a-resposta-e-por-maquina.py",
    # A CHAVE CARREGA O ENDERECO DO TERRA (dono, 07/12/2026 — rodada 030, decisao D3: *"sim, chave de
    # licenca, configuro a embarcacao com o endereco e a chave ja leva o endereco"*). O bordo NAO abre
    # porta, entao `licenca.gerar_token` poe o endereco DENTRO da chave, `ler_token` o le sem rede (e
    # recusa uma copia com um caractere trocado), o vinculo guarda chave+endereco, o destino passa a ser
    # o da CHAVE e a chave antiga continua valendo pelo endereco da instalacao. 13 provas.
    "tests/test-a-chave-carrega-o-endereco.py",
    # O ENDERECO VAI DA TELA VIVA DO ADMIN ATE A CHAVE — ponta a ponta (dono, 07/12/2026 — rodada 030). O
    # campo do endereco e' do formulario VIVO ("Nova embarcacao nesta empresa", na area da empresa), o
    # cartao da embarcacao o mostra, a chave gerada o leva DENTRO (o bordo o le sem rede) e um endereco
    # fora do http(s) e' recusado com 422 na criacao e no editar. 7 provas, servidor e navegador de verdade.
    "tests/test-a-embarcacao-e-o-endereco.py",
    # QUEM ENVIA DO BORDO USA O ENDERECO DA CHAVE (dono, 07/12/2026 — rodada 030, T003). A chave levar o
    # endereco nao bastava: o `repasse.py` (anuncio da camera + telemetria) e o `agente_de_ordens.py`
    # liam `LECSOR_LADO_TERRA_API` por conta propria e ignoravam a chave. Agora ha' UMA fonte
    # (`_base_do_terra_efetiva` no repasse; `licenca.base_do_terra` no agente) e a chave vence.
    "tests/test-o-bordo-envia-para-o-endereco-da-chave.py",
    # O INSTALADOR DO LADO TERRA (dono, 07/12/2026 — rodada 030, T009/T010/T011). D2: *"prepara para linux e
    # windows"*. Cobra o `desktop/servidor-linux/instalar-terra.sh` rodando DE VERDADE (modo ensaio): copia o
    # servidor, grava o endereco e o TLS no `ambiente` (fora do codigo), embute o mediamtx (T005, fora do
    # Docker) e monta as unidades systemd com os caminhos certos; endereco que nao e' http(s) e' RECUSADO.
    "tests/test-o-instalador-do-terra.py",
    # O VINCULO DO TERRA DO CLIENTE COM A NOSSA OPERACAO (dono, 07/12/2026 — rodada 030, T012/T013). A
    # regra do bordo, do outro lado: o terra do cliente NAO abre porta — ele PUBLICA o vinculo (URL +
    # identificacao) na nossa operacao, levando o estado DELE e o ULTIMO SINAL CONHECIDO do bordo. Sem
    # `LECSOR_VINCULO_TOKEN` do nosso lado a rota fica FECHADA; token errado recusa; publicar de novo
    # atualiza (nao duplica). Servidor de verdade. 14 provas.
    "tests/test-o-vinculo-do-terra-do-cliente.py",
    # O CANAL DE ATUALIZACAO DO TERRA + A TRILHA IMUTAVEL (dono, 07/12/2026 — rodada 030, T014/T015).
    # Nada abre porta: a operacao REGISTRA o pedido; o terra do cliente o recebe na resposta da publicacao
    # do vinculo e o app do cliente AUTORIZA (devolvendo a decisao na publicacao seguinte). A trilha e'
    # append-only e ENCADEADA — mexer no banco direto quebra a corrente. Servidor e navegador de verdade.
    # 14 provas.
    "tests/test-o-canal-de-atualizacao-do-terra.py",
    # O INSTALADOR DO LADO TERRA NO WINDOWS (dono, 07/12/2026 — rodada 030, T010). D2: *\"prepara para linux
    # e windows\"*. Roda o `desktop/servidor-windows/instalar-terra.ps1` DE VERDADE (modo `-Ensaio`) sobre um
    # pacote montado na hora: copia o servidor, grava o `ambiente.json` (endereco e TLS fora do codigo),
    # monta as TRES tarefas agendadas (API, mediamtx e o TLS quando embutido) no nome do SISTEMA e sem
    # janela, e RECUSA endereco que nao e' http(s). 14 provas.
    "tests/test-o-instalador-do-terra-windows.py",
    # O PACOTE DO TERRA NAO LEVA O RUNTIME DA BANCADA (defeito medido, 08/12/2026 — rodada 030, T010).
    # Achado: os builders montavam `servidor/` com `cp -a` do diretorio inteiro e iam junto 1,2 GB de
    # clipes de medicao (`ground/medicoes-hd/`, `ground/envios/`) e o BANCO LOCAL `db/pipeline.db` — que
    # carrega credencial de usuario de teste. Pacote de instalacao nunca leva isso. O teste roda o
    # builder do Windows e olha o .zip: 0 clipe, 0 banco, 61,6 MB (era 1,26 GB); e confere que o builder
    # do Linux exclui o MESMO runtime. 26 provas.
    "tests/test-o-pacote-do-terra-nao-leva-o-runtime.py",
    # RODADA 0.42.0 — A TELA DE GRAVACOES CABE NA JANELA (feature Reversa 009). Dono, 01/12/2026, com o
    # player aberto: *"precisa ajustar ao tamanho da tela, com o player tocando, nao tenho acesso ao
    # controle, nem consigo ver a linha do tempo, o scroll nao funciona, mas o ideal e' que nem precisasse
    # rolar a pagina"*. CAUSA-RAIZ MEDIDA na producao (Chrome real, sonda `probe0195-layout.py`), com o
    # player aberto e o trecho TOCANDO: em 1600x950 o documento ia a 1110 px (transbordo de 160), com o
    # player em 801 px e o topo da fita em 938 px; em 1366x768 (o notebook do dono) o documento ia a
    # 1011 px e o topo da fita caia em **811 px** — 43 px ABAIXO da janela, a fita inteira invisivel. NAO
    # era a ordem (a fita ja vinha abaixo do player desde a 008): era NINGUEM ceder altura — o teto fixo
    # de 70 vh no video (665 px + 136 px de caixa) empurrava a fita para fora. Agora (so' TELA, nada em
    # `ground/`): o `desenharTela()` grava `document.body.dataset.tela`; o CSS `body[data-tela="gravacoes"]`
    # deixa a `.principal` sem rolagem; o PLAYER CEDE a altura (`#hd-trecho:not(.oculto){flex:1 1 auto;
    # min-height:150px}` — o 70 vh sai) e o `<video>` e' ESTICADO na CAIXA (`grid-template-rows:
    # minmax(0,1fr)` + `object-fit:contain`, sem cortar a imagem); a fita fica sempre INTEIRA logo abaixo
    # do player e a tabela "Suas gravacoes" ganha rolagem propria (`max-height:30vh`). A prova mede as
    # DUAS janelas (1366x768 e 1600x950) com o video TOCANDO: a pagina nao rola, a fita inteira dentro da
    # janela, o controle do <video> a vista e o video dentro da caixa.
    "tests/e2e-gravacoes-cabe-na-tela.py",
    # RODADA 0.45.0 — A TELA DE GRAVACOES VIRA UM NVR: OS SEIS AJUSTES (feature Reversa 012). Dono,
    # RODADA 0.46.0 — A TELA DE GRAVACOES IGUAL AO MOCKUP CONGELADO (feature Reversa 013). Dono, 02/12/2026,
    # com a imagem `mockup-hd-player-1366x768.png`: *"tem que ser esse front!"* — e, antes: *"falta a aba de
    # linha do tempo que e' a inicial da tela de gravacoes"* e *"nas outras abas sao as listas"*. Prova: as 3
    # abas ("Linha do tempo" inicial, depois as duas listas), a fita SO' na aba dela, o cartao + a tabela das
    # duas listas, o cabecalho do player com pausa/baixar o trecho/tela cheia/voltar para a lista, a barra de
    # reproducao propria (−10 s, fita, +10 s, tempos, volume), a linha unica do trecho marcado e o "guarda ate"
    # em DATA VALIDA (o defeito medido era `guarda ate Invalid Date`). Prova VERMELHA em `b60c8f2` (17 falhas).
    "tests/e2e-a-tela-de-gravacoes-igual-ao-mockup.py",
    # 02/12/2026: *"essa tela de gravacoes nao e' o que buscamos, e o player nem funciona... o que precisamos
    # e' de algo como um app de dvr ou nvr"* + *"sem lista abaixo do player! as listas entram nas abas"*.
    # Provas: as abas ACIMA do player com a lista DENTRO de cada uma, o seletor com o NOME do catalogo (nao o
    # tipo cru), os botoes NOSSOS de pausa e de tela cheia, a tela cheia da JANELA (video + fita + controles)
    # e o cancelamento do pedido do HD ao sair da tela SEM apagar o trecho. A prova VERMELHA da rodada
    # (14 de 17 falhando) esta' em `e3fb4e0`. 17 provas.
    "tests/e2e-os-seis-ajustes-da-tela-de-gravacoes.py",
    # RODADA 0.41.0 — A LINHA DO TEMPO ABAIXO DO PLAYER, O PLAYER MAIOR E A AGULHA DE SEGUNDO A SEGUNDO
    # (feature Reversa 008). Dono, 01/12/2026: *"a linha do tempo deve ficar abaixo do player, o player deve
    # ter um pouco mais de zoom para que a agulha se mova por segundos, não por minutos"*. CAUSA-RAIZ MEDIDA
    # na producao (Chrome real, sonda `probe0192-agulha.py`): a fita do `#ldd-trilha` tem 1316 px para a
    # janela de 24 h (1440 min) -> **1 px = 65,7 s** (1 s = 0,015 px). O navegador pinta o `#ldd-cursor` em
    # pixel inteiro, entao a agulha SO' PODIA andar de minuto em minuto — nao era o `timeupdate`, era a
    # escala da fita. Agora: (a) o `#hd-linha-do-dia` vem DEPOIS do `#hd-trecho` no `app/index.html` (a
    # fita desenha abaixo do player, na mesma largura); (b) o zoom padrao e' 20 m (1 px ~ 0,9 s), com os
    # degraus 24h/2h/1h/30m/20m/5m e a regua com marca de MINUTO nos degraus finos; (c) o relogio da agulha
    # ganhou o SEGUNDO (`hhmmss`, HH:MM:SS — o `hhmm` prendia a leitura por 60 s); (d) enquanto o `<video>`
    # ativo TOCA, um `requestAnimationFrame` move a agulha no segundo (o `timeupdate` para com o video fora
    # de foco); (e) a fita nao abre vazia a direita do "agora" (`S.agoraMin` fecha a janela); (f) o teto do
    # `<video>` subiu de 60 vh para 70 vh. MEDIDO na prova: a agulha anda **0,96 px/s** (na 0.40.0, 0,015).
    # As 8 provas que clicam na fita voltam o zoom para 24h antes do clique (a fracao do dia inteiro).
    "tests/e2e-agulha-de-segundo-e-fita-abaixo-do-player.py",
    # RODADA 0.40.0 — O TRECHO QUE CHEGA *DEPOIS* DO CLIQUE TOCA (feature Reversa 007). Dono, 01/12/2026:
    # *"o player nao esta' funcionando"* + print do player em `Reproducao do trecho · 01/12/2026 00:57:00`,
    # `0:00`, sem imagem, com o texto "trecho completo em terra · 10,7 MB". MEDIDO com o bloco REAL da VPS,
    # no Chrome: o cliente clica num bloco que AINDA nao chegou em terra; o `<video>` era montado na hora com
    # `/api/hd/tocar?id=…&q=0` (0 byte) e o Chrome dava `MEDIA_ELEMENT_ERROR: Format error` — erro PEGAJOSO.
    # Quando o bloco chegava, o app trocava o TEXTO para "trecho completo em terra", mas o `usarSlot()` era
    # pulado (`P.arq` ja' era aquele arquivo) e o `<video>` ficava quebrado em 0:00 PARA SEMPRE (o bloco E'
    # tocavel: 59,99 s, frame renderiza). Correcao no APP: so' monta o `<video>` com BYTES em terra
    # (`trechoTemBytes`), e o `<video>` quebrado e' RE-MONTADO com cache-buster (`&t=<n>`, teto 3) quando os
    # bytes chegam; no TERRA, `/api/hd/tocar` de arquivo de 0 byte devolve 409 em vez de 206/416 vazio; e o
    # GRAVADOR de blocos passa a fixar `-pix_fmt yuv420p` (o `dshow` entrega 4:2:2 e o libx264 gravava
    # `High 4:2:2` — Firefox/Safari nao decodificam, e o proprio Chrome errava a duracao no arquivo cru).
    # Provas novas: (1) a jornada de tela do trecho que chega depois; (2) a recuperacao do `<video>` podre;
    # (3) a rota nunca servir corpo vazio; (4) o gravador em 4:2:0.
    "tests/e2e-trecho-que-chega-depois.py",
    "tests/e2e-player-se-recupera-do-erro.py",
    "tests/test-tocar-sem-bytes.py",
    "tests/test-bloco-em-4-2-0.py",
    # RODADA 0.39.0 — O PLAYER NAO VAZA DA TELA DE GRAVACOES + A AGULHA ACOMPANHA O VIDEO (feature Reversa
    # 006). Dono, 30/11/2026: *"quando retorno da pagina 'Gravacoes' e vou para 'Visualizar', as paginas sao
    # 'misturadas'"* e *"a agulha precisa movimentar para acompanhar o andamento do video"*. O `#hd-trecho`
    # (o player) e IRMAO do `#palco` — fica FORA dos conteineres de tela —, e o `desenharTela()` escondia o
    # `#hd-filtro`/`#hd-linha-do-dia` fora de `gravacoes` mas NAO o player (so' o `desenharTrecho()`, no ramo
    # de gravacoes, o ligava). Agora o `desenharTela()` esconde o player fora de gravacoes, PAUSA o <video>
    # ao sair e RETOMA ao voltar; e o `timeupdate` do <video> leva a agulha (`#ldd-cursor`) junto. Prova:
    "tests/e2e-o-player-nao-vaza-de-tela.py",
    # RODADA 0.38.0 — A REPRODUCAO CONTINUA SEM TRAVAR (feature Reversa 005). Dono, 30/11/2026: *"quando
    # passa para o outro bloco a imagem para pra carregar, o buffer tem que acontecer enquanto o bloco
    # anterior esta' sendo transmitido"*. A causa era NOSSA, no player: `desenharTrecho()` recriava o
    # `<video>` a cada troca de bloco e so' pedia o proximo no fim do atual. Agora sao DOIS `<video>` (um
    # na tela, um oculto), o proximo bloco e' BAIXADO INTEIRO (blob) enquanto o atual toca e a emenda e'
    # TROCA DE VISIBILIDADE (sem recriar elemento, sem pedir `src` novo). Prova de tela nova:
    #  (1) `tests/e2e-reproducao-continua-sem-travar.py` — mede os dois `<video>`, o buffer do proximo no
    #      oculto e a emenda por visibilidade (o mesmo par de elementos). As provas do play (0.34.0) e do
    #      radar (0.33.0) passam a olhar o `<video>` ATIVO (`.video-trecho.na-tela`), nao o primeiro.
    #  (2) A fita continua da 0.37.0 e as provas do play (0.34.0) / do radar (0.33.0) seguem na suite —
    #      so' passaram a olhar o `<video>` ATIVO (`.video-trecho.na-tela`).
    "tests/e2e-reproducao-continua-sem-travar.py",
    # RODADA 0.37.0 — A LINHA DO TEMPO VIRA UM DVR/NVR DE VERDADE, COM A FITA CONTINUA (dono,
    # 30/11/2026: *"te enviei alguns modelos de linha do tempo, a que temos hoje nao e' o que quero"* e,
    # depois de escolher o modelo 3, *"a gravacao deve ser continua, mesmo que seja gravado em blocos, na
    # linha do tempo nao deve ter a divisao dos blocos"*). A GRADE DE BOTOES (24 horas + 60 minutinhos)
    # SAIU: a linha do tempo passa a ser UMA FITA, com a regua de horas, o trecho gravado como faixa
    # costurada, o cursor, a selecao por arraste e o zoom 24h/2h/1h/30m. Duas provas novas:
    #  (1) `tests/test-fita-continua.py` — recorta as funcoes REAIS da fita de `app/app.js` e roda no
    #      Node: 120 blocos seguidos viram UMA faixa e o buraco de UM bloco NAO abre emenda (e' o pedido
    #      literal do dono); um vao de verdade abre duas;
    #  (2) `tests/e2e-dvr-linha-do-tempo.py` (reescrito) — a prova de TELA da fita: as faixas costuradas,
    #      o buraco de um bloco que nao vira emenda, o zoom que muda a janela, o clique que puxa o trecho
    #      e o arraste que marca o trecho para baixar.
    "tests/test-fita-continua.py",
    # RODADA 0.36.0 — O INTERVALO CONTINUO (dono, 30/11/2026: *"no cliente, gravacoes, nao quero por
    # blocos, preciso que seja continuo"*). O terra pede ao bordo TODOS os blocos do periodo e os junta
    # num MP4 so' (`ffmpeg -f concat`), para o cliente baixar o intervalo de uma vez — e DIZ o que
    # faltou, quando faltar. Reusa o canal do bordo (`hd_pedidos`): nenhuma porta nova em campo.
    "tests/test-intervalo-continuo.py",
    # O PORTAO DA NOTA DE RELEASE. O defeito ja' voltou DUAS vezes (0.34.0 e 0.36.0): a nota saiu com
    # `\n` a vista porque o literal foi escrito com uma camada a mais de escape. A correcao nao e' um
    # lembrete — `tools/publicar-releases.py` passou a RECUSAR publicar a versao nova com a nota ilegivel
    # (`nota_esta_legivel`), e este teste prende o portao (e prova que ele PARA sem falar com o GitHub).
    "tests/test-nota-de-release-nao-sai-com-escape.py",
    # RODADA 0.35.0 — O ACERVO NAO PODE MORAR DENTRO DO APLICATIVO (dono, 30/11/2026: *"no cliente,
    # gravacoes, nao quero por blocos, preciso que seja continuo, e onde estao as gravacoes anteriores?
    # ficou o final de semana inteiro gravando e nao posso ver nada"*). MEDIDO no banco real
    # (`saude_bordo`, bordo `DESKTOP-78DSH57`): o bordo tinha 3.998 blocos (27/11 16:25 -> 30/11 10:46)
    # e o acervo ZEROU na subida 0.30.0->0.31.0 (30/11 10:46:51) e de novo na 0.31.0->0.34.0 (13:13:07):
    # o acervo morava em `resources/servidor/ground/hd`, DENTRO do pacote, e a instalacao substitui a
    # pasta do aplicativo. Duas provas novas:
    #  (1) `tests/test-acervo-fora-do-app.py` — o padrao passa a ser a pasta do USUARIO (fora do app),
    #      `migrar_acervo_antigo()` MOVE o acervo da pasta antiga (nada e' apagado) e `indice()` agrupa
    #      o acervo por dia (a resposta a "onde estao as gravacoes anteriores?");
    #  (2) `tests/test-catalogo-do-hd-guarda-o-acervo.py` — o terra guarda o `indice` do acervo, o corte
    #      por CARACTERE (que quebrava o JSON na tela) virou corte por ITEM e a migracao cria a coluna
    #      `indice` na instalacao que ATUALIZA.
    "tests/test-acervo-fora-do-app.py",
    "tests/test-catalogo-do-hd-guarda-o-acervo.py",
    # RODADA 0.34.0 — A TELA DE GRAVACOES VIRA UM CAMINHO SO' (dono, 30/11/2026, com a tela aberta:
    # *"isso esta' muito confuso, nao precisa tambem dessa lista no bloco abaixo 'Gravado a bordo...', e o
    # player continua nao funcionando"*). O dono mandou tirar os TRES caminhos redundantes para a mesma
    # coisa: (a) a barra de filtro `de…ate'` + os 4 atalhos; (b) a lista "Gravado a bordo" (a tabela do HD
    # do bordo). O que fica e' UM caminho: o DIA (passo + campo + "hoje") e a LINHA DO TEMPO (o DVR), mais
    # a lista do que o CLIENTE gravou ("Suas gravacoes"). Decisoes do dono: D1 = "sai a barra de/ate'
    # inteira"; D2 = esta tela mostra "apenas gravacoes feitas pelo cliente"; D4 = o bordo avisa sozinho
    # quando grava bloco que nao abre. As tres provas foram REESCRITAS para a especificacao nova:
    #  (1) `tests/e2e-pagina-unica-de-gravacoes.py` — a pagina abre com o DIA e SEM o filtro `de…ate'`,
    #      desenha UMA tabela (a do cliente, "Suas gravacoes") e o aviso de bloco ilegivel do bordo;
    #  (2) `tests/e2e-tela-do-radar-hd-do-cliente.py` — o cliente acha o trecho do radar na linha do tempo,
    #      toca no player, BAIXA o trecho inteiro e o pedido novo vira pedido de verdade no lado terra;
    #  (3) `tests/e2e-play-do-trecho-e-seletor-sem-digitar.py` — o DIA sem digitar (passo + calendario), e
    #      o play: player aberto, 200 + arquivo inteiro, `Range`, o `<video>` que nao reinicia e o trecho
    #      que ainda ESTA' CHEGANDO (D4).
    "tests/e2e-pagina-unica-de-gravacoes.py",
    "tests/e2e-tela-do-radar-hd-do-cliente.py",
    "tests/e2e-play-do-trecho-e-seletor-sem-digitar.py",
    #  (4) `tests/e2e-observador-do-radar.py` — a pagina "Gravacoes" do OBSERVADOR (Petrobras/IBAMA)
    #      tambem e a linha do tempo: o nome da EMBARCACAO mora no cabecalho do DIA e o minuto
    #      gravado de cada empresa aparece na hora certa (antes, a lista "Gravado a bordo" dizia de
    #      qual embarcacao era e essa lista saiu).
    "tests/e2e-observador-do-radar.py",
    # RODADA 0.31.0 — O BORDO QUE NAO LIGA A CAMERA E A FILA DE ORDENS ORFA (dono, 30/11/2026, depois de
    # 2 dias de bordo ligado: *"aparentemente esta' gravando e tem 3868 blocos no hd, porem, tento
    # religar as cameras no painel do cliente e a resposta que tenho e' a seguinte: 'a maquina de captura
    # nao concluiu o pedido (sem resposta)'"*). Duas provas:
    #  (1) `tests/test-bordo-que-nao-liga-a-camera.py` — a PROVA VERMELHA do defeito de campo: um banco no
    #      schema ANTIGO (sem a coluna `pid_criado_em`), a PRIMEIRA leitura do caminho vivo
    #      (`ligar_camera -> ao_vivo -> _camera_em_uso`) morria com `no such column: pid_criado_em`
    #      (42.958x em `D:\logs\api-erro.log`) e a API FECHAVA a conexao sem responder
    #      (`RemoteDisconnected`). A migracao (`garantir_schema`) so' era chamada em `iniciar()` e
    #      `listar()` — nunca no caminho que o bordo usa. Agora ela roda no caminho vivo e no boot, e
    #      NENHUM pedido termina sem resposta (500 com o motivo escrito).
    #  (2) `tests/test-fila-de-ordens-e-reaper.py` — a ORDEM QUE NUNCA E' ATENDIDA: 12 ordens `iniciar`
    #      paradas em `estado='pedido'` (a ultima de 27/11 16:21:32Z) porque o bordo le' a FLAG
    #      (`/api/estado-desejado`) e nunca mais pergunta a fila antiga (`/api/ordens`). O vigia do terra
    #      (`SEGUNDOS_SEM_RESPOSTA = 30`) fechava a sessao do CLIENTE por causa dela, com o bordo VIVO e
    #      gravando. A LEITURA DA FLAG passa a valer como ENTREGA da ordem (com hora, auditoria inteira).
    "tests/test-bordo-que-nao-liga-a-camera.py",
    "tests/test-fila-de-ordens-e-reaper.py",
    # RODADA 0.32.0 — O PLAYER QUE NAO ABRIA (dono, 30/11/2026: "essa tela de gravacoes nao e' o que
    # buscamos, e o player nem funciona"): o gravador usa o muxer `tee` (para tambem alimentar o rele' do
    # ao vivo) e o `tee` NAO pede o cabecalho global ao encoder — o bloco saia com o `avcC` VAZIO (sem
    # SPS/PPS) e NENHUM decodificador abria (medido: `avcC` de 8 bytes no bloco real da VPS, `ffprobe`
    # "could not find codec parameters"). O `-flags +global_header` entra no comando do gravador.
    #  (1) `tests/test-bloco-do-bordo-toca.py` — a PROVA VERMELHA: o comando do app, rodado com o ffmpeg
    #      do proprio produto, tem de gerar bloco com SPS/PPS no `avcC` e decodificar; o CONTROLE sem a
    #      flag reproduz o defeito e prova que a prova pega a regressao.
    #  (2) `tests/test-trecho-cortado-nao-vira-historico.py` — bloco ABERTO nao e' acervo: o bordo nao
    #      manda pedaco (o cliente recebeu 2.621.468 B de um bloco de 11.136.572 B) e o lado terra recusa
    #      trecho cortado / sem SPS/PPS em vez de marcar "pronto em terra".
    "tests/test-bloco-do-bordo-toca.py",
    "tests/test-trecho-cortado-nao-vira-historico.py",
    # RODADA 0.33.0 — A TELA DE GRAVACOES COMO UM DVR/NVR E A REGRA J5 (dono, 30/11/2026: "essa tela de
    # gravacoes nao e' o que buscamos ... o que precisamos e' de algo como um app de dvr ou nvr", "a
    # visao de dvr/nvr e' apenas para o radar de oleo/flir, nao para cameras comuns").
    #  (1) `tests/e2e-dvr-linha-do-tempo.py` — a PROVA DE TELA (reescrita na 0.37.0 para a FITA CONTÍNUA):
    #      o trecho GRAVADO clicavel puxa aquele bloco do computador de captura e abre o player — o "play"
    #      que antes nao existia na tela. (A grade de horas/minutos da 0.33.0 saiu na 0.37.0.)
    #  (2) `tests/test-j5-saida-da-tela-apaga-o-gravado.py` — A REGRA DO DONO ("quando ele desligar o
    #      sistema ou sair da tela os arquivos serao apagados"): a tela manda DUAS saidas no `pagehide` e o
    #      lado terra guarda UMA por e-mail; quando a que sobreviveu era a do "encerrar", o ramo fechava a
    #      transmissao e NAO apagava o arquivo gravado em terra nem auditava `cliente_saiu_da_tela`.
    "tests/e2e-dvr-linha-do-tempo.py",
    "tests/test-j5-saida-da-tela-apaga-o-gravado.py",
    # RODADA 0.30.0 — UM PID SOZINHO NAO E' IDENTIDADE: o gravador do HD voltava a morrer por `signal 15`
    # (dono, 27/11/2026: *"4 blocos no hd e o gravador nao esta' de pe'"*, com o `gravador.log` mostrando
    # 4x `Exiting normally, received signal 15`). MEDIDO nesta bancada: `os.kill(pid, 0)` no **Windows
    # MATA** o processo (chama `TerminateProcess`) — entao TODA checagem de vida do gravador derrubava o
    # laco que estava conferindo e o `_subir_gravador` dizia "ja' estava de pe'". A rodada passa a matar
    # por IDENTIDADE `(pid, hora de criacao)` (pid reciclado = nao e' o nosso = nao se mata), conserta o
    # `parar()` que derrubava o ffmpeg do gravador por pid velho de linha, e faz a ESCOLHA DO HD
    # sobreviver a atualizacao (a escolha de `D:\` sumia ao passar de 0.28.1 para 0.29.0).
    "tests/test-identidade-de-processo.py",
    # RODADA 0.29.0 — O GRAVADOR E' O DONO DA CAMERA DO RADAR: O RELE' E O SUPERVISOR (incidente do dono,
    # 27/11/2026: no app de captura, *"radar - parado - 5 bloco(s) no HD - a gravacao full-time esta'
    # ligada (desejo do admin), mas o gravador NAO esta' de pe'"*). A causa foi MEDIDA: o `gravador.log`
    # tem 5 execucoes do ffmpeg e as 5 terminam em `received signal 15` — o app MATAVA o gravador porque
    # o vivo abria a MESMA camera (`liberar_camera()` mata quem tem `video=<camera>` na linha de comando),
    # e depois o laco morreu calado sem ninguem reerguer. Agora o gravador publica o fluxo que ja'
    # comprimiu no mediamtx local e o vivo LE' dali (relé, um encode so'), o `liberar_camera` nao encosta
    # no gravador, e um supervisor reergue o laco com o desejo ligado. A MESMA rodada fecha o defeito da
    # qualidade (dono, 3ª vez: *"quando altero a qualidade e aplico, ela nao persiste, retorna a
    # anterior"*): o bordo passa a contar o alvo no estado real e o menu do admin le' a config PUBLICADA.
    "tests/test-rele-do-gravador-e-supervisor.py",
    "tests/test-alvo-do-bordo-chega-no-terra.py",
    # RODADA 0.28.0 — A TELEMETRIA EVIDENTE, O DISCO ESCOLHIDO E O PLAY DO TRECHO (dono, 27/11/2026:
    # "a telemetria do pc de captura precisa estar evidente no dashboard do admin, note que não tem disco
    # e nem rede" · "precisamos definir qual disco e quanto dele será utilizado para gravação" · "preciso
    # poder selecionar data e hora, não ter que digitar" · "não aparece nada para dar play na gravação, eu
    # deveria poder dar play e ver em tempo real com barra de linha do tempo"). D1..D6 = sim / GB / depende
    # do nº de discos / do bordo em tempo real / contínua / completo. O cartão do admin passa a mostrar o
    # DISCO da gravação e a REDE; o admin escolhe o disco e a cota em GB de uma lista que o PRÓPRIO PC de
    # captura mediu; o cliente escolhe o período clicando (calendário + hora + minuto + atalhos) e toca o
    # trecho com linha do tempo — o bloco sai MP4 FRAGMENTADO, então o play toca o que já chegou (D4).
    "tests/test-escolha-do-disco-e-cota-do-hd.py",
    "tests/test-o-fuso-do-bloco-e-do-dono.py",
    "tests/test-as-cameras-que-gravam-e-o-admin.py",
    "tests/e2e-o-painel-do-hd-e-das-cameras.py",
    "tests/test-ffmpeg-sem-janela-no-bordo.py",
    # (o `e2e-play-do-trecho-e-seletor-sem-digitar.py` da 0.28.0 foi REESCRITO na 0.34.0 e esta' na lista
    #  no topo, com as outras duas provas daquela rodada — sem filtro `de…ate'`, so' o DIA)
    "tests/e2e-saude-do-bordo-no-admin.py",
    # RODADA 0.27.1 — O GRAVADOR DO HD VOLTA A LER O CADASTRO NO PYTHON EMBUTIDO (dono, 27/11/2026:
    # "no sistema do admin: 'o hd de bordo continua nao gravando as imagens do radar de oleo'" e "no app
    # de bordo: 'radar - gravando - 0 bloco(s) no HD'"). O log do gravador entregou a causa:
    # "nao consegui ler o cadastro desta maquina (ModuleNotFoundError: No module named 'api')". O
    # `python312._pth` do Python embutido do pacote nao poe a pasta do script no `sys.path`, entao o
    # `import api` do laco explodia e o gravador saia na primeira linha (0 blocos, sem `gravador.log`).
    # A mesma rodada faz a TELA parar de mentir: "gravando" agora e' a MEDIDA (`gravando_agora()`), nao
    # o desejo do admin — no bordo, no `/api/bordo` e no catalogo que vai para terra.
    "tests/test-o-gravador-fala-com-o-cadastro-no-python-embutido.py",
    "tests/e2e-dashboard-de-verdade-e-card-compacto.py",
    # RODADA 0.27.0 — O APP DO PC DE CAPTURA ANTIGO E O PSUTIL DENTRO DO PACOTE (dono, 26/11/2026:
    # "gravação contínua: publicada LIGADA — o bordo: ligada (ligada, mas esta maquina nao tem dispositivo
    # de video configurado (LECSOR_HD_DISPOSITIVO): nada sera' gravado) ... precisamos resolver isso" e
    # "para termos as informações de cpu, memória e rede, precisamos instalar o psutil"). Medido: o PC de
    # captura (DESKTOP-78DSH57) reporta `versao_app: 0.25.0` e `nao_medido` = "sem psutil neste Windows".
    # O produto passou a DENUNCIAR o app antigo (nomeando as duas versoes) e o psutil viaja DENTRO do
    # pacote — o python que o cliente recebe mede CPU, memoria e rede.
    "tests/test-psutil-no-portatil.py",
    "tests/test-versao-do-bordo-e-publicada.py",
    # RODADA 0.26.0 — o HD full-time do radar acha o dispositivo pelo TIPO/NOME do admin e diz o motivo
    # nas duas telas. (A prova existia desde a 0.26.0 mas nao estava na lista — entrou aqui.)
    "tests/test-o-hd-acha-o-dispositivo-do-radar.py",
    # RODADA 0.23.0 — O AO VIVO DO ADMIN LIGA E PARA, E O MONITORAMENTO DIZ SE ESTA' GRAVANDO A BORDO
    # (dono, 26/11/2026: "eu devo poder ligar e parar a camera tambem, 'imagens gravadas a bordo' nao faz
    # sentido, so' preciso no monitoramento saber se esta' sendo gravado a bordo, nao preciso ver as
    # imagens" — decisoes "2.A" e "sim, botao ligar/desligar + indicador"). A tela "Imagens gravadas a
    # bordo" SAIU do admin (as rotas `/api/hd/*` ficam: sao as do cliente e do observador), o admin abre a
    # MESMA sessao do cliente no ao vivo (ele e' a plateia: fechando, a camera para) e a gravacao continua
    # do radar ganhou botao no cartao da embarcacao (o admin publica, o BORDO aplica no HD dele).
    "tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py",
    "tests/e2e-ao-vivo-do-admin-liga-e-para.py",
    # RODADA 0.22.0 — O TIPO LIDO A TELA, A TELA SEM PISCAR E A VARREDURA A PEDIDO (dono, 26/11/2026:
    # "eu aplico novo tipo a camera, mas nao esta persistindo" · "quando a pagina atualiza, parece que
    # remonta toda a pagina ... a pagina 'pisca' e eu perco o que estou fazendo" · "nesta tela preciso
    # tambem de um botao para refazer varredura ... apenas inclui as que nao estao aparecendo, nao
    # remonta tudo pra nao perder as configuracoes ja feitas"). O tipo NUNCA deixou de gravar: quem
    # mentia era a LEITURA (`arvore_do_painel` lia as cameras sem a coluna `tipo`). A acao do usuario
    # atualiza so' o cartao afetado e o auto-refresh nao repinta a tela de trabalho.
    "tests/test-tipo-lido-do-banco.py",
    "tests/test-varredura-a-pedido.py",
    "tests/test-tela-sem-piscar-e-varredura.py",
    # RODADA 0.21.0 — MAIS QUALIDADE DE ENVIO E MENOS TELA (dono, 26/11/2026: "inclua no plano mais
    # possibilidades de qualidade de envio, 2mbps, 2,5mbps e 3mbps" · "o bloco de seleção de qualidade
    # de envio sumiu da tela de configuração de bordo" · "se eu consigo editar empresa, embarcação e
    # câmeras em 'Empresas e configuração', é necessário 'Configuração do bordo'?" · "precisamos deixar
    # tudo mais simples"): a lista FECHADA passou a ter 3,0 / 2,5 / 2,0 Mbps e virou UMA fonte so' (o
    # servidor na frente, o admin derivando dela), o TETO da embarcação foi para o cartão da embarcação
    # e a tela "Configuração do bordo" saiu do menu.
    "tests/test-lista-de-alvos-igual-ao-servidor.py",
    "tests/e2e-qualidade-e-teto-em-empresas.py",
    # RODADA 0.20.0 — DASHBOARDS NO PADRAO DOCK CHECK (dono, 25/11/2026: "tanto o dashboard do admin
    # quanto o do app de captura continuam horriveis, precisa ser algo mais proximo desse do Dock
    # Check"): a leitura unica do admin (`/api/frota-resumo`, SO' ADMIN) com fileira de KPI, a
    # disponibilidade MEDIDA de 7 dias (retrato a retrato), o diagnostico de conexoes e os alertas com
    # "o que fazer" — e o painel do bordo vestindo a MESMA linguagem (`fronts/dashboard.css`).
    "tests/test-dashboard-frota.py",
    # (A TELA "Imagens gravadas a bordo" do admin, da 0.20.0, SAIU na 0.23.0 — por decisao do dono. As
    # ROTAS `/api/hd/*` seguem no ar: sao as do cliente "Radar de oleo (HD)" e do observador
    # Petrobras/IBAMA. A prova da rodada cobra isso.)
    # RODADA 0.18.0 — CAMERA IP: o ENDERECO (IP) e o SEGREDO da camera de rede vivem NO PC DE CAPTURA
    # (dono, 25/11/2026: "senha nao pode vazar, tem que tudo ficar no bordo, entao nao vamos poder
    # inserir nem o ip no admin"). A maquina de captura cadastra/edita/remove a camera de rede; o admin
    # (lado terra) ve so' o nome. Cadastro remoto (sem a maquina se declarar) continua recusado.
    "tests/test-camera-ip-no-bordo.py",
    # RODADA 0.17.0 — a TELA CHEIA leva a contagem e o botao junto (era pedida no <video>, e o card e o
    # aviso sao IRMAOS dele: a sessao morria sem o cliente ter onde clicar); RECARREGAR a pagina nao
    # derruba mais a transmissao (`pendente` + carencia de 8 s, cancelada pelo batimento de volta); e a
    # proporcao da grade passa a ser a MEDIANA (a MENOR encolhia todas as celulas com uma camera parada)
    "tests/e2e-tela-cheia-e-pausa.py",
    "tests/e2e-recarga-nao-derruba.py",
    # RODADA 0.15.0 — o card do controle vira UMA linha de 34 px e a imagem para de encolher (inclusive ao
    # reconectar), a grade passa a aproveitar o espaco e a remedir sozinha (ResizeObserver), o BORDO MUDO
    # (> 180 s sem sinal) encerra a sessao no lado terra, e o /bordo ganha o DASHBOARD DE VERDADE (as 4
    # curvas: cpu, memoria, disco e rede)
    "tests/e2e-dashboard-de-verdade-e-card-compacto.py",
    "tests/e2e-grade-usa-todo-o-palco-e-menu.py",
    "tests/e2e-imagem-sem-faixa-preta.py",
    # RODADA 0.14.0 — a imagem nao muda de tamanho no redesenho, "Parar transmissao" volta clicavel, os
    # dois dashboards (bordo e admin) e a telemetria do PC de captura (cpu/memoria/disco/rede, individual
    # e global)
    "tests/e2e-tamanho-fixo-dashboards-e-telemetria.py",
    # RODADA 0.13.2 — a imagem da grade nao pode ser cortada (o dono: "preciso das imagens inteiras") e o
    # rodape baixou para so' a linha de direitos
    "tests/e2e-imagem-da-grade-nao-corta.py",
    # RODADA 0.13.1 (ja' entra na suite)
    # a janela de 60 s ao sair da tela ao vivo (o batimento so' vale na GRADE) + o card ABAIXO da imagem
    "tests/e2e-janela-ao-sair-da-tela.py",
    # AS NOVAS DA 0.13.0
    # D3 do dono: a flag de transmissao se sustenta so' na sessao de quem assiste (nao ha "ligar" do admin)
    "tests/e2e-flag-de-audiencia.py",
    # saude e desempenho na area unica, e a chave da licenca NUNCA sai inteira (P0 de seguranca)
    "tests/e2e-saude-e-desempenho-na-area.py",
    # contagem regressiva, aviso do ultimo minuto, silencio-desliga (D2) e o botao "Reconectar"
    "tests/e2e-contagem-aviso-e-reconectar.py",
    # o botao de gravar na GRADE do cliente: grava o que JA' CHEGOU (D4) e o mp4 fica no disco
    "tests/e2e-gravacao-no-cliente.py",
    # O QUE A 0.12.0 JA' PROVAVA (mesmas rotas)
    "tests/e2e-admin-unificado.py",
    # CHAVE DE LICENCA (rodada 0.10.0)
    "tests/test-licenca-de-ativacao.py",
    "tests/test-licenca-do-bordo.py",
    "tests/e2e-licenca-no-admin.py",
    "tests/e2e-app-ativado-por-licenca.py",
    "tests/test-licenca-nao-vaza.py",
    "tests/test-licenca-isola-embarcacao.py",
    # escopos de cliente (Fase 1)
    "tests/test-escopos-de-acesso.py",
    "tests/e2e-escopo-no-admin.py",
    # varredura / cadastro automatico (Fase 2)
    "tests/e2e-varredura-do-bordo.py",
    # cadastro do bordo nao se perde (Fase 3)
    "tests/test-fluxo-no-lado-terra.py",
    # observador / Petrobras (Fase 4)
    # (as duas provas do observador foram REESCRITAS na 0.34.0 — a lista "Gravado a bordo" saiu e a
    #  pagina virou a linha do tempo que nomeia a embarcacao — e estao' na lista no topo)
    # RODADA 0.24.0 — "as telas 'Gravacoes' e 'Radar de oleo (HD)' podem ser uma pagina apenas
    # 'Gravacoes'" (dono, 26/11/2026): a pagina unica (bloco do bordo + bloco de terra), o filtro por
    # data e hora valendo nos dois, e o pedido/baixar do bordo seguindo na mesma tela.
    # (as duas provas da 0.24.0 foram REESCRITAS na 0.34.0 — o filtro `de…ate' e a lista "Gravado a bordo"
    #  sairam — e estao' na lista no topo, junto do `e2e-play-do-trecho-e-seletor-sem-digitar.py`)
    # RODADA 0.24.0 — os QUATRO TIPOS DE CLIENTE: o tipo e' DERIVADO dos vinculos (`escopo_do_cliente`)
    # e a prova mede, contra o servidor, o que cada um dos 4 usuarios enxerga (1 embarcacao / algumas /
    # todas da empresa / todas as empresas) — inclusive o HD do bordo e o historico de terra.
    "tests/test-os-4-tipos-de-cliente.py",
    # RODADA 0.25.0 — O PEDIDO DE TRECHO QUE O BORDO NAO RESPONDE (dono, 26/11/2026: "esse 'chegando...'
    # parece que está travado"). O pedido vencido vira `sem_resposta` com motivo (nao fica pendurado nem
    # e' apagado: historico + auditoria), a tela mostra a idade e oferece pedir de novo, e o painel do
    # bordo ocupa a largura toda, diz "nao medido" com o motivo e mostra o boot no Windows.
    "tests/test-pedido-do-hd-sem-resposta.py",
    # RODADA 0.19.0 — O OBSERVADOR FILTRA POR TIPO, NAO POR NOME (dono, 25/11/2026: "petrobras ou ibama
    # pode acessar ... mas apenas do radar de oleo e camera flir se tiver"). A camera ganha a coluna
    # `tipo` (camera|radar|flir); o radar pelo TIPO aparece mesmo sem "radar" no nome; a FLIR aparece; a
    # camera com "radar" no NOME mas tipo 'camera' NAO aparece. A migracao faz o backfill pelo nome.
    "tests/test-observador-por-tipo.py",
    # o que a 0.8.0 ja' provava e passa por estas rotas
    "tests/test-papeis-de-config.py",
    "tests/test-cadastro-so-pelo-admin.py",
    "tests/test-app-unico-por-papel.py",
    "tests/e2e-cadastro-de-camera-salva-no-banco.py",
    "tests/e2e-config-do-bordo-vinda-de-terra.py",
    "tests/e2e-tela-do-captura-so-cadastra.py",
    "tests/e2e-admin-configura-e-bordo-obedece.py",
    "tests/e2e-saude-do-bordo-no-admin.py",
    "tests/e2e-flag-de-estado-liga-a-camera.py",
    # O PC DE CAPTURA SEM LOGIN, COM O PAINEL PROPRIO E PUBLICANDO SOZINHO (dono, 23/11/2026: *"inseri a
    # chave de acesso no app no computador de captura, depois me pede email e senha ... após o reconhecimento
    # da licença não deveria precisar fazer mais nada"*). Ele ficou FORA desta lista desde então e apodreceu
    # em silêncio: em 01/12/2026 estava com 3 provas vermelhas desde ANTES da 0.42.0 (o painel mede o
    # "gravando" pelo bloco mais novo — dono, 27/11/2026 —, e o texto do `abrirComWindows` mudou no P3 de
    # 26/11/2026). As expectativas foram alinhadas ao contrato vigente e o teste ENTRA aqui para não voltar a
    # apodrecer: a lista é escrita à mão e prova fora dela não é prova.
    "tests/test-bordo-sem-login-e-autonomo.py",
    # O APP TEM DE ABRIR (19/11/2026: `hd` fora do `try` derrubava o arranque) — e, desde 01/12/2026, os
    # DOIS `spawn` do `desktop/servidor.js` tem de esconder a janela de console (`windowsHide`: sem ele o
    # Windows abre uma janela por filho, e a reabre a cada reinicio, num PC de bordo sem ninguem olhando).
    "tests/test-app-sobe-o-servidor-local.py",
    # A TELA DE GRAVACOES COM OS COMPONENTES DO MOCKUP NO LUGAR E A FITA MARCANDO SO' O ARRASTADO (feature
    # Reversa 014, rodada 0.47.0). O dono devolveu a 0.46.0 com cinco recortes numerados do mockup congelado
    # (*"nao, nao esta' com o layout novo, onde estao esses componentes?"*) e respondeu C-01..C-05. A prova
    # cobre o seletor de camera visivel, a pausa na BARRA (nao no cabecalho), os rotulos de "baixar o trecho
    # (N min)" e "tela cheia", o "baixar" apontando para o TRECHO MARCADO (R-C04), o arrasto no zoom de 20m
    # marcando so' o arrastado (o defeito medido: `Number(null) === 0` fazia a fita saltar para 00:00 e marcar
    # o acervo inteiro — o print do dono), o trecho que nao abre SUMINDO da fita (R-C02), "assistir dali"
    # abrindo o bloco marcado num clique (R-C01), o trecho que chega abrindo sozinho em ate' 6 s e a lista
    # com o rotulo da camera em vez do id cru do dispositivo.
    "tests/e2e-a-tela-de-gravacoes-como-o-dono-pediu.py",
    # A FITA MARCA O QUE O CLIENTE ARRASTA, AS ABAS FUNCIONAM COM O PLAYER ABERTO E O CABECALHO E' O DO PRINT
    # (feature Reversa 015, rodada 0.48.0). O dono devolveu a 0.47.0: *"nao consigo selecionar o trecho que
    # quero gravar/baixar, as abas 'Gravado do HD' e 'Gravado ao Vivo' nao funcionam, o player esta' ainda bem
    # diferente da imagem do print"*. A prova cobre as 9 lentes: a faixa "gravado" RECORTADA na janela (era
    # desenhada com o minuto do DIA numa escala de JANELA — 42 631 px comecando em x = -41 407 no zoom de 20m),
    # o arrasto marcando o minuto DEBAIXO DO PONTEIRO (a janela congelada no `pointerdown` era a do CURSOR, e o
    # `janelaDaFita()` so' honrava o congelamento DURANTE o gesto: arrasto em x 574..899 saia com a faixa em
    # x 791..1116), a faixa marcada desenhada no lugar do arrasto, o "baixar o trecho" apontando para o TRECHO
    # MARCADO (antes saia `<a download>` SEM href), as abas trocando a tela COM O PLAYER ABERTO (antes o clique
    # mudava o estado e nao a tela — o estado exato do print do dono), o "sair" no canto superior direito, o
    # campo de data preenchido, a fita sem a linha de legenda e com a nota curta do print, e a tela sem erro.
    "tests/e2e-a-fita-o-cabecalho-e-as-abas-como-o-print.py",
    # RODADA 0.49.0 — A TELA FIXA, O CLIQUE NA FITA E O BAIXAR DO TRECHO (dono, 02/12/2026, sobre a 0.48.0 no ar,
    # com o print da tela: *"precisa ficar tudo fixo na tela, quando clico na faixa o player fecha, esta' cheio
    # de bugs, o botao de baixar o trecho tambem nao funciona, precisa fazer os testes corretamente!"*). A prova
    # `tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py` mede as QUATRO coisas ligadas ao mesmo
    # defeito de interacao: a pagina sem rolagem com a fita inteira na janela e a GEOMETRIA que nao pula quando o
    # player abre ou quando um clique redesenha a tela; o CLIQUE NA FITA que nao troca o trecho do cliente por um
    # bloco sem bytes (era o "player fechando": sem bytes a caixa do video esconde) e nao apaga o trecho marcado
    # (o clique zerava `S.selecao`/`S.intervalo` e a barra de acoes fechava — 50 px de pulo na fita); o "BAIXAR O
    # TRECHO" que so' ganha `href` quando o trecho esta' em terra (antes o link nascia junto com o PEDIDO e a API
    # respondia 404 "trecho nao esta' pronto em terra" — o "nao funciona" do dono) e que, sem o arquivo, nao e'
    # um beco sem saida; e o DOWNLOAD de verdade (200 + bytes + Content-Disposition).
    "tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py",
    # RODADA 0.50.0 — O PLAYER NO PALCO DA TELA DE GRAVACOES (feature Reversa 017). Dono, 02/12/2026, sobre a
    # 0.49.0 no ar: *"pra mim nao mudou nada na tela de gravacoes, a tela esta' com pouco espaco para a
    # imagem, parece que ela e' o que menos importa na tela, quando e' o contrario"*. MEDIDO na tela real (a
    # sonda `sonda-017-layout.py`, com o trecho TOCANDO): a imagem do radar entregava 391x220 = **8,2% da
    # AREA** (28,6% da altura da caixa) e a caixa ficava **346 px de preto de cada lado**; o topo gastava
    # 160 px e a fita 168 px. O espaco saiu da FITA (168 -> 136 px), do TOPO (160 -> 115 px: titulo e
    # subtitulo na mesma linha, filtro e abas mais juntos) e do RODAPE do cartao — a barra de reproducao e a
    # linha da nota SAIRAM (decidido pelo dono em 03/12/2026, com a imagem recortada). Os MESMOS comandos
    # voltaram nas LATERAIS PRETAS (o letterbox do `object-fit:contain`), cada um UMA UNICA VEZ e sem cobrir
    # a imagem. Prova VERMELHA contra o codigo de hoje (14 falhas: a imagem em 28,6%/49,3%, a barra e a nota
    # no cartao, o topo em 160 px e a ausencia das colunas). MEDIDO depois, verde: imagem **52,6%** da altura
    # em 1366x768 e **66,3%** em 1920x1080, preto 16,8%/11,1%, topo 115 px, os comandos uma vez cada.
    "tests/e2e-o-player-no-palco-da-tela-de-gravacoes.py",
    # A BANDA E O "NINGUEM ACOMPANHANDO" NO HD (feature Reversa 018, dono, 03/12/2026): *"quando estou vendo as
    # gravacoes do HD nao estou tendo a medicao da banda utilizada e tambem nao esta' seguindo as regras de
    # parar a transmissao quando nao tiver ninguem acompanhando, da mesma forma que as cameras ao vivo"*. Com o
    # lado terra DE VERDADE (servidor + banco + HD proprios) e o cliente por HTTP: o pedido do trecho NASCE com
    # o batimento (`batimento_em` = `criado_em`), o "estou aqui" da tela de Gravacoes RENOVA, o batimento velho
    # faz o pedido virar `cancelado` (motivo "saiu da tela de Gravacoes") e o CANCELADO sai da flag do bordo —
    # e' assim que o bordo para de enviar SOZINHO, sem o app de captura mudar; e a banda medida (bytes x 8 /
    # segundos = 400 kbps do parcial) aparece no catalogo (`bytes_chegados`/`kbps_medio`/`kbps_agora`). O AO
    # VIVO entra como rede de caracterizacao: a transmissao sem batimento continua encerrada pela mesma janela
    # de 60 s, com o motivo dela. 18 provas. VERMELHA contra o codigo de hoje: 11 falhas.
    "tests/e2e-a-banda-e-o-ninguem-acompanhando-no-hd.py",
    # A AGULHA E A SELECAO DA FITA (feature Reversa 019, dono, 03/12/2026): *"a selecao de localizacao da agulha
    # nao esta' precisa, eu clico em uma posicao e a agulha fica ao lado, nao onde eu cliquei, da mesma forma que
    # a selecao do recorte do video, tentei varias vezes, o tamanho da tela fica variando quando tento fazer a
    # selecao, o que atrapalha"*. Tres medidas na tela real (API + Chromium), no zoom padrao (20 min) e no mais
    # apertado (5 min), em 1366x768 e 1920x1080: (1) a agulha cai a <= 4 px do clique; (2) as duas bordas da faixa
    # do recorte a <= 4 px de x1/x2; (3) o `top` da fita NAO muda (+-1 px) quando o trecho abre e o arrasto
    # seguinte (no mesmo y) MARCA. VERMELHA contra o codigo de hoje: **18 falhas** (a agulha ate 148 px ao lado;
    # a faixa ate 146 px; e o arrasto com o trecho aberto nao marcava).
    "tests/e2e-a-agulha-e-a-selecao-da-fita.py",
    "tests/e2e-a-agulha-no-trecho-e-o-marcador-do-agora.py",
    # A AGULHA ONDE O DONO CLICA (feature Reversa 021, dono, 03/12/2026): *"clico em varios lugares da fita a
    # agulha nunca fica no lugar onde eu clico"*. CAUSA-RAIZ MEDIDA na VPS (sonda 030c): o `agulhaDoVideo()`
    # — chamado a CADA QUADRO pelo `animarAgulha` — reescrevia `S.cursor` com o minuto do bloco que o <video>
    # segura; o clique (que cai num bloco SEM bytes e nao troca o video) durava um quadro e voltava. A prova
    # clica num bloco A (abre e toca o video), depois num bloco B longe e SEM bytes: a agulha TEM de ficar em
    # B (na 0.53.0 voltava para o minuto de A) e, depois do arraste, DENTRO do trecho. VERMELHA contra o
    # codigo de hoje: **2 falhas** (cursor 1032,04 num clique de 1043,00).
    "tests/e2e-a-agulha-onde-eu-clico.py",
    # Feature 022 (a agulha PARA no `ate` marcado): o `aoTerminarSlot` so' avancava quando o BLOCO terminava
    # e o `ate` marcado quase nunca cai na borda do bloco — o player tocava ALÉM do trecho (medido na sonda
    # 031f na VPS: `ate` 11:48:49, a agulha ia ate' 11:48:59,85 — 10,6 s de sobra). O `pararNoAte()` faz o
    # ciclo D-1 no instante do `ate`. A prova marca um trecho com o `ate` no MEIO do ultimo bloco e mede a
    # sobra: VERMELHA contra o codigo de hoje (**10,0 s**), verde com a correcao.
    "tests/e2e-o-fim-do-trecho-no-ate.py",
    # 023 — a CAMERA QUE "DORME" (04/12/2026, dono): depois de muito tempo ociosa a camera entrega um
    # quadro PRETO e o vigia de BYTES do bordo (`SEM_BYTES_S=30`) nao ve — o preto continua subindo bytes
    # (medido na sonda 032: 52.264 B/5 s ~ 83 kbps, contra 697.480 B/5 s de um quadro normal). O fix
    # poe `blackdetect`+`metadata=print` no comando da camera e o vigia REABRE a camera (= o "desliga e
    # liga a energia" em software). A prova confere o filtro no comando e a mecanica ponta a ponta.
    "tests/e2e-a-camera-que-dorme-e-o-quadro-preto.py",
    # FEATURE 024 (rodada 0.57.0) — O BAIXAR DO TRECHO E O HD QUE NAO PARA (dono, 04/12/2026): "pra que 2
    # botoes para baixar o arquivo? ... quando clico em baixar o arquivo, abre uma pagina de erro" · "eu
    # selecionei um trecho, o video esta' rodando, mas a agulha esta' parada" · "eu sai da tela ... ainda
    # estava transmitindo ... deveria ter parado apos 1 minuto fora da pagina". A prova sobe o TERRA de
    # verdade: o `GET /api/hd/intervalo` passa a ser servido (o ramo de GET vivia DENTRO do `do_POST` — o
    # `if self.command == "GET"` era codigo morto — e caia no estatico, devolvendo a pagina crua de 404), a
    # regra dos 60 s alcanca o pedido NUNCA batido (`COALESCE(NULLIF(batimento_em,''), criado_em)`) e o
    # front ganha o `pararOEencerrarHd` (sai da tela / esconde a aba).
    "tests/e2e-o-baixar-do-trecho-e-o-hd-que-nao-para.py",
    "tests/e2e-a-agulha-no-inicio-do-trecho-ao-ciclar.py",
    "tests/e2e-a-varredura-da-tela-de-gravacoes.py",
    # A SUPERFICIE DE CADA INSTALADOR EXISTE NO MAPA DO APP (Reversa 073, o defeito "nao esta abrindo o app
    # terra", 22/12/2026): o `construir-instaladores.sh` grava a superficie no pacote e o `main.js` faz
    # `config.abrirAoIniciar = [SUPERFICIE]`; com a superficie `terra` fora do mapa `SUPERFICIES`, o `.exe` do
    # terra subia e nao abria NENHUMA janela (`TypeError: Cannot read properties of undefined (reading
    # 'titulo')`, medido rodando o `LECSOR-Terra-0.79.0-x64.exe`). A prova casa os dois lados (superficies do
    # build x mapa do app x papeis.json) e nomeia o caso do terra. 8 provas.
    "tests/test-079-superficie-de-cada-instalador.py",
)


def main() -> int:
    ruins = []
    for prova in PROVAS:
        caminho = RAIZ / prova
        if not caminho.exists():
            print(f"PULOU (nao existe) {prova}")
            continue
        proc = subprocess.run([sys.executable, str(caminho)], cwd=str(RAIZ),
                              capture_output=True, text=True, timeout=900, errors="replace")
        ultima = ""
        for linha in reversed((proc.stdout or "").splitlines()):
            if linha.strip():
                ultima = linha.strip()
                break
        print(f"rc={proc.returncode:<3} {prova} — {ultima[:120]}")
        if proc.returncode != 0:
            ruins.append(prova)
    print()
    if ruins:
        print("FALHARAM: " + ", ".join(ruins))
        return 1
    print(f"TUDO VERDE ({len(PROVAS)} provas)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
