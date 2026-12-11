# -*- coding: utf-8 -*-
"""O CONSUMO DE INTERNET DESTA MAQUINA, DIA A DIA (dono, 11/12/2026).

Palavras do dono, verbatim: *"quanto esta consumindo de internet no mes"*.

O retrato de saude (a cada 60 s) ja' mede `rede.total.enviado_mb`/`recebido_mb` — mas esses numeros sao
contadores ACUMULADOS desde a instalacao/reinicio (o psutil le do driver da placa): ali nao existe "o
mes". Este modulo guarda o DELTA de cada rodada num LIVRO-DIARIO (`saude/consumo-da-rede.json`): uma linha
por dia, o acumulado desde a instalacao e a serie de dias que a pagina do proprio PC de captura desenha.

Regras (as mesmas do produto):
  * contador que ANDA PARA TRAS (reset do driver, reinicio da maquina) ou uptime menor que o da rodada
    anterior = REINICIO declarado: o dia comeca do valor novo — nunca numero negativo, nunca numero
    inventado;
  * a PRIMEIRA rodada nao inventa o passado: comeca a contar do zero (o "desde" fica dito na tela);
  * falha aqui NUNCA derruba a captura (quem chama ignora o erro — o envio da saude continua);
  * nada de segredo neste arquivo: bytes subidos e baixados, so' isso.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
MESES_GUARDADOS = 3              # o mes corrente + 2 anteriores (a serie nao cresce sem fim)


def caminho() -> pathlib.Path:
    """Onde mora o livro-diario (`LECSOR_CONSUMO_DA_REDE` troca o caminho — usado nos testes)."""
    trocado = (os.environ.get("LECSOR_CONSUMO_DA_REDE") or "").strip()
    return pathlib.Path(trocado) if trocado else (RAIZ / "saude" / "consumo-da-rede.json")


def _ler() -> dict:
    """Le o livro. Ausente ou torto = livro vazio (a tela sabe dizer "nao medido")."""
    try:
        d = json.loads(caminho().read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:  # noqa: BLE001 — sem arquivo ainda e' o caso normal do primeiro boot
        return {}


def _gravar(d: dict) -> dict:
    try:
        alvo = caminho()
        alvo.parent.mkdir(parents=True, exist_ok=True)
        tmp = alvo.with_suffix(".json.novo")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, alvo)
        return {"ok": True}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "motivo": f"{type(e).__name__}: {e}"}


def _dict(x) -> dict:
    """O que veio de um JSON que pode nao ser dict — sempre um dict (vazio quando nao da)."""
    return x if isinstance(x, dict) else {}


def _numero(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def _contadores(retrato: dict) -> tuple[float | None, float | None, int | None]:
    """(subido_mb, recebido_mb, uptime_s) do retrato. `None` = esta maquina nao mediu a rede."""
    r = retrato or {}
    total = ((r.get("rede") or {}).get("total") or {})
    return (_numero(total.get("enviado_mb")), _numero(total.get("recebido_mb")),
            int(r["uptime_s"]) if _numero(r.get("uptime_s")) is not None else None)


def _dia(agora: dt.datetime | None = None) -> str:
    return (agora or dt.datetime.now()).strftime("%Y-%m-%d")


def _mes(agora: dt.datetime | None = None) -> str:
    return (agora or dt.datetime.now()).strftime("%Y-%m")


def _poda(dias: dict, mes: str, meses: int = MESES_GUARDADOS) -> dict:
    """Joga fora o que for mais VELHO que o mes corrente - (meses - 1). Nunca corta o que e' mais NOVO.

    O cortado e' por COMPARACAO de texto (YYYY-MM). O limite superior NAO existe de proposito: uma
    maquina com o relogio atrasado (que depois acerta) nao pode perder os dias que ja' mediu.
    """
    if not dias:
        return {}
    corte = f"{int(mes[:4]):04d}-{int(mes[5:7]):02d}"
    ano, m = int(corte[:4]), int(corte[5:7])
    m -= (meses - 1)
    while m <= 0:
        m += 12
        ano -= 1
    limite = f"{ano:04d}-{m:02d}"
    return {k: v for k, v in dias.items() if k[:7] >= limite}


def registrar(retrato: dict, agora: dt.datetime | None = None) -> dict:
    """Guarda o delta DESTA rodada no dia de hoje. Devolve `{ok, ...}` — nunca levanta."""
    sub, rec, up = _contadores(retrato)
    if sub is None and rec is None:
        return {"ok": False, "motivo": "o retrato nao trouxe medida de rede (sem psutil?)"}
    hoje_dia, mes = _dia(agora), _mes(agora)
    d = _ler()
    dias = _dict(d.get("dias"))
    ult = _dict(d.get("ultimo"))
    acumulado = _dict(d.get("acumulado"))
    linha = dict(dias.get(hoje_dia) or {"subido_mb": 0.0, "recebido_mb": 0.0})

    up_antes = _numero(ult.get("uptime_s"))
    reiniciou = bool(up is not None and up_antes is not None and up < up_antes)
    # O reinicio tambem aparece no CONTADOR: ele so' anda para tras se o driver/maquina reiniciou. As
    # duas marcas valem juntas (uma pode faltar), e e' isto que a tela usa para dizer que o dia
    # comecou do zero em vez de fingir um delta negativo.
    for campo, valor in (("enviado_mb", sub), ("recebido_mb", rec)):
        antes = _numero(ult.get(campo))
        if antes is not None and valor is not None and valor < antes:
            reiniciou = True

    deltas = {}
    for chave, valor, campo in (("subido_mb", sub, "enviado_mb"), ("recebido_mb", rec, "recebido_mb")):
        antes = _numero(ult.get(campo))
        if valor is None:
            deltas[chave] = None
            continue
        if antes is None or valor < antes or reiniciou:
            # primeira rodada do livro, reset do contador ou reinicio da maquina: o que o contador
            # vale AGORA e' o que andou desde o boot — nao ha' passado para somar.
            deltas[chave] = valor
        else:
            deltas[chave] = valor - antes

    for chave in ("subido_mb", "recebido_mb"):
        if deltas[chave] is None:
            continue
        linha[chave] = round(float(linha.get(chave) or 0) + max(0.0, deltas[chave]), 2)
        acumulado[chave] = round(float(acumulado.get(chave) or 0) + max(0.0, deltas[chave]), 2)

    dias[hoje_dia] = linha
    if not acumulado.get("desde"):
        acumulado["desde"] = hoje_dia
    novo = {"acumulado": acumulado, "dias": _poda(dias, mes),
            "ultimo": {"em": (agora or dt.datetime.now()).isoformat(timespec="seconds"),
                       "enviado_mb": sub, "recebido_mb": rec, "uptime_s": up,
                       "reiniciou": reiniciou}}
    r = _gravar(novo)
    if not r.get("ok"):
        return {"ok": False, "motivo": r.get("motivo") or "nao consegui gravar o livro"}
    return {"ok": True, "dia": hoje_dia, "mes": mes, "hoje_subido_mb": linha.get("subido_mb"),
            "delta_subido_mb": (round(deltas["subido_mb"], 2) if deltas["subido_mb"] is not None else None),
            "reiniciou": reiniciou, "dias": len(novo["dias"])}


def resumo(mes: str | None = None, agora: dt.datetime | None = None, dias: int = 31) -> dict:
    """O que a tela mostra: o mes, a media por dia e a serie dia a dia. Sem serie = "nao medido"."""
    agora = agora or dt.datetime.now()
    mes = mes or _mes(agora)
    d = _ler()
    todos = _dict(d.get("dias"))
    no_mes = sorted((k, v) for k, v in todos.items() if str(k)[:7] == mes)
    no_mes = no_mes[-max(1, int(dias)):]
    sub = round(sum(_numero(v.get("subido_mb")) or 0.0 for _, v in no_mes), 2)
    rec = round(sum(_numero(v.get("recebido_mb")) or 0.0 for _, v in no_mes), 2)
    hoje = todos.get(_dia(agora)) or {}
    acumulado = _dict(d.get("acumulado"))
    medidos = len(no_mes)
    return {"mes": mes, "medido": bool(medidos), "dias_medidos": medidos,
            "subido_mb": sub, "recebido_mb": rec,
            "media_por_dia_mb": (round(sub / medidos, 2) if medidos else None),
            "hoje_mb": round(_numero(hoje.get("subido_mb")) or 0.0, 2),
            "dias": [{"dia": k, "subido_mb": round(_numero(v.get("subido_mb")) or 0.0, 2),
                      "recebido_mb": round(_numero(v.get("recebido_mb")) or 0.0, 2)} for k, v in no_mes],
            "acumulado_mb": round(_numero(acumulado.get("subido_mb")) or 0.0, 2),
            "acumulado_recebido_mb": round(_numero(acumulado.get("recebido_mb")) or 0.0, 2),
            "desde": acumulado.get("desde") or "",
            "motivo": "" if medidos else "esta maquina ainda nao mediu nenhum dia de consumo"}


if __name__ == "__main__":  # pragma: no cover — leitura rapida na bancada
    print(json.dumps(resumo(), ensure_ascii=False, indent=2))
