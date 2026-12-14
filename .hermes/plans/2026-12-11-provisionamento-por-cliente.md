# Provisionamento por cliente: um container próprio (ou o IP que o dono indicar)

**Pedido (dono, verbatim, 11/12/2026):** *"o que eu preciso é que quando eu criar um novo cliente e/ou
embarcação, seja criado um container pra ele dentro da nossa vps, a menos que eu forneça um endereço de ip
de outra vps, de um servidor ou NAS"*.
**Status:** PLANO — nada de código antes do **"aprovado"**. Isso é a **Fase 2** do Reversa 060
(`_reversa_forward/060-isolamento-por-cliente/`): o 060 decidiu *dá para isolar*; este plano faz *criar sozinho*.

## Fatos MEDIDOS que sustentam este plano
- O terra **já é instalável por 1 clique**: `docs/instalacao-terra.md` → `instalar-terra.sh` sobe **o próprio
  `mediamtx`** + a API (unidades `lecsor-mediamtx`/`lecsor-terra`), aceita `LECSOR_ENDERECO`/`LECSOR_TLS` e
  **roda em container** ("Sem systemd (NAS, container, VPS sem systemd)", via `/opt/lecsor-terra/lecsor-terra.sh`).
- O app é **parametrizado por ambiente**: `LECSOR_BANCO` (`ground/ferramentas.py:26,47`), porta por `sys.argv`
  + `LECSOR_BIND` (`ground/api.py:8674`), mídia por `LECSOR_GRAVACOES_DIR`/`LECSOR_HD_DIR`, CORS por
  `LECSOR_CORS_ORIGENS` (`ground/api.py:92-95`).
- A VPS tem **docker** (o `mediamtx` já é um container) e o lado terra roda em **systemd** (`pipeline-api`).
- **O que NÃO foi medido:** quanto de RAM/CPU/disco consome **uma** instância completa (API+mediamtx+ffmpeg)
  — e por isso **não** afirmo quantas cabem nos 7,7 GiB do host. Mede-se na Fase 1.

## Fases (cada uma com a prioridade dentro)

### Fase 1 — a "semente" de uma instância (P0)
Definir **como** uma instância nasce: **imagem docker do terra** (construída do `.tar.gz`/repo) **ou** o pacote
`instalar-terra.sh` rodado num container base. A instância de referência sobe com banco, porta e mídia próprios.
- **P0** a imagem (ou o pacote) e o `docker run` de referência; `(v)` a instância responde `/api/saude`.
- **P0** **medir o consumo de UMA instância** (RAM/CPU/disco) — é o que permite dizer quantas cabem.
- **P1** o volume do banco (`LECSOR_BANCO` em volume) e o volume da mídia (`LECSOR_GRAVACOES_DIR`).

### Fase 2 — o gatilho no admin (P0)
Ao **criar cliente/embarcação**, o lado terra chama o provisionador.
- **P0** o módulo `provisionamento.py` no lado terra (cria/derruba/consulta a instância).
- **P0** a gravação do vínculo: **instância ← cliente/embarcação** (nova tabela com dono, como as outras).
- **P1** a tela no admin: fila de provisionamento + **estado** (subindo/no ar/falhou) + o endereço de cada instância.
- **P2** reprovisionar/excluir quando o cliente/embarcação muda.

### Fase 3 — o destino alternativo por IP (P0)
Se o dono **informar um endereço** (outra VPS/servidor/NAS), a instalação vai **para lá**, não para o host.
- **P0** o caminho remoto: `scp` do pacote + `instalar-terra.sh` por SSH no endereço dado.
- **P0** a guarda: mesma senha do `install` só quando o dono **declara** (nada de chute de credencial).
- **P1** o campo no cadastro do cliente/embarcação ("endereço da instância") + validação do que é (IP/host).
- **P2** o re-provisionamento e a checagem de saúde do endereço dado (a instância saiu? a API responde?).

### Fase 4 — o roteamento para a instância certa (P0/P1)
- **P0** cada cliente fala com **a sua** instância (subdomínio ou porta) — hoje é um `host:8085` só.
- **P1** o admin de frota continua vendo **o conjunto** (as instâncias e a soma).
- **P2** fechar o `all_others` do mediamtx por instância.

### Fase 5 — a prova (P0)
- **P0** o **teste de queda**: matar a instância de A e provar que B **segue no ar**.
- **P0** o teste do **destino alternativo**: criar um cliente apontando para um endereço e provar que a
  instalação foi lá (o host local **não** ganhou instância nova).
- **P1** o runbook "subir um cliente novo" (homem e automático).

## [DUVIDA] — para o dono decidir (trava as Fases 2-5)
1. **O gatilho é por CLIENTE ou por EMBARCAÇÃO?** ("cliente e/ou embarcação" — medido: 2 clientes, 4
   embarcações; por cliente = 2 instâncias, por embarcação = 4).
2. **Os clientes que já existem** (o `armador-demo` com 3 embarcações e o `lecsor` com 1) migram para
   instâncias novas, ou ficam onde estão?
3. **Cada instância é um container docker no MESMO host, certo?** (o pedido diz "dentro da nossa vps") —
   confirmo que o disco e a RAM seguem compartilhados do host (medido: 1 volume, 7,7 GiB).
