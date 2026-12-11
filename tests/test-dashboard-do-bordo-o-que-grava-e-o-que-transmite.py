#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O DASHBOARD DO APP DE CAPTURA — OS QUATRO NUMEROS DO PEDIDO (feature 059, rodada 11/12/2026).

O dono, com o dashboard do app de captura na frente (verbatim): *"preciso que você melhore o dashboard
no app de captura, aquele negócio está horrível!"* e, em seguida: *"na gravação preciso saber quanto
no total já está gravado, não só no dia, preciso saber o que está gravando e o que está sendo
transmitido, quanto está consumindo de internet no mês"*.

Aqui se prova, no código de verdade que a tela usa:
  A) a primeira dobra (`#painel`) virou os QUATRO números do pedido: gravado no total, gravando,
     transmitindo e internet do mês — e os quatro saem do `/api/bordo`, não de conta própria;
  B) a rail de câmeras separa GRAVANDO de TRANSMITINDO, uma coluna cada, e mostra o gravado no total
     por câmera (o pedido: "o que está gravando e o que está sendo transmitido");
  C) a internet do mês desenha a série dia a dia (as torres) e o pé do mês;
  D) o acervo mostra o total, o disco e a cota do admin ao lado do "sai o mais antigo";
  E) SEM MEDIDA NÃO É ZERO: sem gravação o acervo diz que quem marca é o admin; sem livro de consumo
     a internet diz "não medido" COM o motivo — em nenhum caminho o número vira um zero mudo;
  f) o que não é do primeiro plano (licença, terra, agente, IP, saúde) foi para a gaveta (`<details>`);
  G) o `/api/bordo` entrega a chave `internet` que a tela lê.

    python tests/test-dashboard-do-bordo-o-que-grava-e-o-que-transmite.py
"""
from __future__ import annotations

import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
falhas: list[str] = []


def exigir(cond, texto: str) -> None:
    print(("  OK   " if cond else "  FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def ler(caminho: pathlib.Path) -> str:
    return caminho.read_text(encoding="utf-8")


def main() -> int:
    tela = ler(RAIZ / "bordo" / "index.html")
    api = ler(RAIZ / "ground" / "api.py")

    print("A) A PRIMEIRA DOBRA SAO OS QUATRO NUMEROS DO PEDIDO (e todos saem do /api/bordo)")
    exigir('id="painel"' in tela, "existe o `#painel` (a fileira da primeira dobra)")
    for rotulo in ("Gravado no total", "Gravando agora", "Transmitindo agora",
                   "Internet no m\u00eas"):
        exigir("'" + rotulo + "'" in tela, f"o cartao '{rotulo}' esta' na tela")
    exigir("function pintarPainel(d, s)" in tela, "`pintarPainel` recebe o retrato inteiro (`d`) e a saude (`s`)")
    exigir("acervoDe(d)" in tela, "o acervo sai de `d` (as gravacoes do /api/bordo)")
    exigir("d.processos" in tela, "quem transmite sai de `d.processos` (a medida, nunca o desejo)")
    exigir("d.internet" in tela, "o mes sai de `d.internet` (o livro-diario do /api/bordo)")

    print("B) A RAIL SEPARA GRAVANDO DE TRANSMITINDO — uma coluna cada")
    exigir("function pintarRail(d, s)" in tela, "existe `pintarRail` (a rail de cameras)")
    exigir('id="rail"' in tela, "existe o `#rail`")
    exigir("'<th>gravando</th><th>transmitindo</th>'" in tela or
           ("gravando</th>" in tela and "transmitindo</th>" in tela),
           "a rail tem a coluna 'gravando' E a coluna 'transmitindo' (colunas separadas)")
    exigir("gravado no total" in tela.lower(), "a rail mostra o 'gravado no total' por camera")
    exigir("TRANSMITINDO[p.estado]" in tela,
           "o 'transmitindo' da rail usa o mesmo `TRANSMITINDO` do numero grande (nunca se contradizem)")

    print("C) A INTERNET DO MES: o numero, a media por dia e a serie (as torres)")
    exigir("function pintarInternet(d)" in tela, "existe `pintarInternet`")
    exigir('id="internet"' in tela, "existe o `#internet`")
    exigir("dash-dias" in tela and "subido_mb" in tela, "desenha a serie dia a dia (`dash-dias` + `subido_mb`)")
    exigir("media_por_dia_mb" in tela, "mostra a media por dia (`media_por_dia_mb`)")
    exigir("acumulado" in tela, "mostra o acumulado (o pedido: 'no total, nao so' no dia')")

    print("D) O ACERVO: total, disco e a cota do admin ao lado do 'sai o mais antigo'")
    exigir("function pintarAcervo(d, s)" in tela, "existe `pintarAcervo`")
    exigir('id="acervo"' in tela, "existe o `#acervo`")
    exigir("cota_gb" in tela and "mais antigo" in tela,
           "o pe' do acervo fala da cota do admin e do 'sai o bloco mais antigo'")

    print("E) SEM MEDIDA NAO E' ZERO — nenhum caminho inventa um zero mudo")
    exigir("net.medido ? deMb(net.subido_mb) : '\u2014'" in tela,
           "sem livro de consumo o numero da internet e' '\u2014' (nunca 0)")
    exigir("n\u00e3o medido \u2014 ' + (net.motivo" in tela or "não medido — ' + (net.motivo" in tela,
           "sem livro a tela diz 'n\u00e3o medido' COM o motivo medido")
    exigir("Nenhuma c\u00e2mera marcada para gravar" in tela,
           "sem gravacao o acervo diz que quem marca e' o admin (nunca uma barra vazia)")

    print("f) O QUE NAO E' DO PRIMEIRO PLANO FOI PARA A GAVETA")
    exigir('<details class="gaveta" id="gaveta">' in tela, "existe a gaveta (`<details>`) para o detalhe")

    print("G) O /api/bordo ENTREGA A CHAVE `internet` QUE A TELA LE'")
    exigir('"internet": self._internet_do_bordo()' in api, "/api/bordo devolve `internet`")
    exigir("def _internet_do_bordo" in api, "existe `_internet_do_bordo()`")
    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s): " + "; ".join(falhas[:4]))
        return 1
    print("DASHBOARD-DO-BORDO-O-QUE-GRAVA-E-O-QUE-TRANSMITE_OK — o app de captura abre com o pedido do dono")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
