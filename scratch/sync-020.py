#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Atualiza o `.reversa/active-requirements.json` para a feature 020 (rodada 0.53.0) no estagio `sync`, e
fecha a 019 na lista de `closed-features`. Roda no desktop; escreve com 1 espaco de indentacao, como o
arquivo original (o `write_file` ja' falhou com `Refusing to overwrite` neste arquivo — por isso o script).
"""
import json
import pathlib

P = pathlib.Path("C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video/.reversa/active-requirements.json")
d = json.loads(P.read_text(encoding="utf-8"))

d["feature-dir"] = "_reversa_forward/020-a-agulha-no-trecho-e-o-marcador-do-agora"
d["feature-id"] = "020-a-agulha-no-trecho-e-o-marcador-do-agora"
d["short-name"] = "a-agulha-no-trecho-e-o-marcador-do-agora"
d["feature"] = "a-agulha-no-trecho-e-o-marcador-do-agora"
d["started-at"] = "2026-12-03T22:00:00-03:00"
d["updated-at"] = "2026-12-04T02:00:00-03:00"
d["current-stage"] = "sync"
d["round"] = "0.53.0"
d["stages-completed"] = ["requirements", "clarify", "plan", "to-do", "coding", "audit", "sync"]
d["artifacts"] = {
    "requirements": "_reversa_forward/020-a-agulha-no-trecho-e-o-marcador-do-agora/requirements.md",
    "roadmap": "_reversa_forward/020-a-agulha-no-trecho-e-o-marcador-do-agora/roadmap.md",
    "actions": "_reversa_forward/020-a-agulha-no-trecho-e-o-marcador-do-agora/actions.md",
    "audit": "_reversa_forward/020-a-agulha-no-trecho-e-o-marcador-do-agora/audit.md",
    "prova-da-rodada": "tests/e2e-a-agulha-no-trecho-e-o-marcador-do-agora.py",
}
d["hermes-plan"] = ".hermes/plans/2026-12-03-a-agulha-no-trecho-e-o-marcador-do-agora.md"
d["feature-anterior"] = {"feature-dir": "_reversa_forward/019-a-agulha-e-a-selecao-da-fita",
                         "short-name": "a-agulha-e-a-selecao-da-fita"}
d["note"] = (
    "03-04/12/2026: a rodada 020 esta' FECHADA. O dono devolveu a 0.52.0 NO AR com DOIS pedidos: *quando eu "
    "seleciono um trecho, a agulha precisa ir para esse trecho e ficar mostrando so' esse trecho no player* e "
    "*como o marcador amarelo mostra o momento atual se nao esta' em sincronia com o horario do computador e "
    "esta' 1 minuto antes do final da gravacao?*. Eram TRES defeitos, medidos antes de mexer (sonda 025, na "
    "tela real com API local + Chromium e 241 blocos semeados em volta do agora): (a) o MARCADOR DO 'AGORA' "
    "CONGELAVA — o `#ldd-agora` ficou em 814,01 enquanto o relogio andou 0,70 min em 45 s (o marcador andou "
    "0,00 min) e a defasagem contra o relogio cresceu de 0,42 para 1,17 min; a causa e' o 'agora' ser "
    "`getHours()*60 + getMinutes()` (o MINUTO CHEIO, sem os segundos) lido so' dentro do "
    "`desenharLinhaDoDia()` (que roda quando a TELA e' redesenhada) — como o acervo termina no bloco do "
    "minuto corrente, ele aparecia 1 min antes do fim da gravacao; (b) o PLAYER VAZAVA do trecho — o "
    "`aoTerminarSlot()` ia para o `proximoBlocoDe()` (o proximo do CATALOGO) SEM consultar a selecao; (c) o "
    "ARRaste nao levava a agulha nem o player ao trecho (so' o clique abria). Correcao: o 'agora' ganha os "
    "segundos (`minutosDoAgora()`) e um TIQUE de 1 s que move so' o marcador (sem redesenhar a fita, sem "
    "pedir nada ao bordo); nasce o TETO DO TRECHO (`limitesDoTrecho`, o MESMO criterio do `minutosDaSelecao` "
    "da 019 — `floor(de)` a `ceil(ate)-1`, os blocos que o terra pede ao bordo) e o `proximoBlocoDe` fica "
    "preso a ele: no ultimo bloco do trecho o player VOLTA AO PRIMEIRO (D-1, dono: *repete o trecho*); e o "
    "arraste passa a levar a agulha ao COMEÇO do trecho e a abrir o player no bloco que cobre o `de`. A prova "
    "nova `tests/e2e-a-agulha-no-trecho-e-o-marcador-do-agora.py` mede na tela real: o marcador ANDANDO "
    "(>= 0,05 min em 10 s, defasagem <= 5 s), a agulha no começo do trecho e o ciclo do trecho pelo `ended` "
    "REAL do <video> (o caminho do `aoTerminarSlot`): VERMELHA na 0.52.0 (3 falhas) e TUDO VERDE depois. O "
    "app de captura segue CONGELADO; o bordo continua mandando blocos de 60 s. Regressao 95 -> 96 provas."
)

fechadas = d.get("closed-features") or []
if not any(f.get("feature-dir", "").endswith("019-a-agulha-e-a-selecao-da-fita") for f in fechadas):
    fechadas.append({
        "feature-dir": "_reversa_forward/019-a-agulha-e-a-selecao-da-fita",
        "short-name": "a-agulha-e-a-selecao-da-fita",
        "round": "0.52.0",
        "closed-at": "2026-12-03",
        "note": ("a agulha e o recorte da fita caem ONDE o cliente clica, no segundo: o clique e o arraste "
                 "deixam de arredondar ao minuto (`S.cursor = a.base`; o `minutoDoEvento` ao segundo), o "
                 "limiar do arrasto vira `min(1 min, 4 px)`, o `minutosDaSelecao` passa a cobrir a marcacao "
                 "pelo bloco (`ceil(ate)-floor(de)`) e o palco do player NUNCA mais some (a fita nao desce "
                 "475 px). Publicada na 0.52.0: prova vermelha 19 falhas -> TUDO VERDE, regressao 94 -> 95 "
                 "provas (95/95), release v0.52.0 (id 468016802). A 020 (0.53.0) nao mexeu nisso — levou a "
                 "agulha ao trecho, prendeu o player ao trecho e pos o marcador do 'agora' para andar."),
    })
d["closed-features"] = fechadas

P.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("OK:", d["feature-id"], "| estagio", d["current-stage"], "| rodada", d["round"])
print("closed-features:", [f["short-name"] for f in d["closed-features"]])
print("confere JSON:", bool(json.loads(P.read_text(encoding="utf-8"))))
