"""Ativa a 069 e pausa a 068 em .reversa/active-requirements.json (escrita atomica)."""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import tempfile

R = pathlib.Path(r"C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video/.reversa/active-requirements.json")
d = json.loads(R.read_text(encoding="utf-8"))
pausadas = d.get("paused-features", [])

entrada = {
    "feature-dir": d.get("feature-dir"),
    "feature-id": d.get("feature-id"),
    "short-name": d.get("short-name"),
    "started-at": d.get("started-at"),
    "current-stage": d.get("current-stage"),
    "stages-completed": d.get("stages-completed", []),
    "paused-at": "2026-12-18T10:10:00-03:00",
    "paused-from-stage": "coding-em-progresso",
    "note": "PAUSADA em 18/12/2026 para abrir a 069 a pedido do dono. Aberta: T018 (aceite de campo do "
            "monitoramento em tempo real, <= 2 ciclos = <= 20 s) — depende de ele atualizar o app de bordo "
            "com o release 0.75.0 (publicado em 18/12/2026, id 487851940). T017 (branch/PR) fechado: "
            "PR #2 mergeado em b39c67d e deploy do lado terra feito na VPS.",
}
pausadas.append(entrada)

novo = {
    "schema-version": 1,
    "feature-dir": "_reversa_forward/069-quem-ve-o-trecho-do-hd",
    "feature-id": "069",
    "short-name": "quem-ve-o-trecho-do-hd",
    "started-at": "2026-12-18T10:10:00-03:00",
    "current-stage": "requirements",
    "stages-completed": ["requirements"],
    "paused-features": pausadas,
    "note": "ABERTA em 18/12/2026 por achado do dono na tela de Gravacoes (papel observador): 'nao faco ideia "
            "do que sejam essas gravacoes' + 'marcar trecho nao e baixar trecho'. MEDIDO: a lista de "
            "hd_pedidos e' por embarcacao, sem filtrar usuario (ground/api.py:1202-1205); a tela desenha sem "
            "filtro (app/app.js:2467-2505); o trecho sobe para o terra ao abrir/tocar o bloco "
            "(app/app.js:1627,1788-1791); na VPS havia 9 trechos de dois donos na mesma tela. 3 [DUVIDA] "
            "abertas (quem ve, o que puxa para o terra, guarda/baixar) - sao decisoes de produto, nao "
            "tecnicas. Artefatos: requirements.md (11 secoes) e clarify.md (Q1-Q3 aguardando o dono). "
            "hermes-plan: .hermes/plans/2026-12-18-quem-ve-o-trecho-do-hd.md (5 fases, P0/P1/P2 por fase). "
            "Nada de codigo antes do aprovado.",
    "hermes-plan": ".hermes/plans/2026-12-18-quem-ve-o-trecho-do-hd.md",
    "closed-features": d.get("closed-features", []),
}

fd, tmp = tempfile.mkstemp(dir=str(R.parent), prefix=".active-requirements.", suffix=".tmp")
os.close(fd)
p = pathlib.Path(tmp)
p.write_text(json.dumps(novo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
os.replace(p, R)
print("ativo:", novo["feature-dir"], "| estagio:", novo["current-stage"])
print("pausadas:", [(x.get("feature-id"), x.get("short-name"), x.get("paused-from-stage")) for x in pausadas])
print("json valido:", bool(json.loads(R.read_text(encoding="utf-8"))))
print("bytes:", R.stat().st_size)
shutil.rmtree(pathlib.Path(tempfile.gettempdir()) / "nada", ignore_errors=True)
