# Aceite da 0.89.0 na bancada (Muse, 28/12/2026 13:55) — REPROVADO pelo mesmo defeito da 0.88.0

## Medido ANTES de instalar (bancada)
- **138 blocos / 1,01 GB** em `resources/servidor/ground/hd` (o acervo morava DENTRO da pasta do aplicativo).

## Medido DEPOIS de instalar a 0.89.0 por cima
- **zero blocos** na pasta antiga; a pasta nova (fora do app) **vazia**; `gravacao_total` **zerado**;
- gravador da **Cam1 em freio por erro de I/O**.

## Causa (medida)
A migracao que a Fase 8 escreveu (`migrar_acervo_antigo()`, chamada na subida do app) roda **depois** do
instalador. O instalador substitui a pasta do aplicativo **antes** de o app subir — quando o app novo acorda
nao ha mais nada para migrar. **A prova do `test-097` simulou a camada errada**: provou a migracao do Python,
nao a substituicao de pasta que o instalador faz.

## Ordem do dono (verbatim, 28/12/2026)
*"Correcao P0, pelo Reversa, nesta ordem: O INSTALADOR preserva o acervo: antes de substituir a pasta do app,
se existir resources/servidor/ground/hd com blocos, ele move/preserva esse acervo para fora da pasta do app
(%LOCALAPPDATA%/LECSOR/hd ou a pasta escolhida registrada) e so' entao instala. Nunca apagar bloco em
atualizacao, em nenhuma versao de origem. O app, na subida, encontra o acervo preservado, aponta a escolha para
ele e declara no painel/log quantos blocos foram preservados na atualizacao. Prova de verdade, nao simulada:
instalar a versao nova POR CIMA de uma instalacao com blocos presentes e medir os mesmos blocos depois, nomes e
tamanhos. Vermelho na 0.89.0 atual, verde na corrigida. Prova de migracao em processo separado nao fecha este
item. Gravador em freio por I/O depois da atualizacao entra na mesma prova: depois de instalar por cima, Cam1 e
Radar gravando, sem freio. Regras: commit sozinho, push sozinho, release nova pelo GitHub so' validada, aceite
refeito na bancada por Muse instalando por cima com blocos presentes. Enquanto isso nao estiver provado na
bancada, nenhuma release vai para cliente com acervo dentro da pasta do app. Nao mistura com D15 nem com
D-074-1."*
