#!/usr/bin/env python3
"""073 D6 — o papel `terra` tem de CHEGAR ao servidor local e ao lado terra.

Medido em campo (22/12/2026): instalado o `LECSOR-Terra-0.83.0-x64.exe` no Servidor 2, o painel continuou
pedindo sessão ("a sessão desta máquina não está ativa - clique em \"entrar\" para se identificar de novo").

CAUSA (arquivo:linha): `sou_o_lado_terra()` (`ground/api.py:366`) exige `LECSOR_PAPEL=terra` no ambiente.
1. `desktop/configuracao.js:35` monta o config de fábrica SEM campo `papel` -> `desktop/servidor.js:113`
   (`if (papel) saida.LECSOR_PAPEL = papel; else delete ...`) APAGA a variável -> o servidor local do terra
   roda sem papel, `sou_o_lado_terra()` = False, e a sessão local nunca é dispensada: 401 na tela.
2. no lado terra (VPS) o unit `/etc/systemd/system/pipeline-api.service` também não declarava
   `LECSOR_PAPEL=terra` -> a prova `X-LECSOR-Terra-Local` era descartada em silêncio (`_usuario_da_prova_local`
   volta None antes de auditar — `ground/api.py:4861`), sem rastro na auditoria.

Esta prova é VERMELHA no código de hoje: o config não carrega o papel, o `amb()` o apaga, e a prova descartada
não deixa rastro. Depois do conserto, verde.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
API = (RAIZ / "ground" / "api.py").read_text(encoding="utf-8")

falhas = []


def ok(nome, cond, detalhe=""):
    print(("  OK   " if cond else "  FALHA") + f" {nome}" + (f"  ({detalhe})" if detalhe else ""))
    if not cond:
        falhas.append(nome)


# ------------------------------------------------------------------ A/B) o papel chega ao ambiente do servidor local
PROBE = r"""
const path = require('path');
const R = process.argv[2];
const cfg = require(path.join(R, 'desktop', 'configuracao.js'));
const srv = require(path.join(R, 'desktop', 'servidor.js'));
const PAPEIS = require(path.join(R, 'desktop', 'papeis.json'));
const PADRAO = require(path.join(R, 'desktop', 'config.json'));
const terra = cfg.resolver(PADRAO, PAPEIS, 'terra', null).config;
const env = srv.amb({}, terra, 'python');
const bancada = cfg.resolver(PADRAO, PAPEIS, 'bancada', null).config;
const envB = srv.amb({}, bancada, 'python');
process.stdout.write(JSON.stringify({
  papel_no_config: terra.papel || null,
  papel_no_ambiente: env.LECSOR_PAPEL || null,
  papel_do_bancada: envB.LECSOR_PAPEL || null,
}));
"""
tmp = Path(tempfile.mkdtemp(prefix="probe-papel-"))
alvo = tmp / "probe-papel.js"
alvo.write_text(PROBE, encoding="utf-8")
r = subprocess.run(["node", str(alvo), str(RAIZ)], capture_output=True, text=True, timeout=120)
if r.returncode != 0:
    print("  (node falhou)\n" + (r.stderr or "")[-800:])
    falhas.append("probe node")
    dados = {}
else:
    dados = json.loads(r.stdout.strip() or "{}")

print("medido:", json.dumps(dados, ensure_ascii=False))
ok("A) o config resolvido do terra carrega o papel (`config.papel == 'terra'`)",
   dados.get("papel_no_config") == "terra", f"veio {dados.get('papel_no_config')!r}")
ok("B) o servidor local sobe com `LECSOR_PAPEL=terra` (`amb()`)",
   dados.get("papel_no_ambiente") == "terra", f"veio {dados.get('papel_no_ambiente')!r}")
ok("B2) o guard continua: outro papel não vira terra",
   dados.get("papel_do_bancada") == "bancada", f"veio {dados.get('papel_do_bancada')!r}")

# ------------------------------------------------------------------ C) rastro quando a prova é descartada
trecho = API[API.find("def _usuario_da_prova_local"):]
trecho = trecho[: trecho.find("def _sessao")]
ok("C) prova de terra local descartada deixa RASTRO na auditoria (`prova_local_ignorada`)",
   "prova_local_ignorada" in trecho,
   "sem rastro = 401 mudo, impossível diagnosticar em campo")

# ------------------------------------------------------------------ D) o unit do lado terra no repo declara o papel
unit = RAIZ / "deploy" / "vps" / "pipeline-api.service"
ok("D) o unit do lado terra (VPS) declara `LECSOR_PAPEL=terra`",
   unit.is_file() and "LECSOR_PAPEL=terra" in unit.read_text(encoding="utf-8"),
   f"{unit.relative_to(RAIZ) if unit.is_file() else 'ausente'}")

print()
if falhas:
    print(f"RESULTADO: {len(falhas)} FALHA(S) — o papel do terra NAO chega ao servidor local")
    sys.exit(1)
print("RESULTADO: verde — o terra declara o papel nas duas pontas")
