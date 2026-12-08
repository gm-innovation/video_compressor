#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O TRECHO VEM DA CAMERA DO PEDIDO (rodada 034).

Dono, 08/12/2026, com a tela do app na frente: *"selecionei a outra câmera na tela app>Gravações e abre
o radar de óleo, não a imagem da outra câmera"*.

Medido no lado terra (`hd_catalogo`): os NOMES dos blocos são iguais nas duas câmeras (o nome é o
relógio) — `bloco-20261208-153900.mp4` = **11.203.013 B** no radar e **3.771.680 B** na `USB Video (1)`.
O pedido na fila estava CERTO (`camera_id = cam-…534d…`, a `USB Video (1)`); quem errava era o bordo:
`ground/agente_de_ordens.py` procurava o bloco em `g.diretorio()/nome` — a pasta PLANA (a do radar) —
sem olhar a câmera do pedido, e o arquivo de mesmo nome do radar era o enviado.

Aqui se prova, contra a pasta de verdade (mesmo nome nos dois lugares, conteúdos diferentes):

  A) o pedido da 2ª câmera envia os BYTES DELA (não os do radar, que têm o mesmo nome);
  B) com a câmera do radar, o caminho continua sendo a pasta plana de sempre (D-04);
  C) `nome_da_camera_do_cadastro` traduz o id do radar de volta para "radar" (senão o pedido do radar
     cairia em `blocos/<id>` e não na pasta plana).

    python tests/test-o-trecho-vem-da-camera-certa.py
"""
from __future__ import annotations

import http.server
import json
import os
import pathlib
import sys
import tempfile
import threading

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
falhas: list[str] = []

CAM1 = "radar"                 # a câmera de sempre (pasta plana)
CAM2 = "USB Video (1)"         # a segunda câmera (blocos/<slug>)
NOME_DO_BLOCO = "bloco-20261208-153900.mp4"
NOVO = "bloco-20261208-154000.mp4"
BYTES_RADAR = b"R" * 2048      # o bloco do radar (no defeito, era ELE que ia no pedido da 2a)
BYTES_CAM2 = b"C" * 777        # o bloco da segunda câmera


def exigir(cond, texto):
    print(("  OK   " if cond else "  FALHA ") + texto)
    if not cond:
        falhas.append(texto)


class TerraFalso(http.server.BaseHTTPRequestHandler):
    """O /api/hd/trecho do lado terra: guarda o que o bordo MANDOU."""

    recebido: list = []

    def do_POST(self):  # noqa: N802 — o nome do stdlib
        n = int(self.headers.get("Content-Length") or 0)
        dados = self.rfile.read(n)
        TerraFalso.recebido.append({"caminho": self.path, "bytes": dados})
        corpo = json.dumps({"ok": True}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *a):  # silencio
        pass


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-trecho-"))
    hd = tmp / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    os.environ["LECSOR_HD_DIR"] = str(hd)
    os.environ["LECSOR_HD_CAMERAS"] = f"{CAM1},{CAM2}"
    os.environ.pop("LECSOR_ACERVO", None)
    os.environ["LECSOR_LADO_TERRA_API"] = ""
    sys.path.insert(0, str(GROUND))
    import gravacao_continua as g  # noqa: PLC0415
    import agente_de_ordens as ag  # noqa: PLC0415

    print("A) AS DUAS PASTAS COM O MESMO NOME DE BLOCO (o defeito mora aqui)")
    plano = g.pasta_dos_blocos(CAM1)
    segunda = g.pasta_dos_blocos(CAM2)
    exigir(plano == hd, f"a câmera 'radar' grava na pasta plana ({plano.name})")
    exigir(segunda != plano and segunda.name == "blocos" or segunda.parent.name == "blocos"
           or "blocos" in str(segunda), f"a 2ª câmera tem pasta própria ({segunda})")
    for d in (plano, segunda):
        d.mkdir(parents=True, exist_ok=True)
    # o bloco pedido + um mais NOVO (senão o bordo acha que o bloco da hora ainda está gravando)
    (plano / NOME_DO_BLOCO).write_bytes(BYTES_RADAR)
    (plano / NOVO).write_bytes(b"R" * 16)
    (segunda / NOME_DO_BLOCO).write_bytes(BYTES_CAM2)
    (segunda / NOVO).write_bytes(b"C" * 16)
    exigir((plano / NOME_DO_BLOCO).read_bytes() == BYTES_RADAR
           and (segunda / NOME_DO_BLOCO).read_bytes() == BYTES_CAM2,
           "mesmo nome, conteúdos diferentes nas duas pastas (o radar 2048 B, a 2ª 777 B)")

    print("B) O PEDIDO DA 2ª CÂMERA LEVA OS BYTES DELA (era o bloco do radar)")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), TerraFalso)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    ag._gravacao_continua = lambda: g  # type: ignore[assignment]
    ag.atender_pedidos(base, "token", "bancada",
                       [{"id": "p1", "camera_id": CAM2, "arquivo": NOME_DO_BLOCO}])
    srv.shutdown()
    enviados = [r for r in TerraFalso.recebido if r["caminho"].startswith("/api/hd/trecho")]
    exigir(len(enviados) == 1, f"o bordo mandou 1 trecho (veio {len(enviados)})")
    dado = enviados[0]["bytes"] if enviados else b""
    exigir(dado == BYTES_CAM2,
           f"os bytes são da 2ª câmera ({len(BYTES_CAM2)} B) — veio {len(dado)} B "
           + ("(os do RADAR!)" if dado == BYTES_RADAR else ""))
    exigir(dado != BYTES_RADAR, "e NÃO o bloco do radar, que tem o mesmo nome")

    print("C) O ID DO RADAR VOLTA A SER 'radar' (a pasta plana de sempre)")
    exigir(g.nome_da_camera_do_cadastro(CAM1) == CAM1, "o nome já interno do radar fica 'radar'")
    id_do_radar = (g.resolucao().get("camera") or "").strip()
    if id_do_radar:
        exigir(g.nome_da_camera_do_cadastro(id_do_radar) == CAM1,
               f"o id do cadastro ({id_do_radar[:28]}…) volta a ser 'radar' — é a pasta PLANA")
        exigir(g.pasta_dos_blocos(g.nome_da_camera_do_cadastro(id_do_radar)) == plano,
               "e a pasta dele continua sendo a plana (o acervo instalado não muda — D-04)")
    else:
        print("     (sem cadastro nesta bancada: a tradução do id ficou só no nome literal)")
    exigir(g.nome_da_camera_do_cadastro(CAM2) == CAM2, "a 2ª câmera não é traduzida (segue o nome dela)")
    print()
    if falhas:
        print(f"FALHOU — {len(falhas)} prova(s): " + "; ".join(falhas[:4]))
        return 1
    print("O-TRECHO-VEM-DA-CAMERA-CERTA_OK — o pedido da 2a camera leva o bloco DELA")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
