# 070 — a cascata da "Linha do tempo": empresa > embarcação > câmera/radar

## Pedido (verbatim)

- dono, 18/12/2026: *"para linha do tempo precisa selecionar empresa>embarcação>câmera/radar"*
- dono, 18/12/2026: *"Entrega inteira. Sem divisão 4a/4b."*
- dono, 18/12/2026: *"Implementa em app/app.js + app/index.html (+ fronts/vms.css só se o layout pedir) com prova em tests/ da cascata completa, incluindo trocar empresa e ver embarcações/câmeras trocarem."*
- dono, 18/12/2026: *"Commit primeiro, deploy depois. Nada sobe para a VPS sem estar no main."*
- dono, 18/12/2026 (esta abertura): *"nada é feito sem passar pelo reversa primeiro, independente se saiu de mim, o plano de implementação do que eu pedi tem que passar pelo reversa"*

## Estado atual, MEDIDO

| fato | onde |
|---|---|
| Nível 1 (EMPRESA): seletor `#hd-empresa-caixa`/`#hd-empresa` na faixa do dia | `app/index.html:120-128` |
| Nível 1 no JS: `preencherSeletorDeEmpresa()`, `empresasDoHd()`, `embarcacoesDaEmpresa()` e o handler do `#hd-empresa` | `app/app.js` |
| Nível 2: `embarcacaoDaVez()`, `embarcacaoEscolhida()` (a embarcação só vale dentro da empresa), `embarcacoesDoHd()` | `app/app.js` |
| Nível 3: `daEmbarcacaoEscolhida()` recorta o acervo (empresa → embarcação); `preencherSeletorDeCamera()` e `catalogosDoHd()` consomem esse recorte | `app/app.js` |
| Fita exige a escolha completa (`faltaEscolher`): sem embarcação ou sem câmera não desenha e a nota diz o que falta | `app/app.js` `desenharLinhaDoDia()` |
| Símbolos da cascata no app | `grep -c` = **25** em `app/app.js` |
| Empresa do payload = linha de `clientes` (`LEFT JOIN clientes cl ON cl.id = e.cliente_id`), nos DOIS papéis | `ground/api.py:5748` (observador) e `:5788` (cliente) |
| Estado ANTES (commit `b14eae0`) | `grep -c hd-empresa app/index.html` = **0**; `ReferenceError: empresasDoHd is not defined` na prova |
| Prova da cascata | `tests/e2e-a-cascata-da-linha-do-tempo.py` (11 checagens; VERDE no `main`) |
| Commit da entrega | **`351dbe9`** (`main`, enviado; `origin/main` = `351dbe9`) |

## Aceite

1. A fita da "Linha do tempo" **só desenha com a escolha completa** (empresa → embarcação → câmera/radar); incompleta, não desenha bloco e a nota diz o que falta.
2. **Trocar a empresa troca as embarcações E as câmeras** — medido por DOM (`#hd-empresa` → `#hd-camera`), não a olho.
3. Nível 3 nunca lista a câmera de outra embarcação; nível 2 nunca lista embarcação de outra empresa.
4. Prova **verde** no `main` e **vermelha** em `b14eae0` (o código antigo tem de rodar a prova).
5. Nada sobe ao VPS antes do commit no `main`; o deploy sai do `main`, não da árvore de trabalho.

## Fora de escopo

- `fronts/vms.css`: o layout não pediu.
- A aba "Gravado do HD": mantém a regra da Fase 1 (sem embarcação o seletor de câmera some e o acervo vale inteiro).
- O servidor: nenhuma rota nova foi necessária (`empresa_nome` já vem no payload dos dois papéis).
- Bump/release: a rodada fecha sem empacotar (regra do dono).

## Registro de execução FORA DE ORDEM (declarado)

O `coding` desta feature rodou **antes** de o forward existir: o plano foi escrito à mão em
`.hermes/plans/2026-12-18-a-camera-so-com-embarcacao.md` e o código saiu no commit `351dbe9` (18/12/2026).
Esta abertura registra o artefato que faltou — `requirements`/`clarify`/`plan`/`to-do` **depois** do código,
por correção de processo exigida pelo dono nesta data. A prova e o vermelho são os medidos acima.
