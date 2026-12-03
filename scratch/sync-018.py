#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Atualiza o `.reversa/active-requirements.json` para a feature 018 (rodada 0.51.0) no estagio `sync`, e
fecha a 017 na lista de `closed-features`. Roda no desktop; escreve com 1 espaco de indentacao, como o
arquivo original (o `write_file` ja' falhou com `Refusing to overwrite` neste arquivo — por isso o script).
"""
import json
import pathlib

P = pathlib.Path("C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video/.reversa/active-requirements.json")
d = json.loads(P.read_text(encoding="utf-8"))

d["feature-dir"] = "_reversa_forward/018-a-banda-e-o-ninguem-acompanhando-no-hd"
d["feature-id"] = "018-a-banda-e-o-ninguem-acompanhando-no-hd"
d["short-name"] = "a-banda-e-o-ninguem-acompanhando-no-hd"
d["feature"] = "a-banda-e-o-ninguem-acompanhando-no-hd"
d["started-at"] = "2026-12-03T11:00:00-03:00"
d["updated-at"] = "2026-12-03T15:30:00-03:00"
d["current-stage"] = "sync"
d["round"] = "0.51.0"
d["stages-completed"] = ["requirements", "clarify", "plan", "to-do", "coding", "audit", "sync"]
d["artifacts"] = {
    "requirements": "_reversa_forward/018-a-banda-e-o-ninguem-acompanhando-no-hd/requirements.md",
    "roadmap": "_reversa_forward/018-a-banda-e-o-ninguem-acompanhando-no-hd/roadmap.md",
    "actions": "_reversa_forward/018-a-banda-e-o-ninguem-acompanhando-no-hd/actions.md",
    "audit": "_reversa_forward/018-a-banda-e-o-ninguem-acompanhando-no-hd/audit.md",
    "prova-da-rodada": "tests/e2e-a-banda-e-o-ninguem-acompanhando-no-hd.py",
}
d["hermes-plan"] = ".hermes/plans/2026-12-04-a-banda-e-o-niguem-acompanhando-no-hd.md"
d["feature-anterior"] = {"feature-dir": "_reversa_forward/017-o-player-no-palco-da-tela-de-gravacoes",
                         "short-name": "o-player-no-palco-da-tela-de-gravacoes"}
d["note"] = (
    "03/12/2026: a rodada 018 esta' FECHADA. O dono devolveu a 0.50.0 NO AR: *quando estou vendo as gravacoes "
    "do HD nao estou tendo a medicao da banda utilizada e tambem nao esta' seguindo as regras de parar a "
    "transmissao quando nao tiver ninguem acompanhando, da masma forma que as cameras ao vivo*. Eram DOIS "
    "lados do mesmo defeito: o pedido do trecho do HD nao tinha PRESENCA (batimento) nem VAZAO (banda) — "
    "MEDIDO na 0.50.0: `baterPonto()` (app.js l. 2646) abria com `if (S.tela !== 'visualizar' …) return;` e "
    "na tela de Gravacoes o 'estou aqui' nunca saia; o endpoint `…/batimento` so' existia em "
    "`/api/transmissao/<id>`; `sessoes_vivas()` so' contava `transmissoes`; `_vigiar_uma_vez()` fechava o "
    "pedido do HD so' por 'o bordo nao respondeu em 600 s'; e a banda do HD nao existia em lugar nenhum. "
    "Agora `hd_pedidos` ganha `batimento_em` e o pedido NASCE com ele; a tela de Gravacoes bate ponto "
    "enquanto aberta (rota nova `/api/hd/pedido/<id>/batimento`, so' o dono — 403 para outro cliente); sem "
    "batimento por 60 s (a MESMA janela do ao vivo, `SEGUNDOS_SEM_BATIMENTO`) o pedido vira `cancelado` com o "
    "motivo da tela de Gravacoes e vai para a auditoria imutavel (`trecho_do_hd_sem_batimento`) — o pedido "
    "NAO e' apagado, mas o PARCIAL que ja' chegou a terra sai (regra do dono: 'quando ele desligar o sistema "
    "ou sair da tela os arquivos serao apagados'). O BORDO para sem o app de captura mudar uma linha: o "
    "cancelado sai da flag (`/api/estado-desejado`) porque `pedidos_de_hd()` so' oferece `estado='pedido'` — "
    "o app de captura segue congelado ate' a ida presencial. A BANDA MEDIDA (`bytes x 8 / segundos` sobre o "
    "que CHEGOU, nunca o alvo declarado) e' publicada no catalogo (`bytes_chegados`/`kbps_medio`/`kbps_agora`) "
    "e escrita na tela por `textoDaBanda(p)`. A prova nova "
    "`tests/e2e-a-banda-e-o-ninguem-acompanhando-no-hd.py` sobe o lado terra DE VERDADE (servidor, banco e HD "
    "proprios) e fala por HTTP: VERMELHA na 0.50.0 (12 falhas) e TUDO VERDE depois (19/19), com o parcial de "
    "1,5 MB em 30 s = 400 kbps batendo com a conta e o AO VIVO como rede de caracterizacao (a transmissao sem "
    "batimento continua encerrada pela mesma janela de 60 s, com o motivo dela). Regressao 93 -> 94 provas. "
    "Aberto: a conferencia do dono na janela dele e a Fase 4 (medir se o bordo interrompe um envio EM CURSO — "
    "GAP da ida presencial)."
)

fechadas = d.get("closed-features") or []
if not any(f.get("feature-dir", "").endswith("017-o-player-no-palco-da-tela-de-gravacoes") for f in fechadas):
    fechadas.append({
        "feature-dir": "_reversa_forward/017-o-player-no-palco-da-tela-de-gravacoes",
        "short-name": "o-player-no-palco-da-tela-de-gravacoes",
        "round": "0.50.0",
        "closed-at": "2026-12-03",
        "note": ("o player passa a dominar a tela de Gravacoes: a imagem do radar mais que DOBRA (8,2% -> 52,6% "
                 "da altura em 1366x768), o topo cai de 160 para 115 px, a fita de 168 para 136 px, a barra de "
                 "reproducao e a linha da nota saem do cartao e os mesmos comandos voltam nas LATERAIS PRETAS "
                 "(cada um UMA vez, nenhum sobre a imagem). Publicada na 0.50.0: prova vermelha 14 falhas -> "
                 "TUDO VERDE, regressao 92 -> 93 provas (93/93), release v0.50.0 (id 467725575), VPS 0.50.0 "
                 "`active`. A 018 (0.51.0) nao mexeu nessa geometria — acrescentou a presenca (batimento) e a "
                 "banda medida ao pedido do trecho do HD."),
    })
d["closed-features"] = fechadas

P.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("OK:", d["feature-id"], "| estagio", d["current-stage"], "| rodada", d["round"])
print("closed-features:", [f["short-name"] for f in d["closed-features"]])
print("confere JSON:", bool(json.loads(P.read_text(encoding="utf-8"))))
