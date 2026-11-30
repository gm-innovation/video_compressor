# Requirements: DVR/NVR do radar de óleo e da FLIR

> Identificador: `001-dvr-do-radar-e-flir`
> Data: `2026-11-30`
> Pasta da extração reversa: `_reversa_sdd/`
> Confidência: 🟢 CONFIRMADO, 🟡 INFERIDO, 🔴 LACUNA / DÚVIDA

## 1. Resumo executivo

A tela "Gravações" passa a funcionar como um **DVR/NVR**, mas **só para o radar de óleo e a câmera
FLIR** — as câmeras comuns ficam fora. O operador e o cliente escolhem o dia, veem a **linha do tempo**
do que existe, clicam no horário e **tocam** o trecho gravado no PC de captura (bordo) e o gravado em
terra. Hoje a tela não entrega isso: o "ver" baixa um arquivo cortado e o player não consegue decodificar
nenhum bloco (evidência medida no Anexo A).

## 2. Contexto a partir do legado

> **A extração reversa ainda não rodou** neste projeto: `_reversa_sdd/` está vazia (o `/reversa` foi
> instalado em 0.31.0 mas nunca foi executado). As citações abaixo são, por ora, do **código medido** —
> confidência 🟢 pelo teste que a produziu, não pelo artefato do Reversa.

| Fonte | Trecho relevante | Confidência |
|-------|------------------|-------------|
| `ground/gravacao_continua.py#comando_do_gravador` / `especificacao_do_tee` | Gravação full time do radar em blocos de 60 s; o muxer é `tee` (bloco + relé do ao vivo) com `movflags=+frag_keyframe+empty_moov+default_base_moof` | 🟢 |
| `ground/agente_de_ordens.py#atender_pedidos` (`read_bytes()`) | O bordo envia o bloco lido do disco **no instante do pedido** — inclusive o bloco ainda aberto | 🟢 |
| `ground/api.py#/api/hd/pedir` (6047) e `#/api/hd/tocar` (4083) | O "ver" do cliente só toca o arquivo que **um pedido** já trouxe para terra | 🟢 |
| `ground/gravacao_continua.py#blocos` / `blocos_no_intervalo` | O catálogo do HD é publicado por bloco (nome = `bloco-AAAAMMDD-HHMMSS.mp4`), com `inicio`/`fim`/`bytes` | 🟢 |
| `app/app.js#trechosDoCatalogo` (891), `#pedidoDoTrecho` (904), `#tocarTrecho` (1007) | A "linha do tempo" de hoje é uma fita estreita do **trecho ao vivo**, não do acervo | 🟢 |
| `app/app.js#pedirTrechoDoHd` (1789) | O caminho do cliente hoje é "pedir" → esperar → "ver" | 🟢 |
| Anexo A | Bancada: o `tee` não pede o cabeçalho global ao encoder → `avcC` vazio → nenhum decodificador abre o bloco | 🟢 |

## 3. Personas e cenários de uso

| Persona | Objetivo | Cenário-chave |
|---------|----------|---------------|
| Cliente (tipos 1 a 4) | Achar e rever o radar/FLIR das embarcações que ele pode ver | Abre "Gravações", escolhe a embarcação e o dia, clica no horário e assiste |
| Observador (Petrobras / IBAMA) | Ver o radar/FLIR de todas as empresas | Percorre a linha do tempo por embarcação, sem ver câmera comum |
| Admin / operação | Triagem e conferência do que existe gravado a bordo | Confere buraco na linha do tempo e baixa o intervalo |
| Dono (Alexandre) | Garantir que nada é perdido nem mostrado a quem não pode | Vê a regra do escopo valendo nas duas pontas |

## 4. Regras de negócio novas ou alteradas

1. **RN-01 — O DVR é do radar de óleo e da FLIR, e só deles.** Câmera comum **não** entra na linha do
   tempo nem no player; a tela não pode somar câmera comum a esse acervo. 🟢
   - Origem no legado: os 4 tipos de cliente (observador vê radar/FLIR e **nenhuma** câmera comum).
   - Tipo: nova.
2. **RN-02 — O terra nunca abre conexão para o bordo.** O acervo só aparece enquanto o bordo estiver vivo
   e puxando o canal dele (a regra que já vale para o comando). 🟢
   - Tipo: alterada (hoje o fluxo depende de o bordo responder a um pedido avulso).
3. **RN-03 — Bloco aberto não é acervo.** O bloco que ainda está sendo gravado não é oferecido como
   trecho; o pedido responde "em gravação". 🟢
   - Tipo: nova (corrige o corte medido no Anexo A).
4. **RN-04 — O que chega em terra é validado antes de virar histórico.** Um trecho incompleto não pode ser
   marcado como entregue nem oferecido para tocar. 🟢
   - Tipo: nova.
5. **RN-05 — A regra "gravação só até o cliente sair"** (J5) continua valendo para o gravado em terra e
   está **violada** hoje. 🟡
   - Tipo: alterada.

## 5. Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de aceite | Confidência |
|----|-----------|------------|--------------------|-------------|
| RF-01 | O bordo grava o radar/FLIR em formato decodificável (SPS/PPS no `avcC`) | Must | O mesmo comando do app gera arquivo que o `ffprobe` lê e decodifica 5 quadros | 🟢 |
| RF-02 | A tela mostra a linha do tempo do dia (existe/buraco/agora) só de radar e FLIR | Must | N câmeras comuns aparecem na linha do tempo | 🟢 |
| RF-03 | Clicar na linha do tempo toca o trecho daquele horário, sem pedido prévio | Must | Medido no navegador: clique → quadro na tela | 🟢 |
| RF-04 | O bordo atende leitura de trechos pelo canal que ele já puxa | Must | O terra recebe os bytes exatos, com hash conferido | 🟢 |
| RF-05 | "Baixar o intervalo" exporta o período escolhido | Should | Arquivo entregue íntegro para um intervalo de 5 min | 🟢 |
| RF-06 | Pedido de bloco aberto responde "em gravação" e não entra no acervo | Must | Arquivo cortado não fica com estado `enviado` | 🟢 |
| RF-07 | O observador (Petrobras/IBAMA) vê o DVR de todas as empresas | Must | Mesma prova dos 4 tipos, agora na linha do tempo | 🟢 |
| RF-08 | Ir ao vivo a partir da linha do tempo | Should | Botão leva ao fluxo ao vivo já existente | 🟡 |

## 6. Requisitos Não Funcionais

| Tipo | Requisito | Evidência ou justificativa | Confidência |
|------|-----------|----------------------------|-------------|
| Rede | O terra não abre conexão para o bordo (nenhuma porta no PC de captura) | Regra do dono (25/11/2026) | 🟢 |
| Banda | O clique custa ~1 segmento; consumo medido e informado | Segmento de 60 s ≈ 10 MB no bordo | 🟢 |
| Observabilidade | Toda leitura e cada trecho entregue/recusado entram na auditoria | "nada é apagado" (trilha imutável) | 🟢 |
| Segurança | O DVR não expõe IP nem credencial de câmera | Regra do dono (25/11/2026) | 🟢 |
| Desempenho | 30 fps travados; o DVR não pode derrubar o ao vivo | Piso atual do produto | 🟡 |

## 7. Critérios de Aceitação

```gherkin
Cenário: o cliente abre o DVR do radar e toca um horário
  Dado que o radar de óleo tem gravação no bordo para o dia escolhido
  E a linha do tempo é desenhada só com radar e FLIR
  Quando o cliente clica no horário 10:48 na linha do tempo
  Então o quadro do trecho aparece na tela sem passar por "pedir"

Cenário: câmera comum não entra no DVR
  Dado que a embarcação tem câmera comum e radar
  Quando o cliente abre "Gravações"
  Então a linha do tempo e o player não oferecem a câmera comum

Cenário: bloco ainda em gravação não é acervo
  Dado que o cliente pede o bloco do minuto corrente
  Quando o bordo responde
  Então o pedido fica "em gravação" e o arquivo não é servido como trecho

Cenário: o bordo está fora
  Dado que o bordo parou de puxar o canal
  Quando o cliente abre a linha do tempo
  Então a tela mostra o que já está em terra e diz que o bordo não está respondendo
```

## 8. Fora de escopo (declarado)

- Câmeras comuns no DVR (decisão do dono, 30/11/2026).
- Trocar a VPS pelo Supabase no ao vivo (decisão já tomada: não substitui).

## 9. Dúvidas (a resolver no `/reversa-clarify`)

1. **[DÚVIDA]** O gravado em terra entra no mesmo player já nesta rodada, ou só o do bordo?
2. **[DÚVIDA]** O segmento padrão do bordo continua em 60 s ou vai para 10 s (seek mais fino, mais banda)?
3. **[DÚVIDA]** A FLIR entra já no escopo ou fica como segunda etapa (ela não aparece nos dados atuais)?

---

## Anexo A — Evidência medida (30/11/2026)

| # | Fato | Como foi medido |
|---|------|-----------------|
| E1 | O bloco do bordo tem o `avcC` **vazio** (8 bytes) → nada decodifica | `xxd` do bloco real na VPS: `ftyp`(28) → `moov`(708), `avcC` em `0x1fc` = `00 00 00 08 61 76 63 43` |
| E2 | Bancada com o ffmpeg **do produto**: sem `-flags +global_header` → `avcC` vazio e decode FALHOU; com a flag → `avcC` de 53 B com SPS/PPS e decode OK | `bancada-avcc2.sh` + `bancada-avcc-check.py` |
| E3 | O trecho que chega em terra é cortado: 2 621 468 B contra 11 136 572 B do catálogo (4,2×) | `hd_pedidos` × `hd_catalogo` do banco real |
| E4 | O player abre preto com a duração certa (0:14) e não decodifica | print do dono + `ffprobe` no arquivo do pedido |
