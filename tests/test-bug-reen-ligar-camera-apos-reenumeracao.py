#!/usr/bin/env python3
"""BUG-20261216-REEN — o `ligar_camera` reusa a fonte do ULTIMO envio e ignora o cadastro.

Prova de MESA (sem camera e sem ffmpeg): carrega o modulo REAL (`ground/ingestao.py`), chama o
`ligar_camera` REAL com um banco FALSO e olha o que ele entrega ao `ao_vivo`.

O defeito medido (16/12/2026, relato do Muse): a placa de captura USB REENUMERA quando o Windows
religa o dispositivo — o sufixo da instancia muda (`&0` vira `&1`). A varredura atualizou o cadastro
da Cam2 para `&1`, mas o `ligar` continuou abrindo o seletor VELHO (`&0`) herdado do ultimo envio, e
o ffmpeg morreu com `Error opening input files: I/O error` em laco.

Checagens (o que a revisao do Muse exigiu):
  1) o seletor HERDADO (`@device_pnp_...`) so' e' dado como vivo se ELE estiver na lista —
     nome amigavel NAO prova (duas placas iguais aparecem com o mesmo nome);
  2) sem cadastro diferente nao se paga a listagem (`listar_dispositivos` roda ffmpeg com 60 s);
  3) cadastro diferente + seletor herdado morto -> o `ao_vivo` recebe o SELETOR DO CADASTRO;
  4) cadastro ausente -> nao troca no escuro (usa o herdado);
  5) ffmpeg fora do PATH (lista vazia) -> nao troca no escuro (usa o herdado);
  6) a lista tem CACHE CURTO (15 s): a rajada do mesmo pedido paga uma listagem so';
  7) quando o herdado e' um NOME (nao um seletor), o nome vivo continua valendo.

Rodar:  python tests/test-bug-reen-ligar-camera-apos-reenumeracao.py
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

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


# O seletor unico por dispositivo, como o ffmpeg o escreve (`Alternative name`) — o que muda na
# reenumeracao e' o sufixo da instancia: `&0` (antigo, morto) -> `&1` (atual).
PNP = "@device_pnp_\\\\?\\usb#vid_534d&pid_2109&mi_00#5&1ae02f07&{}&0000#{{e5323777-f976-4f5b-9b55-b94699c46e44}}\\global"
PNP_VELHO = PNP.format("0")
PNP_NOVO = PNP.format("1")
NOME_IGUAL = "USB Video Device"          # duas placas iguais aparecem com ESTE nome


def lista(*itens):
    """A lista que o `listar_dispositivos()` devolve: nomes + (nome, seletor) por dispositivo."""
    return {"video": [n for n, _ in itens],
            "audio": [],
            "dispositivos": [{"video": n, "seletor": s} for n, s in itens],
            "padrao": "", "maquina": "bancada"}


class _Linha(dict):
    def keys(self):
        return list(super().keys())


class _Cursor:
    def __init__(self, linha):
        self._linha = linha

    def fetchone(self):
        return _Linha(self._linha) if self._linha is not None else None


class _Banco:
    """Um banco do bordo de mentira: so' as duas consultas que o `ligar_camera` faz."""

    def __init__(self, cam, ult):
        self.cam, self.ult = cam, ult

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, params=()):
        if "FROM cameras" in sql:
            return _Cursor(self.cam)
        if "FROM ingestoes" in sql:
            return _Cursor(self.ult)
        return _Cursor(None)


CAM = {"id": "cam-02", "rotulo": "Cam2", "fluxo_id": "cam-02", "embarcacao_id": "b1", "ip": "",
       "alvo": ""}
ULT = {"fonte": "dshow:" + PNP_VELHO, "dispositivo": PNP_VELHO, "tipo": "camera",
       "resolucao": "1280x720", "fps_alvo": 30, "bitrate_alvo": "1500k"}


def main() -> int:
    print("REEN — o ligar_camera depois da reenumeracao da placa USB.\n")
    ing = carrega_modulo("ing_do_reen", RAIZ / "ground" / "ingestao.py")
    _agora_real = ing._dispositivos_agora     # o cache real: os casos 1-5 trocam, o 6 devolve

    # ---- andaimes: nada toca o banco de verdade, o ffmpeg ou a placa --------------------------
    ing._migrar_uma_vez = lambda: None
    ing.licenca_bloqueia_captura = lambda: ""
    ing._publicados_do_cadastro = lambda camera_id: {}
    entregues: list[str] = []
    ing.ao_vivo = lambda **kw: (entregues.append(str(kw.get("dispositivo"))),
                                {"ok": True, "fluxo_id": "cam-02"})[1]

    def com_banco(ult=ULT, cam=CAM):
        ing.conexao = lambda: _Banco(cam, ult)

    def zera_cache():
        ing._CACHE_DISP["d"], ing._CACHE_DISP["t"] = None, 0.0

    # ---- 1) nome amigavel NAO prova a existencia do seletor ------------------------------------
    vistos = {"n": 0}

    def lista_so_o_novo(recarregar=False):
        vistos["n"] += 1
        return lista((NOME_IGUAL, PNP_NOVO))

    ing._dispositivos_agora = lista_so_o_novo
    zera_cache()
    exigir(ing._seletor_ainda_existe(PNP_VELHO) is False,
           "1a) o seletor herdado `&0` NAO esta na lista (so' o `&1`) -> morto (nao troca o nome pelo seletor)")
    exigir(ing._seletor_ainda_existe(PNP_NOVO) is True,
           "1b) o seletor `&1` esta na lista -> vivo")
    exigir(ing._seletor_ainda_existe(NOME_IGUAL) is True,
           "1c) quando o herdado e' um NOME e o nome esta' vivo, vale (nao forca reabrir)")

    # ---- 2) cadastro IGUAL ao herdado: nao paga a listagem -------------------------------------
    ing._dispositivo_cadastrado = lambda camera_id: PNP_VELHO
    vistos["n"] = 0
    zera_cache()
    com_banco()
    entregues.clear()
    ing.ligar_camera("cam-02")
    exigir(vistos["n"] == 0,
           "2) cadastro igual ao herdado -> NAO consulta a lista (listar_dispositivos roda ffmpeg de 60 s)")
    exigir(entregues and entregues[-1] == PNP_VELHO, "2b) e o vivo recebe o proprio seletor herdado")

    # ---- 3) cadastro DIFERENTE + herdado morto -> manda o CADASTRO -----------------------------
    ing._dispositivo_cadastrado = lambda camera_id: PNP_NOVO
    vistos["n"] = 0
    zera_cache()
    com_banco()
    entregues.clear()
    ing.ligar_camera("cam-02")
    exigir(entregues and entregues[-1] == PNP_NOVO,
           "3) seletor `&0` morto + cadastro `&1` -> o vivo abre o SELETOR DO CADASTRO (caso medido no bordo)")
    exigir(vistos["n"] == 1, "3b) e a lista foi consultada UMA vez")

    # ---- 4) cadastro ausente -> nao troca no escuro --------------------------------------------
    ing._dispositivo_cadastrado = lambda camera_id: ""
    zera_cache()
    com_banco()
    entregues.clear()
    ing.ligar_camera("cam-02")
    exigir(entregues and entregues[-1] == PNP_VELHO,
           "4) sem cadastro, mantem o seletor herdado (nao troca no escuro)")

    # ---- 5) ffmpeg fora do PATH (lista vazia) -> nao troca no escuro ---------------------------
    ing._dispositivo_cadastrado = lambda camera_id: PNP_NOVO
    ing._dispositivos_agora = lambda recarregar=False: {"video": [], "audio": [], "padrao": "",
                                                        "erro": "ffmpeg nao encontrado nesta maquina (PATH)"}
    zera_cache()
    com_banco()
    entregues.clear()
    ing.ligar_camera("cam-02")
    exigir(entregues and entregues[-1] == PNP_VELHO,
           "5) sem lista (ffmpeg fora do PATH) -> mantem o herdado: sem medicao nao se troca o dispositivo")

    # ---- 6) a lista tem cache curto (o `_dispositivos_agora` DE VERDADE, so' o ffmpeg e' falso) --
    ing._dispositivos_agora = _agora_real
    chamadas = {"n": 0}
    ing.listar_dispositivos = lambda: (chamadas.__setitem__("n", chamadas["n"] + 1),
                                       lista((NOME_IGUAL, PNP_NOVO)))[1]
    zera_cache()
    ing._dispositivos_agora()
    ing._dispositivos_agora()
    ing._dispositivos_agora()
    exigir(chamadas["n"] == 1,
           f"6) 3 consultas seguidas -> {chamadas['n']} chamada(s) ao ffmpeg (cache de {getattr(ing, 'CACHE_DISP_S', '?')}s)")
    exigir(getattr(ing, "CACHE_DISP_S", None) == 15.0,
           f"6b) o cache declarado e' de 15 s (achei {getattr(ing, 'CACHE_DISP_S', '?')})")
    ing._dispositivos_agora(recarregar=True)
    exigir(chamadas["n"] == 2, "6c) `recarregar=True` refaz a consulta (nao fica preso ao cache)")

    print()
    if falhas:
        print(f"VERMELHO — {len(falhas)} ponto(s) falhou/ falharam:")
        for f in falhas:
            print(" -", f)
        return 1
    print("TUDO VERDE — o ligar_camera acha o seletor vivo depois da reenumeracao, sem pagar "
          "listagem quando nao precisa.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
