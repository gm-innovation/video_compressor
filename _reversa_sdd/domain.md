# Domínio — Compressor de Vídeo (bordo→terra)

## Glossário
- **Bordo / PC de captura**: máquina na embarcação onde as câmeras estão plugadas; captura e comprime local (`README.md:16`). 🟢
- **Terra / lado terra**: VPS ou PC da rede que recebe, publica WebRTC/HLS/RTSP e serve as telas (`README.md:9`). 🟢
- **Licença**: chave `XXXX-XXXX-XXXX-XXXX` que **decide o barco** do PC de captura (`ground/licenca.py:16`, `README.md:115`). 🟢
- **Desejo × estado real**: terra publica o **desejo** (liga/para, com versão); o bordo conta o **estado real** (`db/schema-transmissao.sql:71-99`). 🟢
- **Ordem**: pedido do cliente que nasce no terra e chega ao bordo pelo agente (`db/schema-transmissao.sql:36`). 🟢
- **HD do radar**: gravação full-time, no bordo, em blocos de 60 s com retenção em anel (`ground/gravacao_continua.py:1`). 🟢
- **Trecho**: 1 minuto baixado do que chegou em terra, com atestado calculado (`ground/trecho.py:1`). 🟢
- **Observador (Petrobras)**: papel que vê o radar de óleo de todas as empresas, só leitura (`docs/matriz-de-permissoes-0.8.0.md:21,35`). 🟢

## Regras de negócio centrais (confirmadas no código)
- Nenhum segredo de câmera no repositório; credencial só por ambiente/cofre (`README.md:435`, `db/schema.sql:31`). 🟢
- Medição sem `valor+fonte+data+hardware_versao+comando` **não entra** (`db/schema.sql:2,15-25`). 🟢
- O bordo **não tem porta aberta**; a informação não sai de terra para o bordo — o bordo pergunta (`README.md:176-178`, `ground/agente_de_ordens.py:1`). 🟢
- Sem internet o bordo mantém tudo; corte é só vencimento/revogação (`ground/licenca.py:9-11`). 🟢
- Corte por **sessão**: fechar a tela derruba só a sessão de quem saiu; com outro assistindo, continua (`db/schema-transmissao.sql:8-9`). 🟢
- Enquanto **grava**, o corte por tempo não acontece (`ground/gravacao.py:1`). 🟢
- Histórico/auditoria **nunca** é apagado; apaga-se o arquivo de vídeo (`db/schema-transmissao.sql:12-14`). 🟢
- Alvo de banda no formato `NNNNk` (milhares de bits); `800` sem `k` virava 800 bits/s — defeito medido e corrigido (`README.md:99-103`). 🟢
- Revogar licença é **estado**, nunca `DELETE`; a chave nunca entra em log/auditoria, só a pegada sha256 (`db/schema-fase7.sql:16`, `ground/licenca.py:77`). 🟢

## Lacunas 🔴
- Comportamento do radar físico (imagem real por HDMI) não medido em bancada (`docs/smoke.md:58-61`). 🔴
- Link Starlink Maritime real não medido (`docs/smoke.md:50`). 🔴
