#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Atualiza o `.reversa/active-requirements.json` para a feature 015 (rodada 0.48.0) no estagio `sync`, e
fecha a 014 na lista de `closed-features`. Roda no desktop; escreve com 1 espaco de indentacao, como o
arquivo original."""
import json
import pathlib

P = pathlib.Path("C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video/.reversa/active-requirements.json")
d = json.loads(P.read_text(encoding="utf-8"))

d["feature-dir"] = "_reversa_forward/015-a-fita-o-cabecalho-e-as-abas"
d["feature-id"] = "015-a-fita-o-cabecalho-e-as-abas"
d["short-name"] = "a-fita-o-cabecalho-e-as-abas"
d["feature"] = "a-fita-o-cabecalho-e-as-abas"
d["started-at"] = "2026-12-02T12:20:00-03:00"
d["updated-at"] = "2026-12-02T14:30:00-03:00"
d["current-stage"] = "sync"
d["round"] = "0.48.0"
d["stages-completed"] = ["requirements", "clarify", "plan", "to-do", "coding", "audit", "sync"]
d["artifacts"] = {
    "requirements": "_reversa_forward/015-a-fita-o-cabecalho-e-as-abas/requirements.md",
    "roadmap": "_reversa_forward/015-a-fita-o-cabecalho-e-as-abas/roadmap.md",
    "actions": "_reversa_forward/015-a-fita-o-cabecalho-e-as-abas/actions.md",
    "audit": "_reversa_forward/015-a-fita-o-cabecalho-e-as-abas/audit.md",
    "prova-da-rodada": "tests/e2e-a-fita-o-cabecalho-e-as-abas-como-o-print.py",
    "sondas-da-causa": ["scratch/sonda-020-abas-e-selecao.py",
                        "scratch/sonda-021-selecao-na-fita-e-abas.py"],
}
d["hermes-plan"] = ".hermes/plans/2026-12-02-fita-abas-e-cabecalho-como-o-print.md"
d["feature-anterior"] = {"feature-dir": "_reversa_forward/014-a-tela-como-o-dono-pediu",
                         "short-name": "a-tela-como-o-dono-pediu"}
d["note"] = (
    "02/12/2026: a rodada 015 esta' FECHADA. O dono devolveu a 0.47.0 (*nao consigo selecionar o trecho que "
    "quero gravar/baixar, as abas 'Gravado do HD' e 'Gravado ao Vivo' nao funcionam, o player esta' ainda bem "
    "diferente da imagem do print*). A causa da fita foi MEDIDA na bancada e no browser real (sondas 020/021 + "
    "o diagnostico da propria prova): a faixa 'gravado' era posicionada com o minuto do DIA dentro de uma "
    "escala de JANELA (42 631 px comecando em x = -41 407 no zoom de 20m); a janela do arrasto era congelada "
    "pelo CURSOR (789) em vez da fita DESENHADA (785) e o `janelaDaFita()` so' honrava o congelamento DURANTE "
    "o gesto - arrasto em x 574..899 saia com a faixa em x 791..1116. Corrigido: faixa recortada na janela, "
    "congelamento pela fita desenhada (valendo enquanto existir), `pointercancel` igual ao soltar, o trecho "
    "MARCADO passa a ser pedido (o 'baixar o trecho' saia como `<a download>` SEM href), as abas mandam cada "
    "uma na sua parte (com o player aberto o clique nao mudava a tela) e o cabecalho volta ao print ('sair' e "
    "o botao de menu no canto superior direito, campo de data com o dia em foco, sem a linha de legenda, nota "
    "curta). Prova vermelha 14 falhas -> TUDO VERDE (9 secoes); regressao 90 -> 91 provas, 89/91 na primeira "
    "rodada e as 2 vermelhas eram o contrato antigo do campo de data ('campo vazio = hoje', derrubado pelo "
    "print) - alinhadas e verdes. Publicada a 0.48.0: release `v0.48.0` id 466626020, instalador "
    "`LECSOR-0.48.0-x64.exe` 171946921 B (sha256 4ee55fa9..., == o digest do asset), VPS 0.48.0 `active` com "
    "os 12 marcadores do codigo publicado."
)

fechadas = d.get("closed-features") or []
if not any(f.get("feature-dir", "").endswith("014-a-tela-como-o-dono-pediu") for f in fechadas):
    fechadas.append({
        "feature-dir": "_reversa_forward/014-a-tela-como-o-dono-pediu",
        "short-name": "a-tela-como-o-dono-pediu",
        "round": "0.47.0",
        "closed-at": "2026-12-02",
        "note": ("a tela de Gravacoes com os componentes do mockup NO LUGAR (a pausa na barra, 'tela cheia' "
                 "com rotulo, o seletor de camera a' vista, o 'baixar o trecho' do trecho marcado, o trecho sem "
                 "SPS/PPS fora da fita e o nome da camera na lista): publicada na 0.47.0, prova vermelha 00611f7 "
                 "(13 falhas) -> 22-25 OK, regressao 90/90 e release v0.47.0 (id 466542353)."),
    })
d["closed-features"] = fechadas

P.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("OK:", d["feature-id"], "| estagio", d["current-stage"], "| rodada", d["round"])
print("closed-features:", [f["short-name"] for f in d["closed-features"]])
print("confere JSON:", bool(json.loads(P.read_text(encoding="utf-8"))))
