# Requisitos — Python portatil (runtime embutido)

> Unit (feature) `python` — granularidade `feature` (`config.toml [specs]`). Idioma pt-br (RF-10).
> Legado: `tools/python/python.exe`, `tools/python/python312.zip`; `README.md:349-352`

## Objetivo
Runtime Python embutido no pacote do cliente para rodar API e agentes sem instalar Python.

## Requisitos funcionais
- RF1 — Python portatil embutido em `resources/servidor/python` (`README.md:349`). 🟢
- RF2 — Na maquina do cliente nao se instala Python nem se edita JSON (`README.md:354`). 🟢
- RF3 — Analise local so entra se houver numpy/onnxruntime (o portatil nao tem) (`README.md:350-352`). 🟢

## Requisitos nao funcionais
- Portabilidade: pacote autossuficiente (`README.md:347`). 🟢

## Criterios de aceitacao (Dado/Quando/Entao)
- Dada uma instalacao limpa, Quando o app sobe, Entao a API roda no Python embutido. 🟢

## MoSCoW
Must (o pacote depende). 🟢
