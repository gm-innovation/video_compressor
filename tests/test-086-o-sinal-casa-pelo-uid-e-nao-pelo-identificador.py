"""073 D12 (prova) — o sinal casa pelo UID IMUTAVEL, nao pelo identificador renomeavel da embarcacao.

Defeito medido pelo dono (23/12/2026, foto do cadastro real): embarcacao **Notebook**, identificador
renomeavel **"Bancada testes 2"**, "sem retorno do bordo", terra em `10.10.100.63:8765`, maquinas em
0.87.1 e front em `nunca_visto`. Causa: o sinal era casado pelo identificador renomeavel (o `id` da
embarcacao E' o identificador exibido e o bordo o manda na licenca; `saude_bordo` guarda esse valor sem
FK) — renomear deixava licenca e serie no valor antigo e a tela procurava o novo. E nao havia identidade
de equipamento: uma serie por embarcacao, com o hostname solto no retrato (duas maquinas se sobrescreviam).

Esta prova usa o cadastro REAL (Notebook / "Bancada testes 2") e DOIS equipamentos na mesma embarcacao:

  (1) os dois equipamentos entregam (mesma chave) e a tela mostra OS DOIS, cada um com estado, ultimo
      sinal e versao proprios (nada de um sobrescrever o outro);
  (2) RENOMEAR o identificador da embarcacao NAO perde o sinal: o front continua CONECTADO e os dois
      equipamentos continuam listados (era o `nunca_visto` do defeito);
  (3) o uid da embarcacao NAO muda no renomeio (identidade imutavel x identificador exibido);
  (4) bordo LEGADO (que ainda manda o identificador antigo, porque a licenca dele e' anterior ao
      renomeio) continua resolvendo para a MESMA embarcacao — o apelido cobre o intervalo;
  (5) honestidade: embarcacao sem entrega nenhuma segue `nunca_visto` (nada inventado).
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

RAIZ = pathlib.Path(__file__).resolve().parents[1]
PAC = pathlib.Path(os.environ["LECSOR_PROVA_PAC"]) if os.environ.get("LECSOR_PROVA_PAC") else None
FONTE = PAC or (RAIZ / "ground")
sys.path.insert(0, str(FONTE))
CASA = PAC.parent.parent if PAC else RAIZ
print(f"codigo sob prova: {'PACOTE ' + str(PAC) if PAC else 'arvore de trabalho'}")

LONGE = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-d12-"))
BANCO = str(LONGE / "terra.db")
LIC = str(LONGE / "licenca.json")
TOKEN = "tok-de-prova-d12-1234567890"
CHAVE = "AZVC-44ZE-RCMX-7UBN"
EMB_ID = "bancada-testes-2"                      # identificador ATUAL no cadastro
EMB_NOME = "Notebook"                            # nome exibido do cadastro real
EMB_ID_NOVO = "notebook-bancada-2"               # depois do renomeio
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


def json_de(texto: str) -> dict:
    try:
        return json.loads(texto or "{}")
    except json.JSONDecodeError:
        return {}


import licenca as lm  # noqa: E402

# A LICENCA desta instalacao de bordo: embarcacao da EMBARCACAO, com a chave, e o identificador que ela
# conhece (o de antes do renomeio).
pathlib.Path(LIC).write_text(json.dumps({
    "chave": lm.normalizar(CHAVE), "licenca_id": "lic-bordo", "embarcacao_id": EMB_ID,
    "cliente_id": "emp", "cliente_nome": "Empresa", "status": "ativa", "maquina": "Engenharia01",
    "terra_id": "servidor-2", "diretorio": "http://187.127.60.250:8085",
    "endereco": BASE, "terra_cache_endereco": BASE, "ativada_em": "2026-12-23T12:00:00+00:00",
}, ensure_ascii=False, indent=2), encoding="utf-8")

env = dict(os.environ, LECSOR_BANCO=BANCO, LECSOR_BIND="127.0.0.1", LECSOR_PORTA_API=str(PORTA),
           LECSOR_PAPEL="terra", LECSOR_LICENCA=LIC, LECSOR_TOKEN_INGESTAO=TOKEN,
           LECSOR_SEM_AMBIENTE="1", LECSOR_AMBIENTE_ARQUIVO=str(LONGE / "ambiente.json"),
           LECSOR_ESTADO=str(LONGE), PYTHONUNBUFFERED="1")
log = open(LONGE / "terra.log", "wb")
print(f"subindo o TERRA em {BASE} (licenca do bordo aponta '{EMB_ID}')")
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
    print("  ...  terra de pe'")

    # ---- o CADASTRO REAL: cliente + embarcacao Notebook com o identificador atual
    with sqlite3.connect(BANCO) as c:
        c.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('emp','Empresa')")
        c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) VALUES (?,?,?,'em operacao')",
                  (EMB_ID, "emp", EMB_NOME))
    # A embarcacao TEM camera cadastrada (o caso real: o renomeio tem de arrastar os filhos) — foi
    # assim que o defeito apareceu na prova contra o pacote INSTALADO.
    with sqlite3.connect(BANCO) as c:
        c.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local)"
                  " VALUES ('cam-02','%s','Cam 02','cam-02','bordo')" % EMB_ID)
    with sqlite3.connect(f"file:{BANCO}?mode=ro", uri=True) as c:
        cols = [r[1] for r in c.execute("PRAGMA table_info(embarcacoes)")]
    print(f"  ...  cadastro: embarcacao id={EMB_ID!r} nome={EMB_NOME!r} colunas com uid={'uid' in cols}")

    def entregar(eq_uid: str, maquina_: str, app_: str, emb: str = EMB_ID, versao: str = "0.87.1"):
        retrato = {"maquina": maquina_, "versao_app": versao, "cpu_pct": 7.0, "memoria_pct": 41.0,
                   "quando": "2026-12-23T12:05:00+00:00", "discos": [], "individual": [],
                   "cameras": [{"fluxo_id": "cam-02", "no_ar": True, "gravando": True, "gravando_medido": 1}]}
        return pedir("/api/saude-do-bordo", {"embarcacao_id": emb, "equipamento_uid": eq_uid,
                                             "equipamento": maquina_, "app": app_, "retrato": retrato},
                     token=TOKEN)

    print("\n(1) DOIS equipamentos na MESMA embarcacao entregam; a tela mostra os dois")
    st_a, c_a = entregar("eq-eng01", "Engenharia01", "bordo")
    st_b, c_b = entregar("eq-bancada", "Bancada-2", "bordo", versao="0.87.0")
    print(f"  ...  entregas: [{st_a}] {c_a[:110]} | [{st_b}] {c_b[:110]}")
    ok(st_a == 200 and st_b == 200, f"as duas entregas foram aceitas ([{st_a}], [{st_b}])")
    j_a = json_de(c_a)
    ok(bool(j_a.get("embarcacao_uid")), f"a entrega diz o uid da embarcacao (veio {j_a.get('embarcacao_uid')!r})")
    ok(j_a.get("equipamento_uid") == "eq-eng01", f"a entrega diz qual equipamento entregou (veio {j_a.get('equipamento_uid')!r})")

    s_emb = json_de(pedir(f"/api/saude-do-bordo?embarcacao_id={EMB_ID}")[1])
    eqs = s_emb.get("equipamentos") or []
    print(f"  ...  leitura da embarcacao: {len(eqs)} equipamento(s); "
          f"{[(e.get('maquina'), e.get('estado'), e.get('versao_app')) for e in eqs]}")
    ok(len(eqs) == 2, f"a tela lista os DOIS equipamentos (veio {len(eqs)})")
    ok(all(e.get("estado") == "conectado" for e in eqs), "os dois estao conectados (o de baixo nao apagou o de cima)")
    versoes = sorted(str(e.get("versao_app") or "") for e in eqs)
    ok(versoes == ["0.87.0", "0.87.1"], f"cada equipamento mostra a SUA versao (veio {versoes})")
    resumo = s_emb.get("resumo") or {}
    ok(resumo.get("equipamentos") == 2 and resumo.get("conectados") == 2,
       f"o resumo da embarcacao fecha (veio {resumo})")
    uid_antes = s_emb.get("embarcacao_uid") or ""
    ok(bool(uid_antes), f"a leitura traz o uid da embarcacao (veio {uid_antes!r})")

    d = json_de(pedir("/terra/dados")[1])
    bordo = d.get("bordo") or {}
    print(f"  ...  front: estado={bordo.get('estado')!r} equipamentos={len(bordo.get('equipamentos') or [])} "
          f"resumo={bordo.get('resumo')}")
    ok(bordo.get("estado") == "conectado", f"o front diz BORDO CONECTADO (veio {bordo.get('estado')!r})")
    ok(len(bordo.get("equipamentos") or []) == 2, "o front lista os dois equipamentos do bordo")
    ok((bordo.get("resumo") or {}).get("conectados") == 2, "o front mostra o resumo da embarcacao")

    print("\n(2) RENOMEAR o identificador NAO pode perder o sinal (era o nunca_visto do dono)")
    script = (
        "import json, os, sqlite3, sys; sys.path.insert(0, r'%s');\n"
        "import api;\n"
        "r = api.renomear_identificador('embarcacoes', %r, %r);\n"
        "with sqlite3.connect(os.environ['LECSOR_BANCO']) as c:\n"
        "    c.execute('UPDATE embarcacoes SET nome=? WHERE id=?', ('Bancada testes 2', %r))\n"
        "res = api._saude_resumida(%r)\n"
        "print(json.dumps({'renomear': r, 'tem': api._tem_saude(%r), 'resumo':\n"
        "  {'estado': res.get('estado'), 'em': res.get('em'), 'maquina': res.get('maquina'),\n"
        "   'equipamentos': len(res.get('equipamentos') or []), 'resumo_equipamentos': res.get('resumo_equipamentos')}},\n"
        "  ensure_ascii=False))\n"
        % (str(FONTE), EMB_ID, EMB_ID_NOVO, EMB_ID_NOVO, EMB_ID_NOVO, EMB_ID_NOVO)
    )
    rr = subprocess.run([sys.executable, "-c", script], env=env, capture_output=True, text=True, timeout=120)
    print("  ...  " + (rr.stdout.strip().replace("\n", " | ") or rr.stderr.strip()[-300:]))
    ok(rr.returncode == 0 and '"mudou": true' in rr.stdout,
       f"o renomeio do identificador rodou (rc={rr.returncode})")
    # A TELA DO CADASTRO (a foto do dono, "sem retorno do bordo"): ela resolve pelo identificador EXIBIDO
    # — o NOVO. Antes da correcao o sinal ficava preso no identificador velho e a embarcacao aparecia sem
    # retorno; aqui ela tem de ser achada pela identidade estavel.
    jr = json_de(rr.stdout[rr.stdout.find("{"):]) if "{" in rr.stdout else {}
    _r = jr.get("resumo") or {}
    print(f"  ...  cadastro (id novo {EMB_ID_NOVO!r}): tem_saude={jr.get('tem')} estado={_r.get('estado')!r} "
          f"em={_r.get('em')!r} equipamentos={_r.get('equipamentos')}")
    ok(jr.get("tem") is True, "o cadastro pela id NOVA acha o bordo (era o 'sem retorno do bordo')")
    ok(bool(_r.get("em")), f"e mostra o ULTIMO SINAL (veio {_r.get('em')!r})")
    ok(_r.get("equipamentos") == 2, f"e lista os DOIS equipamentos (veio {_r.get('equipamentos')})")

    s_novo = json_de(pedir(f"/api/saude-do-bordo?embarcacao_id={EMB_ID_NOVO}")[1])
    d = json_de(pedir("/terra/dados")[1])
    bordo = d.get("bordo") or {}
    print(f"  ...  depois do renomeio -> front: estado={bordo.get('estado')!r} "
          f"equipamentos={len(bordo.get('equipamentos') or [])} "
          f"por id novo: {len(s_novo.get('equipamentos') or [])} equipamento(s)")
    ok(bordo.get("estado") == "conectado",
       f"o front CONTINUA conectado depois de renomear (veio {bordo.get('estado')!r}) — era este o defeito")
    ok(len(s_novo.get("equipamentos") or []) == 2, "os dois equipamentos continuam listados pelo id NOVO")
    ok((s_novo.get("embarcacao_uid") or "") == uid_antes,
       f"o uid NAO muda no renomeio (antes {uid_antes!r}, depois {s_novo.get('embarcacao_uid')!r})")

    print("\n(3) bordo LEGADO (licenca com o identificador ANTIGO) continua resolvendo para a MESMA embarcacao")
    st_c, c_c = entregar("eq-eng01", "Engenharia01", "bordo", emb=EMB_ID)
    s_dep = json_de(pedir(f"/api/saude-do-bordo?embarcacao_id={EMB_ID_NOVO}")[1])
    eqs_dep = s_dep.get("equipamentos") or []
    print(f"  ...  entrega legada: [{st_c}] {c_c[:100]} | equipamentos agora: {len(eqs_dep)}")
    ok(st_c == 200, f"a entrega com o identificador antigo foi aceita ([{st_c}])")
    ok((json_de(c_c).get("embarcacao_uid") or "") == uid_antes,
       f"e caiu na MESMA embarcacao (uid {json_de(c_c).get('embarcacao_uid')!r} x {uid_antes!r})")
    ok(len(eqs_dep) == 2, f"o historico continua inteiro (veio {len(eqs_dep)} equipamento(s))")

    # O renomeio tem de arrastar os FILHOS (a camera do cadastro) — com o pai renomeado e a checagem
    # de FK IMEDIATA, "filho primeiro, pai depois" estourava; o adiamento ao COMMIT resolve.
    with sqlite3.connect(BANCO) as c:
        cam = c.execute("SELECT embarcacao_id FROM cameras WHERE id='cam-02'").fetchone()
        tem_uid = any(r[1] == "uid" for r in c.execute("PRAGMA table_info(embarcacoes)"))
        dono = c.execute("SELECT uid FROM embarcacoes WHERE id=?", (EMB_ID_NOVO,)).fetchone() if tem_uid else None
    print(f"  ...  camera cam-02 agora em {cam[0] if cam else None!r}; uid da embarcacao "
          f"{dono[0] if dono else None!r} (coluna uid: {tem_uid})")
    ok(bool(cam) and cam[0] == EMB_ID_NOVO, f"a camera do cadastro acompanhou o renomeio (veio {cam[0] if cam else None!r})")
    ok(tem_uid, "a embarcacao tem a coluna uid (a identidade estavel do D12)")
    ok(bool(dono) and dono[0] == uid_antes, "o uid do cadastro segue o MESMO depois de renomear")

    print("\n(4) honestidade: embarcacao SEM entrega nenhuma segue nunca_visto")
    with sqlite3.connect(BANCO) as c:
        c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado) VALUES ('sem-sinal-1','emp','Sem contato','em operacao')")
    vazio = json_de(pedir("/api/saude-do-bordo?embarcacao_id=sem-sinal-1")[1])
    print(f"  ...  sem entrega: equipamentos={(vazio.get('equipamentos') or [])} resumo={vazio.get('resumo')}")
    ok(not (vazio.get("equipamentos") or []), "embarcacao sem entrega nao inventa equipamento")
    ok(not (vazio.get("atual") or {}).get("recebido_em"), "nem inventa ultimo sinal")
finally:
    try:
        p.terminate()
        p.wait(timeout=15)
    except Exception:  # noqa: BLE001
        pass
    log.close()

print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou — o sinal casa pelo UID imutavel: renomear o identificador nao perde sinal, "
      "os dois equipamentos aparecem com estado/ultimo sinal/versao proprios, o bordo legado segue "
      "resolvendo e embarcacao sem entrega continua nunca_visto")
