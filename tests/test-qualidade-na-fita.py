#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A EMENDA DE QUALIDADE NA FITA — presa ao CÓDIGO QUE RODA (feature 010, F3, item 2).

O plano aprovado da 010 pede: *"A tela do cliente mostra a EMENDA (qual trecho esta' em cada faixa) —
a fita nao pode mentir"*. Com o acervo contínuo (F2) a ordem de qualidade do admin pode mudar no meio
do dia (D-02), e a fita continua dizendo "costurados sem emenda": ela MOSTRA uma faixa azul só e
ESCONDE que a banda mudou ali no meio.

Esta prova NAO reimplementa a regra: recorta as funcoes REAIS (`kbpsDoBloco`, `emendasDaFaixa`,
`bandaDaFaixa`, `faixasDoDia`) de `app/app.js` e roda no Node — o mesmo desenho da tela, sem navegador.

    python tests/test-qualidade-na-fita.py
"""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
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
    pedaco = (recortar(fonte, "const BLOCO_SEGUNDOS", "const JANELAS_DA_FITA")
              + recortar(fonte, "function minutosDoISO", "/* A janela visível da fita"))
    print("     recorte de app.js:", len(pedaco.splitlines()), "linha(s) do proprio app")
    for nome in ("function kbpsDoBloco", "function emendasDaFaixa", "function bandaDaFaixa"):
        if nome not in pedaco:
            print(f"FALHA o recorte nao trouxe `{nome}` — a prova nao estaria medindo o app")
            return 1

    harness = """
const dois = (n) => String(n).padStart(2, '0');
__PEDACO__
const dia = '2026-12-01';
function blocos(minutos, bytes) {
  return minutos.map((m) => ({ inicio: dia + 'T' + hhmm(m) + ':00', bytes: bytes,
                               arquivo: 'bloco-' + hhmm(m).replace(':', '') + '.mp4' }));
}
function faixas(lista) { return faixasDoDia(lista); }
function resumo(lista) {
  const fs = faixas(lista);
  const f = fs[0] || { itens: [] };
  return { faixas: fs.length, itens: f.itens.length,
           emendas: emendasDaFaixa(f).map((m) => hhmm(m.min) + '|' + m.de + '->' + m.kbps),
           banda: bandaDaFaixa(f) };
}
const KB1500 = Math.round(1500 * 60 * 1000 / 8);      // um bloco de 60 s a 1500 kbps
const KB800 = Math.round(800 * 60 * 1000 / 8);
const KB300 = Math.round(300 * 60 * 1000 / 8);
const saida = {};
const cem = (i) => 600 + i;
saida.umabanda = resumo(blocos(Array.from({length: 60}, (_, i) => 600 + i), KB1500));
saida.troca = resumo([...blocos(Array.from({length: 60}, (_, i) => 600 + i), KB1500),
                      ...blocos(Array.from({length: 60}, (_, i) => 660 + i), KB800)]);
saida.ruido = resumo(blocos(Array.from({length: 60}, (_, i) => 600 + i + (i % 2 ? 0 : Math.round(KB1500 * 0.03))), KB1500));
saida.tresbandas = resumo([...blocos(Array.from({length: 30}, (_, i) => 600 + i), KB1500),
                           ...blocos(Array.from({length: 30}, (_, i) => 630 + i), KB800),
                           ...blocos(Array.from({length: 30}, (_, i) => 660 + i), KB300)]);
saida.sembytes = resumo(blocos(Array.from({length: 30}, (_, i) => 600 + i), 0));
saida.vazio = resumo([]);
console.log(JSON.stringify(saida));
""".replace("__PEDACO__", pedaco)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-fita-q-")) / "_q_harness.js"
    tmp.write_text(harness, encoding="utf-8")
    r = subprocess.run([node, str(tmp)], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        print("FALHA o Node nao rodou o recorte do app:", (r.stderr or "")[-700:])
        return 1
    d = json.loads(r.stdout.strip().splitlines()[-1])

    print()
    checar("60 blocos na MESMA banda: uma faixa, ZERO emenda, banda 1500",
           d["umabanda"]["faixas"] == 1 and d["umabanda"]["emendas"] == [] and d["umabanda"]["banda"] == [1500, 1500],
           str(d["umabanda"]))
    checar("a troca de banda no meio NAO abre faixa nova — a fita continua UMA",
           d["troca"]["faixas"] == 1, str(d["troca"]))
    checar("…mas a emenda APARECE: 1 marca, em 11:00, de 1500 para 800 kbps",
           d["troca"]["emendas"] == ["11:00|1500->800"], str(d["troca"]["emendas"]))
    checar("a faixa passa a DIZER as duas bandas (1500–800 kbps) em vez de mentir",
           d["troca"]["banda"] == [800, 1500], str(d["troca"]["banda"]))
    checar("3 bandas no mesmo dia = 2 emendas (uma em cada troca)",
           len(d["tresbandas"]["emendas"]) == 2, str(d["tresbandas"]["emendas"]))
    checar("o ruido do encoder (3 %) NAO vira emenda",
           d["ruido"]["emendas"] == [], str(d["ruido"]["emendas"]))
    checar("sem o tamanho no catalogo nao ha' banda nem emenda (nada inventado)",
           d["sembytes"]["emendas"] == [] and d["sembytes"]["banda"] == [], str(d["sembytes"]))
    checar("sem bloco nenhum nao ha' faixa nem emenda", d["vazio"]["faixas"] == 0 and d["vazio"]["emendas"] == [],
           str(d["vazio"]))

    print()
    if FALHAS:
        print(f"FALHOU — {len(FALHAS)} prova(s): " + "; ".join(FALHAS[:4]))
        return 1
    print("OK — a fita costura os blocos SEM esconder a emenda de qualidade (a ordem do admin vale "
          "a partir do momento da troca)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
