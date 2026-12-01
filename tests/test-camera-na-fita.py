#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A CÂMERA DA VEZ NA TELA DE GRAVAÇÕES (feature 010, F4 — item 4).

O plano aprovado da 010 manda que o bordo grave mais de uma câmera e que o cliente escolha a que quer ver
(*"podemos precisar gravar outras câmeras além do radar de óleo"*, com o alvo sempre definido pelo admin).
O bordo publica um catálogo por câmera (o `test-catalogo-por-camera.py` mede a subida); aqui se mede a
OUTRA PONTA: qual catálogo a tela mostra.

Esta prova NÃO reimplementa a regra: recorta as funções REAIS (`cameraDoHd`, `catalogosDaCamera`) de
`app/app.js` e roda no Node — o mesmo desenho da tela, sem navegador.

    python tests/test-camera-na-fita.py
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
    pedaco = recortar(fonte, "function cameraDoHd", "/* O CAT\u00c1LOGO DA VEZ")
    print("     recorte de app.js:", len(pedaco.splitlines()), "linha(s) do proprio app")
    for nome in ("function cameraDoHd", "function catalogosDaCamera"):
        if nome not in pedaco:
            print(f"FALHA o recorte nao trouxe `{nome}` — a prova nao estaria medindo o app")
            return 1
    if "S.hd" in pedaco or "document." in pedaco:
        print("FALHA o recorte trouxe estado/dom (as funcoes medidas tem de ser puras)")
        return 1

    harness = """
__PEDACO__
const catalogo = (id, arquivos, rotulo) => ({
  camera_id: id, resumo: { camera: id, rotulo: rotulo, ligada: true },
  blocos: (arquivos || []).map((a) => ({ arquivo: a, bytes: 10 })),
});
const radar = catalogo('cam-radar', ['radar-1.ts'], 'radar de oleo');
const flir = catalogo('cam-flir', ['flir-1.ts'], 'flir');
const so = [radar], dois = [radar, flir];
const ids = (l) => l.map((c) => c.camera_id);
const saida = {
  uma: cameraDoHd(so, ''),
  umaLista: ids(catalogosDaCamera(so, '')),
  umaBlocos: catalogosDaCamera(so, '').reduce((n, c) => n + c.blocos.length, 0),
  duasSemEscolha: cameraDoHd(dois, ''),
  duasSemEscolhaLista: ids(catalogosDaCamera(dois, '')),
  duasSemEscolhaBlocos: catalogosDaCamera(dois, '').reduce((n, c) => n + c.blocos.length, 0),
  escolhendoAFlir: cameraDoHd(dois, 'cam-flir'),
  escolhendoAFlirLista: ids(catalogosDaCamera(dois, 'cam-flir')),
  escolhendoAFlirBlocos: catalogosDaCamera(dois, 'cam-flir').reduce((n, c) => n + c.blocos.length, 0),
  ordenaAsDuas: ids(catalogosDaCamera(dois, 'cam-flir')).concat(ids(catalogosDaCamera(dois, ''))).sort().join(','),
  escolhaQueNaoExiste: cameraDoHd(dois, 'cam-de-outra-instalacao'),
  escolhaQueNaoExisteLista: ids(catalogosDaCamera(dois, 'cam-de-outra-instalacao')),
  vazio: cameraDoHd([], ''),
  vazioLista: ids(catalogosDaCamera([], 'cam-radar')),
  semId: cameraDoHd([{ resumo: {} }, null], ''),
  semIdLista: ids(catalogosDaCamera([{ resumo: {} }, null], '')),
  semEscolhaUndefined: cameraDoHd(dois, undefined),
  semEscolhaNull: cameraDoHd(dois, null),
};
console.log(JSON.stringify(saida));
"""

    with tempfile.TemporaryDirectory() as tmp:
        script = pathlib.Path(tmp) / "prova-camera.js"
        script.write_text(harness.replace("__PEDACO__", pedaco), encoding="utf-8")
        r = subprocess.run([node, str(script)], capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            print("FALHA o Node nao rodou o recorte do app:")
            print((r.stderr or "").strip()[:1500])
            return 1
        d = json.loads(r.stdout.strip().splitlines()[-1])

    checar("com UMA camera (o bordo instalado) a camera da vez e' ela e so' ela",
           d["uma"] == "cam-radar" and d["umaLista"] == ["cam-radar"] and d["umaBlocos"] == 1)
    checar("com DUAS cameras e sem escolha, a fita abre na PRIMEIRA publicada (o radar)",
           d["duasSemEscolha"] == "cam-radar" and d["duasSemEscolhaLista"] == ["cam-radar"],
           f'{d["duasSemEscolha"]} {d["duasSemEscolhaLista"]}')
    checar("a fita NAO mistura as cameras: sem escolha, so' os blocos da primeira (1, nao 2)",
           d["duasSemEscolhaBlocos"] == 1, str(d["duasSemEscolhaBlocos"]))
    checar("escolhendo a outra camera, e' o catalogo DELA que a tela mostra",
           d["escolhendoAFlir"] == "cam-flir" and d["escolhendoAFlirLista"] == ["cam-flir"]
           and d["escolhendoAFlirBlocos"] == 1, str(d))
    checar("as duas cameras tem cada uma a sua fita (nenhuma some da tela)",
           d["ordenaAsDuas"] == "cam-flir,cam-radar", d["ordenaAsDuas"])
    checar("escolha que nao existe mais (cadastro mudou) nao deixa a tela vazia: cai na primeira",
           d["escolhaQueNaoExiste"] == "cam-radar" and d["escolhaQueNaoExisteLista"] == ["cam-radar"],
           str(d["escolhaQueNaoExisteLista"]))
    checar("sem escolha nenhuma (undefined/null) e' o caminho de sempre: a primeira",
           d["semEscolhaUndefined"] == "cam-radar" and d["semEscolhaNull"] == "cam-radar")
    checar("sem catalogo nenhum a resposta e' vazia (e o `#hd-resumo` e' quem diz o motivo)",
           d["vazio"] == "" and d["vazioLista"] == [] and d["semId"] == "" and d["semIdLista"] == [])
    checar("catalogo sem `camera_id` (bordo velho) nao vira uma camera fantasma",
           d["semId"] == "" and d["semIdLista"] == [])

    print()
    if FALHAS:
        print("RESULTADO: %d falha(s):" % len(FALHAS))
        for f in FALHAS:
            print("  - " + f)
        return 1
    print("RESULTADO: tudo passou — a tela mostra UMA camera por vez (a escolhida), com uma so' e' a de "
          "sempre e escolha invalida nao apaga a fita.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
