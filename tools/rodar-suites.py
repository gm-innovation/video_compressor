"""Roda a suíte de testes do sistema (o runner canônico é `tests/suite.py`).

Os testes do projeto são scripts `tests/test-*.py` que devolvem código 0 quando passam;
`tests/suite.py` os junta num `unittest` de verdade. Este atalho existe para que exista UM
comando só, curto e estável, para rodar a suíte inteira antes de publicar:

    python tools/rodar-suites.py

Passa adiante o código de saída do runner (0 = tudo passou) e imprime, no fim, O NOME de cada
teste que falhou (mais o caminho do log completo) — um resumo que só diz "14 falhas" sem
dizer quem falhou não serve para corrigir nada.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RUNNER = RAIZ / "tests" / "suite.py"
LOG = Path(__import__("os").environ.get("TEMP", "/tmp")) / "rodar-suites.log"

_RE_FALHA = re.compile(r"^(FAIL|ERROR):\s+(\S+)", re.MULTILINE)


def nomes_falhos(saida: str) -> list[str]:
    """Extrai 'FAIL: nome' / 'ERROR: nome' do texto do unittest, sem repetir."""
    vistos: list[str] = []
    for tipo, nome in _RE_FALHA.findall(saida):
        linha = f"{tipo}: {nome}"
        if linha not in vistos:
            vistos.append(linha)
    return vistos


def main() -> int:
    if not RUNNER.is_file():
        print(f"runner da suíte nao encontrado: {RUNNER}", file=sys.stderr)
        return 2
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "suite.py", "-t", "."],
        cwd=str(RAIZ), capture_output=True, text=True,
    )
    saida = (proc.stdout or "") + (proc.stderr or "")
    try:
        LOG.write_text(saida, encoding="utf-8", errors="replace")
    except OSError as e:  # log fora do caminho crítico: sem ele o resto ainda vale
        print(f"(nao deu para gravar o log em {LOG}: {e})", file=sys.stderr)
    print(saida[-4000:], flush=True)
    falhos = nomes_falhos(saida)
    if falhos:
        print(f"\n=== quem falhou ({len(falhos)}) ===", flush=True)
        for f in falhos:
            print(f"  - {f}", flush=True)
    else:
        print("\n=== quem falhou: ninguem ===", flush=True)
    print(f"\n=== log completo: {LOG} ===", flush=True)
    print(f"=== suite.py: codigo de saida {proc.returncode} ===", flush=True)
    return proc.returncode



if __name__ == "__main__":
    raise SystemExit(main())
