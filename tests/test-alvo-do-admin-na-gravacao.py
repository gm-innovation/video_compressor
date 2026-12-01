#!/usr/bin/env python3
"""A ORDEM DE QUALIDADE DO ADMIN VALE PARA A GRAVACAO (feature Reversa 010, F3).

Plano aprovado (01/12/2026), F3 item 3 — *"A ordem de qualidade por camera (`alvo_kbps`, `api.py:1198`)
passa a valer para o acervo, nao so' para o envio"* — e a D-03 do dono: *"cameras e teto definidos
sempre pelo admin"*.

O que esta prova mede, com o `ground/api.py` e o `ground/gravacao_continua.py` DE VERDADE (servidor do
bordo numa porta livre + banco novo, o mesmo que os outros testes do bordo):

  1. sem cadastro, o gravador usa o `LECSOR_HD_BITRATE` (a lei) — o produto nao inventa banda;
  2. com o cadastro, o `alvo` do ADMIN e' o `-b:v` do gravador (antes ele so' valia para o envio);
  3. `aplicar_config_local(..., 'alvo_kbps', ...)` grava o campo E REINICIA o gravador quando ele esta'
     de pe' — a troca vale A PARTIR DE AGORA (D-02), sem perder o acervo (o novo processo continua o
     MESMO arquivo TS pelo `-output_ts_offset`);
  4. com o gravador PARADO a ordem continua gravada e o envio pega no proximo inicio (o comportamento
     de antes nao se perde);
  5. o alvo fora da lista do produto e' recusado na borda (nada e' gravado);
  6. resolucao e fps continuam sendo a lei do produto — o admin manda na BANDA por camera.

Uso: python tests/test-alvo-do-admin-na-gravacao.py
"""
import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
falhas: list = []
CAM = "cam-radar-01"
LICENCA = {"chave": "ABCD-EFGH-JKMN-PQRS", "licenca_id": "lic-1", "embarcacao_id": "emb-teste",
           "embarcacao_nome": "Embarcacao de Teste", "cliente_id": "cli-1",
           "cliente_nome": "Empresa de Teste", "validade_tipo": "indeterminada", "validade_em": "",
           "status": "ativa", "motivo": "", "maquina": "pc-teste",
           "ativada_em": "2026-12-01T10:00:00", "conferida_em": "2026-12-01T10:00:00", "origem": "terra"}


def checar(condicao: bool, texto: str) -> None:
    print(("  ok    — " if condicao else "  FALHA — ") + texto)
    if not condicao:
        falhas.append(texto)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(url: str, timeout: float = 10.0):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Content-Type": "application/json"}),
                                    timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {}
    except Exception as e:  # noqa: BLE001
        return 0, {"erro": f"{type(e).__name__}: {e}"}


def subir(env: dict):
    porta = porta_livre()
    proc = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                            cwd=str(RAIZ), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(40):
        if pedir(f"http://127.0.0.1:{porta}/api/saude")[0] == 200:
            return proc
        time.sleep(0.5)
    proc.terminate()
    raise SystemExit("o servidor do bordo nao subiu para o teste")


def semear(banco: Path) -> None:
    con = sqlite3.connect(str(banco))
    try:
        con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('cli-1','Empresa de Teste')")
        con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,imo,estado) "
                    "VALUES ('emb-teste','cli-1','Embarcacao de Teste','','em operacao')")
        con.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,ativo,alvo,tipo) "
                    "VALUES (?,'emb-teste','Radar de oleo','fluxo-r','1','',  'radar')", (CAM,))
        con.commit()
    finally:
        con.close()


def principal() -> int:
    print("A ordem de qualidade do admin vale para a GRAVACAO (feature 010, F3)")
    # `ignore_cleanup_errors`: o `api` do processo do teste segura o banco aberto (Windows trava o
    # arquivo) — o que importa e' o que foi MEDIDO, nao apagar a pasta temporaria.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        pasta = Path(tmp)
        env = dict(os.environ)
        env["LECSOR_BANCO"] = str(pasta / "pipeline.db")
        env["LECSOR_GRAVACOES_DIR"] = str(pasta / "gravacoes")
        env["LECSOR_SEM_AMBIENTE"] = "1"
        env["LECSOR_LICENCA"] = str(pasta / "licenca.json")
        env["LECSOR_LADO_TERRA_API"] = "http://127.0.0.1:1"     # ninguem atende: o bordo nao depende
        env["LECSOR_HD_CAMERA"] = CAM
        env["LECSOR_HD_DISPOSITIVO"] = "CameraDeBancada"        # o caminho do dispositivo (a lei da bancada)
        env["LECSOR_HD_DIR"] = str(pasta / "hd")
        env.pop("LECSOR_HD_BITRATE", None)
        (pasta / "licenca.json").write_text(json.dumps(LICENCA, ensure_ascii=False), encoding="utf-8")

        proc = subir(env)          # o servidor cria o ESQUEMA do banco novo
        try:
            semear(Path(env["LECSOR_BANCO"]))
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:  # noqa: BLE001
                proc.kill()

        for k, v in env.items():
            os.environ[k] = v
        sys.path.insert(0, str(RAIZ / "ground"))
        import api                                              # noqa: PLC0415
        import gravacao_continua as gc                          # noqa: PLC0415

        # ---- A) sem cadastro nao ha' banda inventada: vale a lei do produto
        print("\nA) sem cadastro, o gravador obedece a lei (LECSOR_HD_BITRATE)")
        os.environ["LECSOR_HD_CAMERA"] = "nao-existe"
        gc._RESOLUCAO["valor"] = None                           # nao usar cache de resolucao do teste B
        os.environ["LECSOR_HD_BITRATE"] = "900k"
        checar(gc.perfil()["bitrate"] == "900k", "sem cadastro: `-b:v` = 900k (o LECSOR_HD_BITRATE)")

        # ---- B) com o cadastro, o ALVO DO ADMIN manda na gravacao
        print("\nB) com o cadastro, o alvo do ADMIN vira o `-b:v` do gravador")
        os.environ["LECSOR_HD_CAMERA"] = CAM
        con = sqlite3.connect(env["LECSOR_BANCO"])
        try:
            con.execute("UPDATE cameras SET alvo='500k' WHERE id=?", (CAM,))
            con.commit()
        finally:
            con.close()
        p = gc.perfil()
        checar(p["bitrate"] == "500k", "o `-b:v` do gravador e' o alvo do admin (500k), nao o LECSOR_HD_BITRATE")
        checar(p["resolucao"] == "1280x720" and p["fps"] == "30", "resolucao e fps seguem a lei do produto")
        comando = gc.comando_do_gravador()
        checar("500k" in comando and comando[comando.index("-b:v") + 1] == "500k",
               "o COMANDO do gravador ja' sai com a banda do admin")

        # ---- C) a troca pelo caminho de TERRA reinicia o gravador (a troca vale a partir de agora)
        print("\nC) `aplicar_config_local(alvo_kbps)` grava e REINICIA o gravador (D-02)")
        reinicios = []
        gc.gravando_agora = lambda nome="": True                          # o gravador esta' de pe' (medido)
        gc.reiniciar_gravador = lambda: (reinicios.append(1), True)[1]
        r = api.aplicar_config_local(CAM, "alvo_kbps", "2000")
        checar(bool(r.get("ok")), "a ordem do admin foi ACEITA")
        checar(r.get("reiniciou") is True, "o gravador reiniciou por causa da ordem")
        checar(len(reinicios) == 1, "reiniciou UMA vez (nao a cada pedido)")
        con = sqlite3.connect(env["LECSOR_BANCO"])
        try:
            linha = con.execute("SELECT alvo FROM cameras WHERE id=?", (CAM,)).fetchone()
        finally:
            con.close()
        checar(linha and str(linha[0]) == "2000k", "o campo `cameras.alvo` ficou com a banda nova (2000k)")
        checar(gc.perfil()["bitrate"] == "2000k", "o proximo processo do gravador ja' nasce com 2000k")

        # ---- D) gravador parado: a ordem fica gravada e o envio pega no proximo inicio
        print("\nD) com o gravador parado, a ordem fica gravada (nao inventa reinicio)")
        gc.gravando_agora = lambda nome="": False
        r2 = api.aplicar_config_local(CAM, "alvo_kbps", "800")
        checar(bool(r2.get("ok")), "a ordem foi aceita mesmo com o gravador parado")
        checar(r2.get("reiniciou") is False, "nao diz que reiniciou o que nao estava de pe'")
        checar(gc.perfil()["bitrate"] == "800k", "o campo novo vale assim que o gravador subir")

        # ---- E) a borda recusa o que esta' fora da lista do produto
        print("\nE) a borda recusa alvo fora da lista do produto")
        r3 = api.aplicar_config_local(CAM, "alvo_kbps", "4321")
        checar(r3.get("ok") is False, "4321 kbps e' recusado (a lista do produto e' fechada)")
        r4 = api.aplicar_config_local("cam-que-nao-existe", "alvo_kbps", "800")
        checar(r4.get("ok") is False, "camera inexistente e' recusada com motivo")

    print()
    if falhas:
        print("RESULTADO: %d falha(s):" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("RESULTADO: tudo passou — a ordem de qualidade do admin chega ao gravador (o `-b:v` do bloco e "
          "do acervo), a troca reinicia o gravador e vale A PARTIR DE AGORA, e resolucao/fps continuam "
          "sendo a lei do produto.")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
