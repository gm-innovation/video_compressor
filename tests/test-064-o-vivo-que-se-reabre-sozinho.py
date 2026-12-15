#!/usr/bin/env python3
"""064 — A queda do ao vivo: o vivo que se reabre sozinho e o vigia que NAO encerra a toa.

Prova de MESA (sem navegador e sem camera): chama a regra REAL do vigia de terra (`_vigiar_uma_vez`),
a medida do mediamtx (`_fluxo_no_ar_neste_lado`) e as funcoes do agente do bordo
(`ground/agente_de_ordens.py`: `_no_ar_medido`, `_chamar_local`, `_reconciliar`).

Rodar:  python tests/test-064-o-vivo-que-se-reabre-sozinho.py

O que a rodada entrega (dono, 14/12/2026):
  * D1 — *"se for por um problema interno, ele tem que se reconectar o mais rapido possivel"*:
    o `ligados.json` NAO e' a palavra final — quem manda e' a MEDICAO (o mediamtx);
  * a queda medida no bordo: so' as paths `gravador-…` no ar, nenhuma `cam-…`, e o vigia de terra
    fechando a sessao como `sem_sinal` com o bordo publicando.

Checagens:
  1) `_fluxo_no_ar_neste_lado` mede o mediamtx (ready + faixas), nunca palpite;
  2) o vigia NAO encerra por "sem resposta" a sessao cuja imagem JA' chega (o defeito medido);
  3) o bordo que NAO entrega continua sendo encerrado (sem regressao da 062);
  4) `_reconciliar` SOLTA e REABRE o vivo cujo `ffmpeg` morreu;
  5) `_chamar_local` repete o soco cujo 1o pedido deu timeout;
  6) `_no_ar_medido` repete a medida cujo 1o pedido deu timeout.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import os
import pathlib
import sqlite3
import sys
import tempfile
import types

RAIZ = pathlib.Path(__file__).resolve().parents[1]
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


def carrega_api(banco: pathlib.Path):
    os.environ["LECSOR_BANCO"] = str(banco)
    os.environ["PYTHONIOENCODING"] = "utf-8"
    os.environ["LECSOR_SEM_AMBIENTE"] = "1"
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_DESTINO_SRT"):
        os.environ.pop(k, None)
    api = carrega_modulo("api_da_064", RAIZ / "ground" / "api.py")
    api.inicializar()
    return api


def abre_sessao(con, cam: str, *, criada_h: float, bat_h: float, termina_h: float,
                estado: str = "pedida") -> str:
    agora = dt.datetime.now(dt.timezone.utc)

    def em(h):
        return (agora + dt.timedelta(hours=h)).isoformat(timespec="seconds")

    tid = f"t-{cam}-{estado}"
    con.execute("""INSERT OR REPLACE INTO transmissoes
                   (id,seq,embarcacao_id,camera_id,fluxo_id,usuario_email,segundos_max,criada_em,
                    batimento_em,termina_em,encerrada_em,estado,motivo,gravando)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,0)""",
                (tid, 1, "bancada", cam, cam, "cliente@lecsor.test", 900, em(criada_h), em(bat_h),
                 em(termina_h), "", estado, ""))
    con.commit()
    return tid


def _ordem_entregue_hum(api, con, tid: str) -> None:
    """Poe a ordem `iniciar` da sessao como ENTREGUE ha 2 h (o caso medido: `entregue`, sem atendida)."""
    o = api.enfileirar_ordem("bancada", "cam1", "cam1", "iniciar", "teste 064", transmissao_id=tid)
    velho = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=2)).isoformat(timespec="seconds")
    con.execute("UPDATE ordens_do_bordo SET estado='entregue', entregue_em=? WHERE id=?", (velho, o["id"]))
    con.commit()


def main() -> int:
    print("064 — a queda do ao vivo: o vivo que se reabre e o vigia que nao encerra a toa.\n")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-064-"))
    api = carrega_api(tmp / "terra.db")
    banco = tmp / "terra.db"

    con = sqlite3.connect(str(banco))
    con.row_factory = sqlite3.Row
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('lecsor','LECSOR')")
    con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES ('bancada','lecsor','Bancada')")
    con.execute("""INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo,alvo,tipo)
                   VALUES ('cam1','bancada','Cam','cam1','bordo',1,'800k','camera')""")
    con.commit()

    # --- 1) a medida do mediamtx (nunca palpite) ---------------------------------------------------
    api.caminhos_do_mediamtx = lambda *a, **k: {"cam1": {"ready": True, "tracks": ["H264"], "bytesReceived": 9}}
    exigir(api._fluxo_no_ar_neste_lado("cam1") is True,
           "1) fluxo publicado (ready + faixas) conta como NO AR")
    api.caminhos_do_mediamtx = lambda *a, **k: {"cam1": {"ready": False, "tracks": []}}
    exigir(api._fluxo_no_ar_neste_lado("cam1") is False, "1b) ready=False e' 'nao esta no ar'")
    api.caminhos_do_mediamtx = lambda *a, **k: {"outra-path": {"ready": True}}
    exigir(api._fluxo_no_ar_neste_lado("cam1") is False,
           "1c) mediamtx RESPONDEU e a path esta' ausente -> 'nao esta no ar'")
    api.caminhos_do_mediamtx = lambda *a, **k: {}
    exigir(api._fluxo_no_ar_neste_lado("cam1") is None,
           "1d) nenhum mediamtx respondeu -> NAO MEDI (o timeout NAO vira queda)")
    exigir(api._fluxo_no_ar_neste_lado("") is None, "1e) sem fluxo nao mede nada")

    # --- 2) o vigia NAO encerra a sessao cuja imagem JA' chega (o defeito medido) -------------------
    tid = abre_sessao(con, "cam1", criada_h=-0.02, bat_h=0.0, termina_h=+0.5, estado="pedida")
    _ordem_entregue_hum(api, con, tid)
    api.caminhos_do_mediamtx = lambda *a, **k: {"cam1": {"ready": True, "tracks": ["H264"]}}
    api._vigiar_uma_vez()
    linha = con.execute("SELECT estado,motivo FROM transmissoes WHERE id=?", (tid,)).fetchone()
    exigir(linha["estado"] == "pedida",
           f"2) a imagem no ar e a sessao DENTRO da janela -> NAO e' encerrada por 'sem resposta' "
           f"(estado={linha['estado']!r})")
    con.execute("DELETE FROM transmissoes")
    con.execute("DELETE FROM ordens_do_bordo")
    con.commit()

    # --- 2b) a JANELA de recuperacao (T007): publicando ALEM dela, encerra pela regra e diz o motivo --
    tid = abre_sessao(con, "cam1", criada_h=-1, bat_h=0.0, termina_h=+0.5, estado="pedida")
    _ordem_entregue_hum(api, con, tid)
    api.caminhos_do_mediamtx = lambda *a, **k: {"cam1": {"ready": True, "tracks": ["H264"]}}
    api._vigiar_uma_vez()
    linha = con.execute("SELECT estado,motivo FROM transmissoes WHERE id=?", (tid,)).fetchone()
    exigir(linha["estado"] == "sem_sinal" and "janela" in (linha["motivo"] or ""),
           f"2b) publicando ALEM da janela de {api.JANELA_RECUPERACAO_S}s a sessao encerra e o motivo diz "
           f"a regra (estado={linha['estado']!r} motivo={(linha['motivo'] or '')[:60]!r})")
    con.execute("DELETE FROM transmissoes")
    con.execute("DELETE FROM ordens_do_bordo")
    con.commit()

    # --- 3) o bordo que NAO entrega continua sendo encerrado (sem regressao) ------------------------
    tid = abre_sessao(con, "cam1", criada_h=-1, bat_h=0.0, termina_h=+0.5, estado="pedida")
    _ordem_entregue_hum(api, con, tid)
    api.caminhos_do_mediamtx = lambda *a, **k: {}   # nada publicado
    api._vigiar_uma_vez()
    linha = con.execute("SELECT estado,motivo FROM transmissoes WHERE id=?", (tid,)).fetchone()
    exigir(linha["estado"] == "sem_sinal" and "sem resposta" in (linha["motivo"] or ""),
           f"3) sem o fluxo no ar, a sessao segue sendo encerrada 'sem_sinal' "
           f"(estado={linha['estado']!r} motivo={(linha['motivo'] or '')[:40]!r}...)")
    con.execute("DELETE FROM transmissoes")
    con.execute("DELETE FROM ordens_do_bordo")
    con.commit()
    con.close()

    # ---------------------------------------------------------------- o agente do bordo (a 064)
    ag = carrega_modulo("ag_da_064", RAIZ / "ground" / "agente_de_ordens.py")
    import time as _t  # noqa: E402
    ag.time = types.SimpleNamespace(sleep=lambda *a, **k: None, time=_t.time, monotonic=_t.monotonic,
                                    strftime=_t.strftime)
    ag._log = lambda *a, **k: None                 # nada de escrever log no repo de teste
    ag._salvar_ligados = lambda: None
    ag.LIGADOS.clear()
    ag.LIGADOS["cam1"] = {"camera_id": "cam1", "desde": 0.0}

    # --- 4) `_reconciliar` solta e reabre o vivo morto ---------------------------------------------
    chamadas: list[str] = []
    _chamar_local_orig = ag._chamar_local          # a 5) exercita a FUNCAO REAL, nao o duble da 4)
    ag._chamar_local = lambda local, acao, cam_id, *a, **k: (chamadas.append(acao),
                                                             (200, {"ok": True, "fluxo_id": cam_id}))[1]
    fluxo = ag._reconciliar("cam1", "http://127.0.0.1:8085", "cam1")
    exigir(chamadas[:2] == ["desligar", "iniciar"] and fluxo == "cam1",
           f"4) o vivo morto e' SOLTO e REABERTO ({chamadas} -> {fluxo!r})")
    exigir(ag.LIGADOS.get("cam1", {}).get("desde", 0) > 0,
           "4b) e a memoria `LIGADOS` e' reescrita com o carimbo novo (nao fica o antigo)")

    # --- 5) `_chamar_local`: um timeout no 1o soco nao e' a resposta final --------------------------
    ag._chamar_local = _chamar_local_orig
    n = {"i": 0}

    def _http_timeout(*a, **k):
        n["i"] += 1
        if n["i"] == 1:
            raise TimeoutError("timed out")
        return (200, {"ok": True, "fluxo_id": "cam1"})

    ag._http = _http_timeout
    s, r = ag._chamar_local("http://127.0.0.1:8085", "iniciar", "cam1")
    exigir(s == 200 and r.get("ok") and n["i"] == 2,
           f"5) o timeout do 1o pedido e' REPETIDO e a 2a tentativa vale ({s}, tentativas={n['i']})")

    # --- 6) `_no_ar_medido`: um timeout no 1o soco nao vira "sem medida" ----------------------------
    class _Resp:
        def __init__(self, b): self._b = b
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return self._b

    m = {"i": 0}

    def _urlopen(url, timeout=None):
        m["i"] += 1
        if m["i"] == 1:
            raise TimeoutError("timed out")
        return _Resp(b'{"items":[{"name":"cam1","ready":true,"tracks":["H264"],"bytesReceived":1}]}')

    ag.urllib = types.SimpleNamespace(request=types.SimpleNamespace(urlopen=_urlopen))
    medido = ag._no_ar_medido("cam1")
    exigir(medido is True and m["i"] == 2,
           f"6) o timeout do mediamtx e' REPETIDO e a 2a tentativa MEDE ({medido}, tentativas={m['i']})")

    # --- 7) o painel do bordo: "transmitindo" e' a MEDIDA, nao o desejo (o `ligados.json`) ----------
    class _FakeBordo:
        def _no_ar_do_bordo(self):
            return [{"fluxo": "cam-1", "camera_id": "cam1", "desde": "", "ordem": ""}]

        def _gravacoes_do_bordo(self):
            return []

    api._fluxo_no_ar_neste_lado = lambda f: False
    linhas = api.Handler._processos_do_bordo(_FakeBordo())
    exigir(len(linhas) == 1 and linhas[0]["transmitindo"] is False and linhas[0]["desejo"] is True
           and linhas[0]["estado"] == "parado",
           "7) o painel diz 'parado' quando o `ligados.json` diz ligado mas o mediamtx nao tem a path"
           f" ({linhas[0]['estado'] if linhas else 'sem linha'})")
    api._fluxo_no_ar_neste_lado = lambda f: True
    linhas = api.Handler._processos_do_bordo(_FakeBordo())
    exigir(linhas[0]["transmitindo"] is True and linhas[0]["estado"] == "transmitindo",
           f"7b) com a path no mediamtx a coluna volta para 'no ar' ({linhas[0]['estado'] if linhas else '?'})")

    # --- 8) T001: a ausencia so' e' confirmada em 3 medicoes SEGUIDAS -------------------------------
    ag._FALTA_SEGUIDA.clear()
    r1 = ag._confirmar_ausencia("cam1", False)
    r2 = ag._confirmar_ausencia("cam1", False)
    r3 = ag._confirmar_ausencia("cam1", False)
    exigir((r1, r2, r3) == (False, False, True),
           f"8) a ausencia so' confirma na 3a medicao seguida ({r1},{r2},{r3})")
    ag._FALTA_SEGUIDA.clear()
    ag._confirmar_ausencia("cam1", None) or ag._confirmar_ausencia("cam1", False)
    exigir(ag._confirmar_ausencia("cam1", False) is False,
           "8b) um timeout (None) ZERA a serie: o timeout nao e' queda")

    # --- 9) T004: o freio (espera 5/15/30/60 s e teto de 5 por camera em 10 min) --------------------
    ag._FREIO.clear()
    t0 = 1000.0
    ok1, _ = ag._deixo_reabrir("cam1", t0)
    ag._anotar_reabertura("cam1", t0)
    ok2, motivo2 = ag._deixo_reabrir("cam1", t0 + 3)
    ok3, _ = ag._deixo_reabrir("cam1", t0 + 6)
    exigir(ok1 is True and ok2 is False and "espera" in motivo2 and ok3 is True,
           f"9) a espera progressiva segura a reabertura ({ok1},{ok2},{ok3})")
    ag._FREIO.clear()
    for i in range(ag.TETO_REABERTURAS):
        ag._anotar_reabertura("cam1", t0 + i)
    ok4, motivo4 = ag._deixo_reabrir("cam1", t0 + 6)
    exigir(ok4 is False and "teto" in motivo4,
           f"9b) no teto de {ag.TETO_REABERTURAS} reaberturas em 10 min entra em cooldown ({motivo4})")

    print()
    if falhas:
        print(f"VERMELHO — {len(falhas)} ponto(s) falhou/ falharam:")
        for f in falhas:
            print(" -", f)
        return 1
    print("TUDO VERDE — o vivo se reabre sozinho e o vigia nao encerra quem esta' no ar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
