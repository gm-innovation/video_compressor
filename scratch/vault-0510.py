#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Publica a nota da 0.51.0 no vault (roda NA VPS).

Mesmo desenho do `vault-0500.py`: grava a nota em 20-runbooks/<slug>.md e insere o bullet logo depois do
cabecalho `## Planos e decisoes` do index.md, so' se o `[[slug]]` ainda nao existir. Preserva CRLF
(newline="") em tudo. Comita e empurra para HEAD:master e PROVA no remoto.
"""
import pathlib
import subprocess

VAULT = pathlib.Path("/docker/hermes-agent-ohcv/data/vault")
SLUG = "2026-12-03-a-banda-e-o-ninguem-acompanhando-no-hd-0.51.0"
REL = f"20-runbooks/{SLUG}.md"
ANC = "## Planos e decisões"


def ler(p):
    with open(p, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def escrever(p, t):
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(t)


nota = ler("/tmp/0510-nota.md")
bullet = ler("/tmp/0510-bullet.txt").strip()
dest = VAULT / REL
escrever(dest, nota)
print(f"nota gravada: {REL} ({len(nota)} chars)")

idx = VAULT / "index.md"
s = ler(idx)
if f"[[{SLUG}]]" in s:
    print("bullet ja' estava no index")
else:
    i = s.find(ANC)
    if i < 0:
        raise SystemExit("ABORTA: ancora nao achada no index.md")
    j = i + len(ANC)
    nl = "\r\n" if s[j:j + 2] == "\r\n" else "\n"
    s = s[:j] + nl + bullet + s[j:]
    escrever(idx, s)
    print("bullet inserido depois do cabecalho")

for cmd in (["git", "add", "-A"],
            ["git", "commit", "-m",
             "docs(vault): 0.51.0 — a banda e o \"ninguem acompanhando\" no HD (o batimento do trecho, a parada em 60 s, o parcial que sai e a banda medida)"],
            ["git", "push", "origin", "HEAD:master"]):
    r = subprocess.run(cmd, cwd=str(VAULT), capture_output=True, text=True)
    print(cmd[0], cmd[1], "->", r.returncode, (r.stdout or r.stderr or "").strip()[:300])

print("== prova no REMOTO ==")
for cmd in (["git", "cat-file", "-s", f"origin/master:{REL}"],
            ["git", "grep", "-c", SLUG, "origin/master", "--", "index.md"],
            ["git", "log", "-1", "--format=%h %s", "origin/master"]):
    r = subprocess.run(cmd, cwd=str(VAULT), capture_output=True, text=True)
    print("  ", " ".join(cmd[1:4]), "->", (r.stdout or r.stderr or "").strip()[:200])
