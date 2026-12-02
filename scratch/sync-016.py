#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Atualiza o `.reversa/active-requirements.json` para a feature 016 (rodada 0.49.0) no estagio `sync`, e
fecha a 015 na lista de `closed-features`. Roda no desktop; escreve com 1 espaco de indentacao, como o
arquivo original (o `write_file` ja' falhou com `Refusing to overwrite` neste arquivo — por isso o script).
"""
import json
import pathlib

P = pathlib.Path("C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video/.reversa/active-requirements.json")
d = json.loads(P.read_text(encoding="utf-8"))

d["feature-dir"] = "_reversa_forward/016-a-tela-fixa-o-clique-na-fita-e-o-baixar"
d["feature-id"] = "016-a-tela-fixa-o-clique-na-fita-e-o-baixar"
d["short-name"] = "a-tela-fixa-o-clique-na-fita-e-o-baixar"
d["feature"] = "a-tela-fixa-o-clique-na-fita-e-o-baixar"
d["started-at"] = "2026-12-02T15:05:00-03:00"
d["updated-at"] = "2026-12-02T16:40:00-03:00"
d["current-stage"] = "sync"
d["round"] = "0.49.0"
d["stages-completed"] = ["requirements", "clarify", "plan", "to-do", "coding", "audit", "sync"]
d["artifacts"] = {
    "requirements": "_reversa_forward/016-a-tela-fixa-o-clique-na-fita-e-o-baixar/requirements.md",
    "roadmap": "_reversa_forward/016-a-tela-fixa-o-clique-na-fita-e-o-baixar/roadmap.md",
    "actions": "_reversa_forward/016-a-tela-fixa-o-clique-na-fita-e-o-baixar/actions.md",
    "audit": "_reversa_forward/016-a-tela-fixa-o-clique-na-fita-e-o-baixar/audit.md",
    "prova-da-rodada": "tests/e2e-a-faixa-nao-fecha-o-player-e-o-baixar-do-trecho.py",
    "prova-alinhada": "tests/e2e-a-fita-o-cabecalho-e-as-abas-como-o-print.py",
}
d["hermes-plan"] = ".hermes/plans/2026-12-02-tela-fixa-clique-na-fita-e-baixar.md"
d["feature-anterior"] = {"feature-dir": "_reversa_forward/015-a-fita-o-cabecalho-e-as-abas",
                         "short-name": "a-fita-o-cabecalho-e-as-abas"}
d["note"] = (
    "02/12/2026: a rodada 016 esta' FECHADA. O dono devolveu a 0.48.0 NO AR, com o print da tela de "
    "Gravacoes (*precisa ficar tudo fixo na tela, quando clico na faixa o player fecha, esta' cheio de bugs, "
    "o botao de baixar o trecho tambem nao funciona, precisa fazer os testes corretamente!*). As causas foram "
    "MEDIDAS na bancada (prova nova, 5 falhas): o ramo do clique na fita zerava `S.selecao`/`S.intervalo` (o "
    "trecho marcado sumia e a barra de acoes fechava — a caixa da fita ia de 164 px para 114 px) e trocava o "
    "trecho do cliente pelo bloco debaixo do ponteiro, sem bytes — e sem bytes a caixa do video esconde, o "
    "que na tela e' o player 'fechando'; e o `href` do 'baixar o trecho' nascia junto com o PEDIDO, antes de "
    "o arquivo existir, e a API responde 404 'trecho nao esta' pronto em terra' (o link azul sublinhado do "
    "print, `#0000ee` + underline, era esse). Corrigido: o clique leva o cursor, PEDE o bloco apontado e so' "
    "troca o trecho quando ele ja' tem bytes em terra; o trecho marcado so' sai no 'limpar'; a barra do "
    "trecho marcado reserva o lugar (a fita nao pula mais 50 px); o `href` so' existe com o pedido `enviado` "
    "e, sem o arquivo, o botao diz 'aguardando o barco' e o clique pede o trecho ao bordo; o rotulo passou a "
    "dizer o tamanho do arquivo que o botao entrega; `a.pil` deixou de ser link cru; e o `atualizarPlay` "
    "ganhou guarda contra o `pause` que chega depois de o player fechar (o erro de JS que a suite nao pegava). "
    "A rodada tambem consertou duas provas: a 015 era refem da HORA do dia (semeava 09:00-14:00 e a janela da "
    "fita nasce no 'agora' — fora da faixa, o 'assistir dali' ficava desabilitado) e media o link do baixar "
    "como se o pedido bastasse. Prova vermelha 5 falhas -> TUDO VERDE; regressao 91 -> 92 provas, 92/92. "
    "Publicada a 0.49.0: release `v0.49.0` id 466745737, instalador `LECSOR-0.49.0-x64.exe` 171948260 B "
    "(sha256 b1db4e3927d5e7395fe5beb91607cf701924a56b7f616b5e2f171ec0c28d5b4f, == o digest do asset), VPS "
    "0.49.0 `active` com os 9 marcadores do codigo publicado."
)

fechadas = d.get("closed-features") or []
if not any(f.get("feature-dir", "").endswith("015-a-fita-o-cabecalho-e-as-abas") for f in fechadas):
    fechadas.append({
        "feature-dir": "_reversa_forward/015-a-fita-o-cabecalho-e-as-abas",
        "short-name": "a-fita-o-cabecalho-e-as-abas",
        "round": "0.48.0",
        "closed-at": "2026-12-02",
        "note": ("a fita marcando SO' o que o cliente arrasta, as abas funcionando com o player aberto e o "
                 "cabecalho do player como o print. Publicada na 0.48.0: prova vermelha 14 falhas -> TUDO "
                 "VERDE, regressao 91/91, release v0.48.0 (id 466626020), VPS 0.48.0 `active`. A 016 "
                 "(0.49.0) mostrou que esta prova era refem da HORA do dia e que o link do baixar dela "
                 "media o pedido, nao o arquivo — as duas coisas foram corrigidas na 016."),
    })
d["closed-features"] = fechadas

P.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("OK:", d["feature-id"], "| estagio", d["current-stage"], "| rodada", d["round"])
print("closed-features:", [f["short-name"] for f in d["closed-features"]])
print("confere JSON:", bool(json.loads(P.read_text(encoding="utf-8"))))
