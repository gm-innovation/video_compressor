# User story — O cliente pede e a camera sobe

**Como** cliente (dono da embarcacao), **quero** iniciar a transmissao de uma camera pela web,
**para** acompanhar o que acontece a bordo.

## Fluxo
1. Cliente abre `/app`, clica *Transmitir* → *Iniciar transmissao* (`README.md:368-370`).
2. A ordem nasce no terra (`api.py:659 enfileirar_ordem`) e vai para `ordens_do_bordo`
   (`db/schema-transmissao.sql:38`).
3. O agente do bordo pergunta e obedece (`agente_de_ordens.py:162`), chamando `/api/cameras/ligar`.
4. O video comprimido sobe por SRT; terra publica WebRTC (`ground/repasse.py:1`).

## Criterios (J2, `docs/smoke.md:23`)
- fps, Mbps, latencia, tempo de subida e a imagem decodificada no navegador. 🟢
- Sem medida, a jornada nao e "OK" (`docs/smoke.md:40`). 🟢
