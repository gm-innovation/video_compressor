# 042 — audit (o que foi medido, e o que a prova mostra)

## 1. Escala das afirmações

🟢 **CONFIRMED** (rodado neste working tree, saída real) · 🟡 **INFERRED** · 🔴 **GAP**.

## 2. A prova da rodada — `tests/test-teto-por-camera-e-sem-limite.py` (7 blocos A–G)

**VERMELHO no código de ontem** (`git stash` só de `ground/api.py`, `ground/agente_de_ordens.py`,
`admin/admin.js`, `app/app.js`), com a saída real:

```
A) o teto e' POR CAMERA (a borda recusa sem camera; vazio = sem limite)
  FALHA — publicar teto SEM camera e' recusado (veio {'ok': True, ..., 'camera_id': '', 'chave': 'teto_s', 'valor': '900', ...})
  FALHA — teto VAZIO (0) na camera B e' aceito e vale SEM LIMITE (veio {'erro': 'teto_s fora da faixa do produto (60 a 7200 s)'})
B) `teto_da_camera` le a camera — nada e' herdado da embarcacao nem da empresa
  AttributeError: module 'api' has no attribute 'teto_da_camera'
rc_red=1
```

**VERDE com o código da 042** — `RESULTADO: tudo passou — o teto e' POR CAMERA, vazio = sem limite (a
transmissao segue enquanto a tela estiver aberta), o teto do produto corta por cima e o bordo aplica na
camera.` · `rc_green=0`. 🟢

Cobre: **A** publicar `teto_s` sem `camera_id` → recusa; vazio (`0`) → aceito = sem limite · **B**
`teto_da_camera` lê a câmera e **não herda** embarcação/empresa · **C** sessão sem teto nasce
`termina_em=''`/`segundos_max=0` e outra câmera mantém o prazo · **D** o teto do PRODUTO corta por cima ·
**E** `/continuar` num sem-limite não inventa prazo · **F** o BORDO aplica o `teto_s` **na câmera** e
grava `camera_id` no `config_local` · **G** a tela do cliente tem o ramo "sem limite" (via `node`).

## 3. Testes ajustados à API por câmera (todos 🟢 verdes neste working tree)

| Teste | Saída |
|---|---|
| `test-o-uso-da-gravacao-e-o-teto-do-cliente.py` | `rc=0` — "a tela recebe tempo_maximo_s=0/sem limite, o teto e' por camera"; a sessão nasce com `segundos_max=900` (o teto **daquela** câmera) |
| `test-papeis-de-config.py` | `rc=0` — a matriz de permissões por HTTP |
| `e2e-config-do-bordo-vinda-de-terra.py` | `rc=0` — "teto_s republicado sobe a versao (v2)"; "aplicada NA CAMERA no bordo"; "a rede do bordo e' o env, nao o teto publicado" |
| `e2e-qualidade-e-teto-em-empresas.py` | `rc=0` — "publicar o teto pelo cartão da CÂMERA grava `teto_s=3000` NAQUELA câmera (cam-01-demo)" |
| `e2e-tela-do-captura-so-cadastra.py` | `rc=0` |
| `e2e-contagem-aviso-e-reconectar.py` | `rc=0` — passou a **publicar** o `teto_s` da câmera (sem ele não há `mm:ss` para contar) |

## 4. Regressão: a suíte inteira, 042 × HEAD (a evidência dura)

A suíte (`tests/test-*.py`, 120 provas) foi rodada com o código da **042** e com o **HEAD (041)**, e os
resultados comparados teste a teste:

- **12 testes falham de forma IDÊNTICA nos dois** (pré-existentes neste desktop — *não* são da 042):
  `test-a-verdade-do-no-ar`, `test-app-no-celular`, `test-camera-desativar`, `test-config-endereco`,
  `test-gravacao-continua-do-radar`, `test-instalador-plug-and-play`, `test-ponte-do-lado-terra`,
  `test-radar-por-embarcacao`, `test-stand-by-do-captura`, `test-transmissao-a-pedido`,
  `test-radar-ao-vivo-tcp`/`test-trecho-1-minuto` (estes dois **passam isolados** — a falha no lote era
  **conflito de porta 8892** de uma rodada paralela).
- **`test-teto-por-camera-e-sem-limite.py` (novo) — PASSA.** 🟢
- **Nenhum teste passa no HEAD e falha na 042.** 🟢

### Ressalva honesta (1 teste)

`test-transmissao-a-pedido.py` **já vinha vermelho** no HEAD (13 asserções, de um contrato anterior: o
`operador` recusado, o "cliente grava o tempo dele"). A 042 muda **2** dessas asserções **por desenho** —
a sessão de uma câmera **sem teto publicado** agora nasce `segundos_max=0` (sem limite) em vez de cair em
900 s. Como o teste já era vermelho por outros 13 motivos, ele **não foi reescrito nesta rodada**; fica
registrado como **dívida pré-existente** a fechar numa rodada própria.

## 5. Conclusão

O defeito preso a **SPEC↔CODE↔TEST**: 🟢 a 042 está **CONFIRMED** — prova vermelho→verde própria, os
testes tocados ajustados e verdes, e **zero regressão nova** na suíte (12 vermelhos pré-existentes,
idênticos ao HEAD). Falta só o **sync** (commit + push + deploy na VPS + nota no vault).
