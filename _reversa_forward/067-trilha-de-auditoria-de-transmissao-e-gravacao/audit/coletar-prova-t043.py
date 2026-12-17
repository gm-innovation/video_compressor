"""067 / T043 — COLETOR DA PROVA DE ACEITE NO BORDO (roda na maquina do bordo ou no terra).

Nao mede nada por conta propria: le a trilha pela API REAL (`/api/trilha*`) e escreve o retrato da
sessao de aceite no arquivo de evidencia. O dono roda ANTES da sessao (`--rotulo antes`) e DEPOIS
(`--rotulo depois`), com as operacoes de verdade feitas no meio.

Uso (no PC de captura, com a API local no ar):
    python coletar-prova-t043.py --url http://127.0.0.1:8765 --rotulo antes
    ...  (sessao: pedir transmissao, ver no ar, gravar, encerrar)
    python coletar-prova-t043.py --url http://127.0.0.1:8765 --rotulo depois

Saida: `audit/T043-aceite-no-bordo-AAAAMMDD.txt` (acrescenta os dois retratos no mesmo arquivo).
Codigo de saida 0 = cadeia integra; 1 = a cadeia esta' quebrada ou a API nao respondeu (fica visivel).
"""

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request


def pedir(base, rota, timeout=20):
    try:
        with urllib.request.urlopen(base.rstrip('/') + rota, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode() or '{}')
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode() or '{}')
        except json.JSONDecodeError:
            return e.code, {}
    except Exception as e:  # noqa: BLE001
        return 0, {'erro': f'{type(e).__name__}: {e}'}


def retrato(base, rotulo):
    linhas = []
    agora = dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    linhas.append(f'===== retrato "{rotulo}" em {agora} =====')

    cod, integ = pedir(base, '/api/trilha/integridade')
    if cod != 200:
        linhas.append(f'!! /api/trilha/integridade respondeu {cod}: {integ}')
        return linhas, False
    ok = integ.get('ok')
    linhas.append(f'cadeia integra: {ok}   eventos: {integ.get("total")}   '
                  f'ultimo hash: {str(integ.get("ultimo_hash"))[:16]}')
    if not ok:
        for q in (integ.get('quebras') or [])[:5]:
            linhas.append(f'   QUEBRA: {q.get("motivo")} na entrada {str(q.get("linha"))[:12]}')

    cod, al = pedir(base, '/api/trilha/alertas')
    sev = (al or {}).get('por_severidade') or {}
    linhas.append(f'alertas ativos: {(al or {}).get("total")}   '
                  f'(erro {sev.get("erro", 0)} / aviso {sev.get("aviso", 0)} / info {sev.get("info", 0)})')
    for a in ((al or {}).get('alertas') or [])[:10]:
        linhas.append(f'   [{a.get("severidade")}] {a.get("titulo")} — {str(a.get("detalhe"))[:90]}')

    cod, tr = pedir(base, '/api/trilha?limite=500')
    eventos = (tr or {}).get('eventos') or []
    contagem = {}
    for e in eventos:
        contagem[e.get('tipo')] = contagem.get(e.get('tipo'), 0) + 1
    linhas.append(f'eventos lidos pela API: {len(eventos)}')
    for tipo in sorted(contagem):
        linhas.append(f'   {contagem[tipo]:>4}  {tipo}')
    linhas.append('ultimos 8 eventos (mais novo primeiro):')
    for e in eventos[:8]:
        linhas.append(f'   {e.get("criado_em")}  {e.get("tipo"):<22} {e.get("embarcacao")} / '
                      f'{e.get("camera")}  origem={e.get("origem")}')
    esperados = {'transmissao.pedida', 'transmissao.no_ar', 'transmissao.encerrada',
                 'gravacao.iniciada', 'gravacao.pronta', 'ordem.pedido', 'ordem.atendida'}
    faltando = sorted(esperados - set(contagem))
    linhas.append(f'familias esperadas ainda sem evento: {faltando or "nenhuma"}')
    linhas.append('')
    return linhas, bool(ok)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', default='http://127.0.0.1:8765', help='API do bordo (loopback)')
    ap.add_argument('--rotulo', default='antes', help='antes | depois | o-que-o-dono-quiser')
    ap.add_argument('--saida', default='')
    args = ap.parse_args()

    pasta = os.path.dirname(os.path.abspath(__file__))
    saida = args.saida or os.path.join(
        pasta, f'T043-aceite-no-bordo-{dt.datetime.now().strftime("%Y%m%d")}.txt')

    linhas, cadeia_ok = retrato(args.url, args.rotulo)
    texto = '\n'.join(linhas) + '\n'
    print(texto)
    with open(saida, 'a', encoding='utf-8') as f:
        f.write(texto + '\n')
    print(f'>> gravado em {saida}')
    return 0 if cadeia_ok else 1


if __name__ == '__main__':
    sys.exit(main())
