#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A REGRA DA FITA CONTÍNUA, presa ao CÓDIGO QUE RODA (dono, 30/11/2026).

O dono, sobre a linha do tempo: *"modelo 3, mas a gravação deve ser contínua, mesmo que seja gravado em
blocos, na linha do tempo não deve ter a divisão dos blocos"*.

O bordo grava em blocos de 60 s. A fita do cliente tem de mostrar UMA faixa por trecho CONTÍNUO — e o
buraco de UM bloco (a captura engasgou um minuto) NÃO pode abrir emenda, senão a "divisão dos blocos"
reaparece na cara do cliente.

Esta prova NÃO reimplementa a regra: ela recorta as funções REAIS (`minutosDoISO`, `hhmm`, `faixasDoDia`)
de `app/app.js` e roda no Node — o mesmo desenho da tela, sem navegador. É o que prende SPEC -> CODE -> TEST.

    python tests/test-fita-continua.py
"""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
APP = RAIZ / "app" / "app.js"
FALHAS: list[str] = []


def checar(texto: str, cond, detalhe: str = "") -> None:
    print(("OK   " if cond else "FALHA ") + texto + (f" — {detalhe}" if detalhe and not cond else ""))
    if not cond:
        FALHAS.append(texto)


def recortar(fonte: str, inicio: str, fim: str) -> str:
    i = fonte.index(inicio)
    j = fonte.index(fim, i)
    return fonte[i:j]


def main() -> int:
    node = shutil.which("node")
    if not node:
        print("PULADO — sem `node` no PATH (a prova nao roda; a jornada fica NAO MEDIDA)")
        return 1
    fonte = APP.read_text(encoding="utf-8")
    # o PEDACO VIVO do app: as duas constantes da fita + as tres funcoes que decidem as emendas
    pedaco = (recortar(fonte, "const BLOCO_SEGUNDOS", "const JANELAS_DA_FITA")
              + recortar(fonte, "function minutosDoISO", "/* A janela visível da fita"))
    print("     recorte de app.js:", len(pedaco.splitlines()), "linha(s) do proprio app")

    harness = """
const dois = (n) => String(n).padStart(2, '0');
__PEDACO__
const dia = '2026-11-30';
function blocos(minutos) { return minutos.map((m) => ({ inicio: dia + 'T' + hhmm(m) + ':00',
                                                         arquivo: 'bloco-' + hhmm(m).replace(':', '') + '.mp4' })); }
function comoTexto(fs) { return fs.map((f) => hhmm(f.iniMin) + '->' + hhmm(f.fimMin + 1) + ' x' + f.itens.length); }
const saida = {};
saida.cemvinteseg = comoTexto(faixasDoDia(blocos(Array.from({length: 120}, (_, i) => 600 + i))));
saida.umblocoperdido = comoTexto(faixasDoDia(blocos([600, 601, 602, 604])));          // falta o 603
saida.doisblocosperdidos = comoTexto(faixasDoDia(blocos([600, 601, 604, 605])));      // faltam 602 e 603
saida.diaseguinte = comoTexto(faixasDoDia(blocos([1438, 1439])));
saida.foradadeordem = comoTexto(faixasDoDia([...blocos([700]), ...blocos([698]), ...blocos([699])]));
saida.vazio = comoTexto(faixasDoDia([]));
saida.retorno = (function () {                       // a fita nao guarda estado entre chamadas
  faixasDoDia(blocos([10, 11, 12]));
  return comoTexto(faixasDoDia(blocos([20])));
})();
saida.segundos = FAIXA_TOLERANCIA_SEGUNDOS;
console.log(JSON.stringify(saida));
""".replace("__PEDACO__", pedaco)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-fita-")) / "_fita_harness.js"
    tmp.write_text(harness, encoding="utf-8")
    r = subprocess.run([node, str(tmp)], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        print("FALHA o Node nao rodou o recorte do app:", (r.stderr or "")[-700:])
        return 1
    d = json.loads(r.stdout.strip().splitlines()[-1])

    print()
    checar("120 blocos de 60 s seguidos viram UMA faixa (nada de 120 emendas)",
           d["cemvinteseg"] == ["10:00->12:00 x120"], str(d["cemvinteseg"]))
    checar("o buraco de UM bloco NAO abre emenda (600,601,602,604 = uma faixa de 10:00 a 10:05)",
           d["umblocoperdido"] == ["10:00->10:05 x4"], str(d["umblocoperdido"]))
    checar("um vao de VERDADE (602 e 603 perdidos) abre DUAS faixas",
           d["doisblocosperdidos"] == ["10:00->10:02 x2", "10:04->10:06 x2"], str(d["doisblocosperdidos"]))
    checar("o fim do dia nao estoura (23:58 e 23:59 = 23:58 -> 24:00)",
           d["diaseguinte"] == ["23:58->24:00 x2"], str(d["diaseguinte"]))
    checar("bloco fora de ordem entra ordenado (698,699,700 = uma faixa)",
           d["foradadeordem"] == ["11:38->11:41 x3"], str(d["foradadeordem"]))
    checar("sem bloco nenhum nao ha faixa nenhuma (nada inventado)", d["vazio"] == [], str(d["vazio"]))
    checar("a fita nao guarda estado entre chamadas", d["retorno"] == ["00:20->00:21 x1"], str(d["retorno"]))
    checar("a tolerancia da fita e' de 90 s (1,5 bloco: aguenta 1 perdido, abre em 2)",
           d["segundos"] == 90, str(d["segundos"]))

    print()
    if FALHAS:
        print(f"FALHOU — {len(FALHAS)} prova(s): " + "; ".join(FALHAS[:4]))
        return 1
    print("OK — a fita costura os blocos e o buraco de um bloco NAO vira emenda (o pedido do dono)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
