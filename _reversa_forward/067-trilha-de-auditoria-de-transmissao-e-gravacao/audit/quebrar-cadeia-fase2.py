"""067 — Fase 2: gera uma amostra com a cadeia QUEBRADA para provar o alerta (T008).

Copia audit/amostra-fase2.db → audit/amostra-fase2-quebrada.db, remove o gatilho
de DELETE (o desenho impede deleção legítima), apaga um evento do MEIO da cadeia e
recria o gatilho. A verificação de integridade deve acusar a quebra.

Uso:  python audit/quebrar-cadeia-fase2.py
"""

import os
import shutil
import sqlite3

AQUI = os.path.dirname(os.path.abspath(__file__))
ORIGEM = os.path.join(AQUI, 'amostra-fase2.db')
DESTINO = os.path.join(AQUI, 'amostra-fase2-quebrada.db')

if not os.path.exists(ORIGEM):
    raise SystemExit(f'amostra nao encontrada: {ORIGEM} (rode semear-amostra-fase2.py antes)')

shutil.copyfile(ORIGEM, DESTINO)
for extra in ('-wal', '-shm'):
    if os.path.exists(ORIGEM + extra):
        shutil.copyfile(ORIGEM + extra, DESTINO + extra)

con = sqlite3.connect(DESTINO)
try:
    total_antes, = con.execute('SELECT COUNT(*) FROM eventos_auditoria').fetchone()
    meio, = con.execute(
        'SELECT id FROM eventos_auditoria ORDER BY seq LIMIT 1 OFFSET 5').fetchone()
    con.execute('DROP TRIGGER IF EXISTS trg_eventos_auditoria_no_delete')
    con.execute('DELETE FROM eventos_auditoria WHERE id = ?', (meio,))
    con.execute("""CREATE TRIGGER trg_eventos_auditoria_no_delete
                   BEFORE DELETE ON eventos_auditoria
                   BEGIN SELECT RAISE(ABORT, 'eventos_auditoria e append-only'); END""")
    con.commit()
    total_depois, = con.execute('SELECT COUNT(*) FROM eventos_auditoria').fetchone()
    print(f'base quebrada: {DESTINO}')
    print(f'  evento removido do meio: {meio}')
    print(f'  linhas: {total_antes} -> {total_depois}')
    # confere que o gatilho voltou a bloquear delecao (com outro evento, ainda existente)
    outro, = con.execute('SELECT id FROM eventos_auditoria ORDER BY seq LIMIT 1 OFFSET 3').fetchone()
    try:
        con.execute('DELETE FROM eventos_auditoria WHERE id = ?', (outro,))
        con.rollback()
        print('  ATENCAO: o gatilho NAO bloqueou a delecao')
    except sqlite3.IntegrityError as e:
        con.rollback()
        print(f'  gatilho de DELETE reativado e bloqueando: {e}')
finally:
    con.close()
