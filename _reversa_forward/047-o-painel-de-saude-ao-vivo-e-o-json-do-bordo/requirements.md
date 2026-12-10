# 047 — requirements

## Pedido (dono, verbatim, 10/12/2026)

> *"preciso que essas informações sejam atualizadas automaticamente a cada 60s, e também preciso poder visualizar o json enviado pelo bordo com essas informações"*

(com o print do painel **"Saúde e desempenho"** da embarcação: `saúde: ok · CPU 69.8% · memória 54.8% · gravação 25.3 GB de 50 GB · ffmpeg presente · mediamtx ativo · dispositivos de vídeo 4 · …`)

## O que o dono quer

1. O painel de saúde de cada embarcação **buscando o dado sozinho, a cada 60 s** (sem ele apertar "Atualizar").
2. **Ver o JSON cru** que o bordo mandou com aquelas informações.

## Medição (a sonda `scratch/sonda-047-painel.py`, antes de qualquer mudança)

O defeito **não** é coleta nem rota — é a TELA:

| passo | medido |
|---|---|
| painel ao abrir a empresa | `CPU 10%` |
| o bordo manda retrato novo (CPU 90) | — |
| painel 20 s depois, sem tocar na tela | `CPU 10%` (**não mudou**) |
| painel após clicar "Atualizar" (controle) | `CPU 90%` (**mudou**) |

**Causa:** `admin/admin.js:113` — `TELAS_DE_FORMULARIO` inclui `empresas`; `admin/admin.js:184-195`
(`atualizarDoRelogio`) **retorna cedo** nessas telas (de propósito: não repintar por cima do que o admin
digita). O cartão/painel (`:3058` → `:3162` → `:3091`) só é reconstruído por ação do usuário.

**O JSON já existe no servidor:** o bordo manda o retrato a cada 60 s
(`ground/agente_de_ordens.py:691`); o cru fica em `saude_bordo.retrato` (`ground/api.py:2428`) e a rota
`GET /api/saude-do-bordo?embarcacao_id=` (`ground/api.py:4714` → `saude_de`, `:2465`) devolve em
`atual.retrato`. Falta a **janela**.

## Contrato

- **Tela** (`admin/admin.js`): timer de **60 s** que troca **só** o nó `.saude-emb[data-emb=<id>]` de cada
  cartão — nunca o cartão (os campos de nome/qualidade/tipo estão nele) e nunca com o foco num campo.
- **Servidor**: **nenhuma** rota nova — reusa `GET /api/saude-do-bordo?embarcacao_id=` (`atual.retrato`).
- **Bordo**: nenhuma mudança (o intervalo de 60 s é dele).

## Não-objetivos

Histórico do JSON (os últimos N retratos); refazer o painel de outra tela; mexer no auto-refresh de 15 s
das outras telas; o `blackdetect`/`teto`/grade (rodadas anteriores).
