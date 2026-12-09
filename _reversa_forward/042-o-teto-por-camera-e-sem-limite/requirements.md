# 042 — o teto de transmissão POR CÂMERA e o vazio = SEM LIMITE (requirements)

**Dono (09/12/2026, verbatim):** *"se deixar o teto de transmissão vazio, a câmera continua transmitindo
enquanto a tela estiver aberta, pausa a transmissão nas outras regras, saindo da tela por mais de 60s
desligando o computador..."* · *"isso precisa ser definido por câmera, não por embarcação e nem por empresa"*
· *"prossiga"*.

**Escala:** 🟢 CONFIRMED (medida no código/banco de verdade) · 🟡 INFERRED · 🔴 GAP.

## O que a medição mostrou (working tree, 09/12/2026)

| # | O que | Medido | Onde | Escala |
|---|---|---|---|---|
| 1 | O teto é publicado **por embarcação**, não por câmera | a tela mandava `camera_id: ''` | `admin/admin.js` (bloco antigo `cfg-teto`) | 🟢 |
| 2 | O BANCO e a função **já** suportam por câmera | `config_bordo` tem `camera_id` na chave `(embarcacao_id, camera_id, chave)`; `publicar_config` já recebe `camera_id` | `ground/api.py:1368,1478` | 🟢 |
| 3 | O BORDO aplicava o teto **por embarcação** | `aplicar_config_local` gravava o `teto_s` com `''` fixo; `teto_do_bordo()` lia `camera_id=''` | `ground/api.py:1727`; `ground/agente_de_ordens.py:85` | 🟢 |
| 4 | O campo do admin **não aceitava vazio** | publicar vazio mandava `teto_s = 0` e a API **recusava** ("fora da faixa") | `ground/api.py:1427` | 🟢 |
| 5 | Mesmo sem nada publicado, a sessão **tinha prazo** | caía no cadastro do cliente ou em `TEMPO_MAXIMO_PADRAO = 900 s` | `ground/api.py:693-720,524` | 🟢 |
| 6 | O que **já** encerra a sessão (não muda) | 60 s sem batimento; bordo mudo; ordem sem resposta; o "parar" | `ground/api.py:2658-2725,529` | 🟢 |

## O pedido, decomposto

1. **O teto é POR CÂMERA** — cada câmera tem o seu, e **nada é herdado** da embarcação nem da empresa. A
   câmera que nunca publicou conta como **sem limite** (Decisão B).
2. **Teto vazio = SEM LIMITE de tempo** — a sessão vive enquanto a tela do cliente estiver aberta. O que a
   encerra são as regras que **já existem**: 60 s sem batimento (tela fechada / PC desligado), bordo mudo,
   ordem sem resposta e o "parar" do cliente/admin. Nada de um teto escondido de 15/30 min.
3. **O teto do PRODUTO continua cortando por cima** (Decisão A) — é a política global; e a rede de segurança
   do **bordo** (2 h, só para o envio órfão) fica como está (Decisão C).
4. **O teto por embarcação publicado hoje deixa de valer** (Decisão D) — a `bancada` tem `teto_s=900` com
   `camera_id=''`; o admin republica por câmera e o antigo sai de cena.

## Critérios de aceite (o que a prova tem de mostrar)

- **A** publicar `teto_s` **sem `camera_id`** → `422`; publicar **vazio (`0`)** → aceito = **sem limite**.
- **B** `teto_da_camera(EMB, CAM)` lê **a câmera**; uma câmera sem nada publicado = `0` (não herda).
- **C** a sessão de uma câmera sem teto nasce com `termina_em=''` e `segundos_max=0`; uma sessão de
  **outra** câmera (com teto) mantém o prazo.
- **D** o teto do PRODUTO, quando existe, corta por cima.
- **E** `/continuar` num "sem limite" **não inventa** prazo.
- **F** o BORDO aplica o `teto_s` **na câmera** (não em `''`), e a rede de 2 h do envio órfão continua vindo
  do env (não do teto publicado).

## Fora de escopo (não muda)

O teto do produto, o batimento de 60 s, o "bordo mudo", a ordem sem resposta, o "parar", a gravação (o corte
por tempo já espera a gravação) e a lista fechada de tempos.
