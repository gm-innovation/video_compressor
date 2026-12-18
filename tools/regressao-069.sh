#!/usr/bin/env bash
# T018 da 069 — a suite da area ANTES x DEPOIS, comparando POR NOME contra o baseline.
#
# Por que existe: "14 falhas" nao diz nada. O baseline da area tem vermelho pre-existente
# (`test_scripts_do_projeto`, 13 nomes, registrado em %TEMP%\rodar-suites.log), e sem comparar
# nome a nome nao da' para saber se o vermelho de agora e' o de sempre ou um defeito novo.
#
# Uso:
#   bash tools/regressao-069.sh                 # roda e compara com o baseline (se existir)
#   bash tools/regressao-069.sh --baseline      # grava a saida de agora como baseline
#
# Saida:
#   _reversa_forward/069-quem-ve-o-trecho-do-hd/audit/T018-depois.txt     (a rodada de agora, por nome)
#   _reversa_forward/069-quem-ve-o-trecho-do-hd/audit/T018-baseline.txt   (o antes)
#   _reversa_forward/069-quem-ve-o-trecho-do-hd/audit/T018-cross-check.md (o antes x depois)
set -u

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
AUDIT="$RAIZ/_reversa_forward/069-quem-ve-o-trecho-do-hd/audit"
DEPOIS="$AUDIT/T018-depois.txt"
BASELINE="$AUDIT/T018-baseline.txt"
CROSS="$AUDIT/T018-cross-check.md"
RODAR="$TEMP/rodar-suites.log"
[ -n "${TEMP:-}" ] || RODAR="/tmp/rodar-suites.log"

mkdir -p "$AUDIT"
cd "$RAIZ" || exit 2

echo "== rodando a suite (tools/rodar-suites.py) — o log completo vai para $RODAR"
# A suite inteira nao cabe numa sessao (medido 18/12/2026: 11+ min sem terminar). O nome
# unittest real e' 'TestesDoSistema.test_scripts_do_projeto' (tests/suite.py), e esse teste
# roda TODOS os tests/test-*.py num so' metodo — logo '-k scripts_do_projeto' e' a unica
# forma de rodar "a area" pelo runner. O log antigo e' apagado antes: lido stale, ele
# contamina o depois com nomes de outra rodada (aconteceu em 18/12/2026).
FILTRO="${*:-}"
PEDE_BASELINE=nao
case "$FILTRO" in *--baseline*) FILTRO="${FILTRO/--baseline/}"; PEDE_BASELINE=sim;; esac
FILTRO="$(printf '%s' "$FILTRO" | xargs)"
rm -f "$RODAR"
if [ -n "$FILTRO" ]; then
  echo "== filtro por nome: '$FILTRO'"
  python -u -m unittest discover -s tests -p 'suite.py' -t . -k "$FILTRO" >"$RODAR" 2>&1
else
  python -u tools/rodar-suites.py >"$RODAR" 2>&1
fi
CODIGO=$?
echo "== a suite saiu com codigo $CODIGO"
# codigo 5 = 'nenhum teste rodou': o filtro nao casou. Sem isso o depois sairia vazio e a
# comparacao diria "sumiram todos" — mentira de ferramenta, nao resultado.
if [ "$CODIGO" = "5" ]; then
  echo "== ABORTADO: o filtro '$FILTRO' nao casou nenhum teste (codigo 5). Confira o nome no runner."
  exit 2
fi

# O MESMO padrao do runner (`_RE_FALHA` em tools/rodar-suites.py): 'FAIL: nome' / 'ERROR: nome'.
grep -E "^(FAIL|ERROR):" "$RODAR" 2>/dev/null | sed -E 's/^(FAIL|ERROR):[[:space:]]+//' | sort -u > "$DEPOIS"
N_DEPOIS=$(wc -l < "$DEPOIS" | tr -d ' ')
echo "== falhas de agora, por nome: $N_DEPOIS"

if [ "$PEDE_BASELINE" = "sim" ]; then
  cp "$DEPOIS" "$BASELINE"
  echo "== baseline gravado em $BASELINE ($N_DEPOIS nomes)"
  exit 0
fi

if [ ! -f "$BASELINE" ]; then
  echo "== SEM BASELINE ($BASELINE) — gravando o de agora; rode de novo depois para comparar"
  cp "$DEPOIS" "$BASELINE"
  exit 0
fi

NOVAS=$(comm -13 "$BASELINE" "$DEPOIS" | sed '/^$/d')
SUMIRAM=$(comm -23 "$BASELINE" "$DEPOIS" | sed '/^$/d')
N_NOVAS=$(printf '%s' "$NOVAS" | grep -c . || true)
N_SUMIRAM=$(printf '%s' "$SUMIRAM" | grep -c . || true)

{
  echo "# T018 da 069 — a suite da area ANTES x DEPOIS, por nome"
  echo
  echo "- baseline: \`T018-baseline.txt\` ($(wc -l < "$BASELINE" | tr -d ' ') nomes)"
  echo "- agora: \`T018-depois.txt\` ($N_DEPOIS nomes)"
  echo "- **novas: $N_NOVAS** | sumiram: $N_SUMIRAM"
  echo
  echo "## Novas (o que a mudanca trouxe)"
  [ -n "$NOVAS" ] && printf '%s\n' "$NOVAS" | sed 's/^/- /' || echo "- (nenhuma)"
  echo
  echo "## Sumiram (o que a mudanca consertou)"
  [ -n "$SUMIRAM" ] && printf '%s\n' "$SUMIRAM" | sed 's/^/- /' || echo "- (nenhuma)"
  echo
  echo "log completo da rodada: \`$RODAR\`"
} > "$CROSS"

echo "== cross-check: $CROSS"
if [ "$N_NOVAS" -gt 0 ]; then
  echo "== FALHOU: $N_NOVAS falha(s) NOVA(S):"
  printf '%s\n' "$NOVAS" | sed 's/^/   /'
  exit 1
fi
echo "== OK: nenhuma falha nova (o vermelho de agora e' o do baseline)"
