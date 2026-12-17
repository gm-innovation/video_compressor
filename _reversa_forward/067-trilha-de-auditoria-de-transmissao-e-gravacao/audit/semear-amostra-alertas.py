"""067 — Fase 3: gera a amostra de ALERTAS para a prova no navegador.

Monta uma trilha com:
  * uma sessão completa (transmissão + ordem)  → não alarma
  * uma sessão só com transmissão              → 1 órfão
  * uma sessão só com ordem                    → 1 órfão
  * um buraco de 40 min no meio da cadeia      → 1 lacuna
Resultado esperado: 3 alertas, todos AVISO, 0 erro, cadeia íntegra.

Uso:  python audit/semear-amostra-alertas.py
"""

import os
import sys
from datetime import datetime, timedelta, timezone

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ)

from trilha import _conectar, validar_integridade, verificar_alertas  # noqa: E402
from audit.cadeia_datas import inserir_com_data  # noqa: E402

DESTINO = os.path.join(AQUI, 'amostra-alertas.db')
T0 = datetime(2026, 12, 17, 9, 0, 0, tzinfo=timezone.utc)


def main() -> None:
    for extra in ('', '-wal', '-shm'):
        try:
            os.unlink(DESTINO + extra)
        except OSError:
            pass

    con = _conectar(DESTINO)
    try:
        # S-1: sessão completa — transmissão e ordem juntas
        inserir_com_data(con, 'transmissao.pedida', 'terra', T0, sessao='S-1')
        inserir_com_data(con, 'transmissao.no_ar', 'bordo', T0 + timedelta(seconds=4), sessao='S-1')
        inserir_com_data(con, 'ordem.pedido', 'terra', T0 + timedelta(seconds=6), sessao='S-1')
        inserir_com_data(con, 'ordem.atendida', 'bordo', T0 + timedelta(seconds=9), sessao='S-1')

        # S-2: só transmissão (sem a ordem correspondente) → órfão
        inserir_com_data(con, 'transmissao.pedida', 'terra', T0 + timedelta(minutes=10), sessao='S-2')
        inserir_com_data(con, 'transmissao.encerrada', 'terra', T0 + timedelta(minutes=12), sessao='S-2')

        # S-3: só ordem (sem transmissão) → órfão
        inserir_com_data(con, 'ordem.pedido', 'terra', T0 + timedelta(minutes=20), sessao='S-3')

        # buraco de 40 min (> 900s) → lacuna
        inserir_com_data(con, 'transmissao.no_ar', 'bordo', T0 + timedelta(minutes=60), sessao='S-1')

        # atividade de sistema: não pode virar alerta
        inserir_com_data(con, 'trilha.sincronizada', 'terra', T0 + timedelta(minutes=61))
        con.commit()
    finally:
        con.close()

    integra, falhas = validar_integridade(db_path=DESTINO)
    estado = verificar_alertas(db_path=DESTINO)

    print(f'amostra de alertas: {DESTINO}')
    print(f'  cadeia integra: {integra}  (quebras: {len(falhas)})')
    print(f'  alertas: {estado["total"]}  por severidade: {estado["por_severidade"]}')
    for alerta in estado['alertas']:
        print(f'    - [{alerta["severidade"]}] {alerta["id"]} :: {alerta["titulo"]} — {alerta["detalhe"]}')


if __name__ == '__main__':
    main()
