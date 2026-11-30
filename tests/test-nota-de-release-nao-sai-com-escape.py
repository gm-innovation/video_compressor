#!/usr/bin/env python3
"""O POrTAO DA NOTA DE RELEASE: uma nota ilegivel nao pode ser publicada.

Defeito medido DUAS vezes (0.34.0 e 30/11/2026, 0.36.0): o corpo da release saiu numa linha so', com
`\\n` a VISTA, porque o literal da NOTA foi escrito com DOIS backslashes + n no fonte (uma camada a mais
de escape). `curl` na API do GitHub: 0 quebras reais e 18 escapes literais.

A causa e' sempre a mesma, entao a correcao e' um PORTao no caminho da publicacao (nao um lembrete):
`tools/publicar-releases.py` recusa publicar a versao NOVA quando a nota dela esta' ilegivel.

    python tests/test-nota-de-release-nao-sai-com-escape.py

Provas:
  1) a nota da versao NOVA (VERSOES_PUBLICADAS[0]) tem quebra de linha de verdade e ZERO escapes;
  2) `nota_esta_legivel()` acusa a nota com barra+n literal (e a que nao tem quebra nenhuma);
  3) `main()` PARA (rc 2) quando a nota da versao nova esta' ilegivel — e nem chega a falar com o GitHub.
"""
from __future__ import annotations

import importlib.util
import os
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
ARQ = RAIZ / "tools" / "publicar-releases.py"
BARRA = chr(92)
NL = chr(10)

falhas: list[str] = []


def exigir(cond, texto):
    print(("  ok    " if cond else "  FALHA ") + texto)
    if not cond:
        falhas.append(texto)


# o modulo le' o token no import: um valor de mentira evita ler o arquivo do disco (e nada sai daqui)
os.environ["GITHUB_TOKEN_FOR_RELEASES"] = "NAO-E-TOKEN-DE-VERDADE"
spec = importlib.util.spec_from_file_location("publicar_releases_prova", ARQ)
pr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pr)

NOVA = pr.VERSOES_PUBLICADAS[0]


def main() -> int:
    print(f"publicador: {ARQ}\nversao NOVA (a que publica): {NOVA}\n")

    print("1. A nota da versao NOVA esta' LEGIVEL")
    nota = pr.NOTAS.get(NOVA, "")
    reais, literais = nota.count(NL), nota.count(BARRA + "n")
    exigir(reais > 0, f"a nota da {NOVA} tem quebra de linha de verdade ({reais})")
    exigir(literais == 0, f"a nota da {NOVA} nao tem escape literal barra+n ({literais})")
    exigir(pr.nota_esta_legivel(NOVA) == "", "e o portao a aprova")

    print("\n2. `nota_esta_legivel()` ACUSA a nota quebrada")
    guardada = pr.NOTAS[NOVA]
    try:
        pr.NOTAS[NOVA] = "uma linha" + BARRA + "n" + "e a barra+n virou texto"
        exigir("ILEGIVEL" in pr.nota_esta_legivel(NOVA), "aponta a nota com barra+n LITERAL")
        pr.NOTAS[NOVA] = "sem quebra nenhuma, numa linha so'"
        exigir("ILEGIVEL" in pr.nota_esta_legivel(NOVA), "aponta a nota sem quebra de linha nenhuma")
    finally:
        pr.NOTAS[NOVA] = guardada
    exigir(pr.nota_esta_legivel(NOVA) == "", "e volta a aprovar quando a nota esta' boa")

    print("\n3. `main()` PARA (rc 2) com a nota nova ilegivel, SEM falar com o GitHub")
    def explodir(*a, **k):  # se o fluxo chegar na rede com a nota quebrada, o portao falhou
        raise AssertionError("o main() chegou na rede com a nota ilegivel")
    pedir_de_verdade = pr.pedir
    pr.pedir = explodir
    try:
        pr.NOTAS[NOVA] = "ilegivel" + BARRA + "n" + "de proposito"
        rc = pr.main()
    finally:
        pr.NOTAS[NOVA] = guardada
        pr.pedir = pedir_de_verdade
    exigir(rc == 2, f"com a nota ilegivel, main() devolve 2 (veio {rc})")

    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s):\n  - " + "\n  - ".join(falhas))
        return 1
    print("TUDO CERTO — a nota ilegivel nao passa: o publicador recusa e a release nao sai quebrada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
