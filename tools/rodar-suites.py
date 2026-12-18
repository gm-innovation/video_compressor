"""Roda a suíte de testes do sistema (o runner canônico é `tests/suite.py`).

Os testes do projeto são scripts `tests/test-*.py` que devolvem código 0 quando passam;
`tests/suite.py` os junta num `unittest` de verdade. Este atalho existe para que exista UM
comando só, curto e estável, para rodar a suíte inteira antes de publicar:

    python tools/rodar-suites.py

Passa adiante o código de saída do runner (0 = tudo passou), imprime o fim da saída e nada
mais: serve tanto para leitura humana quanto para captura automática do resultado.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RUNNER = RAIZ / "tests" / "suite.py"


def main() -> int:
    if not RUNNER.is_file():
        print(f"runner da suíte nao encontrado: {RUNNER}", file=sys.stderr)
        return 2
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "suite.py", "-t", "."],
        cwd=str(RAIZ), capture_output=True, text=True,
    )
    saida = (proc.stdout or "") + (proc.stderr or "")
    print(saida[-4000:], flush=True)
    print(f"\n=== suite.py: codigo de saida {proc.returncode} ===", flush=True)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
