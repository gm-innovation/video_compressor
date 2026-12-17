"""067 — Rotas da trilha de auditoria (Fase 4: Auto-reparo)

T026: POST /api/trilha/reparar     — Repara a chain local
T027: GET  /api/trilha/sincronizar — Bordo baixa trilha de terra
T028: GET  /api/trilha/fragmento   — Devolve entradas a partir de um hash

Uso:
    from rotas import encaminhar
    # No Handler:
    if encaminhar(self, db_path='/path/to/db.db'):
        return
"""

import json
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

from trilha import (
    fragmento_apos,
    obter,
    reparar,
    ultimo_hash,
    validar_integridade,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _corpo(handler) -> dict:
    n = int(handler.headers.get("Content-Length") or 0)
    if not n:
        return {}
    try:
        return json.loads(handler.rfile.read(n) or b"{}")
    except json.JSONDecodeError:
        return {}


def _json(handler, status: int, dados: dict, headers_extra: Optional[dict] = None):
    body = json.dumps(dados, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    if headers_extra:
        for k, v in headers_extra.items():
            handler.send_header(k, v)
    handler.end_headers()
    handler.wfile.write(body)


# ---------------------------------------------------------------------------
# T026 — POST /api/trilha/reparar
# ---------------------------------------------------------------------------

def rota_reparar(handler, db_path: str = ':memory:'):
    """POST /api/trilha/reparar

    Body (opcional): {"ate_hash": "abc..."}
    """
    corpo = _corpo(handler)
    ate_hash = corpo.get("ate_hash") if isinstance(corpo, dict) else None

    try:
        resultado = reparar(db_path=db_path, ate_hash=ate_hash)
        if resultado.get('reparado'):
            _json(handler, 200, resultado)
        else:
            _json(handler, 409, resultado)
    except ValueError as e:
        _json(handler, 400, {"erro": str(e)})
    except Exception as e:
        _json(handler, 500, {"erro": f"{type(e).__name__}: {e}"})


# ---------------------------------------------------------------------------
# T027 — GET /api/trilha/sincronizar
# ---------------------------------------------------------------------------

def rota_sincronizar(handler, db_path_terra: str = ':memory:',
                     db_path_bordo: Optional[str] = None):
    """GET /api/trilha/sincronizar?ultimo_hash=<hash>&limite=1000

    Bordo baixa a trilha de terra desde o ultimo hash que conhece.
    """
    qs = parse_qs(urlparse(handler.path).query)
    ultimo = (qs.get("ultimo_hash") or [None])[0]
    if not ultimo:
        return _json(handler, 400, {"erro": "parametro 'ultimo_hash' obrigatorio"})

    try:
        limite = int((qs.get("limite") or ["1000"])[0])
    except (ValueError, TypeError):
        limite = 1000

    try:
        fragmentos = fragmento_apos(ultimo, db_path=db_path_terra, limite=limite + 1)
        ha_mais = len(fragmentos) > limite
        fragmentos = fragmentos[:limite]

        _json(handler, 200, {
            "ultimo_hash_bordo": ultimo,
            "ultimo_hash_terra": ultimo_hash(db_path=db_path_terra),
            "fragmentos": fragmentos,
            "total": len(fragmentos),
            "ha_mais": ha_mais,
        })
    except Exception as e:
        _json(handler, 500, {"erro": f"{type(e).__name__}: {e}"})


# ---------------------------------------------------------------------------
# T028 — GET /api/trilha/fragmento
# ---------------------------------------------------------------------------

def rota_fragmento(handler, db_path: str = ':memory:'):
    """GET /api/trilha/fragmento?depois_de=<hash>&limite=1000"""
    qs = parse_qs(urlparse(handler.path).query)
    depois_de = (qs.get("depois_de") or [None])[0]
    if not depois_de:
        return _json(handler, 400, {"erro": "parametro 'depois_de' obrigatorio"})

    try:
        limite = int((qs.get("limite") or ["1000"])[0])
    except (ValueError, TypeError):
        limite = 1000

    try:
        fragmentos = fragmento_apos(depois_de, db_path=db_path, limite=limite + 1)
        ha_mais = len(fragmentos) > limite
        fragmentos = fragmentos[:limite]

        if not fragmentos and ultimo_hash(db_path=db_path) == 'GENESIS':
            return _json(handler, 404, {"erro": "trilha vazia"})

        _json(handler, 200, {
            "depois_de": depois_de,
            "fragmentos": fragmentos,
            "total": len(fragmentos),
            "ha_mais": ha_mais,
        })
    except Exception as e:
        _json(handler, 500, {"erro": f"{type(e).__name__}: {e}"})


# ---------------------------------------------------------------------------
# Auxiliar — GET /api/trilha/integridade
# ---------------------------------------------------------------------------

def rota_integridade(handler, db_path: str = ':memory:'):
    """GET /api/trilha/integridade"""
    try:
        ok, falhas = validar_integridade(db_path=db_path)
        total = len(obter(db_path=db_path))
        _json(handler, 200, {
            "ok": ok,
            "ultimo_hash": ultimo_hash(db_path=db_path),
            "total": total,
            "quebras": falhas,
        })
    except Exception as e:
        _json(handler, 500, {"erro": f"{type(e).__name__}: {e}"})


# ---------------------------------------------------------------------------
# Roteamento
# ---------------------------------------------------------------------------

ROTAS_TRILHA: dict[str, dict[str, tuple]] = {
    'GET': {
        '/api/trilha/sincronizar': (rota_sincronizar, {}),
        '/api/trilha/fragmento': (rota_fragmento, {}),
        '/api/trilha/integridade': (rota_integridade, {}),
    },
    'POST': {
        '/api/trilha/reparar': (rota_reparar, {}),
    },
}


def encaminhar(handler, db_path: str = ':memory:',
               db_path_terra: Optional[str] = None,
               db_path_bordo: Optional[str] = None) -> bool:
    """Tenta encaminhar para as rotas de reparo.

    Returns:
        True se a rota foi reconhecida e processada.
    """
    rota = urlparse(handler.path).path
    method = handler.command

    rotas = ROTAS_TRILHA.get(method, {})
    if rota not in rotas:
        return False

    func, kwargs = rotas[rota]
    if func == rota_sincronizar:
        func(handler, db_path_terra=db_path_terra or db_path,
             db_path_bordo=db_path_bordo)
    else:
        func(handler, db_path=db_path)
    return True


# ---------------------------------------------------------------------------
# Servidor standalone
# ---------------------------------------------------------------------------

class HandlerTrilha(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        self.db_path = kw.pop('db_path', ':memory:')
        super().__init__(*a, **kw)

    def log_message(self, *a):
        pass

    def do_GET(self):
        if encaminhar(self, db_path=self.db_path):
            return
        self._json(404, {"erro": "rota nao encontrada"})

    def do_POST(self):
        if encaminhar(self, db_path=self.db_path):
            return
        self._json(404, {"erro": "rota nao encontrada"})

    def _json(self, status, dados):
        _json(self, status, dados)


def servir(db_path: str = ':memory:', porta: int = 8090):
    from functools import partial
    handler = partial(HandlerTrilha, db_path=db_path)
    server = ThreadingHTTPServer(('', porta), handler)
    print(f"Servidor trilha rodando em :{porta}, db={db_path}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nParando...")
        server.shutdown()


if __name__ == '__main__':
    db = sys.argv[1] if len(sys.argv) > 1 else ':memory:'
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8090
    servir(db_path=db, porta=port)
