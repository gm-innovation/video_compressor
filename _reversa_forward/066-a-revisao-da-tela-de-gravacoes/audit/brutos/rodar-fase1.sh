#!/usr/bin/env bash
# 066 Fase 1 (T001): a suite da TELA DE GRAVACOES do cliente — o mapa verde/vermelho por prova.
# As provas sao auto-contidas (cada uma sobe o proprio ground/api.py com banco e HD proprios):
# nao encostam na VPS de producao. Sequenciais de proposito (disputam porta 8892/8765).
cd "C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video" || exit 1
mkdir -p scratch/066
: > scratch/066/fase1-resultado.txt

ARQ=$(ls tests/e2e-*.py tests/test-*.py 2>/dev/null | grep -E "(gravaco|fita|agulha|trecho|player|baixar|hd-do|hd-que|reproducao|tela-cheia|pagina-unica|camera-na|qualidade-na-fita|intervalo|dez-segundos|fuso|selecao-de-qualidade|nome-da-camera|ate)" | sort -u)

total=0; verdes=0; vermelhos=0
for f in $ARQ; do
  [ -f "$f" ] || continue
  total=$((total+1))
  ini=$(date +%s)
  out=$(timeout 300 python "$f" 2>&1); rc=$?
  fim=$(date +%s)
  if [ $rc -eq 0 ]; then
    verdes=$((verdes+1))
    echo "VERDE   $((fim-ini))s $(basename $f)" >> scratch/066/fase1-resultado.txt
  else
    vermelhos=$((vermelhos+1))
    echo "VERMELHO rc=$rc $((fim-ini))s $(basename $f) :: $(printf '%s' "$out" | tail -1 | cut -c1-130)" >> scratch/066/fase1-resultado.txt
  fi
done

{
  echo "=== 066 Fase 1 — a suite da tela de Gravacoes ==="
  echo "TOTAL=$total VERDES=$verdes VERMELHOS=$vermelhos  ($(date '+%d/%m/%Y %H:%M:%S'))"
  echo "--- prova por prova ---"
  cat scratch/066/fase1-resultado.txt
} | tee scratch/066/fase1-resumo.txt
