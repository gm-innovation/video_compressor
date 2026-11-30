#!/usr/bin/env python3
"""A FILA DE ORDENS NAO PODE FICAR ORFA — e o vigia do "sem resposta" nao pode julgar por ela.

Medido no banco real da VPS (30/11/2026), depois de 2 dias de bordo ligado:

  * **12 ordens `iniciar`** paradas em `estado='pedido'` com `entregue_em` vazio; a ultima atendida foi
    em 27/11 16:21:32Z;
  * **9 transmissoes** de 30/11 fechadas 32-35 s depois do clique do cliente, com o motivo literal
    *"a maquina de captura nao concluiu o pedido (sem resposta)"*;
  * e o bordo VIVO: gravador de pe', blocos novos no HD (o `bordo_mudo` do reaper nunca disparou).

A causa: o agente do bordo le' a FLAG (`/api/estado-desejado`) a cada 2 s e so' pergunta a fila de
ordens (`/api/ordens`) quando a flag nao existe — ou seja, nunca, desde a 0.7.0. A ordem ficava
`pedido` para sempre e o vigia do lado terra (`SEGUNDOS_SEM_RESPOSTA = 30`) fechava a sessao do cliente
por causa dela, mesmo com o bordo recebendo tudo pela flag.

    python tests/test-fila-de-ordens-e-reaper.py

Provas (banco em pasta temporaria):
  1) a LEITURA DA FLAG marca a ordem pendente como `entregue` (com hora) — a fila nao acumula orfa;
  2) ordem entregue (o bordo recebeu) NAO fecha a sessao do cliente pelo vigia de 30 s;
  3) ordem que o bordo NAO recebeu nenhuma vez (nenhuma flag, prazo vencido) AINDA fecha — o vigia
     continua servindo para o que foi feito: bordo que nunca soube do pedido;
  4) bordo mudo (sem sinal ha' mais de `SEGUNDOS_SEM_BORDO`) fecha a sessao — o outro caminho segue valendo.
"""
from __future__ import annotations

import datetime as dt
import os
import pathlib
import sqlite3
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
falhas: list[str] = []
EMB = "bancada"


def exigir(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def agora_utc(segundos_atras: float = 0.0) -> str:
    quando = dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=segundos_atras)
    return quando.isoformat(timespec="seconds")


def monta_banco(banco: pathlib.Path) -> None:
    con = sqlite3.connect(str(banco))
    try:
        con.executescript((RAIZ / "db" / "schema.sql").read_text(encoding="utf-8"))
        for esquema in sorted(p for p in (RAIZ / "db").glob("schema*.sql") if p.name != "schema.sql"):
            con.executescript(esquema.read_text(encoding="utf-8"))
        con.commit()
    finally:
        con.close()


def insere_transmissao(banco: pathlib.Path, tid: str, cam: str, criada_em: str, estado: str = "pedida",
                       batimento_em: str = "") -> None:
    con = sqlite3.connect(str(banco))
    try:
        con.execute("""INSERT INTO transmissoes (id,seq,embarcacao_id,camera_id,fluxo_id,usuario_email,
                       segundos_max,criada_em,batimento_em,termina_em,encerrada_em,estado,motivo,gravando)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (tid, 1, EMB, cam, f"vivo-{cam}", "cliente@teste", 0, criada_em,
                     batimento_em or criada_em, "", "", estado, "", 0))
        con.commit()
    finally:
        con.close()


def insere_ordem(banco: pathlib.Path, oid: str, cam: str, tid: str, criada_em: str,
                 estado: str = "pedido", entregue_em: str = "") -> None:
    con = sqlite3.connect(str(banco))
    try:
        con.execute("""INSERT INTO ordens_do_bordo (id,seq,embarcacao_id,camera_id,fluxo_id,acao,
                       transmissao_id,motivo,criado_em,entregue_em,atendida_em,estado,resultado)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (oid, 1, EMB, cam, f"vivo-{cam}", "iniciar", tid, "prova", criada_em,
                     entregue_em, "", estado, ""))
        con.commit()
    finally:
        con.close()


def estado_de(banco: pathlib.Path, tabela: str, campo: str, oid: str) -> str:
    con = sqlite3.connect(str(banco))
    try:
        linhas = con.execute(f"SELECT {campo} FROM {tabela} WHERE id=?", (oid,)).fetchone()
        return str(linhas[0] or "") if linhas else ""
    finally:
        con.close()


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-fila-"))
    banco = tmp / "pipeline.db"
    os.environ["LECSOR_BANCO"] = str(banco)
    os.environ["LECSOR_HD_DIR"] = str(tmp / "hd")
    os.environ["LECSOR_SEM_AMBIENTE"] = "1"
    os.environ["LECSOR_LICENCA"] = str(tmp / "sem-licenca.json")
    os.environ["LECSOR_SEM_FLAG"] = "0"
    os.environ.pop("LECSOR_LADO_TERRA_API", None)
    (tmp / "hd").mkdir(parents=True, exist_ok=True)
    monta_banco(banco)
    sys.path.insert(0, str(GROUND))

    import api as A       # noqa: PLC0415

    # --- caso 1: o cliente pediu "ligar" e o bordo LEU A FLAG (a ordem fica pendente na fila antiga) --
    insere_transmissao(banco, "t-flag", "cam-flag", agora_utc(5))
    insere_ordem(banco, "o-flag", "cam-flag", "t-flag", agora_utc(5))
    entregues = A.marcar_ordens_entregues_pela_flag(EMB)
    exigir(entregues == 1, f"a leitura da flag marca 1 ordem pendente como entregue (marcou {entregues})")
    exigir(estado_de(banco, "ordens_do_bordo", "estado", "o-flag") == "entregue",
           "a ordem de `iniciar` sai de 'pedido' para 'entregue' quando o bordo le' a flag")
    exigir(bool(estado_de(banco, "ordens_do_bordo", "entregue_em", "o-flag")),
           "a entrega fica registrada com hora (a auditoria inteira: nada e' apagado)")

    feitas = A._vigiar_uma_vez(dt.datetime.now(dt.timezone.utc))
    exigir("t-flag" not in (feitas.get("sem_resposta") or []),
           "sessao com ordem ENTREGUE nao e' fechada pelo vigia de 'sem resposta'")
    exigir(estado_de(banco, "transmissoes", "estado", "t-flag") == "pedida",
           "a sessao do cliente segue de pe' (o bordo esta' recebendo o pedido pela flag)")

    # --- caso 2 (controle): o bordo NUNCA soube do pedido (nenhuma flag leu) — o vigia continua valendo -
    # a tela do cliente esta' viva (batimento de agora): e' o caso de campo — quem cai e' o PEDIDO, nao a tela
    insere_transmissao(banco, "t-mudo", "cam-mudo", agora_utc(600), batimento_em=agora_utc(0))
    insere_ordem(banco, "o-mudo", "cam-mudo", "t-mudo", agora_utc(600))
    feitas2 = A._vigiar_uma_vez(dt.datetime.now(dt.timezone.utc))
    exigir("t-mudo" in (feitas2.get("sem_resposta") or []),
           "ordem que o bordo nunca recebeu (prazo de 30 s vencido) AINDA fecha a sessao")
    exigir(estado_de(banco, "transmissoes", "estado", "t-mudo") == "sem_sinal",
           "e o estado fica `sem_sinal` (o vigia nao deixou de existir)")

    # --- caso 3: o bordo esta' MUDO (sem sinal) — o outro caminho do vigia segue valendo ---------------
    insere_transmissao(banco, "t-sumido", "cam-sumido", agora_utc(600), batimento_em=agora_utc(600))
    con = sqlite3.connect(str(banco))
    con.execute("""INSERT INTO saude_bordo (embarcacao_id, recebido_em, maquina, versao_app, estado, retrato)
                   VALUES (?,?,?,?,?,?)""", (EMB, agora_utc(3600), "PC-DE-BORDO", "0.31.0", "ok", "{}"))
    con.commit()
    con.close()
    feitas3 = A._vigiar_uma_vez(dt.datetime.now(dt.timezone.utc))
    exigir("t-sumido" in (feitas3.get("bordo_mudo") or []),
           "com o ultimo sinal do bordo vencido, a sessao e' fechada por bordo mudo")

    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s): " + "; ".join(falhas[:4]))
        return 1
    print("OK — a fila de ordens nao fica orfa (a flag entrega) e o vigia so' fecha o que realmente "
          "nao chegou ou o bordo que ficou mudo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
