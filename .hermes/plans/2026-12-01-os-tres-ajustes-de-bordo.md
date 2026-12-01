# Plano — os três ajustes de bordo (pré-congelamento do app de captura)

**Data:** 01/12/2026 · **Roda:** 011 (follow-up da 010) · **Versão alvo:** 0.44.0
**Estado:** os três itens estavam **medidos e não implementados** ao fechar a 0.43.0; o dono pediu o que
faltava aprovar, a lista foi apresentada e ele respondeu **"prossiga"** → implementar, provar, publicar.

## Por que estes três, e só estes

O app de captura vai ser **congelado** (o dono, 01/12/2026: *"não poderemos ficar atualizando o app de
captura, para atualizarmos teremos que ir pessoalmente a cada embarcação e atualizar via pen drive"*).
Antes de trancar, entra o que já está medido — e **nada** que não esteja: os três itens abaixo saem de
medição, não de opinião. Tudo o que é do **front de terra** continua fora do congelamento.

## Item 1 — a PSI do TS (o `~+100 kbps` que o dono viu na qualidade)

| | |
|---|---|
| **O pedido (dono, 01/12/2026)** | *"vamos aproveitar e fazer uma revisão, está dando uns 100kbps de diferença pra mais na qualidade selecionada"* |
| **O que foi medido** | a 800 kbps o bloco sai com **892,0 kbps**: encoder **815,5** + TS **17,4** + stuffing **25,8** + **PSI 33,3** |
| **A correção** | PSI mais barata no muxer do bloco: `pat_period=1` (+ `sdt_period=1` onde a lista couber) |
| **A restrição (medida agora)** | dentro do `tee` o `:` separa opção e **não há escape** para o valor — cabe **um** par; o segundo vira opção do muxer externo (`Unknown option 'sdt_period'`) |
| **Escopo** | o **bloco** (o artefato que a tela mede). O relé/retenção do vivo **não** entra (o PSI dele não chega ao enlace: o mediamtx reenquadra o fluxo) |

## Item 2 — a janela preta (`windowsHide`)

| | |
|---|---|
| **O defeito** | `desktop/servidor.js` sobe mediamtx + api + gravador com `spawn(..., {shell:false})` **sem** `windowsHide` — cada filho (e cada reinício automático) pode abrir a janela de console no Windows |
| **A correção** | `windowsHide: true` nos **dois** `spawn` (a subida e o reinício) |
| **Escopo** | o app desktop; nada de comportamento de gravação |

## Item 3 — o fim da sombra (`apagar=True`)

| | |
|---|---|
| **A regra (dono — D-01)** | *"D-01 tem que manter o mesmo arquivo"* |
| **O estado** | `anexar_fechados()` anexa o bloco fechado ao acervo e **não apaga** o bloco (a *sombra*): o acervo é construído em paralelo, ao custo de **disco em dobro** |
| **A condição escrita no próprio código** | *"quando o produto passar a ler o acervo, este `apagar` vira True"* — **já lê** (`blocos()` e `pedaco_do_acervo()` consultam o acervo; o `bloco_fechado()` idem) |
| **A correção** | `apagar=True` por padrão; `anexar_fechados(apagar=False)` **mantém** a sombra para a bancada medir os dois caminhos |
| **O anel/limite já existe** | com o acervo ligado o anel é pela **frente do arquivo** (`acervo_continuo.recortar`) e o limite é a cota do admin ou o espaço livre menos a reserva — **não** ficar sem limite de disco |

## Fora de escopo (declarado, para não virar surpresa)

- miniaturas na fita (B-03);
- re-encode dos blocos 4:2:2 antigos;
- qualquer mudança no front de terra (a tela, a fita, o player).

## Provas obrigatórias

1. **PSI na bancada** (`scratch/probe0206-psi-no-tee.py`): a matriz A–E, com o ffmpeg do produto.
2. **O comando do produto** (`tests/test-acervo-continuo-no-bordo.py`, seção A): as duas formas (com e sem
   relé), e o mp4 **sem** PSI.
3. **O fim da sombra** (mesmo teste, seções B e B2): o bloco fechado **sai** do disco; com `apagar=False`
   fica; o pedaço do acervo continua **byte a byte** o bloco.
4. **A janela** (`tests/test-app-sobe-o-servidor-local.py`): os dois `spawn` com `windowsHide`, mais o
   `subir()` de verdade.
5. **Regressão inteira** (`tools/regressao-0130.py`) verde, agora com o teste do app de captura dentro da
   lista.

## Regra de autorização

Nada além do acima. Qualquer achado novo que mude escopo **volta para este plano**.
