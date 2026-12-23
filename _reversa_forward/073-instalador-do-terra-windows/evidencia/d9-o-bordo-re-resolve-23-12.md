# D9 — o BORDO re-resolve o endereço quando a entrega é recusada (23/12/2026)

**Feature:** 073-instalador-do-terra-windows · **Defeito:** D9 · **Prioridade:** P0 (T082..T085, T087) + P1 (T086)
**Estado:** corrigido e provado (vermelho → verde). **Sem bump e sem release** — a versão a publicar sai só depois
de validado e do **aceite** no Servidor 2 (RN-23).

## 1. Medição de entrada (dono/Muse por SSH, 2026-12-23 11:11)

| Lado | Medido |
|---|---|
| TERRA (`DESKTOP-83326N1`, v0.86.1) | `sou_o_lado_terra=true`, `anuncio.de_pe=true`, escuta `10.10.100.63:8765` |
| BORDO (notebook `Engenharia01`, v0.86.1) | mesma chave, `terra_id servidor-2`, mas `licenca.json.endereco` **e** `terra_cache_endereco` = `http://10.10.100.63:8085` |
| Entrega do bordo | **`WinError 10061`** (conexão recusada) |
| Do próprio notebook | terra `:8765` = **200**; diretório/VPS (`187.127.60.250:8085`) = **200** |

Ou seja: o terra estava de pé e o diretório respondia — o bordo é que batia **para sempre** na porta fantasma.

## 2. Causa (arquivo:linha)

- `ground/licenca.py:508` (antes): `base_do_terra()` fazia `da_chave = endereco_do_terra()` e **retornava sem
  passar pelo `resolver_terra()`** — o endereço guardado (velho/cache) decidia toda entrega, para sempre.
- `ground/agente_de_ordens.py:1098` (antes): o único ponto de falha de entrega **só logava** na recusa — não
  re-resolvia nem tentava de novo.
- Consequência: com o cache preso em `…:8085` e o terra em `…:8765`, **nenhuma** entrega chegava e nada no app
  jamais corrigia isso (nem no boot).

## 3. Correção (arquivo:linha)

**Uma fonte só de endereço, com revisão quando falha (RN-25):**

| Arquivo:linha | O que mudou |
|---|---|
| `ground/licenca.py:629` | **nova** `curar_endereco_do_terra(motivo)` — nova resolução **forçada** no diretório (ignora o cache), confere a identidade (`conferir_terra_esperado`) e regrava `endereco` + `terra_cache_endereco` + `terra_id`; devolve `{ok, endereco, antes, mudou, estado, caminho, motivo}`. **Sem diretório guardado, nada é inventado.** |
| `ground/licenca.py:502` | `base_do_terra(destino="", revalidar=False)` — com `revalidar=True` chama a cura **antes** de falar. |
| `ground/agente_de_ordens.py:1072` | **nova** `entregar_saude(base, token, emb, retrato)` — um POST puro, sem política. |
| `ground/agente_de_ordens.py:1078` | `enviar_saude(..., curar=True)` — na recusa (`WinError 10061`/sem rota/timeout) re-resolve via `licenca.curar_endereco_do_terra` e **repete a MESMA entrega uma vez**; falha não derruba a captura. |
| `ground/agente_de_ordens.py:1187,1199` | o ciclo (flag/ordens/saúde) passa a seguir no **endereço curado**; flag sem resposta também dispara a cura. |
| `ground/api.py:531` | **nova** `curar_o_bordo_no_boot()` — simétrica a `retomar_o_terra_no_boot`: instalação de bordo **já ativada** com endereço guardado **sem escuta** (medido por TCP + `/api/saude`) pergunta de novo ao diretório e regrava; sem chave/diretório não faz nada. |
| `ground/api.py:10183` | o boot sobe essa cura em segundo plano (não trava a tela). |
| `ground/repasse.py:80,271,285` | `_base_do_terra_efetiva(revalidar=True)` + `_postar_anuncio(...)`: o anúncio do cadastro usa o endereço curado pela **mesma** função (nada de segunda régua de endereço). |

**Prova:** `tests/test-084-o-bordo-re-resolve-quando-a-entrega-e-recusada.py` (novo).

## 4. Vermelho → verde (medido, não declarado)

### Vermelho — base `7e67e33` (o defeito do dono), mesmo arquivo de prova

```
(2) ... FALHA o lado terra ACEITOU a entrega no endereco curado (resposta {})
    FALHA o cache foi corrigido pela re-resolucao no diretorio (veio 'http://10.10.100.63:8085')
    FALHA o endereco gravado foi corrigido (veio 'http://10.10.100.63:8085')
    FALHA o front muda para BORDO CONECTADO (veio 'sem_sinal')
    FALHA o front mostra o ultimo sinal (veio '')
(4) FALHA o boot corrigiu o endereco fantasma do bordo (veio 'http://10.10.100.63:8085')

RESULTADO: 6 falha(s) — VERMELHO
```

### Verde — código de 073 + D9 (`rc=0`)

```
(1) ...  base_do_terra() = 'http://10.10.100.63:8085'          <- o cache fantasma vence, como no defeito
(2) aviso: nao consegui enviar a saude do bordo em http://10.10.100.63:8085 (URLError: [WinError 10061] ...)
    entrega recusada em http://10.10.100.63:8085: re-resolvi no diretorio -> http://127.0.0.1:54719
    entreguei a saude do bordo no endereco CURADO http://127.0.0.1:54719 (o antigo era http://10.10.100.63:8085)
    ...  licenca: endereco='http://127.0.0.1:54719' cache='http://127.0.0.1:54719'
    OK   o lado terra ACEITOU a entrega no endereco curado ({'ok': True, 'embarcacao_id': 'emb-notebook', 'recebido_em': '2026-12-23T14:35:08+00:00', ...})
    OK   o cache foi corrigido pela re-resolucao no diretorio
    OK   o endereco gravado foi corrigido
(3) ...  bordo: estado='conectado' ultimo='2026-12-23T14:35:08+00:00'
    OK   o front muda para BORDO CONECTADO
    OK   o front mostra o ultimo sinal
    OK   a CURACAO nao troca de terra: a identidade continua a mesma
(4) ...  cache do bordo depois do boot: 'http://127.0.0.1:54719' (antes 'http://10.10.100.63:8085')
    OK   o boot corrigiu o endereco fantasma do bordo

RESULTADO: tudo passou          (11 verificações, rc=0)
```

## 5. Regressão (mesma árvore, 23/12/2026)

| Prova | Resultado |
|---|---|
| `test-070-terra-plug-and-play` | `rc=0` — tudo passou |
| `test-081-o-terra-anuncia-onde-escuta` | `rc=0` |
| `test-082-o-terra-ja-ativado-se-cura-no-boot` | `rc=0` |
| `test-a-chave-carrega-o-endereco` | `rc=0` |
| `test-anuncio-do-cadastro` | `rc=0` |
| `test-radar-do-gravador-le-o-rele` | `rc=0` |
| `test-o-bordo-envia-para-o-endereco-da-chave` | 1 falha **idêntica na base `7e67e33`** (bancada) |
| `test-083-o-pacote-instalado-cura-o-d8` | 5 falhas **idênticas na base** — o pacote instalado é o **0.86.1** e o md5 não bate com o repo (que está à frente por D9); prova de bancada, não regressão |
| `e2e-o-painel-de-saude-ao-vivo-e-o-json-do-bordo` | `rc=1` (`TimeoutError` do Playwright) **idêntico na base** — pré-existente de bancada |

Nenhuma prova piorou por causa do D9: as três que falham falham **igual** antes das correções, com o mesmo
número de falhas (A/B na worktree de `7e67e33`).

## 6. O que falta para fechar o D9

1. Bump + build + instalação (0.87.0) e a prova no **pacote/app instalado** com a bancada limpa (`test-083`).
2. **Aceite no Servidor 2**: bordo do dono pareado com a mesma chave e o front em **BORDO CONECTADO**.
3. Só então release + deploy (o deploy sai do `main`, depois do commit).
