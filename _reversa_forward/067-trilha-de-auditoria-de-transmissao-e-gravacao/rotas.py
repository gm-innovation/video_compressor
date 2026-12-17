"""067 — Rotas da trilha de auditoria (visão /admin + auto-reparo)

Fase 2 — visão /admin:
  T004  GET  /api/trilha              — lista paginada com filtros
  T005  GET  /api/trilha/integridade  — estado da chain
  T010  GET  /api/trilha/csv          — exporta a consulta atual
        GET  /api/trilha/tipos        — tipos distintos (dropdown da página)
        GET  /admin/trilha            — serve admin.html
Fase 3 — alertas:
  T016  GET  /api/trilha/alertas      — alertas ativos (chain, lacunas, órfãos)
Fase 4 — auto-reparo:
  T026  POST /api/trilha/reparar      — repara a chain local
  T027  GET  /api/trilha/sincronizar  — bordo baixa a trilha de terra
  T028  GET  /api/trilha/fragmento    — entradas a partir de um hash

Uso (dentro do servidor do produto):
    from rotas import encaminhar
    if encaminhar(self, db_path=BANCO):
        return

Ou standalone:
    python rotas.py <db_path> <porta>
"""

import csv
import io
import json
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

from trilha import (
    contar,
    verificar_alertas,
    fragmento_apos,
    obter,
    reparar,
    tipos_distintos,
    ultimo_hash,
    validar_integridade,
)
from trilha import LACUNA_PADRAO_SEGUNDOS

AQUI = os.path.dirname(os.path.abspath(__file__))

# Banco padrão do servidor standalone (o produto passa BANCO em db_path=).
DEFAULT_DB_PATH = os.environ.get('TRILHA_DB_PATH') or os.path.join(AQUI, 'trilha.db')

PAGINA_PADRAO = 1
POR_PAGINA_PADRAO = 50
POR_PAGINA_MAX = 1000

# T006 — cor por categoria do tipo (a página usa item['cor'])
CORES = {
    'transmissao': '#3b82f6',   # azul
    'gravacao':    '#22c55e',   # verde
    'ordem':       '#eab308',   # amarelo
    'desejo':      '#a855f7',   # roxo
    'saude':       '#f97316',   # laranja
    'admin':       '#ef4444',   # vermelho
    'trilha':      '#0ea5e9',   # ciano (eventos de reparo/sincronização)
}
COR_PADRAO = '#6b7280'          # cinza

# Colunas do CSV — começa em 'id,tipo' (contrato da página e do teste do servidor)
COLUNAS_CSV = [
    'id', 'tipo', 'categoria', 'seq', 'criado_em', 'hora_local', 'desvio_utc',
    'empresa', 'embarcacao', 'camera', 'usuario', 'sessao', 'origem', 'motivo',
    'versao', 'detalhes', 'hash_anterior', 'hash',
]


# ---------------------------------------------------------------------------
# Helpers de apresentação (T006/T007/T008)
# ---------------------------------------------------------------------------

def _categoria(tipo: Optional[str]) -> str:
    """Categoria = parte antes do primeiro ponto ('transmissao.pedida' → 'transmissao')."""
    if not tipo:
        return ''
    return tipo.split('.', 1)[0]


def _cor_do_tipo(tipo: Optional[str]) -> str:
    """Cor associada à categoria do tipo de evento."""
    return CORES.get(_categoria(tipo), COR_PADRAO)


def _int(qs: dict, chave: str, padrao: int, minimo: int = 0,
         maximo: Optional[int] = None) -> int:
    try:
        valor = int((qs.get(chave) or [padrao])[0])
    except (TypeError, ValueError):
        return padrao
    if valor < minimo:
        return padrao
    if maximo is not None and valor > maximo:
        return maximo
    return valor


def _texto(qs: dict, chave: str) -> Optional[str]:
    valor = (qs.get(chave) or [None])[0]
    return valor.strip() if isinstance(valor, str) and valor.strip() else None


def _filtros_da_query(qs: dict) -> dict:
    """Lê os filtros da query string — os mesmos nomes que a página envia."""
    return {
        'tipo': _texto(qs, 'tipo'),
        'origem': _texto(qs, 'origem'),
        'embarcacao': _texto(qs, 'embarcacao'),
        'camera': _texto(qs, 'camera'),
        'desde': _texto(qs, 'desde'),
        'ate': _texto(qs, 'ate'),
    }


# ---------------------------------------------------------------------------
# T004 — GET /api/trilha (lista paginada com filtros)
# ---------------------------------------------------------------------------

def listar_trilha(db_path: str = DEFAULT_DB_PATH, tipo: Optional[str] = None,
                  embarcacao: Optional[str] = None, camera: Optional[str] = None,
                  desde: Optional[str] = None, ate: Optional[str] = None,
                  origem: Optional[str] = None,
                  pagina: int = PAGINA_PADRAO,
                  por_pagina: int = POR_PAGINA_PADRAO) -> dict[str, Any]:
    """Lista paginada, mais recente primeiro, com 'cor' e 'categoria' em cada item.

    'tipo' aceita curinga ('transmissao.%').
    """
    pagina = max(1, int(pagina or 1))
    por_pagina = max(1, int(por_pagina or POR_PAGINA_PADRAO))
    like = bool(tipo and '%' in tipo)

    total = contar(db_path=db_path, tipo=tipo, desde=desde, ate=ate, origem=origem,
                   embarcacao=embarcacao, camera=camera, tipo_like=like)

    dados = obter(db_path=db_path, tipo=tipo, desde=desde, ate=ate, origem=origem,
                  embarcacao=embarcacao, camera=camera,
                  limite=por_pagina, offset=(pagina - 1) * por_pagina,
                  desc=True, tipo_like=like)

    for linha in dados:
        linha['categoria'] = _categoria(linha.get('tipo'))
        linha['cor'] = _cor_do_tipo(linha.get('tipo'))

    total_paginas = max(1, -(-total // por_pagina))  # teto da divisão
    return {
        'total': total,
        'dados': dados,
        'pagina': pagina,
        'por_pagina': por_pagina,
        'total_paginas': total_paginas,
    }


# ---------------------------------------------------------------------------
# T005 — GET /api/trilha/integridade
# ---------------------------------------------------------------------------

def estado_integridade(db_path: str = DEFAULT_DB_PATH) -> dict[str, Any]:
    """Estado da chain: {ok, total, ultimo_hash, quebras}. Chain vazia é íntegra."""
    ok, falhas = validar_integridade(db_path=db_path)
    return {
        'ok': ok,
        'total': contar(db_path=db_path),
        'ultimo_hash': ultimo_hash(db_path=db_path),
        'quebras': falhas,
    }


# ---------------------------------------------------------------------------
# T010 — GET /api/trilha/csv
# ---------------------------------------------------------------------------

def exportar_csv(db_path: str = DEFAULT_DB_PATH, tipo: Optional[str] = None,
                 embarcacao: Optional[str] = None, camera: Optional[str] = None,
                 desde: Optional[str] = None, ate: Optional[str] = None,
                 origem: Optional[str] = None) -> str:
    """Exporta a consulta (mesmos filtros da listagem) em CSV com BOM (Excel)."""
    linhas = obter(db_path=db_path, tipo=tipo, desde=desde, ate=ate, origem=origem,
                   embarcacao=embarcacao, camera=camera,
                   limite=None, desc=True, tipo_like=bool(tipo and '%' in tipo))

    buf = io.StringIO()
    escritor = csv.DictWriter(buf, fieldnames=COLUNAS_CSV, extrasaction='ignore',
                              lineterminator='\n')
    escritor.writeheader()
    for linha in linhas:
        registro = {col: linha.get(col, '') for col in COLUNAS_CSV}
        registro['categoria'] = _categoria(linha.get('tipo'))
        escritor.writerow(registro)
    return '\ufeff' + buf.getvalue()


# ---------------------------------------------------------------------------
# /api/trilha/tipos — dropdown de tipo na página
# ---------------------------------------------------------------------------

def listar_tipos(db_path: str = DEFAULT_DB_PATH) -> dict[str, Any]:
    return {'tipos': tipos_distintos(db_path=db_path)}


# ---------------------------------------------------------------------------
# Helpers HTTP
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


def _csv_resposta(handler, conteudo: str, nome: str = 'trilha-auditoria.csv'):
    body = conteudo.encode('utf-8')  # o BOM ja faz parte de exportar_csv()
    handler.send_response(200)
    handler.send_header("Content-Type", "text/csv; charset=utf-8")
    handler.send_header("Content-Disposition", f'attachment; filename="{nome}"')
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


# ---------------------------------------------------------------------------
# T004/T005/T010 — rotas HTTP da visão
# ---------------------------------------------------------------------------

def rota_listar(handler, db_path: str = DEFAULT_DB_PATH):
    """GET /api/trilha?tipo=&origem=&embarcacao=&camera=&desde=&ate=&pagina=&por_pagina="""
    qs = parse_qs(urlparse(handler.path).query)
    filtros = _filtros_da_query(qs)
    pagina = _int(qs, 'pagina', PAGINA_PADRAO, minimo=1)
    por_pagina = _int(qs, 'por_pagina', POR_PAGINA_PADRAO, minimo=1, maximo=POR_PAGINA_MAX)
    try:
        _json(handler, 200, listar_trilha(db_path=db_path, pagina=pagina,
                                          por_pagina=por_pagina, **filtros))
    except Exception as e:
        _json(handler, 500, {"erro": f"{type(e).__name__}: {e}"})


def rota_tipos(handler, db_path: str = DEFAULT_DB_PATH):
    """GET /api/trilha/tipos"""
    try:
        _json(handler, 200, listar_tipos(db_path=db_path))
    except Exception as e:
        _json(handler, 500, {"erro": f"{type(e).__name__}: {e}"})


def rota_csv(handler, db_path: str = DEFAULT_DB_PATH):
    """GET /api/trilha/csv?... (mesmos filtros da listagem)"""
    qs = parse_qs(urlparse(handler.path).query)
    filtros = _filtros_da_query(qs)
    try:
        nome = 'trilha-auditoria-' + (filtros['tipo'] or 'todas') + '.csv'
        _csv_resposta(handler, exportar_csv(db_path=db_path, **filtros),
                      nome.replace('*', '').replace('%', ''))
    except Exception as e:
        _json(handler, 500, {"erro": f"{type(e).__name__}: {e}"})


# ---------------------------------------------------------------------------
# T016 — GET /api/trilha/alertas
# ---------------------------------------------------------------------------

def rota_alertas(handler, db_path: str = DEFAULT_DB_PATH):
    """GET /api/trilha/alertas?lacuna_segundos=900

    Devolve os alertas ativos: chain quebrada (erro), lacunas de tempo e
    eventos órfãos (aviso) — com a contagem por severidade.
    """
    qs = parse_qs(urlparse(handler.path).query)
    try:
        limite = int((qs.get('lacuna_segundos') or [LACUNA_PADRAO_SEGUNDOS])[0])
    except (ValueError, TypeError):
        limite = LACUNA_PADRAO_SEGUNDOS
    try:
        _json(handler, 200, verificar_alertas(db_path=db_path, limite_segundos=limite))
    except Exception as e:
        _json(handler, 500, {"erro": f"{type(e).__name__}: {e}"})



def rota_integridade(handler, db_path: str = DEFAULT_DB_PATH):
    """GET /api/trilha/integridade"""
    try:
        _json(handler, 200, estado_integridade(db_path=db_path))
    except Exception as e:
        _json(handler, 500, {"erro": f"{type(e).__name__}: {e}"})


# ---------------------------------------------------------------------------
# Roteamento
# ---------------------------------------------------------------------------

ROTAS_TRILHA: dict[str, dict[str, Any]] = {
    'GET': {
        '/api/trilha': (rota_listar, {}),
        '/api/trilha/tipos': (rota_tipos, {}),
        '/api/trilha/integridade': (rota_integridade, {}),
        '/api/trilha/alertas': (rota_alertas, {}),
        '/api/trilha/csv': (rota_csv, {}),
        '/api/trilha/sincronizar': (rota_sincronizar, {}),
        '/api/trilha/fragmento': (rota_fragmento, {}),
    },
    'POST': {
        '/api/trilha/reparar': (rota_reparar, {}),
    },
}

# Páginas servidas (T006 — a visão /admin)
PAGINAS = {
    '/admin/trilha': 'admin.html',
    '/admin/trilha.html': 'admin.html',
}


def _servir_pagina(handler, arquivo: str) -> bool:
    caminho = os.path.join(AQUI, arquivo)
    if not os.path.exists(caminho):
        _json(handler, 404, {"erro": f"pagina {arquivo} nao encontrada"})
        return True
    with open(caminho, 'rb') as fh:
        body = fh.read()
    handler.send_response(200)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)
    return True


def encaminhar(handler, db_path: str = DEFAULT_DB_PATH,
               db_path_terra: Optional[str] = None,
               db_path_bordo: Optional[str] = None) -> bool:
    """Tenta encaminhar para as rotas da trilha.

    O banco é SEMPRE o configurado no servidor: um `db_path` vindo da query
    string é ignorado de propósito (não se aponta o painel para arquivo
    arbitrário pelo cliente).

    Returns:
        True se a rota foi reconhecida e processada.
    """
    rota = urlparse(handler.path).path
    method = handler.command

    if method == 'GET' and rota in PAGINAS:
        return _servir_pagina(handler, PAGINAS[rota])

    rotas = ROTAS_TRILHA.get(method, {})
    if rota not in rotas:
        return False

    func, _kwargs = rotas[rota]
    if func is rota_sincronizar:
        func(handler, db_path_terra=db_path_terra or db_path,
             db_path_bordo=db_path_bordo)
    else:
        func(handler, db_path=db_path)
    return True


# ---------------------------------------------------------------------------
# Servidor standalone
# ---------------------------------------------------------------------------

class TrilhaHandler(SimpleHTTPRequestHandler):
    """Handler da trilha: rotas /api/trilha* + página /admin/trilha."""

    db_path = DEFAULT_DB_PATH
    db_path_terra: Optional[str] = None

    def __init__(self, *a, **kw):
        kw.pop('db_path', None)  # caminho fixado na configuração do servidor
        super().__init__(*a, **kw)

    def log_message(self, *a):
        pass

    def do_GET(self):
        if encaminhar(self, db_path=self.db_path, db_path_terra=self.db_path_terra):
            return
        _json(self, 404, {"erro": "rota nao encontrada"})

    def do_POST(self):
        if encaminhar(self, db_path=self.db_path, db_path_terra=self.db_path_terra):
            return
        _json(self, 404, {"erro": "rota nao encontrada"})


def servir(db_path: str = DEFAULT_DB_PATH, porta: int = 8090):
    from functools import partial

    class _Handler(TrilhaHandler):
        pass

    _Handler.db_path = db_path
    handler = partial(_Handler)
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
