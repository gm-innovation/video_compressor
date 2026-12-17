"""067 — Fase 2: prova do furo de integridade (elo da cadeia) e do conserto.

O `validar_integridade()` original recalculava o hash de cada linha a partir dos
seus próprios campos — inclusive o `hash_anterior` GRAVADO. Assim, o hash de cada
linha continuava "conferindo" mesmo depois de um evento do MEIO ser apagado: a
cadeia não era de fato verificada como corrente.

Este probe compara as duas leituras na mesma base:
  - amostra íntegra       → antigo ok / novo ok
  - amostra com um evento do meio apagado → antigo ok (NÃO detecta) / novo QUEBRADA

Uso:  python audit/probe-integridade-elo-fase2.py
"""

import hashlib
import json
import os
import sqlite3
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
PACOTE = os.path.dirname(AQUI)
sys.path.insert(0, PACOTE)

import trilha  # noqa: E402

INTEGRA = os.path.join(AQUI, 'amostra-fase2.db')
QUEBRADA = os.path.join(AQUI, 'amostra-fase2-quebrada.db')

CAMPOS_HASH = ('tipo', 'seq', 'criado_em', 'hora_local', 'desvio_utc',
               'empresa', 'embarcacao', 'camera', 'usuario', 'sessao',
               'origem', 'motivo', 'versao', 'detalhes', 'hash_anterior')


def conferencia_antiga(db_path: str) -> tuple[bool, int]:
    """Como era antes: só recalcula o hash de cada linha, sem olhar o elo."""
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    linhas = con.execute(
        f"SELECT {', '.join(CAMPOS_HASH)}, hash FROM eventos_auditoria "
        "ORDER BY rowid ASC").fetchall()
    con.close()
    quebradas = 0
    for row in linhas:
        dados = {campo: row[campo] for campo in CAMPOS_HASH}
        serializado = json.dumps(dados, sort_keys=True, ensure_ascii=False)
        if hashlib.sha256(serializado.encode('utf-8')).hexdigest() != row['hash']:
            quebradas += 1
    return (quebradas == 0, quebradas)


def main():
    if not os.path.exists(QUEBRADA):
        raise SystemExit('rode audit/quebrar-cadeia-fase2.py antes')
    falhas = []

    for nome, caminho, esperado_ok in (('íntegra', INTEGRA, True),
                                       ('com evento do meio apagado', QUEBRADA, False)):
        antigo_ok, antigo_n = conferencia_antiga(caminho)
        novo_ok, novo_falhas = trilha.validar_integridade(db_path=caminho)
        print(f"base {nome}:")
        print(f"  leitura antiga (só recalcula o hash): ok={antigo_ok} · {antigo_n} hash(es) divergente(s)")
        print(f"  leitura nova   (verifica o elo)     : ok={novo_ok} · {len(novo_falhas)} quebra(s) "
              f"{'→ ' + json.dumps(novo_falhas[0], ensure_ascii=False)[:160] if novo_falhas else ''}")
        if novo_ok != esperado_ok:
            falhas.append(f"leitura nova deveria dar ok={esperado_ok} em {nome}")
        if esperado_ok and antigo_ok is not True:
            falhas.append(f"leitura antiga deveria estar ok na base {nome}")
        if not esperado_ok and antigo_ok is True:
            print("  → o furo existia (leitura antiga dizia ok) e o conserto fecha: "
                  "evento apagado do meio agora é detectado")

    # a emenda de sincronização não pode ser confundida com quebra
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        db_terra = os.path.join(tmp, 'terra.db')
        db_bordo = os.path.join(tmp, 'bordo.db')
        for i in range(4):
            trilha.registrar(f'teste.sync.{i}', 'terra',
                             detalhes=json.dumps({'i': i}), db_path=db_terra)
        fragmentos = trilha.obter(db_path=db_terra, limite=2)
        r1 = trilha.sincronizar('GENESIS', fragmentos, db_path=db_bordo)
        resto = trilha.fragmento_apos(fragmentos[-1]['hash'], db_path=db_terra)
        r2 = trilha.sincronizar(fragmentos[-1]['hash'], resto, db_path=db_bordo)
        ok, fs = trilha.validar_integridade(db_path=db_bordo)
        print("duas sincronizações seguidas (emenda):")
        print(f"  sincronizado: {r1['sincronizado']}/{r2['sincronizado']} · "
              f"inseridos: {r1['total_inserido']}+{r2['total_inserido']} · "
              f"cadeia ok={ok} ({len(fs)} falha(s)) · "
              f"últimos hashes iguais: {trilha.ultimo_hash(db_bordo) == trilha.ultimo_hash(db_terra)}")
        if not (r1['sincronizado'] and r2['sincronizado'] and ok):
            falhas.append(f"emenda de sincronização tratada como quebra: {fs}")
        if trilha.ultimo_hash(db_bordo) != trilha.ultimo_hash(db_terra):
            falhas.append("último hash do bordo difere do terra após sincronizar")

    print(f"\nRESULTADO: {len(falhas)} falha(s)" + (f" -> {falhas}" if falhas else " — TODAS VERDES"))
    return 1 if falhas else 0


if __name__ == '__main__':
    sys.exit(main())
