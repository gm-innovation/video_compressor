# 061 — a capacidade medida do lado terra (requirements)

**Pergunta (dono, verbatim, 11/12/2026):** *"da forma como está hoje, quantos clientes, embarcações e câmeras
conseguimos atender?"*.
**Status:** MEDIÇÃO (este Reversa é a medição; não há código a escrever sem o **"aprovado"** de uma mudança).

## A pergunta, em uma frase
**Qual é o teto de clientes/embarcações/câmeras da VPS do lado terra como ela está hoje?** O veredito é MEDIDO
(abaixo e em `roadmap.md`); o que não deu para medir está marcado como **não sei**.

## O que foi MEDIDO (prova: `scratch/medir-capacidade.py` e `scratch/medir-capacidade-2.py`, rodados na VPS)

### O que já existe hoje (a régua)
- **2 clientes** (`armador-demo`, `lecsor`), **4 embarcações**, **12 câmeras**, **17 ingestões**.
- `saude_bordo`: 44.756 linhas, **1 embarcação** enviando, janela de **22,0 dias** (19/11 → 11/12).

### O gargalo medido: o BANCO
- `saude_bordo` = **235,31 MB** dos 262,4 MB do banco (o resto: `auditoria_acesso` 16,35 MB, `anuncios_recebidos` 1,06 MB).
- Ritmo: **2.036 linhas/dia** para **1** embarcação → **~12 MB/dia por embarcação** (banco inteiro).
- Disco livre: **40.795 MB** (de 96 G, 58 G usados).
- Conta direta (só o banco, sem rotação): **10 embarcações ≈ 342 dias · 50 ≈ 68 dias · 100 ≈ 34 dias**.

### O host (o que aperta)
- **2 vCPU**, `load average` **1,11** — e `top` mostra **33,3 % de steal** (`Cpu(s): 22,2 us, 33,3 sy, 11,1 id, 33,3 st`):
  a VPS divide o processador com outros inquilinos.
- **RAM**: 7.940 MB no total, **3.496 MB disponíveis**, **swap 0**.
- O LECSOR **não** é o único morador: `uvicorn` 1.160 MB, `hermes` ×3 (440/345/214 MB) no mesmo host.

### O vídeo (o que é barato e o que não sei)
- O terra é **relé** (`-c copy`, `ground/repasse.py:12` — "nunca reencodar"); **1** stream ativo hoje.
- `mediamtx`: 6,1 % de CPU, **42 MB**, `docker stats` = cpu **10,38 %**, mem **42 MiB**, net acumulada **734 GB** recebidos.
- `ffmpeg` (fonte sintética): **31,9 %** de CPU, 83 MB.
- **Banda MEDIDA (`speedtest-cli`, servidor próximo):** **898,24 Mbit/s de subida**, **887,54 Mbit/s de
  descida**, ping 4,87 ms. A ~1,5 Mbps por stream (`-b:v 1500k`), o link aguenta **~590 streams simultâneos**
  (contando ingestão e cada espectador 1× o bitrate). `eth0` responde `speed=-1` (virtualizado) e por isso a
  medida saiu por teste, não por leitura de NIC.

## RF — o que uma resposta se compromete a dizer (para o dono aferir)
- **RF1** um número **por unidade** (cliente, embarcação, câmera), não "depende".
- **RF2** a **conta aberta** (o que foi medido, por quê), para o dono poder conferir.
- **RF3** dizer **"não sei"** onde não deu para medir — em vez de inventar (o que **não** foi medido está marcado).

## Saídas
- Os números são deste host (VPS Hostinger KVM 2, medido agora). **Não** valem para outro host sem medir de novo.
