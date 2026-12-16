#!/usr/bin/env python3
"""BUG-20261216-PCAP — a placa de captura que DORME (quadro preto) e o agente do BORDO que NAO a reabre.

Prova de MESA (sem navegador e sem camera): carrega o modulo REAL do agente do bordo
(`ground/agente_de_ordens.py`) e chama o `aplicar_flag` REAL.

O defeito medido (16/12/2026): o leitor do quadro preto so' existia no `__main__` do
`ground/enviar_para_vps.py` — o script de BANCADA —, e o PC de captura NAO sobe esse processo
(processos medidos no bordo: `api.py`, `agente_de_ordens.py`, `gravacao_continua.py` (2x),
`repasse.py` (3x) e os `ffmpeg`; nenhum `enviar_para_vps.py`). O `blackdetect` roda e escreve o
lateral `...quadro-preto`, mas ninguem le': o agente de ordens so' reabria quando a path SUMIA do
mediamtx, e o preto mantem a path `ready`. Logo a camera dorme, a tela fica preta e o sistema NAO
reage. O dono: *"a placa de captura dormiu, tem que resetar ela pra religar! isso já havia sido
corrigido"*.

Checagens (COMPORTAMENTO, nao assinatura — o `aplicar_flag` REAL tem de reabrir sozinho):
  1) preto CONTINUO desta sessao no lateral -> o agente REABRE a camera;
  2) quadro NORMAL (o ultimo evento e' `black_end`) -> NAO reabre;
  3) lateral VELHO, de sessao anterior (mtime ANTES do inicio da sessao) -> NAO reabre
     (nunca reabrir camera saudavel por causa de um `black_start` orfao);
  4) preto que ja' dura muito (cena legitimamente escura, noite/lente tampada) -> NAO reabre;
  5) os limiares declarados no plano: 30 s CONTINUOS de preto e janela de 120 s para o INICIO do preto.

Rodar:  python tests/test-bug-pcap-a-placa-de-captura-dorme.py
"""
from __future__ import annotations

import importlib.util
import os
import pathlib
import sqlite3
import sys
import tempfile
import time

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))
falhas: list[str] = []


def exigir(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def carrega_modulo(nome: str, caminho: pathlib.Path):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[nome] = mod
    spec.loader.exec_module(mod)
    return mod


PRETO = ("frame:0    pts:0       pts_time:0\n"
         "lavfi.black_start pts:0 pts_time:0\n")
NORMAL = (PRETO + "lavfi.black_end pts:100 pts_time:3.3\n")


def main() -> int:
    print("PCAP — a placa de captura que dorme: o agente do bordo tem de reabrir sozinho.\n")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-pcap-"))
    banco = tmp / "bordo.db"
    os.environ["LECSOR_BANCO"] = str(banco)
    con = sqlite3.connect(str(banco))
    con.execute("CREATE TABLE ingestoes (id INTEGER PRIMARY KEY, fluxo_id TEXT, log TEXT, estado TEXT)")
    con.commit()
    con.close()

    ag = carrega_modulo("ag_da_pcap", RAIZ / "ground" / "agente_de_ordens.py")
    ag._log = lambda *a, **k: None
    ag._salvar_ligados = lambda: None
    ag._ligado = lambda cam_id: "cam1" if cam_id == "cam1" else ""
    ag._no_ar_medido = lambda f: True          # a path esta' `ready` no mediamtx: e' o caso da placa dormindo
    ag._confirmar_ausencia = lambda f, m: False
    reabertos: list[str] = []
    ag._reconciliar = lambda cam_id, local, fluxo: (reabertos.append(cam_id), "cam1")[1]

    def monta(conteudo: str, mtime_ha: float, desde_ha: float) -> None:
        """Escreve o lateral + a linha do banco e arma a sessao. `*_ha` = segundos ATRAS."""
        log = tmp / f"cam1-{int(time.time() * 1000)}.log"
        log.write_text("", encoding="utf-8")
        side = log.with_suffix(".quadro-preto")
        side.write_text(conteudo, encoding="utf-8")
        os.utime(side, (time.time() - mtime_ha, time.time() - mtime_ha))
        c = sqlite3.connect(str(banco))
        c.execute("DELETE FROM ingestoes")
        c.execute("INSERT INTO ingestoes (fluxo_id, log, estado) VALUES ('cam1', ?, 'no_ar')", (str(log),))
        c.commit()
        c.close()
        ag.LIGADOS.clear()
        ag._FREIO.clear()
        ag.LIGADOS["cam1"] = {"camera_id": "cam1", "desde": time.time() - desde_ha}

    def roda() -> bool:
        reabertos.clear()
        ag.aplicar_flag([{"camera_id": "cam1", "desejo": "ligar"}],
                        "http://127.0.0.1:8765", "http://127.0.0.1:8765", "tok", "bancada")
        return bool(reabertos)

    # --- 1) o preto CONTINUO desta sessao reabre --------------------------------------------------
    monta(PRETO, mtime_ha=31, desde_ha=100)
    exigir(roda() is True,
           "1) preto continuo de 31 s, DESTA sessao -> o agente REABRE a camera sozinho")

    # --- 2) quadro normal NAO reabre --------------------------------------------------------------
    monta(NORMAL, mtime_ha=31, desde_ha=100)
    exigir(roda() is False, "2) quadro normal (ultimo evento `black_end`) -> NAO reabre")

    # --- 3) lateral VELHO (sessao anterior) NAO reabre ---------------------------------------------
    monta(PRETO, mtime_ha=50, desde_ha=30)
    exigir(roda() is False,
           "3) `black_start` orfao de sessao ANTERIOR (mtime ANTES do inicio da sessao) -> NAO reabre")

    # --- 4) preto longo (cena legitimamente escura) NAO reabre ------------------------------------
    monta(PRETO, mtime_ha=600, desde_ha=2000)
    exigir(roda() is False,
           "4) preto que ja' dura 10 min (cena escura de verdade) -> NAO reabre")

    # --- 5) os limiares declarados no plano --------------------------------------------------------
    exigir(getattr(ag, "PRETO_CONTINUO_S", None) == 30.0 and getattr(ag, "PRETO_JANELA_S", None) == 120.0,
           f"5) limiares: preto continuo {getattr(ag, 'PRETO_CONTINUO_S', '?')}s e janela "
           f"{getattr(ag, 'PRETO_JANELA_S', '?')}s (o 023 usava 2 s)")

    print()
    if falhas:
        print(f"VERMELHO — {len(falhas)} ponto(s) falhou/ falharam:")
        for f in falhas:
            print(" -", f)
        return 1
    print("TUDO VERDE — o agente do bordo reabre a placa que dorme, e nao reabre camera saudavel.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
