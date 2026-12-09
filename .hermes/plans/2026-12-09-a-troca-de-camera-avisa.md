**Status:** aprovado

**Aprovado pelo dono em 09/12/2026** (verbatim: "1. sim / 2. sim / 3. sim"): (1) a troca de câmera **fecha** o
trecho aberto; (2) o aviso mora **no palco do trecho**, com `role="status"`; (3) a 035 vai para
`paused-features` com o D5 (a agulha) em aberto, e a 036 fica só com o que foi pedido.

# A troca de câmera avisa (e "camâra" vira "câmera")

**Pedido (dono, 09/12/2026, verbatim):** *"quando eu seleciono uma câmera (e é câmera, não camâra), e depois
seleciono outra, fica aparecendo ainda a primeira na tela sem nenhum aviso, então parece que não funcionou,
mas demora um pouco pra outra entrar, dessa forma o usuário pensa que não está funcionando, precisa ter algo
que mostre o usuário que o comando está em execussão. corrija a grafia de 'camâra' para 'câmera'"* (com dois
prints da tela de Gravações).

**Reversa:** feature `036-a-troca-de-camera-avisa` — `_reversa_forward/036-a-troca-de-camera-avisa/requirements.md`
(RF-01…RF-05, RN-01…RN-03). Este arquivo é o **apontador** do plano; o corpo aprovado para o Coding é o
`requirements.md` + as fases abaixo.

---

## Evidência (levantada antes das fases)

| Fato | Como foi verificado |
|------|---------------------|
| O rótulo do seletor é `camâra` | `app/index.html:94` — `<span class="rotulo-hd">camâra</span>` (única ocorrência da palavra em todo o repo) |
| O `change` do seletor **não fecha o trecho aberto** | `app/app.js:3172-3176` → `S.cameraDoHd = …; S.cursor = null; S.selecao = null; desenharTela();` (não há `S.tocando = null`) |
| A troca de **aba** já fecha o trecho — a de câmera devia seguir a mesma regra | `app/app.js:3182-3187` → `if (aba !== 'linha' && S.tocando) S.tocando = null;` |
| O player desenha a partir de `S.tocando`, e é isso que deixa o quadro da câmera anterior na tela | `app/app.js:2160-2174` (`desenharTrecho` → `montarVazio` só quando `!S.tocando`) |
| Já existe texto de estado do trecho (mas nada de "trabalhando" na troca) | `app/app.js:2081-2128` (`pintaEstadoDoTrecho`) |
| A troca de câmera **não** pede rede (o catálogo é do cliente) | `app/app.js:899-909` (`catalogosDaCamera` filtra `S.hd.catalogos`); `carregarHd()` só é chamada em `:170`, `:3017`, `:3198`, `:3215`, `:3229` |

**Consequência:** o "fica aparecendo ainda a primeira na tela" é o **trecho velho** (a câmera anterior) mantido
pelo player; o "demora um pouco pra outra entrar" é o trecho novo sendo **pedido ao bordo** (o `desenharTrecho`
pinta o estado textual, mas o palco fica com o quadro anterior até o trecho novo ter bytes). As duas coisas
cabem em UM conserto: **fechar o trecho na troca + avisar que está trabalhando.**

## Fase 1 — P0

- **P0 · RF-01 + RN-01 — o trecho pertence à fita, e a fita é da câmera da vez.** No `change` do `#hd-camera`
  (`app/app.js:3174`), fechar o trecho (`S.tocando = null`) e limpar o `#hd-trecho` **no mesmo quadro** —
  nenhum quadro da câmera anterior pode sobrar. Mesma regra da troca de aba (`:3184`).
  *Aceite:* com um trecho da câmera A aberto, trocar para B não deixa nenhum `<video>` carregado de A no
  `#hd-trecho` (prova: `tests/test-a-troca-de-camera-avisa.py`).
- **P0 · RF-02 + RF-04 + RN-02 — o comando em execução avisa.** Um **aviso de "trabalhando"** visível na tela de
  Gravações enquanto o comando não termina: (a) troca de câmera, (b) troca de dia, (c) trecho sendo buscado.
  Reaproveitar `pintaEstadoDoTrecho()` (o texto já existe) e acrescentar um **marcador visual** (elemento com
  `role="status"` + `aria-live="polite"`), que **some sozinho** quando o conteúdo novo entra.
  *Aceite:* durante cada um dos três comandos há um elemento visível com o texto de trabalho em andamento; e
  ele desaparece com o conteúdo pronto, sem clique.

## Fase 2 — P1 (o pedido explícito, custo de uma linha)

- **P1 · RF-03 + RN-03 — "camâra" → "câmera".** `app/index.html:94`; varrer o repo pela palavra
  (`grep -rn "camâra"`) e conferir que o resto do texto usa "câmera".
  *Aceite:* `grep -rn "camâra" app/ admin/ fronts/` devolve **0**.

## Fase 3 — P2 (guarda da regressão)

- **P2 · RF-05 — a troca não vira rede nova.** Provar que o `change` do seletor **não** faz requisição
  (`/api/hd/*`) — o catálogo é do cliente.
- **P2 — a prova entra na régua.** Acrescentar `tests/test-a-troca-de-camera-avisa.py` ao
  `tools/regressao-0130.py`, na mesma leva do fix.

## Arquivos que mudam

- `app/index.html` (o rótulo `camâra` e, se preciso, o nó do aviso).
- `app/app.js` (`change` do `#hd-camera`; o desenho do aviso de trabalho em andamento).
- `fronts/vms.css` **só se** o marcador visual precisar de estilo (usar as variáveis/tokens que já existem).
- `tests/test-a-troca-de-camera-avisa.py` (nova) + `tools/regressao-0130.py` (a régua).
- `_reversa_forward/036-a-troca-de-camera-avisa/` (requirements + o que o `coding`/`audit` escreverem).
- `.hermes/plans/2026-12-09-a-troca-de-camera-avisa.md` (este arquivo).

## Verificação

1. Prova vermelha **antes** do fix (`git stash push -- app/app.js app/index.html` → rodar a prova → vermelho;
   `git stash pop` → verde), com a saída real colada no `audit.md`.
2. `tests/test-a-troca-de-camera-avisa.py` — o trecho velho não fica; o aviso de trabalho aparece e some; a
   troca não faz requisição; a palavra `camâra` não existe.
3. Regressão `tools/regressao-0130.py` em background, cauda lida por `grep` (não em foreground).
4. VPS: é **tela** (o `app/` é servido pela VPS em `/opt/pipeline/app/app/`) — deploy do `app/` + `fronts/`.
   **O PC de captura não é tocado por esta rodada** (não muda bordo).

## Riscos e limites (declarados)

- O pedido diz "demora um pouco pra outra entrar" sem dizer **qual** etapa demora (a dúvida D1 do
  `requirements.md`). O conserto cobre os três comandos, então atende qualquer das leituras — mas a medição
  do "depois" depende de o dono ver na tela dele.
- Não vou medir a tela ao vivo no navegador: a sonda anterior parou no login do app (não se digita senha).
- Não entra nesta rodada: a **agulha da fita** (D5 da 035, segue aberta/não medida) e nada do bordo.

## Decisões (com recomendação)

1. **A troca de câmera deve FECHAR o trecho aberto (recomendo) ou mantê-lo e só avisar?** Fechar é a mesma
   regra da troca de aba e é o que tira o quadro da câmera anterior da tela. *Recomendo: fechar.*
2. **Onde mora o aviso de "trabalhando": um marcador no palco do trecho (onde o cliente olha) — recomendado —
   ou uma tarja no topo da tela?** *Recomendo: no palco do trecho, com `role="status"`.*
3. **A feature anterior (035) vai para `paused-features` com o D5 (agulha) em aberto — recomendado — ou a
   agulha entra nesta 036?** *Recomendo: pausar a 035 com a nota do D5 e deixar a 036 só com o que o dono pediu.*
