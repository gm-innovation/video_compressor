#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O DISPOSITIVO DE VIDEO POR CAMERA (feature Reversa 010, F4).

O plano aprovado da 010, F4 item 1: *"O gravador vira N instancias (uma por dispositivo), cada uma com o
seu acervo, o seu indice e a sua fita"*. O estado (pid, desejo, pasta dos blocos) ja' e' por camera; o
que faltava era o DISPOSITIVO: o de video e' o recurso EXCLUSIVO — se a segunda instancia receber o
mesmo do radar, o `dshow` do ffmpeg nao abre e a camera nova nao grava.

Esta prova usa o `ground/api.py` DE VERDADE (o servidor do bordo numa porta livre + um banco novo, o
mesmo caminho dos outros testes do bordo) com DUAS cameras no cadastro — o radar e a FLIR, cada uma com
o dispositivo dela — e mede quem responde o que, e o que o GRAVADOR pede.

    python tests/test-dispositivo-por-camera.py
"""
from __future__ import annotations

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
RADAR = "cam-radar-01"
FLIR = "cam-flir-01"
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
                    "VALUES (?,'emb-teste','Radar de oleo','fluxo-r','1','','radar')", (RADAR,))
        con.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,ativo,alvo,tipo) "
                    "VALUES (?,'emb-teste','FLIR da proa','fluxo-f','1','','flir')", (FLIR,))
        con.execute("INSERT OR REPLACE INTO config_local (camera_id,chave,valor,atualizado_em) "
                    "VALUES (?,'dispositivo','CameraDoRadar',datetime('now'))", (RADAR,))
        con.execute("INSERT OR REPLACE INTO config_local (camera_id,chave,valor,atualizado_em) "
                    "VALUES (?,'dispositivo','CameraDaFlir',datetime('now'))", (FLIR,))
        con.commit()
    finally:
        con.close()


def principal() -> int:  # noqa: C901
    print("O dispositivo de video por camera (feature 010, F4)")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        pasta = Path(tmp)
        env = dict(os.environ)
        env["LECSOR_BANCO"] = str(pasta / "pipeline.db")
        env["LECSOR_GRAVACOES_DIR"] = str(pasta / "gravacoes")
        env["LECSOR_SEM_AMBIENTE"] = "1"
        env["LECSOR_LICENCA"] = str(pasta / "licenca.json")
        env["LECSOR_LADO_TERRA_API"] = "http://127.0.0.1:1"
        env["LECSOR_HD_DIR"] = str(pasta / "hd")
        env.pop("LECSOR_HD_DISPOSITIVO", None)      # sem o atalho de bancada: quem responde e' o cadastro
        env.pop("LECSOR_HD_CAMERA", None)
        env.pop("LECSOR_HD_CAMERAS", None)
        (pasta / "licenca.json").write_text(json.dumps(LICENCA, ensure_ascii=False), encoding="utf-8")

        proc = subir(env)              # o servidor cria o ESQUEMA do banco novo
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

        print("\nA) A API — quem responde, de acordo com o nome que a instancia pede")
        sem = api.dispositivo_do_radar()
        checar(sem.get("dispositivo") == "CameraDoRadar",
               "sem nome: o dispositivo do radar do cadastro (o comportamento de sempre, intacto)")
        checar(sem.get("camera") == RADAR, f"e ele diz de QUE camera e' ({sem.get('camera')})")

        por_id = api.dispositivo_do_radar(FLIR)
        checar(por_id.get("dispositivo") == "CameraDaFlir",
               "pelo ID da camera: cada instancia recebe o dispositivo DELA (era o que faltava da F4)")
        checar(por_id.get("camera") == FLIR, f"e diz de qual camera veio ({por_id.get('camera')})")

        por_tipo = api.dispositivo_do_radar("flir")
        checar(por_tipo.get("dispositivo") == "CameraDaFlir",
               "pelo TIPO (`flir`), que e' como a instalacao nomeia a camera nova")

        nome_que_nao_existe = api.dispositivo_do_radar("cam-que-nao-existe")
        checar(nome_que_nao_existe.get("dispositivo") == "" and "cam-que-nao-existe" in str(nome_que_nao_existe.get("motivo")),
               "camera fora do cadastro: VAZIO com o motivo (nunca um dispositivo 'mais ou menos')")

        print("\nB) O GRAVADOR — cada instancia pergunta pelo dispositivo DA CAMERA DELA")
        os.environ["LECSOR_HD_CAMERA"] = FLIR
        gc._RESOLUCAO["valor"] = None
        cad = gc._do_cadastro()
        checar(cad.get("dispositivo") == "CameraDaFlir",
               f"com `LECSOR_HD_CAMERA={FLIR}`, o cadastro responde o dispositivo da FLIR")
        checar(gc.resolucao(recarregar=True).get("dispositivo") == "CameraDaFlir",
               "e a resolucao do gravador usa esse (a camera fisica da instancia)")

        os.environ["LECSOR_HD_CAMERA"] = RADAR
        gc._RESOLUCAO["valor"] = None
        checar(gc._do_cadastro().get("dispositivo") == "CameraDoRadar",
               "trocando para a instancia do radar, ela recebe o dispositivo do RADAR")

        os.environ.pop("LECSOR_HD_CAMERA", None)
        gc._RESOLUCAO["valor"] = None
        checar(gc._do_cadastro().get("dispositivo") == "CameraDoRadar",
               "sem a variavel (o bordo instalado): o radar de sempre — nada muda para quem ja' grava")

    print()
    if falhas:
        print("RESULTADO: %d falha(s):" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    print("RESULTADO: tudo passou — o dispositivo de video e' resolvido POR CAMERA (pelo id, pelo tipo ou "
          "pelo de sempre) e cada instancia do gravador pede o dela.")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
