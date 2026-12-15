#!/usr/bin/env python3
"""065 — O bordo que nao se ouve: o agente acha a API local do PROPRIO bordo.

Prova de MESA (sem navegador e sem camera): carrega o modulo REAL do agente do bordo
(`ground/agente_de_ordens.py`) e o do servidor (`ground/ferramentas.py`).

Rodar:  python tests/test-065-o-bordo-que-nao-se-ouve.py

O que a rodada entrega (medido no bordo `DESKTOP-78DSH57`, 15/12/2026):
  * a API local do bordo atende em **8765** (`netstat` -> 127.0.0.1:8765 LISTENING; `python api.py 8765`);
  * o agente falava com ela em **8085** — o default do LADO TERRA, nao do bordo (`curl 127.0.0.1:8085` -> 000);
  * logo, o `aplicar_flag`/`_reconciliar` mandavam `iniciar` para uma porta onde nao ha' nada -> o vivo nao sobe.

Checagens:
  1) `base_local()` aponta para **8765** (o default do servidor), nao 8085;
  2) `LECSOR_PORTA_LOCAL` continua vencendo (valvula de escape);
  3) `LECSOR_PORTA_API` e' honrado (a MESMA fonte do servidor);
  4) o default do agente == o default do servidor (`ferramentas.minha_porta()`);
  5) o `aplicar_flag` REAL manda o `iniciar` para a porta do servidor;
  6) o `_reconciliar` REAL solta e reabre pela porta do servidor;
  7) o log da rodada diz QUAL lado falhou (o terra).
"""
from __future__ import annotations

import importlib.util
import os
import pathlib
import sys
import types

RAIZ = pathlib.Path(__file__).resolve().parents[1]
falhas: list[str] = []


def exigir(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def carrega_modulo(nome: str, caminho: pathlib.Path):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[nome] = mod
    spec.loader.exec_module(mod)
    return mod


def com_ambiente(ag, **env):
    """Roda com as duas chaves de porta controladas (devolve o que `base_local()` respondeu)."""
    antes = {k: os.environ.get(k) for k in ("LECSOR_PORTA_LOCAL", "LECSOR_PORTA_API")}
    for k in antes:
        os.environ.pop(k, None)
    os.environ.update(env)
    try:
        return ag.base_local()
    finally:
        for k, v in antes.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def main() -> int:
    ag = carrega_modulo("ag_da_065", RAIZ / "ground" / "agente_de_ordens.py")
    import time as _t  # noqa: E402
    _campos = {k: getattr(_t, k) for k in dir(_t) if not k.startswith("_")}
    _campos["sleep"] = lambda *a, **k: None
    ag.time = types.SimpleNamespace(**_campos)
    ag._log = lambda *a, **k: None                 # nada de escrever log no repo de teste
    ag._salvar_ligados = lambda: None
    ag.LIGADOS.clear()

    # --- 1) a porta local do bordo e' 8765 (o default do servidor), nao 8085 -----------------------
    padrao = com_ambiente(ag)
    exigir(padrao == "http://127.0.0.1:8765",
           f"1) sem ambiente, o agente fala com a API local em 8765 ({padrao!r})")

    # --- 2) `LECSOR_PORTA_LOCAL` continua vencendo (valvula de escape) -----------------------------
    exigir(com_ambiente(ag, LECSOR_PORTA_LOCAL="9001") == "http://127.0.0.1:9001",
           "2) `LECSOR_PORTA_LOCAL` vence (valvula de escape)")

    # --- 3) `LECSOR_PORTA_API` e' honrado — a MESMA fonte que o servidor usa ------------------------
    exigir(com_ambiente(ag, LECSOR_PORTA_API="9002") == "http://127.0.0.1:9002",
           "3) `LECSOR_PORTA_API` e' honrado (a mesma fonte do servidor)")

    # --- 4) o default do agente == o default do SERVIDOR (`ferramentas.minha_porta()`) --------------
    fer = carrega_modulo("fer_da_065", RAIZ / "ground" / "ferramentas.py")
    argv_antes = sys.argv
    sys.argv = ["ferramentas"]                      # sem numero no argv -> o default do servidor
    try:
        porta_servidor = fer.minha_porta()
    finally:
        sys.argv = argv_antes
    exigir(padrao.endswith(f":{porta_servidor}"),
           f"4) o default do agente ({padrao}) == o default do servidor (:{porta_servidor})")

    # --- 5) o `aplicar_flag` REAL manda o `iniciar` para a porta do servidor -----------------------
    urls: list[str] = []

    def _http_captura(metodo, url, corpo=None, token="", timeout=40.0):
        urls.append(url)
        return (200, {"ok": True, "fluxo_id": "cam1"})

    ag._http = _http_captura
    ag._no_ar_medido = lambda *a, **k: None         # sem mediamtx nesta maquina: nao mede
    ag._gravando_a_bordo = lambda *a, **k: None
    ag.LIGADOS.clear()
    res = ag.aplicar_flag([{"camera_id": "cam1", "desejo": "ligar"}], ag.base_local(),
                          "http://187.127.60.250:8085", "", "bancada")
    ligar = [u for u in urls if "/ligar" in u]
    exigir(len(ligar) == 1 and ligar[0].startswith("http://127.0.0.1:8765")
           and bool(res.get("acoes")) and res["acoes"][0].get("ok") is True,
           f"5) o `aplicar_flag` manda o `iniciar` para a porta do servidor ({ligar[:1]})")

    # --- 6) o `_reconciliar` REAL solta e reabre pela porta do servidor ----------------------------
    urls.clear()
    ag.LIGADOS["cam1"] = {"camera_id": "cam1", "desde": 0.0}
    fluxo = ag._reconciliar("cam1", ag.base_local(), "cam1")
    exigir(len(urls) == 2 and all(u.startswith("http://127.0.0.1:8765") for u in urls) and fluxo == "cam1",
           f"6) o `_reconciliar` solta e reabre pela porta do servidor ({fluxo!r}, {len(urls)} chamada(s))")

    # --- 7) o log da rodada diz QUAL lado falhou (o terra) -----------------------------------------
    fonte = (RAIZ / "ground" / "agente_de_ordens.py").read_text(encoding="utf-8")
    exigir("falha na rodada no LADO TERRA" in fonte,
           "7) o log da rodada nomeia o lado TERRA (nao confunde com a API local)")

    print()
    if falhas:
        print(f"VERMELHO — {len(falhas)} ponto(s) falhou/ falharam:")
        for f in falhas:
            print(" -", f)
        return 1
    print("TUDO VERDE — o agente acha a API local do PROPRIO bordo (8765) e o vivo sobe por ordem dele.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
