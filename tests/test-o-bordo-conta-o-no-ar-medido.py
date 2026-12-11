#!/usr/bin/env python3
"""O BORDO CONTA O "NO AR" PELA PUBLICACAO VIVA — nunca pela memoria `LIGADOS` (Fase 4 da 058).

Dono, 11/12/2026 (verbatim): "pro cliente também não está subindo a imagem do radar de óleo, é um
problema crítico!" e "cronômetro correndo e tela preta com o aviso novamente".

Medido no terra (11/12/2026): as 13:54 o `estado_bordo` dizia `no_ar` para o radar e o `path` NAO estava
no mediamtx do terra (o ultimo publish tinha sido 13:37:34) — a tela do cliente mostrava o cronometro
correndo sobre uma imagem preta. A causa nao e' o terra: quem contava "no ar" era a memoria do agente
(`LIGADOS`), que so' lembra que a API LOCAL respondeu 200 no `iniciar` — e 200 so' diz que o PROCESSO foi
aberto, nao que ha' imagem.

Medido no bordo: o vivo publica no mediamtx LOCAL (`ground/mediamtx.yml`) e o `repasse.py`
(`runOnAvailable`) empurra para o terra — o mesmo que mede "saida 1285 kbps" no `repasse-…-345f….log`.
Quando o vivo morre (o `device already in use` do log de 10:54), a `path` desaparece DAQUI: e' esta a
medida que separa "no ar" de "processo aberto e sem imagem".

O que se mede aqui (sem rede, sem camera, sem mediamtx):

  1) `_no_ar_medido` le' o mediamtx DESTA maquina (`/v3/paths/list`) e devolve True/False — ou None
     quando nao consegue medir (None NUNCA vira "no ar");
  2) `aplicar_flag` conta `no_ar` SO' com a medida; com a flag ligada e o fluxo AUSENTE conta `erro`
     com o motivo escrito (e o terra recebe isso no `/api/estado-real`);
  3) com o fluxo publicado, segue `no_ar` (sem regressao).

    python tests/test-o-bordo-conta-o-no-ar-medido.py
"""
from __future__ import annotations

import json
import pathlib
import sys
import types

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
falhas: list[str] = []


def checar(nome: str, cond: bool, detalhe: str = "") -> None:
    print(("  OK   " if cond else "  FALHA") + f" {nome}" + (f" — {detalhe}" if detalhe else ""))
    if not cond:
        falhas.append(nome)


# ---------------------------------------------------------------------------------------------------
print("\n1) `_no_ar_medido` le' o mediamtx DESTA maquina e a medida vira True/False/None")
sys.path.insert(0, str(GROUND))
import agente_de_ordens as ao  # noqa: E402

_fonte = (GROUND / "agente_de_ordens.py").read_text(encoding="utf-8", errors="replace")
checar("a medida existe (`_no_ar_medido`)", "def _no_ar_medido(" in _fonte)
checar("a medida pergunta ao `/v3/paths/list` do mediamtx local",
       "/v3/paths/list" in _fonte and "127.0.0.1:{porta}" in _fonte)


class _Resp:
    def __init__(self, dados: bytes) -> None:
        self._dados = dados

    def read(self) -> bytes:
        return self._dados

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


_original = ao.urllib.request.urlopen


def _medir(itens, erro=None):
    def fake(url, timeout=None):
        if erro is not None:
            raise erro
        return _Resp(json.dumps({"items": itens}).encode())
    ao.urllib.request.urlopen = fake
    try:
        return ao._no_ar_medido("fluxo-do-radar")
    finally:
        ao.urllib.request.urlopen = _original


checar("publicado (pronto + com faixas) => True",
       _medir([{"name": "fluxo-do-radar", "ready": True, "tracks": ["v"]}]) is True)
checar("path presente mas SEM faixas => False",
       _medir([{"name": "fluxo-do-radar", "ready": True, "tracks": []}]) is False)
checar("path AUSENTE (o caso do radar) => False",
       _medir([{"name": "gravador-outro", "ready": True, "tracks": ["v"]}]) is False)
checar("sem mediamtx nesta maquina => None (nunca 'no ar')",
       _medir([], erro=OSError("connection refused")) is None)

# ---------------------------------------------------------------------------------------------------
print("\n2) com a flag ligada e o fluxo AUSENTE, o bordo conta `erro` (nao `no_ar`) — e conta isso ao terra")
ENVIADOS: list = []


def _http_falso(metodo, url, corpo, token=None):
    ENVIADOS.append((metodo, url, corpo))
    return 200, {"ok": True}


ao._http = _http_falso
ao.LIGADOS.clear()
ao.LIGADOS["fluxo-do-radar"] = {"camera_id": "cam-radar", "desde": 1000.0}
ao._no_ar_medido = lambda fluxo: False
r = ao.aplicar_flag([{"camera_id": "cam-radar", "desejo": "ligar", "versao": 7}],
                    "http://127.0.0.1:8085", "http://terra:8085", "tok", "bancada")
reais = r["reais"][0] if r.get("reais") else {}
checar("a flag ligada + fluxo ausente conta `erro`", reais.get("estado") == "erro", str(reais.get("estado")))
checar("...e o motivo DIZ que o fluxo nao esta' publicado",
       "NAO esta' publicado" in str(reais.get("motivo") or ""), str(reais.get("motivo")))
checar("...e o bordo conta isso ao terra no `/api/estado-real`",
       bool(ENVIADOS) and ENVIADOS[-1][1].endswith("/api/estado-real")
       and ENVIADOS[-1][2]["cameras"][0]["estado"] == "erro")

# ---------------------------------------------------------------------------------------------------
print("\n3) com o fluxo publicado, segue `no_ar` (sem regressao no caso bom)")
ao._no_ar_medido = lambda fluxo: True
r2 = ao.aplicar_flag([{"camera_id": "cam-radar", "desejo": "ligar", "versao": 7}],
                     "http://127.0.0.1:8085", "http://terra:8085", "tok", "bancada")
reais2 = r2["reais"][0] if r2.get("reais") else {}
checar("o fluxo publicado conta `no_ar`", reais2.get("estado") == "no_ar", str(reais2.get("estado")))
checar("...com o motivo de sempre", "no ar por ordem de quem assiste" in str(reais2.get("motivo") or ""))

# ---------------------------------------------------------------------------------------------------
print("\n4) sem conseguir medir (None), o bordo NAO inventa 'no ar medido' — mas conta a duvida")
ao._no_ar_medido = lambda fluxo: None
r3 = ao.aplicar_flag([{"camera_id": "cam-radar", "desejo": "ligar", "versao": 7}],
                     "http://127.0.0.1:8085", "http://terra:8085", "tok", "bancada")
reais3 = r3["reais"][0] if r3.get("reais") else {}
checar("sem medida, o estado segue o que o agente abriu (nosso aviso fica mais fraco, nao mais forte)",
       reais3.get("estado") == "no_ar", str(reais3.get("estado")))
checar("...mas o motivo declara a falta da medida", "sem medida do fluxo" in str(reais3.get("motivo") or ""))

# ---------------------------------------------------------------------------------------------------
print()
if falhas:
    print(f"FALHOU: {len(falhas)} — " + "; ".join(falhas))
    sys.exit(1)
print("TUDO VERDE (o bordo conta o 'no ar' pela publicacao viva, nunca pela memoria do agente)")
