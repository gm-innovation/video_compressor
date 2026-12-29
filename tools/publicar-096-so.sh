#!/usr/bin/env bash
# Publica SO' a 0.96.0 (D15 — o token de ingestao segue a EMBARCACAO).
# A credencial de ESCRITA da release e' a do GIT (o `gho_` do GCM), lida do `git credential fill`:
# nada de segredo na linha de comando e nada impresso. Ordem: commit no main PRIMEIRO, release DEPOIS.
cd "C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video" || exit 1
export GITHUB_TOKEN_FOR_RELEASES
GITHUB_TOKEN_FOR_RELEASES=$(printf 'protocol=https\nhost=github.com\n\n' | git credential fill | sed -n 's/^password=//p')
[ -n "$GITHUB_TOKEN_FOR_RELEASES" ] || { echo "sem credencial do git (GCM)"; exit 2; }
python tools/publicar-096-so.py
echo "PUBLICACAO_096_rc=$?"
