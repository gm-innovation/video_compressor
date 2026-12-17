#!/usr/bin/env python3
"""Regressao: verifica que os 4 cenarios da Fase 1 (T003) continuam passando."""

import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, str(Path(__file__).resolve().parent))
from trilha import registrar, validar_integridade, ultimo_hash


def test_corrente_fecha():
    """(a) 3 inserts -> corrente fecha."""
    tmp = tempfile.mktemp(suffix='.db')
    try:
        e1 = registrar('transmissao.pedida', 'terra',
                       empresa='ACME', embarcacao='BARCO-01',
                       camera='CAM-01', detalhes='{"c":"1"}', db_path=tmp)
        e2 = registrar('transmissao.no_ar', 'bordo',
                       empresa='ACME', embarcacao='BARCO-01',
                       camera='CAM-01', detalhes='{"c":"1"}', db_path=tmp)
        e3 = registrar('transmissao.encerrada', 'terra',
                       empresa='ACME', embarcacao='BARCO-01',
                       camera='CAM-01', detalhes='{"c":"1"}', db_path=tmp)

        assert e2['hash_anterior'] == e1['hash'], "e2 anterior != e1 hash"
        assert e3['hash_anterior'] == e2['hash'], "e3 anterior != e2 hash"
        assert e1['hash_anterior'] == 'GENESIS', "e1 anterior != GENESIS"

        ok, falhas = validar_integridade(db_path=tmp)
        assert ok, f"Chain quebrada: {falhas}"
        assert len(falhas) == 0

        assert ultimo_hash(db_path=tmp) == e3['hash'], "ultimo_hash != e3"
    finally:
        os.unlink(tmp)
    print("  (a) Corrente fecha: OK")


def test_adulteracao_detectada():
    """(b) Adulterar detalhes -> detectado."""
    tmp = tempfile.mktemp(suffix='.db')
    try:
        e1 = registrar('transmissao.pedida', 'terra',
                       empresa='ACME', embarcacao='BARCO-01',
                       camera='CAM-01', detalhes='{"c":"1"}', db_path=tmp)
        registrar('transmissao.no_ar', 'bordo',
                  empresa='ACME', embarcacao='BARCO-01',
                  camera='CAM-01', detalhes='{"c":"1"}', db_path=tmp)

        ok, _ = validar_integridade(db_path=tmp)
        assert ok

        conn = sqlite3.connect(tmp)
        conn.executescript("DROP TRIGGER IF EXISTS trg_eventos_auditoria_no_update")
        conn.execute("UPDATE eventos_auditoria SET detalhes='ADULTERADO' WHERE id=?", (e1['id'],))
        conn.commit()
        conn.close()

        ok, falhas = validar_integridade(db_path=tmp)
        assert not ok, "Deveria detectar adulteracao"
        assert len(falhas) >= 1
        assert falhas[0]['linha'] == e1['id'], "Falha na linha errada"
    finally:
        os.unlink(tmp)
    print("  (b) Adulteracao detectada: OK")


def test_insercao_paralela():
    """(c) 5 threads x 10 inserts -> corrente integra."""
    tmp = tempfile.mktemp(suffix='.db')
    try:
        def inserir(tid):
            r = []
            for i in range(10):
                r.append(registrar('test.p', 'terra',
                                   empresa='ACME', embarcacao='BARCO-01',
                                   camera=f'CAM-{tid}',
                                   detalhes=json.dumps({'t': tid, 'i': i}),
                                   db_path=tmp))
            return r

        with ThreadPoolExecutor(5) as ex:
            fs = [ex.submit(inserir, t) for t in range(5)]
            todos = []
            for f in as_completed(fs):
                todos.extend(f.result())

        assert len(todos) == 50, f"Esperado 50, got {len(todos)}"

        ok, falhas = validar_integridade(db_path=tmp)
        assert ok, f"Chain quebrada: {falhas}"

        hashes = [e['hash'] for e in todos]
        assert len(hashes) == len(set(hashes)), "Hashes duplicados"
    finally:
        os.unlink(tmp)
    print("  (c) Insercao paralela: OK")


def test_update_delete_bloqueados():
    """(d) UPDATE/DELETE -> IntegrityError."""
    tmp = tempfile.mktemp(suffix='.db')
    try:
        registrar('test', 'terra',
                  empresa='ACME', embarcacao='BARCO-01',
                  camera='CAM-01', db_path=tmp)

        conn = sqlite3.connect(tmp)
        try:
            conn.execute("UPDATE eventos_auditoria SET detalhes='x' WHERE 1=1")
            assert False, "UPDATE deveria falhar"
        except sqlite3.IntegrityError:
            pass
        conn.close()

        conn = sqlite3.connect(tmp)
        try:
            conn.execute("DELETE FROM eventos_auditoria WHERE 1=1")
            assert False, "DELETE deveria falhar"
        except sqlite3.IntegrityError:
            pass
        conn.close()
    finally:
        os.unlink(tmp)
    print("  (d) UPDATE/DELETE bloqueados: OK")


if __name__ == '__main__':
    print("Regressao Fase 1 (T003):")
    test_corrente_fecha()
    test_adulteracao_detectada()
    test_insercao_paralela()
    test_update_delete_bloqueados()
    print("\nRegressao: todos os 4 cenarios passam!")
