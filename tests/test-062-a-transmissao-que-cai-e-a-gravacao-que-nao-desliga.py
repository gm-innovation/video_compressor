#!/usr/bin/env python3
"""062 — A transmissão que cai sozinha ("ninguém assistindo") e a gravação que não desliga.

Prova de MESA (sem navegador): sobe o `ground/api.py` de verdade num banco próprio e chama a regra
real do tempo e do batimento (`_vigiar_uma_vez`), a decisão do desejo do bordo (`_desejo_das_cameras`)
e a leitura do que a tela mostra.

Rodar:  python tests/test-062-a-transmissao-que-cai-e-a-gravacao-que-nao-desliga.py

As duas regras do dono (14/12/2026, verbatim: *"são as duas coisas, se sair da tela por mais de 60s
desliga a transmissão, e se bater o tempo determinado, também para a transmissão"*):

  1) SEGURA o que tem de segurar: sessão com batimento EM DIA e dentro do tempo NÃO cai;
  2) sai da tela > 60 s  -> encerra, e o motivo NOMEIA a regra;
  3) bate o tempo        -> encerra, e o motivo NOMEIA a regra;
  4) [O DEFEITO] o desejo do bordo (o que o bordo lê e o que a tela pinta) tem de trazer o MOTIVO REAL
     do último encerramento, não o genérico "ninguem esta' assistindo" (`ground/api.py:898`).
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import os
import pathlib
import sqlite3
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
falhas: list[str] = []


def exigir(cond, texto):
    print(("OK   " if cond else "FALHA ") + texto)
    if not cond:
        falhas.append(texto)


def carrega_api(banco: pathlib.Path):
    os.environ["LECSOR_BANCO"] = str(banco)
    os.environ["PYTHONIOENCODING"] = "utf-8"
    os.environ["LECSOR_SEM_AMBIENTE"] = "1"
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_DESTINO_SRT"):
        os.environ.pop(k, None)
    spec = importlib.util.spec_from_file_location("api_da_062", RAIZ / "ground" / "api.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["api_da_062"] = mod
    spec.loader.exec_module(mod)
    mod.inicializar()
    return mod


def abre_sessao(con, cam: str, *, criada_h: float, bat_h: float, termina_h: float,
                estado: str = "no_ar", motivo: str = "") -> str:
    """Grava uma sessão com os relógios deslocados `h` horas no PASSADO."""
    agora = dt.datetime.now(dt.timezone.utc)

    def em(h):
        return (agora + dt.timedelta(hours=h)).isoformat(timespec="seconds")

    tid = f"t-{cam}-{int(abs(bat_h) * 1000)}"
    con.execute("""INSERT OR REPLACE INTO transmissoes
                   (id,seq,embarcacao_id,camera_id,fluxo_id,usuario_email,segundos_max,criada_em,
                    batimento_em,termina_em,encerrada_em,estado,motivo,gravando)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,0)""",
                (tid, 1, "bancada", cam, cam, "cliente@lecsor.test", 900, em(criada_h), em(bat_h),
                 em(termina_h), "", estado, motivo))
    con.commit()
    return tid


def main() -> int:
    print("062 — a transmissão que cai sozinha e o motivo que a tela mostra.\n")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-062-"))
    api = carrega_api(tmp / "terra.db")
    banco = tmp / "terra.db"

    con = sqlite3.connect(str(banco))
    con.row_factory = sqlite3.Row
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('lecsor','LECSOR')")
    con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES ('bancada','lecsor','Bancada')")
    for cam in ("cam1", "cam2"):
        con.execute("""INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo,alvo,tipo)
                       VALUES (?,?,'Cam','?','bordo',1,'800k','camera')""".replace("'?'", "?"), (cam, "bancada", cam))
    con.commit()

    # --- 1) o que tem de segurar: batimento em dia e dentro do tempo -----------------------------
    abre_sessao(con, "cam1", criada_h=-0.02, bat_h=0.0, termina_h=+0.2)
    api._vigiar_uma_vez()
    linha = con.execute("SELECT estado,motivo FROM transmissoes WHERE camera_id='cam1'").fetchone()
    exigir(linha["estado"] in ("pedida", "no_ar"),
           f"1) a sessao com batimento em dia e dentro do tempo NAO cai ({linha['estado']} / {linha['motivo']!r})")
    con.execute("DELETE FROM transmissoes")
    con.commit()

    # --- 2) saiu da tela > 60 s -> encerra, e o motivo nomeia a regra ----------------------------
    abre_sessao(con, "cam1", criada_h=-0.5, bat_h=-0.05, termina_h=+0.5)   # batimento 3 min velho
    api._vigiar_uma_vez()
    linha = con.execute("SELECT estado,motivo FROM transmissoes WHERE camera_id='cam1'").fetchone()
    exigir(linha["estado"] == "encerrada" and "60 s" in (linha["motivo"] or ""),
           f"2) sair da tela > 60 s encerra e o motivo NOMEIA a regra dos 60 s ({linha['motivo']!r})")
    con.execute("DELETE FROM transmissoes")
    con.commit()

    # --- 3) bateu o tempo -> encerra, e o motivo nomeia a regra ----------------------------------
    abre_sessao(con, "cam1", criada_h=-1, bat_h=0.0, termina_h=-0.01)      # termina_em no passado
    api._vigiar_uma_vez()
    linha = con.execute("SELECT estado,motivo FROM transmissoes WHERE camera_id='cam1'").fetchone()
    exigir(linha["estado"] == "expirada" and "tempo" in (linha["motivo"] or ""),
           f"3) bater o tempo encerra e o motivo NOMEIA a regra do tempo ({linha['motivo']!r})")
    con.execute("DELETE FROM transmissoes")
    con.commit()

    # --- 4) O DEFEITO: o desejo do bordo tem de trazer o MOTIVO REAL -----------------------------
    # Caso real medido no terra (14/12/2026): a sessao morreu com "a tela do cliente foi fechada".
    abre_sessao(con, "cam2", criada_h=-0.5, bat_h=-0.5, termina_h=+0.5,
                estado="encerrada", motivo="a tela do cliente foi fechada")
    desejos = {d.get("camera_id"): d for d in api._desejo_das_cameras("bancada")}
    do_cam2 = desejos.get("cam2", {})
    exigir("a tela do cliente foi fechada" in str(do_cam2.get("motivo")),
           "4) [DEFEITO] o desejo traz o MOTIVO REAL do encerramento, nao o generico "
           f"(desejo={do_cam2.get('desejo')!r} motivo={do_cam2.get('motivo')!r})")

    # --- 5) o painel do admin NAO pode afirmar "no ar" antes de um quadro ---------------------------
    # `admin/admin.js` (abrirPlayerAoVivo): o aviso vira "no ar" no evento `playing` do video; antes
    # dele diz o que e' verdade ("conectando…") — era esse aviso sincrono o verde em cima do preto.
    js = (RAIZ / "admin" / "admin.js").read_text(encoding="utf-8", errors="replace")
    # 074/F5 2a metade (28/12/2026): a assinatura virou `ligar = (medido)` — a janela so' escreve
    # "conectando…" com a medida do mediamtx. A prova le a assinatura vigente e a antiga.
    _i = js.find("const ligar = (medido) => {")
    if _i < 0:
        _i = js.find("const ligar = () => {")
    corpo = js[_i:].split("{", 1)[1].split("\n  };", 1)[0]
    exigir("'playing'" in corpo and "conectando" in corpo
           and corpo.index("conectando") < corpo.index("Video.ligar"),
           "5) o painel so' vira 'no ar' depois do 1o quadro (`playing`), nunca antes")

    # --- 6) [DEFEITO Fase 4] `_quem_segura` casa o DISPOSITIVO, nao "qualquer envio vivo" -----------
    # Medido no bordo (DESKTOP-78DSH57, 14/12/2026): o `api.log` acusou
    # `a fonte do fluxo "...37f" esta em uso por "Cam2"` quando a Cam2 abre o `...253`. A varredura
    # devolvia QUALQUER envio vivo; agora so' o que segura a MESMA fonte.
    import qualidade as q
    con.execute("DELETE FROM ingestoes")
    con.execute("""INSERT INTO ingestoes (id,fluxo_id,camera_id,rotulo,fonte,tipo,estado,pid,atualizado_em)
                   VALUES (901,'cam2','cam2','Cam2',?,'camera','no_ar',?,?)""",
                ("dshow:@device_pnp_...253", os.getpid(),
                 dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")))
    con.commit()
    dono = q._quem_segura({"tipo": "camera", "fonte": "dshow:@device_pnp_...253"})
    exigir(bool(dono) and dono.get("id") == 901,
           "6a) _quem_segura acha o dono quando a FONTE e' a mesma (...253)")
    outro = q._quem_segura({"tipo": "camera", "fonte": "dshow:@device_pnp_...37f"})
    exigir(outro is None,
           "6b) [DEFEITO] _quem_segura NAO acusa a Cam2 pela fonte da Cam1 (...37f != ...253)")

    con.close()
    print()
    if falhas:
        print(f"VERMELHO — {len(falhas)} defeito(s) provado(s):")
        for f in falhas:
            print(" -", f)
        return 1
    print("TUDO VERDE — as duas regras do dono disparam e o motivo real chega na tela.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
