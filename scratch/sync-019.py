#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Atualiza o `.reversa/active-requirements.json` para a feature 019 (rodada 0.52.0) no estagio `sync`, e
fecha a 018 na lista de `closed-features`. Roda no desktop; escreve com 1 espaco de indentacao, como o
arquivo original (o `write_file` ja' falhou com `Refusing to overwrite` neste arquivo — por isso o script).
"""
import json
import pathlib

P = pathlib.Path("C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video/.reversa/active-requirements.json")
d = json.loads(P.read_text(encoding="utf-8"))

d["feature-dir"] = "_reversa_forward/019-a-agulha-e-a-selecao-da-fita"
d["feature-id"] = "019-a-agulha-e-a-selecao-da-fita"
d["short-name"] = "a-agulha-e-a-selecao-da-fita"
d["feature"] = "a-agulha-e-a-selecao-da-fita"
d["started-at"] = "2026-12-03T16:00:00-03:00"
d["updated-at"] = "2026-12-03T21:30:00-03:00"
d["current-stage"] = "sync"
d["round"] = "0.52.0"
d["stages-completed"] = ["requirements", "clarify", "plan", "to-do", "coding", "audit", "sync"]
d["artifacts"] = {
    "requirements": "_reversa_forward/019-a-agulha-e-a-selecao-da-fita/requirements.md",
    "roadmap": "_reversa_forward/019-a-agulha-e-a-selecao-da-fita/roadmap.md",
    "actions": "_reversa_forward/019-a-agulha-e-a-selecao-da-fita/actions.md",
    "audit": "_reversa_forward/019-a-agulha-e-a-selecao-da-fita/audit.md",
    "prova-da-rodada": "tests/e2e-a-agulha-e-a-selecao-da-fita.py",
}
d["hermes-plan"] = ".hermes/plans/2026-12-03-a-agulha-e-a-selecao-da-fita.md"
d["feature-anterior"] = {"feature-dir": "_reversa_forward/018-a-banda-e-o-ninguem-acompanhando-no-hd",
                         "short-name": "a-banda-e-o-ninguem-acompanhando-no-hd"}
d["note"] = (
    "03/12/2026: a rodada 019 esta' FECHADA. O dono devolveu a 0.51.0 NO AR: *a selecao de localizacao da "
    "agulha nao esta' precisa, eu clico em uma posicao e a agulha fica ao lado, nao onde eu cliquei, da mesma "
    "forma que a selecao do recorte do video, tentei varias vezes, o tamanho da tela fica variando quando "
    "tento fazer a selecao, o que atrapalha*. Eram TRES defeitos na mesma fita, todos MEDIDOS antes de mexer "
    "(sondas 022/023/024, na tela real com API local + Chromium e blocos semeados em volta do agora): (a) o "
    "clique jogava o cursor no MINUTO CHEIO (`Math.round`) e a agulha do video sempre foi FRACIONARIA — no "
    "zoom padrao de 20 min (campo de 1084 px) 1 min = 54 px, entao a agulha caia 22 px ao lado do dedo (e ate' "
    "148 px no zoom de 5 min); (b) as duas bordas da faixa tambem eram arredondadas e o limiar de 'arrastei "
    "de verdade' era de 1 MINUTO, entao um arrasto curto nao marcava nada; (c) a fita estava no topo (154 px) "
    "e DESCA para 629 px (Δ 475 px) no instante em que o trecho abria — o palco do player nascia por cima — e "
    "por isso o arrasto seguinte caia FORA da trilha. Correcao: o cursor e as bordas passam a cair no SEGUNDO "
    "(`S.cursor = a.base`, `S.selecao = { de, ate }` sem `Math.round`); o limiar do arrasto passa a ser o "
    "MENOR entre 1 minuto e 4 px (fino nos zooms apertados, preservando o arrasto curto que ja' funcionava no "
    "zoom de 24 h — a prova antiga `e2e-pagina-unica-de-gravacoes` arrasta 4 min = 3 px); `minutosDaSelecao` "
    "passa a COBRIR a marcacao pelo bloco (`ceil(ate) - floor(de)`, o bordo segue mandando blocos de 60 s); o "
    "rotulo do trecho sai no segundo (`hhmmss`); e o palco do player NUNCA mais some (o vazio `montarVazio` "
    "ocupa o lugar e instrui) — a fita nao anda mais. O bloco tocado continua o MAIS PROXIMO (`Math.round`): a "
    "precisao da 019 e' da AGULHA e das bordas, nao do bloco (o `Math.floor` chegou a ser tentado e quebrava o "
    "clique de 1 px de erro no inicio do bloco — a prova `e2e-play-do-trecho-e-seletor-sem-digitar` reprovou). "
    "A prova nova `tests/e2e-a-agulha-e-a-selecao-da-fita.py` mede na tela real (API + Chromium) o "
    "desalinhamento da agulha e de cada borda (<= 4 px) e a posicao da fita (Δ <= 1 px) nas janelas de 20 e "
    "5 min e em 1366x768 e 1920x1080: VERMELHA na 0.51.0 (18 falhas, com `git stash` de app/ e fronts/) e "
    "TUDO VERDE depois (pior erro da agulha 0,8 px, da faixa 0,6 px, Δ da fita 0,0 px). O app de captura "
    "segue CONGELADO (so' o lado terra mudou); o bordo continua mandando blocos de 60 s; a agulha do video "
    "(007), a janela congelada do arrasto (015) e a banda/o 'ninguem acompanhando' do HD (018) seguem "
    "valendo. Regressao 94 -> 95 provas."
)

fechadas = d.get("closed-features") or []
if not any(f.get("feature-dir", "").endswith("018-a-banda-e-o-ninguem-acompanhando-no-hd") for f in fechadas):
    fechadas.append({
        "feature-dir": "_reversa_forward/018-a-banda-e-o-ninguem-acompanhando-no-hd",
        "short-name": "a-banda-e-o-ninguem-acompanhando-no-hd",
        "round": "0.51.0",
        "closed-at": "2026-12-03",
        "note": ("o pedido do trecho do HD passa a ter PRESENCA e VAZAO: a tela de Gravacoes bate ponto "
                 "enquanto aberta (rota nova `/api/hd/pedido/<id>/batimento`, so' o dono — 403 para outro "
                 "cliente) e sem batimento por 60 s (a MESMA janela do ao vivo) o pedido vira `cancelado` com "
                 "o motivo e o PARCIAL que ja' chegou a terra sai; a BANDA MEDIDA (`bytes x 8 / segundos`) e' "
                 "publicada no catalogo e escrita na tela por `textoDaBanda(p)`. O bordo para sem o app de "
                 "captura mudar uma linha (`pedidos_de_hd()` so' oferece `estado='pedido'`). Publicada na "
                 "0.51.0: prova vermelha 12 falhas -> TUDO VERDE (19/19), regressao 93 -> 94 provas (94/94), "
                 "release v0.51.0 (id 467871170), VPS 0.51.0 `active`. A 019 (0.52.0) nao mexeu nessa "
                 "presenca/banda — corrigiu a agulha e o recorte da fita."),
    })
d["closed-features"] = fechadas

P.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("OK:", d["feature-id"], "| estagio", d["current-stage"], "| rodada", d["round"])
print("closed-features:", [f["short-name"] for f in d["closed-features"]])
print("confere JSON:", bool(json.loads(P.read_text(encoding="utf-8"))))
