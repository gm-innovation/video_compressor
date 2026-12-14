# 060 — o veredito e o plano (roadmap)

**Veredito (medido, nesta rodada):** 🔵 **SIM, é possível isolar por cliente — e sem mudar o código do
motor.** Três das quatro camadas já são parametrizadas: **o banco** (`LECSOR_BANCO`, `ground/ferramentas.py:26,47`),
**a porta/bind do processo** (porta por `sys.argv`, bind por `LECSOR_BIND`, `ground/api.py:8674`) e **a mídia**
(`LECSOR_GRAVACOES_DIR` em `ground/gravacao.py:39-40`, `LECSOR_HD_DIR` em `ground/gravacao_continua.py:720`).
Ou seja: **uma instância por cliente sobe com variável + argumento, sem tocar em linha de código.**
O que **falta** (também medido): o **vídeo** (o `mediamtx` é um container com `paths: all_others` e as portas
WebRTC/HLS/API são **constantes no código**, `ground/api.py:153`) e o **destino do repasse** (uma var só,
`ground/repasse.py:118`); **2 tabelas sem dono** (`anuncios_recebidos` 9.814 linhas, `inventario_cameras`);
e **quem roteia** a requisição para a instância certa (hoje um só `host:8085`).
**Nada instalado, nada codado** — só depois do **"aprovado"**.

## Fase 0 — a decisão que muda o desenho (P0, e só ela trava tudo)
**[DUVIDA 1]** isolar por **CLIENTE** (a empresa) ou por **EMBARCAÇÃO** (o navio)? Medido: 4 embarcações, 2
clientes (`armador-demo`=3, `lecsor`=1). Cliente ⇒ 2 instâncias; embarcação ⇒ 4. **Enquanto o dono não
responder, as Fases 1-4 assumem POR CLIENTE.**
- **P0** a resposta do dono. **P2** registrar em `clarify.md`.

## Fase 1 — a instância por cliente (P0)
Provar, com teste, que uma segunda instância do MESMO binário (`ground/api.py`) sobe com `LECSOR_BANCO`,
porta e `LECSOR_GRAVACOES_DIR` próprios, e **não enxerga** o banco da primeira.
- **P0** o teste de isolamento (a instância B não lê o dado de A).
- **P0** o roteador: **um host/porta por cliente** (subdomínio) — decidir o desenho (nginx? porta? domínio?).
- **P1** o serviço systemd por cliente (um `pipeline-api-<cliente>.service`).
- **P2** a varredura das constantes fixas de porta (`8889/8888/9997`) → virar env.

## Fase 2 — o vídeo separado (P0/P1)
- **P0** o `mediamtx` por cliente: hoje 1 container, `all_others` (todo nome aceito) e portas fixas.
- **P1** o destino do repasse por cliente (hoje `LECSOR_DESTINO_SRT` é um só, `repasse.py:118`).
- **P2** trocar `all_others` por paths declarados por cliente (fecha o "todo nome entra").

## Fase 3 — os dados que hoje não têm dono (P1)
- **P1** dono em `anuncios_recebidos` (**9.814 linhas**, só `fluxo_id`/`ip`) e `inventario_cameras` (1 linha).
- **P2** revisar as ~25 tabelas presas por FK (`ingestoes`→`camera_id`, `sessoes`→`usuario_id`, …) — hoje
  herdam o dono; a partição precisa provar que herdam sempre.

## Fase 4 — a operação e a prova (P0)
- **P0** o **teste de queda**: matar a instância do cliente A e provar que B **continua no ar** (é o receio do dono).
- **P0** o admin de frota continua vendo **o conjunto** (a visão do dono não se perde no isolamento).
- **P1** o runbook de "subir um cliente novo" (instância + banco + pasta + mediamtx + rota).
- **P2** a segunda barreira: `pode_ver_embarcacao` (8 pontos, 303 filtros) **fica** — isolar não substitui o filtro.

## Limites declarados
- Isto **não** é estimativa de esforço: é o que foi medido. Dizer "X dias" seria chute — o dono cobrou o contrário.
- A VPS tem 7,7 GiB e **3,6 GiB livres** (medido antes): N instâncias num host só têm de ser medidas **antes**
  de subir (Fase 1) — não afirmo que cabe sem medir.
