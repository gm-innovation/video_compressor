#!/usr/bin/env python3
"""o BORDO QUE NAO LIGA A CAMERA — a migracao do banco nunca rodava no caminho vivo (defeito da 0.30.0).

Medido no PC de captura do dono (30/11/2026), depois de 2 dias gravando:

  * `D:\\logs\\api-erro.log`      -> **42.958x** `no such column: pid_criado_em`
     (traceback: `api.py:4870` -> `ing_ligar_camera` -> `ingestao.ligar_camera` -> `ao_vivo`
      -> `_camera_em_uso`, que e' onde a 0.30.0 passou a ler a coluna);
  * `D:\\logs\\agente-ordens.log` -> **64x** `NAO consegui ligar a camera ... (RemoteDisconnected:
     Remote end closed connection without response)`;
  * o cliente, na tela: *"a maquina de captura nao concluiu o pedido (sem resposta)"*.

A causa NAO e' arquivo faltando: `db/schema-ingestao.sql` esta' no pacote instalado e TEM a coluna. O
que faltava era a MIGRACAO rodar: `garantir_schema()` (o `ALTER TABLE`) era chamado em `iniciar()` e em
`listar()`, nunca no caminho `ligar_camera -> ao_vivo` — o unico que o computador de bordo usa. Num banco
criado por uma versao anterior o primeiro pedido estourava o `OperationalError`, o handler da API morria
SEM responder e a camera nunca subia.

    python tests/test-bordo-que-nao-liga-a-camera.py

Provas (banco em pasta temporaria; nada do repositorio e' tocado):
  1) o banco de uma versao ANTERIOR (sem `pid_criado_em`) e' o caso de teste — nao o banco novo;
  2) `_camera_em_uso` (o primeiro ponto que a 0.30.0 mudou) nao pode derrubar quem chamou;
  3) `ligar_camera` num banco antigo tem de MIGRAR e seguir — devolvendo o que o chamador espera;
  4) a rota `POST /api/cameras/ligar` tem de RESPONDER (HTTP) — nunca fechar a conexao sem resposta.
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
import types
import urllib.error
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
falhas: list[str] = []
VERSAO_ANTERIOR = "3a213ae"      # 0.29.0 — o ultimo commit antes de a coluna existir


def exigir(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def nota(texto):
    print("     " + texto)


def colunas(banco: pathlib.Path, tabela: str) -> set:
    con = sqlite3.connect(str(banco))
    try:
        return {r[1] for r in con.execute(f"PRAGMA table_info({tabela})").fetchall()}
    finally:
        con.close()


def monta_banco_da_versao_anterior(banco: pathlib.Path) -> None:
    """O banco que o produto INSTALADO ja' tinha: os esquemas de hoje MENOS a coluna da 0.30.0.

    E' o mesmo que `api.inicializar()` faz no boot (todos os `db/schema*.sql`), e depois tira a coluna
    que so' a 0.30.0 trouxe — um banco de instalacao anterior, que e' o que existe no PC de bordo.
    """
    con = sqlite3.connect(str(banco))
    try:
        con.executescript((RAIZ / "db" / "schema.sql").read_text(encoding="utf-8"))
        for esquema in sorted(p for p in (RAIZ / "db").glob("schema*.sql") if p.name != "schema.sql"):
            con.executescript(esquema.read_text(encoding="utf-8"))
        con.execute("ALTER TABLE ingestoes DROP COLUMN pid_criado_em")
        con.commit()
    finally:
        con.close()


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(metodo: str, url: str, corpo=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    cab = {"Content-Type": "application/json"} if dados else {}
    req = urllib.request.Request(url, data=dados, method=metodo, headers=cab)
    try:
        with urllib.request.urlopen(req, timeout=40) as f:
            return f.status, json.loads(f.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}
    except Exception as e:                      # conexao fechada sem resposta = o defeito de campo
        return 0, {"erro": f"{type(e).__name__}: {e}"}


# ---------------------------------------------------------------------------------------------------
def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-bordo-"))
    banco = tmp / "pipeline.db"
    hd = tmp / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    os.environ["LECSOR_BANCO"] = str(banco)
    os.environ["LECSOR_HD_DIR"] = str(hd)
    os.environ["LECSOR_SEM_AMBIENTE"] = "1"      # sem gravador de teste subindo sozinho
    os.environ["PYTHONIOENCODING"] = "utf-8"
    os.environ.pop("LECSOR_LADO_TERRA_API", None)

    monta_banco_da_versao_anterior(banco)
    exigir("pid_criado_em" not in colunas(banco, "ingestoes"),
           "a prova comeca de um banco de versao ANTERIOR (sem `pid_criado_em`)")

    # a fixture e' o estado REAL da versao anterior, e nao uma invencao: o schema da 0.29.0 tambem nao tem a coluna
    try:
        antigo = subprocess.run(["git", "-C", str(RAIZ), "show", f"{VERSAO_ANTERIOR}:db/schema-ingestao.sql"],
                                capture_output=True, text=True, timeout=30).stdout
        if antigo:
            exigir("pid_criado_em" not in antigo,
                   f"o schema da {VERSAO_ANTERIOR} (0.29.0) tambem nao tem a coluna (fixture fiel ao medido)")
    except Exception as e:  # noqa: BLE001
        nota(f"sem git para conferir o schema antigo ({type(e).__name__}): a prova segue")

    sys.path.insert(0, str(GROUND))
    import ingestao as ing      # noqa: PLC0415

    # --- o cadastro desta maquina (o que o app de captura grava) e o ultimo envio da camera ---------
    con = sqlite3.connect(str(banco))
    con.row_factory = sqlite3.Row
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('lecsor','LECSOR')")
    con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES ('bancada','lecsor','Bancada')")
    con.execute("""INSERT OR REPLACE INTO cameras
                   (id,embarcacao_id,rotulo,fluxo_id,local,ativo,ip,porta,protocolo,canal,alvo)
                   VALUES ('cam-01','bancada','Proa','vivo-bordo-prova','',1,'','','rtsp','','300k')""")
    agora = ing.agora()
    con.execute("""INSERT INTO ingestoes (fluxo_id,rotulo,fonte,tipo,repetir,codec,bitrate_alvo,
                   resolucao,fps,estado,srt_host,criado_em,atualizado_em)
                   VALUES ('vivo-bordo-prova','Proa','dshow:@device_pnp_prova','camera',1,'libx264',
                           '300k','1280x720',30,'parado','127.0.0.1',?,?)""", (agora, agora))
    con.commit()
    con.close()

    # --- 1) o ponto exato que a 0.30.0 mudou: `_camera_em_uso` num banco antigo ----------------------
    erro_em_uso = None
    try:
        achado = ing._camera_em_uso("@device_pnp_prova")
    except Exception as e:  # noqa: BLE001
        erro_em_uso = e
        achado = None
    exigir(erro_em_uso is None,
           f"`_camera_em_uso` num banco de versao anterior NAO pode estourar (erro: {erro_em_uso!r})")
    exigir(achado is None or isinstance(achado, dict),
           f"`_camera_em_uso` responde se a camera esta' ocupada ({achado!r})")
    # a PROVA da causa: a primeira leitura num banco antigo ja' tem de deixar a coluna la'
    exigir("pid_criado_em" in colunas(banco, "ingestoes"),
           "a MIGRACAO rodou no caminho vivo: a coluna passou a existir no banco de versao anterior")

    # --- 2) o caminho VIVO inteiro: `ligar_camera` (a funcao que a rota chama) ----------------------
    chamadas = {"iniciar": 0}
    ing.licenca_bloqueia_captura = lambda: ""                       # a licenca nao e' o objeto desta prova
    ing.liberar_camera = lambda *a, **k: {"dispositivo": "", "liberados": 0, "pids": []}
    ing._rele_do_gravador = lambda *a, **k: ""

    def _iniciar(*a, **k):
        chamadas["iniciar"] += 1
        return {"ok": True, "fluxo_id": k.get("fluxo_id") or "vivo-bordo-prova"}

    ing.iniciar = _iniciar
    falso = types.ModuleType("qualidade")
    falso.medir_se_preciso = lambda *a, **k: {"ok": False, "erro": "prova: a medicao nao e' o objeto"}
    sys.modules["qualidade"] = falso

    erro = None
    try:
        r = ing.ligar_camera("cam-01")
    except Exception as e:  # noqa: BLE001
        erro, r = e, None
    exigir(erro is None, f"`ligar_camera` num banco de versao anterior NAO pode estourar (erro: {erro!r})")
    exigir(isinstance(r, dict), f"o pedido de ligar devolve resposta (nao estoura o chamador): {r!r}")
    exigir("pid_criado_em" in colunas(banco, "ingestoes"),
           "a MIGRACAO rodou no caminho vivo: a coluna passou a existir no banco antigo")
    exigir(chamadas["iniciar"] == 1,
           f"o pedido SEGUIU ate' abrir o envio (envios abertos: {chamadas['iniciar']})")

    # --- 3) a rota de verdade: `POST /api/cameras/ligar` tem de responder ---------------------------
    # A rota so' abre camera na MAQUINA DE CAPTURA (e' a regra do split: o sinal chega no PC de bordo).
    # Esta bancada TEM entrada de video (a webcam aparece no `-list_devices`), entao o caminho do bordo
    # e' medivel aqui; sem entrada de video a prova e' declarada NAO MEDIDA e conta como falha.
    porta = porta_livre()
    env = dict(os.environ)
    env["LECSOR_BANCO"] = str(banco)
    env["LECSOR_LICENCA"] = str(tmp / "licenca-que-nao-existe.json")
    env["LECSOR_SEM_AMBIENTE"] = "1"
    env["LECSOR_BIND"] = "127.0.0.1"
    env.pop("LECSOR_LADO_TERRA_API", None)
    log = (tmp / "api.log").open("wb")
    api = subprocess.Popen([sys.executable, str(GROUND / "api.py"), str(porta)],
                           cwd=str(RAIZ), env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        subiu = False
        for _ in range(80):
            if api.poll() is not None:
                break
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/saude", timeout=3):
                    subiu = True
                    break
            except Exception:
                time.sleep(0.5)
        exigir(subiu, "a API local do bordo subiu (e' a mesma que o agente chama)")

        if subiu:
            st, j = pedir("POST", f"http://127.0.0.1:{porta}/api/cameras/ligar", {"camera_id": "cam-01"})
            exigir(st != 0, f"a rota `/api/cameras/ligar` RESPONDEU (status {st}) — sem conexao fechada sem resposta: {str(j)[:120]}")
            texto = str(j.get("erro") or "")
            nao_medido = "nao e' a de captura" in texto or "nao ha' entrada de video" in texto
            exigir(st != 0 and not nao_medido,
                   f"a rota foi ATE' o caminho do bordo (nao parou em 'esta maquina nao e a de captura'): {texto[:120]!r}")
            if nao_medido:
                nota("NAO MEDIDO: esta bancada nao tem entrada de video — a rota nao chega ao caminho do bordo")
    finally:
        try:
            api.terminate()
        except Exception:
            pass
    # a prova passa pelo caminho real do envio, e isso deixa o log do envio no repositorio: apaga o que
    # ESTA prova criou (e so' isso) — o teste nao deixa lixo para tras
    for sobra in (RAIZ / "ground" / "envios" / "log").glob("*vivo-bordo-prova*"):
        try:
            sobra.unlink()
        except OSError:
            pass

    erros = ""
    try:
        erros = (tmp / "api.log").read_text(errors="replace")[-1500:]
    except Exception:
        pass

    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s): " + "; ".join(falhas[:4]))
        if "no such column" in erros:
            nota("o log da API confirma o defeito medido no PC de bordo: 'no such column: pid_criado_em'")
        return 1
    print("OK — o bordo liga a camera mesmo com o banco de uma versao anterior: a migracao roda no "
          "caminho vivo e a rota responde")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
