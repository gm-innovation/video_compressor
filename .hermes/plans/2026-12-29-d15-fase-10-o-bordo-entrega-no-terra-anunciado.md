# 075 D15 — Fase 10: 8.8/RN-42 — o bordo entrega no TERRA ANUNCIADO da própria embarcação, caindo para o diretório

**Status:** **APROVADO** (dono, 29/12/2026: *"Aprovado: tenta o anunciado com backoff curto e cai pro
diretório, caminho nomeia a instalação, endereço da chave nunca entrega"*) — **IMPLEMENTADO**; falta o
ACEITE MEDIDO na máquina do dono (Fase 10 não fecha sem ele, §3.8).

## Ordem do dono (29/12/2026 17:22, verbatim)
> "preciso que o reversa me garanta isso"

**Contexto medido:** terra 0.99.0 no Servidor 2, grade de um bordo só, mas o último retrato é das **15:53** —
há **87 min** na foto das 17:21. O dia foi gasto em fases de tela (8 e 9) enquanto o **8.8/RN-42** — bordo
entregar no terra anunciado da própria embarcação, caindo para o diretório — ficou **declarado fora da frente**.
*"Tela certa com dado velho não é aceite."*

## A regra que passa a valer (§3.8, registrada com o verbatim)
1. Nenhuma fase fecha, e nenhuma release sai como "funcionou", sem o critério de pronto medido na máquina real
   do dono: **sinal contínuo do bordo neste terra por ≥ 5 min**, último sinal sempre fresco, entrega aceita sem
   recusa nova, **foto da tela do dono**.
2. Defeito que bloqueia o critério de pronto não pode ser declarado "fora da frente" para fechar fase: ou entra
   na fase, ou a fase fica aberta declarando o bloqueio.
3. Fatiar escopo aprovado sem a palavra do dono é proibido.
4. Prova em laboratório, suíte verde e deploy são **etapas**, nunca veredito. Veredito só com aceite medido.

## O defeito, por arquivo:linha
- `ground/licenca.py:249-254` — `endereco_do_terra()`: **o endereço de dentro da chave vence tudo**.
- `ground/licenca.py:516-518` — `base_do_terra()` retorna o endereço da CHAVE **antes** de tentar o diretório.
- `ground/agente_de_ordens.py:117-131` — `base_do_lado_terra()` é a fonte única do endereço de entrega.
- Muse (15:56:44): o bordo entrega em `http://187.127.60.250:8085` (central) com o terra anunciado
  (`10.10.100.25:8765`) de pé → o último retrato no Servidor 2 fica velho (15:53).

## Fases
- **10.A (P0)** — ordem de preferência: **anunciado da embarcação da chave** primeiro; **diretório** como queda;
  o endereço de dentro da chave deixa de vencer sozinho; conferência de identidade também no anunciado.
- **10.B (P0)** — o caminho usado é declarado nas duas telas (`anunciado`/`diretorio`/`cache`/`chave` + endereço
  + hora da última entrega aceita).
- **10.C (P0)** — prova VERMELHA com o comportamento de hoje e VERDE com a entrega no anunciado (200).
- **10.D (P0/P1)** — o nível equipamento/uid do RN-41 entra aqui se for necessário para o sinal fechar.
- **10.E (P0)** — critério de pronto na máquina real do dono (sinal contínuo ≥ 5 min, último sinal fresco,
  entrega aceita sem recusa nova, foto) + a limpeza do ruído pelo caminho nomeado.

## Regras de sempre
commit sozinho, push sozinho, release pelo GitHub só validada, deploy do central só com aprovado, token nunca em
chat, log ou memória. Bancada do bordo segue **0.95.0** gravando Cam1 e Radar; terra **Servidor 2 = 0.99.0**.

## Dúvidas abertas (16–18, em `clarify.md`)
16 — anunciado fora do ar: cai para o diretório já na 1ª falha ou tenta com backoff?
17 — o caminho declarado nomeia a INSTALAÇÃO de destino, ou basta o tipo + endereço?
18 — o endereço de dentro da chave deixa de ser usado para sempre, ou fica como último recurso?
