"""073 D10 (prova) — o FRONT do terra tem de ler o sinal ONDE ELE CHEGA: na entrega do bordo.

Medição do dono (Muse por SSH, 23/12/2026 12:09), nas máquinas reais:

    Terra Servidor 2 v0.87.0: sou_o_lado_terra=true, anuncio de_pe=true, endereco 10.10.100.63:8765, central VPS certo.
    Notebook bordo v0.87.0: endereco curado de 8085 para 10.10.100.63:8765 sozinho, entregas ok (cam-02, placa USB,
    envios de teste). MAS /terra/dados no terra segue bordo.estado=nunca_visto, ultimo_sinal vazio, equipamentos
    sem estado do bordo.

Defeito medido em bancada (sonda `probe-d10.py`, 23/12/2026): a entrega do bordo é ACEITA (HTTP 200, linha em
`saude_bordo`) e o front continua vazio — porque a fonte que o front lê é a LICENÇA do terra (`embarcacao_id`,
que a instalação do Servidor 2 não carrega) e a tabela `embarcacoes` DESTA máquina (que não tem a embarcação do
bordo: o log do terra diz, literalmente, "a embarcacao '…' do pacote nao existe no banco desta maquina").

Esta prova reproduz exatamente isso: terra ativado SEM `embarcacao_id` na licença, banco SEM a embarcação do
bordo, e o bordo ENTREGANDO com a chave da embarcação. Tem de FALHAR antes do conserto e passar depois:

  (1) a entrega é aceita (200) — o defeito não é a entrega;
  (2) o terra APRENDE a embarcação pela entrega (a entrega é a fonte);
  (3) o front `/terra/dados` diz BORDO CONECTADO com o ÚLTIMO SINAL (o que o dono cobra);
  (4) a tela e os equipamentos passam a ser os DA EMBARCAÇÃO QUE ENTREGOU (nada de bancada/psu de outro);
  (5) honestidade: sem entrega, o front NÃO inventa sinal (nunca conectado sem sinal).
"""
from __future__ import annotations

import json
import os
import pathlib
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

# A raiz vem do PROPRIO arquivo: a prova roda identica numa copia do repositorio (o A/B vermelho na
# base so' e' honesto porque o codigo do terra e' o da copia, nao o da arvore de trabalho).
RAIZ = pathlib.Path(__file__).resolve().parents[1]
# A prova roda contra a ARVORE de trabalho por padrao e, com `LECSOR_PROVA_PAC`, contra o codigo
# EMPACOTADO/INSTALADO (o mesmo do app do dono) — a fonte do sinal tem de valer no que foi empacotado.
PAC = pathlib.Path(os.environ["LECSOR_PROVA_PAC"]) if os.environ.get("LECSOR_PROVA_PAC") else None
FONTE = PAC or (RAIZ / "ground")
sys.path.insert(0, str(FONTE))
CASA = PAC.parent.parent if PAC else RAIZ      # para o api.py achar o servidor/tools do pacote
print(f"codigo sob prova: {'PACOTE ' + str(PAC) if PAC else 'arvore de trabalho'}")
LONGE = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-d10-"))
BANCO = str(LONGE / "terra.db")
LIC = str(LONGE / "licenca.json")
TOKEN = "tok-de-prova-d10-1234567890"
EMB = "emb-notebook"
CHAVE = "AZVC-44ZE-RCMX-7UBN"
falhas: list[str] = []

s = socket.socket()
s.bind(("127.0.0.1", 0))
PORTA = s.getsockname()[1]
s.close()
BASE = f"http://127.0.0.1:{PORTA}"


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def pedir(rota: str, dados: dict | None = None, token: str = "", timeout: float = 8.0) -> tuple[int, str]:
    corpo = json.dumps(dados).encode() if dados is not None else None
    req = urllib.request.Request(BASE + rota, data=corpo, method="POST" if corpo else "GET")
    if corpo:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return 0, f"{type(e).__name__}: {e}"


def _txt_id(v) -> str:
    return str(v or "").strip()


def json_de(texto: str) -> dict:
    try:
        return json.loads(texto or "{}")
    except json.JSONDecodeError:
        return {}


import licenca as lm  # noqa: E402

# O ESTADO DO SERVIDOR 2: a instalação do terra está ativada (chave, diretório, terra_id, endereço) mas o
# `embarcacao_id` NÃO está no `licenca.json` — é ele que o front usava para saber de quem é o sinal.
pathlib.Path(LIC).write_text(json.dumps({
    "chave": lm.normalizar(CHAVE), "licenca_id": "lic-terra", "embarcacao_id": "",
    "embarcacao_nome": "", "cliente_id": "emp", "cliente_nome": "Empresa",
    "status": "ativa", "maquina": "Servidor2", "terra_id": "servidor-2",
    "diretorio": "http://187.127.60.250:8085",
    "endereco": BASE, "terra_cache_endereco": BASE, "ativada_em": "2026-12-23T12:00:00+00:00",
}, ensure_ascii=False, indent=2), encoding="utf-8")

env = dict(os.environ, LECSOR_BANCO=BANCO, LECSOR_BIND="127.0.0.1", LECSOR_PORTA_API=str(PORTA),
           LECSOR_PAPEL="terra", LECSOR_LICENCA=LIC, LECSOR_TOKEN_INGESTAO=TOKEN,
           LECSOR_SEM_AMBIENTE="1", LECSOR_AMBIENTE_ARQUIVO=str(LONGE / "ambiente.json"),
           PYTHONUNBUFFERED="1")
log = open(LONGE / "terra.log", "wb")
print(f"subindo o TERRA (Servidor 2) em {BASE} — licença SEM embarcacao_id, chave {lm.normalizar(CHAVE)}")
p = subprocess.Popen([sys.executable, str(FONTE / "api.py"), str(PORTA)], cwd=str(CASA),
                     env=env, stdout=log, stderr=subprocess.STDOUT)
try:
    for _ in range(80):
        if pedir("/api/saude")[0] == 200:
            break
        time.sleep(0.5)
    else:
        print("RESULTADO: 1 falha(s) — VERMELHO\n  - o terra nao subiu")
        sys.exit(1)
    print("  ...  terra de pe' (papel terra)")

    print("\n(1) o bordo ENTREGA a saude e o terra ACEITA (o defeito nao e' a entrega)")
    retrato = {"maquina": "Engenharia01", "versao_app": "0.87.0", "cpu_pct": 7.0, "memoria_pct": 41.0,
               "quando": "2026-12-23T12:05:00+00:00", "discos": [], "individual": [],
               "cameras": [{"fluxo_id": "cam-02", "no_ar": True, "gravando": True, "gravando_medido": 1}]}
    st, corpo = pedir("/api/saude-do-bordo", {"embarcacao_id": EMB, "retrato": retrato}, token=TOKEN)
    print(f"  ...  entrega: [{st}] {corpo[:120]}")
    ok(st == 200 and json_de(corpo).get("ok") is True,
       f"a entrega do bordo foi aceita (veio [{st}] {corpo[:80]})")

    print("\n(2) a ENTREGA e' a fonte: a leitura da saude ja' traz quem entregou (sem depender da licenca)")
    with sqlite3.connect(f"file:{BANCO}?mode=ro", uri=True) as c:
        linhas = c.execute("SELECT count(*) FROM saude_bordo WHERE embarcacao_id=?", (EMB,)).fetchone()[0]
    ok(linhas >= 1, f"o retrato esta' guardado em `saude_bordo` ({linhas} linha(s))")
    lista = json_de(pedir("/api/saude-do-bordo")[1])
    itens = lista.get("embarcacoes") or []
    com = [x for x in itens if _txt_id(x.get("embarcacao_id")) == EMB]
    print(f"  ...  leitura sem embarcacao_id: {len(itens)} item(ns); "
          f"embarcacao do topo={lista.get('embarcacao_id')!r}; atual={'sim' if lista.get('atual') else 'nao'}")
    ok(bool(com), f"a leitura sem embarcacao_id JA' traz a embarcacao que entregou ({[x.get('embarcacao_id') for x in itens]})")
    ok(lista.get("embarcacao_id") == EMB and bool(lista.get("atual")),
       f"e diz QUAL entregou por ultimo, com o retrato atual (veio {lista.get('embarcacao_id')!r}, "
       f"atual={'sim' if lista.get('atual') else 'nao'})")

    print("\n(3) o front /terra/dados diz BORDO CONECTADO com o ultimo sinal")
    d = json_de(pedir("/terra/dados")[1])
    bordo = d.get("bordo") or {}
    print(f"  ...  front: estado={bordo.get('estado')!r} ultimo_sinal={bordo.get('ultimo_sinal')!r} "
          f"equipamento={bordo.get('equipamento')!r} identidade.embarcacao_id={(d.get('identidade') or {}).get('embarcacao_id')!r}")
    ok(bordo.get("estado") == "conectado", f"o front diz BORDO CONECTADO (veio {bordo.get('estado')!r})")
    ok(bool(bordo.get("ultimo_sinal")), f"o front mostra o ultimo sinal (veio {bordo.get('ultimo_sinal')!r})")
    ok((d.get("identidade") or {}).get("embarcacao_id") == EMB,
       f"o front sabe de quem e' o bordo (veio {(d.get('identidade') or {}).get('embarcacao_id')!r})")

    print("\n(4) o sinal e' o DO BORDO QUE ENTREGOU (a maquina e o retrato vem da entrega)")
    print(f"  ...  bordo.equipamento={bordo.get('equipamento')!r} "
          f"bordo.retrato={'sim' if bordo.get('retrato') else 'nao'} estado_classificado={bordo.get('estado_classificado')!r}")
    ok(bordo.get("equipamento") == "Engenharia01",
       f"o front mostra a maquina que entregou (veio {bordo.get('equipamento')!r})")
    ok(bool(bordo.get("estado_classificado")) or bool(bordo.get("retrato")),
       "o front mostra o retrato/estado classificado vindo da entrega")

    print("\n(5) honestidade: NUNCA diz conectado sem ter o ultimo sinal")
    ok(not (bordo.get("estado") == "conectado" and not bordo.get("ultimo_sinal")),
       "conectado exige ultimo sinal medido (nada de verde sem sinal)")
finally:
    p.terminate()

print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou — a entrega do bordo e' a fonte do sinal que o front do terra le' "
      "(BORDO CONECTADO com ultimo sinal)")
