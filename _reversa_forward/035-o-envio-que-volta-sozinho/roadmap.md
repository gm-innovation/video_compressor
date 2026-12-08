# Roadmap: 035 o envio que volta (e a câmera gravada transmite)

> Identificador: `035-o-envio-que-volta-sozinho`
> Data: `2026-12-08`
> Requirements: `_reversa_forward/035-o-envio-que-volta-sozinho/requirements.md`

## 1. Resumo da abordagem

O relé do gravador deixa de ser **um** e passa a ser **por câmera**. Hoje `gravacao_continua.fluxo_do_relay()`,
`url_do_relay()`, `destino_do_relay()` e `dono_da_camera()` falam sempre da **câmera do processo** (`camera_id()`,
que na API/vivo é a de sempre = o radar). Como a 032 pôs **duas** câmeras no `hd_cameras`, a segunda (`…-37f`,
USB Video (1)) nunca é reconhecida como "do gravador": o vivo abre o `dshow` direto, o dispositivo está com o
gravador, e o envio morre com "a camera nao abriu: pode estar em uso" (`envios_mortos[0]`, 17:12:16).

A correção é pequena e local: as quatro funções ganham o parâmetro da câmera (com o valor de hoje quando ele não
vem, para nada antigo mudar de comportamento) e `dono_da_camera()` passa a olhar **todas** as câmeras de
`cameras_de_gravacao()`, devolvendo o relé **daquela** câmera. O gravador continua publicando UM relé por instância
(ele já roda uma instância por câmera, com `LECSOR_HD_CAMERA`); o que muda é o lado do VIVO, que passa a saber ler
o relé certo.

## 2. Princípios aplicados

- **O que é MEDIDO manda no que é desejado.** A prova é o retrato do bordo (`envios_mortos[0]`), não a hipótese.
- **Nada antigo muda de comportamento sem parâmetro.** Sem o argumento da câmera, as funções respondem como hoje
  (o bordo instalado com UMA câmera não pode regredir).
- **Um defeito preso a SPEC↔CODE↔TEST.** A prova nova falha no código velho e passa no novo.
- 🟢/🟡/🔴 em cada decisão: nada de 🟢 em cima de suposição.

## 3. Decisões técnicas

| # | Decisão | Fonte | Confidência |
|---|---|---|---|
| T1 | `fluxo_do_relay(cam="")` / `url_do_relay(cam="")` / `destino_do_relay(cam="")` aceitam a câmera; sem argumento, é `camera_id()` (o comportamento de hoje) | `ground/gravacao_continua.py:129`–`:157` | 🟢 |
| T2 | `dono_da_camera(alvo)` percorre `cameras_de_gravacao()` e devolve verdadeiro quando `alvo` é **qualquer** uma delas (comparando id, `fluxo_id`, o nome interno e o caminho do relé) | `ground/gravacao_continua.py:170`; `cameras_de_gravacao()` `:925` | 🟢 |
| T3 | O "de pé" passa a ser **por câmera**: `gravador_de_pe(cam="")` → `_laco_vivo(cam)` (a mesma medida que `gravando_agora(nome)` já usa) | `ground/gravacao_continua.py:165`; `_sufixo_do_estado` | 🟢 |
| T4 | `ingestao._rele_do_gravador(camera_id)` devolve `gc.url_do_relay(camera_id)` (o relé **daquela** câmera) | `ground/ingestao.py:1351` | 🟢 |
| T5 | O ramo do vivo que já lê o relé (`ingestao.py:1221`) **não muda**: ele já decide certo; o que faltava era `dono_da_camera` responder certo | `ground/ingestao.py:1219`–`:1246` | 🟢 |
| T6 | Resolver a câmera pelo cadastro (`cameras` no banco local: `id` e `fluxo_id`) — a mesma tradução que `fluxo_do_relay` já faz | `ground/gravacao_continua.py:137`–`:146` | 🟢 |

## 4. Premissas

- A resolução da 035 (D1–D3, publicada na 0.63.0) está correta e não é tocada.
- O bordo (0.63.0) tem **duas** câmeras no `hd_cameras` e o gravador de pé nas duas (`gravando_medido` 1).
- A prova roda no desktop (sem `dshow`) com o `api` dobrado — o mesmo padrão das provas da 032
  (`test-gravador-com-mais-de-uma-camera.py`).

## 5. Delta arquitetural

- `ground/gravacao_continua.py`: as três funções do relé ganham a câmera; `dono_da_camera` e `gravador_de_pe` deixam
  de ser singulares.
- `ground/ingestao.py`: `_rele_do_gravador` passa a câmera adiante.
- **Nada** muda no gravador em si (a publicação do relé) — o `especificacao_do_tee()` já roda por instância/câmera.

## 6. Delta no modelo de dados

Nenhum. Nenhuma tabela, coluna ou migração. O relé é caminho de `mediamtx` (efêmero), não dado.

## 7. Delta de contratos externos

Nenhum contrato HTTP/JSON muda. As funções alteradas são internas do módulo.

## 8. Plano de migração

Não há migração (é substituição de função, sem dado). A entrega é o pacote **0.64.0**; o bordo precisa do app novo
para valer no PC de captura.

## 9. Riscos e mitigações

| Risco | Mitigação |
|---|---|
| Regressão no bordo de UMA câmera | Sem argumento, tudo responde como hoje — e há prova de compatibilidade explícita (a câmera de sempre = "radar") |
| Nome do fluxo do relé divergir entre o que o gravador publica e o que o vivo lê | A resolução passa pelo MESMO caminho dos dois lados (`camera_id()`/cadastro); a prova compara os dois nomes |
| `_laco_vivo(cam)` dar falso para a segunda câmera e o vivo abrir o dispositivo (o bug de volta) | A prova cobre "gravador de pé nas duas" e "gravador fora → abre o dispositivo" |
| Uma câmera que o admin desmarcou continuar "do gravador" | A lista é sempre `cameras_de_gravacao()` (a escolha viva do admin) |

## 10. Critério de pronto

1. [ ] A prova nova `tests/test-o-do-gravador-e-por-camera.py` fica **VERMELHA** no código de hoje (mostrando a
   segunda câmera caindo no `dshow`) e **VERDE** depois do fix.
2. [ ] `dono_da_camera` responde verdadeiro para **as duas** câmeras de `cameras_de_gravacao()` e falso para uma
   câmera que não grava.
3. [ ] `url_do_relay(cam)` devolve o caminho do relé **daquela** câmera (um `gravador-…` por câmera, distintos).
4. [ ] Sem argumento, `fluxo_do_relay()`/`url_do_relay()`/`dono_da_camera()` respondem **exatamente** como hoje
   (prova de compatibilidade).
5. [ ] Alvo publicado (0.64.0) com o pacote do bordo, a VPS atualizada e o `ground/` novo entregue.
6. [ ] Regressão `tools/regressao-0130.py` com a prova nova na lista (a cauda mostra a prova verde).

## 11. Histórico de alterações

| Data | Alteração | Autor |
|------|-----------|-------|
| 2026-12-08 | Versão inicial (requirements revisado pela medição do bordo) | Hermes/reversa |
