"""Runner dos testes do sistema: um `unittest` que chama os scripts `tests/test-*.py`.

Os testes do projeto são scripts (nome com hífen, não importáveis) que devolvem código de saída 0 quando
passam. Aqui eles entram num runner de verdade, para que "os testes passaram" seja um fato verificável
(`python -m unittest`), e não a leitura de um print solto.

    python -m unittest discover -s tests -p 'suite.py' -t .
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TESTES = sorted(p for p in (RAIZ / "tests").glob("test-*.py") if p.is_file())


class TestesDoSistema(unittest.TestCase):
    """Cada script `tests/test-*.py` tem de sair com código 0."""

    @unittest.skipIf(not TESTES, "nenhum script tests/test-*.py encontrado")
    def test_scripts_do_projeto(self) -> None:
        for script in TESTES:
            with self.subTest(script=script.name):
                with tempfile.TemporaryDirectory(prefix="lecsor-suite-") as tmp:
                    # ISOLAMENTO DO AMBIENTE DA INSTALACAO (medido em 22/12/2026, 073 D8): a ativacao de
                    # uma licenca PROVISIONA o token de ingestao e grava no `ambiente.json` — e o
                    # `ground/ambiente.json` do repositorio e' o da bancada de quem roda a suite. Vazado,
                    # ele faz TODA prova que nao declara o seu ver token+embarcacao que nao sao dela
                    # (medido: `test-anuncio-do-cadastro` passou a dizer "anuncio de pe" SEM token, e
                    # `test-radar-do-gravador-le-o-rele` leu outro motivo). Cada prova roda com o SEU
                    # arquivo de ambiente; nenhuma enxerga o da maquina.
                    env = dict(os.environ)
                    env["LECSOR_AMBIENTE_ARQUIVO"] = str(Path(tmp) / "ambiente.json")
                    proc = subprocess.run(
                        [sys.executable, str(script)],
                        cwd=str(RAIZ), env=env, capture_output=True, text=True, timeout=900,
                    )
                    self.assertEqual(
                        proc.returncode, 0,
                        f"{script.name} saiu com {proc.returncode}\n"
                        f"--- saida:\n{proc.stdout[-1500:]}\n--- erro:\n{proc.stderr[-1500:]}",
                    )


if __name__ == "__main__":
    unittest.main(verbosity=2)
