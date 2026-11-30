"""Splice: troca o bloco do VIDEO AO VIVO do admin (fecharAoVivo + abrirAoVivo) pelo novo, que liga e
para a camera (2.A) e mostra o selo 'gravando a bordo'. Preserva CRLF."""
import pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
ALVO = RAIZ / "admin" / "admin.js"
NOVO = RAIZ / "tools" / "_novo_ao_vivo.js"

with open(ALVO, "r", encoding="utf-8", newline="") as f:
    texto = f.read()
with open(NOVO, "r", encoding="utf-8", newline="") as f:
    novo = f.read().replace("\r\n", "\n").replace("\n", "\r\n")

inicio = texto.find("function fecharAoVivo() {")
fim = texto.find("/* ============================================================================ DASHBOARD DO ADMIN")
if inicio < 0 or fim < 0 or fim < inicio:
    raise SystemExit(f"ABORTA: ancoras nao encontradas (inicio={inicio}, fim={fim})")

antigo = texto[inicio:fim]
if "async function ligarCameraNoAdmin" in antigo:
    raise SystemExit("ABORTA: o bloco novo ja' esta' no lugar")

texto = texto[:inicio] + novo + texto[fim:]
with open(ALVO, "w", encoding="utf-8", newline="") as f:
    f.write(texto)
print(f"OK: bloco do ao vivo trocado ({len(antigo)} -> {len(novo)} chars)")
