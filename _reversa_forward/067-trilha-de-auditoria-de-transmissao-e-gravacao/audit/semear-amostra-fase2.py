"""067 — Fase 2: semeia uma trilha de amostra para a prova da visão /admin.

Cria `audit/amostra-fase2.db` com eventos realistas (transmissão, gravação,
ordem, saúde, admin) para abrir a página e conferir a visão consolidada.

Uso:  python audit/semear-amostra-fase2.py
"""

import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..'))

from trilha import registrar  # noqa: E402

DB = os.path.join(AQUI, 'amostra-fase2.db')

if os.path.exists(DB):
    os.unlink(DB)

EVENTOS = [
    ('transmissao.pedida',    'terra', 'ACME',            'BARCO-01', 'cam-1', 'cli@x.com', 'cliente pediu a camera 1'),
    ('transmissao.no_ar',     'bordo', 'ACME',            'BARCO-01', 'cam-1', '',          'subiu ao vivo'),
    ('gravacao.iniciada',     'bordo', 'ACME',            'BARCO-01', 'cam-1', '',          'gravador abriu o arquivo'),
    ('transmissao.batimento', 'bordo', 'ACME',            'BARCO-01', 'cam-1', '',          'batimento 30s'),
    ('gravacao.pronta',       'bordo', 'ACME',            'BARCO-01', 'cam-1', '',          '50 MB prontos'),
    ('transmissao.encerrada', 'terra', 'ACME',            'BARCO-01', 'cam-1', 'cli@x.com', 'cliente saiu'),
    ('ordem.pedido',          'terra', 'ACME',            'BARCO-02', 'cam-2', 'cli2@x.com', 'iniciar transmissao'),
    ('ordem.atendida',        'bordo', 'ACME',            'BARCO-02', 'cam-2', '',          'ordem atendida'),
    ('saude.atencao',         'bordo', 'ACME',            'BARCO-02', '',      '',          'disco em 85%'),
    ('desejo.ligar',          'terra', 'Transportes X',   'BARCO-03', 'cam-1', 'op@x.com',  'desejo de ligar camera'),
    ('admin.config',          'terra', 'Transportes X',   'BARCO-03', '',      'adm@x.com', 'bitrate alterado para 2000'),
    ('transmissao.erro',      'bordo', 'Transportes X',   'BARCO-03', 'cam-2', '',          'sem sinal no gateway'),
]

for tipo, origem, empresa, embarcacao, camera, usuario, motivo in EVENTOS:
    registrar(tipo, origem, empresa=empresa, embarcacao=embarcacao, camera=camera,
              usuario=usuario, motivo=motivo,
              detalhes='{"origem_teste": "amostra-fase2"}',
              db_path=DB)

from trilha import contar, validar_integridade, ultimo_hash  # noqa: E402

ok, falhas = validar_integridade(db_path=DB)
print(f"amostra: {contar(db_path=DB)} eventos em {DB}")
print(f"chain: ok={ok} falhas={len(falhas)} ultimo_hash={ultimo_hash(db_path=DB)[:12]}…")
