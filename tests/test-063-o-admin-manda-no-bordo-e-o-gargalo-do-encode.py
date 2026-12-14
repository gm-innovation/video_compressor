#!/usr/bin/env python3
"""063 — O admin manda no bordo (fps e resolucao) e o encode por hardware com volta.

Prova de MESA (sem navegador e sem camera): sobe o `ground/api.py` de verdade num banco proprio e
chama a regra real da publicacao (`aplicar_config_local`), o `perfil()` do gravador
(`ground/gravacao_continua.py`) e o resolvedor do encoder (`ground/ingestao.py`).

Rodar:  python tests/test-063-o-admin-manda-no-bordo-e-o-gargalo-do-encode.py

O que a rodada entrega (dono, 14/12/2026, verbatim: *"precisamos garantir que o que o admin definir
sera' aplicado no bordo, tanto fps, quanto bitrate..."* + *"caso haja algum problema, precisamos
poder retornar a versao anterior"*):

  1) o `fps` publicado entra e fica em `config_local` (a fonte que o gravador e o envio leem);
  2) `fps` fora da faixa do produto (1-30) e' RECUSADO com o motivo — e o que ja' estava no ar NAO cai;
  3) a `resolucao` so' entra da lista do produto (640x480 / 1280x720 / 1920x1080);
  4) camera que nao existe nesta maquina e' recusada (nunca "achei que apliquei");
  5) o GRAVADOR obedece o que o admin publicou (`perfil()`), nao o ambiente;
  6) o ENCODE: `h264_qsv` quando da', `libx264` no fallback — e a VOLTA pelo ambiente
     (`LECSOR_ENCODE=libx264`) sem trocar o aplicativo.
"""
from __future__ import annotations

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
    api = carrega_modulo("api_da_063", RAIZ / "ground" / "api.py")
    api.inicializar()
    return api


def main() -> int:
    print("063 — o admin manda no bordo (fps/resolucao) e o encode por hardware.\n")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-063-"))
    api = carrega_api(tmp / "terra.db")
    banco = tmp / "terra.db"

    con = sqlite3.connect(str(banco))
    con.row_factory = sqlite3.Row
    con.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('lecsor','LECSOR')")
    con.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome) VALUES ('bancada','lecsor','Bancada')")
    con.execute("""INSERT OR REPLACE INTO cameras (id,embarcacao_id,rotulo,fluxo_id,local,ativo,alvo,tipo)
                   VALUES ('cam1','bancada','Cam','cam1','bordo',1,'800k','camera')""")
    con.commit()

    # --- 1) o fps publicado entra e fica -----------------------------------------------------------
    r = api.aplicar_config_local("cam1", "fps", "20")
    linha = con.execute("SELECT valor FROM config_local WHERE camera_id='cam1' AND chave='fps'").fetchone()
    exigir(r.get("ok") and linha and linha["valor"] == "20",
           f"1) o fps do admin entra e fica em config_local (ok={r.get('ok')} valor={linha and linha['valor']!r})")

    # --- 2) fps fora da faixa: RECUSA explicada, e o que ja' estava nao cai ------------------------
    r = api.aplicar_config_local("cam1", "fps", "60")
    exigir(not r.get("ok") and "faixa" in (r.get("motivo") or ""),
           f"2) fps 60 e' RECUSADO com o motivo ({r.get('motivo')!r})")
    for fora in ("0", "31", "-5", "abc"):
        rr = api.aplicar_config_local("cam1", "fps", fora)
        exigir(not rr.get("ok"), f"2b) fps {fora!r} nao entra")
    linha = con.execute("SELECT valor FROM config_local WHERE camera_id='cam1' AND chave='fps'").fetchone()
    exigir(linha["valor"] == "20", "2c) a recusa NAO sobrescreve o que ja' estava (o que esta' no ar nao cai)")

    # --- 3) a resolucao so' entra da lista do produto ----------------------------------------------
    for boa in ("640x480", "1280x720", "1920x1080"):
        r = api.aplicar_config_local("cam1", "resolucao", boa)
        exigir(r.get("ok"), f"3) a resolucao {boa} entra")
    r = api.aplicar_config_local("cam1", "resolucao", "3840x2160")
    exigir(not r.get("ok") and "lista" in (r.get("motivo") or ""),
           f"3b) resolucao fora da lista e' RECUSADA ({r.get('motivo')!r})")

    # --- 4) camera que nao existe nesta maquina e' recusada ----------------------------------------
    r = api.aplicar_config_local("cam-que-nao-existe", "fps", "30")
    exigir(not r.get("ok") and "nao existe" in (r.get("motivo") or ""),
           f"4) camera inexistente e' recusada, nunca 'apliquei' ({r.get('motivo')!r})")

    # --- 5) o GRAVADOR obedece o que o admin publicou ----------------------------------------------
    gc = carrega_modulo("gc_da_063", RAIZ / "ground" / "gravacao_continua.py")
    gc.camera_id = lambda: "cam1"           # a camera que este gravador segura (no bordo, o radar)
    api.aplicar_config_local("cam1", "fps", "15")
    api.aplicar_config_local("cam1", "resolucao", "640x480")
    p = gc.perfil()
    exigir(p["fps"] == "15" and p["resolucao"] == "640x480",
           f"5) o gravador le o admin, nao o ambiente (fps={p['fps']!r} resolucao={p['resolucao']!r})")
    exigir(p["bitrate"] == "800k", f"5b) o bitrate continua vindo do alvo do admin ({p['bitrate']!r})")

    # --- 6) o ENCODE: qsv quando da', libx264 no fallback, e a VOLTA pelo ambiente ------------------
    os.environ["LECSOR_ENCODE"] = "libx264"      # a "versao anterior" sem trocar o aplicativo
    ig = carrega_modulo("ing_da_063", RAIZ / "ground" / "ingestao.py")
    ig._qsv_ok = None
    exigir(ig.codec_do_envio("") == "libx264",
           "6) LECSOR_ENCODE=libx264 forca o software (a volta sem release novo)")
    ig._qsv_ok = None
    exigir(ig.codec_do_envio("h264_qsv") == "libx264",
           "6b) pedido de qsv sem qsv nesta maquina cai no libx264")
    args = ig.ajuste_encode("2500k", 30, "h264_qsv")
    exigir(args[:2] == ["-c:v", "h264_qsv"] and "nv12" in args and "2500k" in args,
           f"6c) ajuste_encode monta o h264_qsv ({' '.join(args[:6])} ...)")
    args = ig.ajuste_encode("2500k", 30, "libx264")
    exigir("libx264" in args and "nv12" not in args,
           "6d) ajuste_encode mantem o libx264 como estava (o fallback no MESMO pacote)")
    os.environ.pop("LECSOR_ENCODE", None)
    # 6e) e a publicacao do fps tambem chega ao VIVO: o `ligar_camera` le a mesma config_local
    fonte = (RAIZ / "ground" / "ingestao.py").read_text(encoding="utf-8", errors="replace")
    exigir("_publicados_do_cadastro(camera_id)" in fonte,
           "6e) o envio ao vivo le o fps/resolucao publicados (nao o '30' fixo)")

    # --- 7) o ORCAMENTO DE CARGA: recusa o envio novo em vez de derrubar o que esta' no ar ----------
    # O dono: "se colocarmos mais duas cameras gravando e transmitindo junto com o radar de oleo,
    # provavelmente vai travar tudo". O teto e' medido (qsv: ~4,5 fluxos 720p30 em tempo real -> 4).
    agora_utc = __import__("datetime").datetime.now(__import__("datetime").timezone.utc)
    con.execute("DELETE FROM ingestoes")
    for i, cam in enumerate(("cam1", "cam2")):
        con.execute("""INSERT INTO ingestoes (id,fluxo_id,camera_id,rotulo,fonte,tipo,estado,pid,atualizado_em)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    (910 + i, cam, cam, cam, f"dshow:{cam}", "camera", "no_ar", os.getpid(),
                     agora_utc.isoformat(timespec="seconds")))
    con.commit()
    ig.max_envios = lambda: 2
    exigir(ig.envios_vivos() == 2, f"7) conta os envios ao vivo de pe' ({ig.envios_vivos()})")
    r = ig.ao_vivo(tipo="camera", dispositivo="video=@device_pnp_QUE-NAO-EXISTE", rotulo="cam3",
                   fluxo_id="cam3")
    exigir("erro" in r and "teto de carga" in str(r.get("erro")),
           f"7b) no teto (2), o envio novo e' RECUSADO com o motivo ({str(r.get('erro'))[:60]!r}...)")
    exigir(ig.envios_vivos(exceto_camera="cam1") == 1,
           "7c) a propria camera fica de fora da conta (religar nao recusa a si mesma)")
    ig.max_envios = lambda: 4
    r = ig.ao_vivo(tipo="peixe", rotulo="x")
    exigir("erro" in r and "invalida" in str(r.get("erro")),
           "7d) o teto NAO substitui a validacao: tipo invalido continua sendo recusado primeiro")

    con.close()
    print()
    if falhas:
        print(f"VERMELHO — {len(falhas)} ponto(s) falhou/ falharam:")
        for f in falhas:
            print(" -", f)
        return 1
    print("TUDO VERDE — o admin manda no bordo e o encode tem volta.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
