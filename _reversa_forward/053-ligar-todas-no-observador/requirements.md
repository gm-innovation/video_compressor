# 053 — requirements

## Pedido (dono, verbatim, 10/12/2026, com print da tela do observador)

> *"na área do observador é onde é mais importante poder ligar todas as transmissões ao mesmo tempo"*

## Emenda (verbatim, mesma conversa — virou requisito)

> *"só precisa deixar claro que o observador só enxerga as imagens do radar de óleo e câmera flir"*

## Aceite

1. O observador **vê** os dois botões ("Ligar todas" / "Desligar todas") e eles funcionam.
2. "Ligar todas" pede **todas as câmeras do tipo dele das embarcações marcadas no seletor** — não a frota do
   mundo.
3. O servidor **aceita** o pedido do observador (201) — e **recusa** (403) qualquer câmera que não seja radar de
   óleo ou FLIR. O limite é de **TIPO**, não de papel.
4. A tela **diz** o limite: subtítulo, chip da conta e título dos botões falam "radar de óleo e a câmera FLIR".
5. A grade dele continua sem câmera comum, sem cadastro, sem analytics, sem HD.
6. "Desligar todas" encerra **só** as sessões dele.
7. Sem nada marcado, ele avisa e não pede nada.
8. Nada muda para cliente, operador e admin.

## Fora de escopo

Teto por clique (Fase 3 do plano); qualquer mudança no que o observador **vê** além de radar/FLIR.
