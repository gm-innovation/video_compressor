# F4 — o gravador admite mais de uma câmera? (a prova vermelha, medida)

**Item do plano (010, F4):**

1. *"O gravador vira N instâncias (uma por dispositivo), cada uma com o seu acervo, o seu índice e a sua fita."*
2. *"Quais câmeras gravam e o teto são sempre do admin (D-03)"* — o produto não fixa 2, 4 ou 8.
3. [P1] O disco e a cota são do PC (não da câmera).
4. [P2] A tela de gravações do cliente ganha seleção de câmera.

## O que já é por câmera (medido)

| peça | radar | flir | veredito |
| --- | --- | --- | --- |
| `camera()` | `radar` | `flir` | 🟢 por câmera |
| pasta do **acervo** (`acervo_continuo.pasta`) | `hd/radar` | `hd/flir` | 🟢 por câmera |
| fluxo do **relé** (`fluxo_do_relay`) | `gravador-radar` | `gravador-flir` | 🟢 por câmera |
| rótulo | `radar` | `flir` | 🟢 por câmera |

## O que é ÚNICO — e por isso COLIDE (a prova vermelha)

| peça | caminho | medido |
| --- | --- | --- |
| arquivo do **pid** | `hd/gravador.pid` | 🔴 IGUAL para as duas |
| arquivo do **desejo** | `hd/ligada.txt` | 🔴 IGUAL para as duas |
| pasta dos **blocos** | `hd/` (plano) | 🔴 IGUAL para as duas |

`python probe0203-cameras.py` → **exit 1**, com a evidência nos arquivos reais:

```
C:\...\Temp\lecsor-0203-...\hd\gravador.pid == C:\...\Temp\lecsor-0203-...\hd\gravador.pid -> True
C:\...\Temp\lecsor-0203-...\hd\ligada.txt  == C:\...\Temp\lecsor-0203-...\hd\ligada.txt  -> True
o acervo JÁ é por câmera (bom): 'radar' != 'flir' -> True
```

**Consequência, no produto:** com duas câmeras na lei, a segunda instância encontra o `gravador.pid`
da primeira **de pé** → o supervisor responde *"já estava de pé"* e **nela não sobe nada**; e o
`ligada.txt` é um só, então **desligar a flir desliga o radar**. Se as duas gravassem, o bloco de cada
uma nasceria com **o mesmo nome no mesmo diretório** (o nome do bloco é o relógio) — uma escrita
sobrescreve a outra. O **acervo** (o de maior valor) já nasce separado, e o **relé** também.

## O conserto — o desenho (decisões técnicas)

1. **Estado por câmera** (`_arquivo_do_pid`/`_arquivo_do_desejo`, `gravador_pid`, `gravador_criado_em`,
   `_laco_vivo`, `_subir_gravador`, `_parar_gravador`): o nome ganha a câmera. **A câmera "radar"
   mantém os nomes de hoje** (`gravador.pid` / `ligada.txt`) → a atualização **não perde** o desejo que
   o admin já deu na 0.42.0 (o bordo instalado tem `ligada.txt` valendo).
2. **Pasta dos blocos por câmera**: `diretorio()/blocos/<slug-da-camera>/` para as **novas**, com o
   catálogo lendo **também** a pasta plana de hoje (`hd/bloco-*`) — o acervo antigo **não muda** (D-04)
   e a linha do tempo não perde o fim de semana.
3. **A lei das câmeras**: a instalação declara a lista (`LECSOR_HD_CAMERAS=radar,flir`); cada instância
   roda com o `LECSOR_HD_CAMERA` da sua. O **admin** liga/desliga cada uma pelo mesmo arquivo de desejo
   (agora por câmera) — o produto continua **sem fixar** 2, 4 ou 8 (D-03).
4. **A rede de caracterização antes de mexer** (o que já roda e **não pode** passar a mentir):
   `tests/test-rele-do-gravador-e-supervisor.py`, `tests/test-bloco-do-bordo-toca.py`,
   `tests/test-escolha-do-disco-e-cota-do-hd.py`, `tests/test-acervo-continuo-no-bordo.py`,
   `tests/test-alvo-do-admin-na-gravacao.py` — todos verdes hoje; a F4 tem de **continuar** medindo o
   caso de uma câmera (e é ele que o bordo instalado usa).

**Veredito desta fase:** 🟢 o que já é por câmera está medido; 🔴 o estado único do gravador estava
**medido** (o vermelho acima, com o comando e a saída) — e o conserto entrou.

## O conserto (feito, no `main`)

| item | o que mudou |
| --- | --- |
| estado por câmera | `gravador[-<camera>].pid` e `ligada[-<camera>].txt`; a câmera "radar" fica **sem** sufixo (os nomes da 0.42.0 — a atualização não perde o desejo já dado) |
| blocos por câmera | `pasta_dos_blocos()`: no radar a pasta **plana** de hoje; nas câmeras novas, `blocos/<camera>/` |
| a lei | `cameras_de_gravacao()` lê `LECSOR_HD_CAMERAS=radar,flir`; sem a lista, a câmera única de sempre |
| o supervisor | `garantir()` virou o laço das câmeras (o corpo por câmera é o `_garantir_uma`); com **uma** câmera a resposta é a de sempre, sem chave nova |

**O mesmo probe, depois:** `VERDE — a segunda câmera convive com a primeira` (exit 0), com
`gravador.pid` ≠ `gravador-flir.pid` e `ligada.txt` ≠ `ligada-flir.txt` nos arquivos reais da bancada.
**Prova permanente:** `tests/test-gravador-com-mais-de-uma-camera.py` (19 provas, no `main`), mais os 7
testes do gravador que já existiam — todos verdes.

**O dispositivo por câmera (feito).** O dispositivo de vídeo é o recurso **exclusivo**: duas instâncias
com o mesmo dispositivo = o `dshow` não abre na segunda. `api.dispositivo_do_radar(camera)` resolve a
câmera da vez pelo `id`, pelo `tipo` ou pelo `rótulo` — e **sem nome o radar de sempre** (intacto) —, e
o `_do_cadastro()` do gravador passa a câmera da instância. Prova:
`tests/test-dispositivo-por-camera.py` (11 provas, com o `api.py` de verdade e um banco com o radar e a
FLIR).

**O catálogo sobe por câmera (feito).** O agente publicava um catálogo só (o do resumo do processo). Agora
ele percorre `cameras_de_gravacao()` e publica o de **cada** câmera — o resumo, os blocos e o índice são
os DELA e o `camera_id` vem do cadastro (`_resolucao_da_camera`). Prova:
`tests/test-catalogo-por-camera.py` (10 provas, com o agente de verdade e o bordo dobrado).

**A tela do cliente mostra uma câmera por vez (feito).** A tela de Gravações ganhou o seletor
(`#hd-camera`, dentro do `#hd-filtro`) e a fita, o acervo do dia e o player usam o **catálogo da vez**
(`cameraDoHd`/`catalogosDaCamera`/`catalogosDoHd`). O seletor só aparece com **mais de uma** câmera; sem
escolha (ou com escolha que não existe mais) a tela cai na **primeira publicada** — o radar, que é a
primeira da ordem da instalação —, e com uma câmera só a tela é exatamente a de sempre. Com duas câmeras
a fita **não mistura** os blocos (media 2 blocos somados antes; agora mede os 1 de cada). Prova:
`tests/test-camera-na-fita.py` (9 provas, recortando as funções reais e rodando no Node).

**F4 FECHADO** (itens 1–4: o gravador, o dispositivo, os leitores/estado/resumo, o catálogo e a tela).
O que falta da feature 010 é só a **F5** (release + deploy + vault).
