# T018 — o aceite de campo (o dono, no bordo, painel × máquina)

**O que se prova:** o painel `/admin` acompanha o PC de bordo **em até 2 ciclos (≤ 20 s)** e o clique em
"Atualizar" **sempre responde** (com dado igual, escreve "sem novidade desde HH:MM:SS").

**Antes de começar:** o lado terra (o painel que serve o `/admin`) tem de estar com o código da 068
(cadência 10 s em `ground/agente_de_ordens.py` + `admin/admin.js`). Enquanto o terra estiver na versão
antiga, o aceite mede a versão antiga — não a desta rodada.

## Passo a passo (linguagem de leigo)

1. No PC de bordo, deixe aberta a tela que mostra a saúde da máquina (a mesma que você usou para conferir).
2. Na sua máquina, rode, na pasta do projeto:

   ```
   uv run --with websocket-client --python 3.14 python ^
     _reversa_forward/068-o-monitoramento-em-tempo-real/audit/t018-coletar-painel.py
   ```

   (se quiser apontar para outra URL, passe como primeiro argumento; por padrão ele abre
   `http://187.127.60.250:8085/admin`).
3. **Na primeira vez**, a janela do Chrome que abrir vai pedir login: entre normalmente. O perfil fica salvo,
   então nas próximas vezes ele já abre logado.
4. O próprio programa espera ~40 s e faz 4 ciclos de 10 s, tirando print e carimbando o que o painel diz
   (hora do relógio da tela, idade do retrato e os KPIs). Ele **não julga nada** — quem julga é você.
5. Olhe o painel e o PC de bordo ao mesmo tempo e escreva, na coluna **"o que o PC de bordo mostrava"** de
   `_reversa_forward/068-o-monitoramento-em-tempo-real/audit/t018-coleta.md`, o que a máquina mostrava em cada ciclo.
6. Clique em **Atualizar** uma vez com o dado igual: tem de aparecer **"sem novidade desde HH:MM:SS"** e a tela
   tem de redesenhar (não pode parecer surda).

## Veredito do aceite

| Resultado | Critério |
|---|---|
| **passou** | todo número do painel apareceu no bordo em ≤ 2 ciclos (≤ 20 s) e o clique respondeu nas duas situações |
| **com ressalvas** | o painel acompanhou, mas algum bloco (ex.: uma embarcação) ficou para trás — anotar qual |
| **não passou** | algum valor demorou mais de 2 ciclos, ou o clique ficou mudo — anotar o ciclo e o bloco |

Prints e tabela ficam em `audit/` e `audit/capturas/t018-ciclo-*.png`. **Sem bump/release** até este aceite.
