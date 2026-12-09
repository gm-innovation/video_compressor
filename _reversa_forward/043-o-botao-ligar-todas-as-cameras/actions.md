# 043 — actions (o que foi tocado, arquivo por arquivo)

## Servidor

| Arquivo | Mudança |
|---|---|
| `ground/api.py` | **`do_GET`**: rota nova `GET /api/transmissao/minhas` → `{"minhas": [{id, camera_id, embarcacao_id, estado}]}` das minhas sessões abertas (`pedida`/`no_ar`) que continuam visíveis (`pode_ver_camera`), em toda a carteira. Nenhuma outra rota mudou. |

## Tela do cliente

| Arquivo | Mudança |
|---|---|
| `app/index.html` | No `#controles` (cabeçalho da tela "Transmissões ao vivo"), depois do seletor `#embarcacao`: `<button id="btn-ligar-todas">▶ Ligar todas</button>` e `<button id="btn-desligar-todas">⏹ Desligar todas</button>`. |
| `app/app.js` | (a) `carregarTransmissao()` passa a ler `GET /api/transmissao/minhas` e a encher `S.minhas` com a **carteira inteira** (o batimento de 60 s e o `pagehide` passam a cobrir as sessões de todas as embarcações);<br>(b) `ligarTodasAsCameras()` — `GET /api/cameras` (sem filtro) + `POST /api/transmissao/iniciar` **uma por vez, em série**, com progresso e resumo; conta `noAr`/`jaEstavam`/`falhas`;<br>(c) `desligarTodasAsCameras()` — `POST /api/transmissao/<id>/encerrar` para cada id de `S.minhas`;<br>(d) `abrir()` esconde os dois botões para quem não é `cliente`;<br>(e) `abrirObservador()` também os esconde explicitamente;<br>(f) handlers de clique no bloco dos handlers do `#controles`. |

## Provas

| Arquivo | O que mede |
|---|---|
| `tests/test-o-botao-ligar-todas-a-carteira.py` (**novo**, 12.498 B) | HTTP/sem navegador — a rota nova (401 sem login), a carteira inteira em `GET /api/cameras`, 3 câmeras de 2 embarcações abertas em série, o `minhas` com as 3, o pedido repetido sem 2ª sessão, o batimento das 3, o `minhas` por pessoa e o observador recusado (403). |
| `tests/e2e-ligam-todas-as-cameras.py` (**novo**, 10.305 B) | Playwright/Chromium — o botão no cabeçalho, **um clique** abrindo as 3 câmeras (2 embarcações) com 3 ordens `iniciar`, o clique repetido sem sessão nova, o "Desligar todas" encerrando as 3 e a sessão do outro cliente intacta. |

## Documentação

| Arquivo | Mudança |
|---|---|
| `.hermes/plans/2026-12-09-botao-ligar-todas-as-cameras.md` | Status → **APROVADO E EXECUTADO**. |
| `_reversa_forward/043-o-botao-ligar-todas-as-cameras/{requirements,roadmap,actions,audit}.md` | Este pacote. |
| `.reversa/active-requirements.json` | Aponta a 043 (stage `sync`). |

## O que NÃO foi tocado (de propósito)

O teto por câmera (042), o batimento, o corte por sessão, a gravação, a ordem no bordo, as permissões do
observador (segue recusado no `/iniciar`) e o `admin/`.
