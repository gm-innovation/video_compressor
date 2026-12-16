#!/usr/bin/env python3
"""BUG-20261216-IDLO — o agente repete `camera nao encontrada` em laco: IDs do terra que nao existem aqui.

Prova de MESA (sem bordo e sem rede): carrega o modulo REAL (`ground/agente_de_ordens.py`) e chama o
`aplicar_flag` REAL com a API local e o HTTP falseados — so' o CAMINHO da divergencia e' exercitado.

O defeito medido (16/12/2026, relato do Muse): o lado terra pede `cam-01`, `cam-02` e
`cam-device-pnp-usb-vid-0408-...`, que NAO existem no cadastro do bordo. A cada ciclo (~4 s de 11:28 a
12:04) o agente chamava a API local e escrevia `NAO consegui ligar a camera ... (camera nao
encontrada)`: laco sem freio, divergencia que ninguem declarava e ID que ninguem alinhava.

Checagens (o que a revisao do Muse exigiu):
  1) a divergencia e' declarada UMA vez: 4 ciclos com a MESMA versao do desejo -> 1 chamada a API local;
  2) versao NOVA (o terra mexeu no pedido) -> tenta de novo;
  3) TTL (`TTL_DIVERGENCIA_S`): vencido o prazo, confere de novo sem precisar reiniciar o bordo;
  4) a prova e' o CODIGO estruturado da API local, nao a frase (o texto fica so' como rede);
  5) falha TRANSITORIA nao entra como divergencia (o agente continua tentando todo ciclo);
  6) a divergencia sobe no estado contado ao terra;
  7) o codigo tem de existir de verdade na API local (`ground/ingestao.py`).

Rodar:  python tests/test-bug-idlo-divergencia-de-id-sem-laco.py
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


class _Cursor:
    def fetchone(self):
        return None


class _Banco:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, params=()):
        return _Cursor()


def main() -> int:
    print("IDLO — divergencia de ID: declarar uma vez, sem laco e sem engolir falha transitoria.\n")
    ag = carrega_modulo("ag_do_idlo", RAIZ / "ground" / "agente_de_ordens.py")

    # ---- andaimes: nada liga camera, nada fala com o terra -------------------------------------
    ag._log = lambda *a, **k: None
    ag._salvar_ligados = lambda: None
    ag._ligado = lambda cam_id: ""                 # nada esta' no ar aqui
    ag._no_ar_medido = lambda fluxo: None
    ag._confirmar_ausencia = lambda fluxo, medido: False
    ag._gravando_a_bordo = lambda cam: None
    ag._http = lambda *a, **k: None                # o estado vai ao terra: aqui nao interessa
    ag.DIVERGENCIAS_DE_ID.clear()

    chamadas: list[str] = []
    resposta = {"erro": "camera nao encontrada", "codigo": "camera_nao_encontrada"}

    def local_divergente(local, acao, cam_id, tentativas=2):
        chamadas.append(cam_id)
        return (422, dict(resposta))

    ag._chamar_local = local_divergente
    pedido = lambda versao: [{"camera_id": "cam-02", "desejo": "ligar", "versao": versao}]

    # ---- 1) a MESMA versao em 4 ciclos: uma chamada so' ----------------------------------------
    r = ag.aplicar_flag(pedido(7), "http://local", "http://terra", "tok", "emb1")
    for _ in range(3):
        r = ag.aplicar_flag(pedido(7), "http://local", "http://terra", "tok", "emb1")
    exigir(len(chamadas) == 1,
           f"1) 4 ciclos com a MESMA versao do desejo -> {len(chamadas)} chamada a API local (o laco virou declaracao)")
    exigir(r["acoes"] and r["acoes"][0].get("ok") is False and r["acoes"][0].get("divergencia") is True,
           "1b) a acao segue `ok: false` mas marcada como divergencia (nao como falha nova)")
    exigir(r["reais"] and r["reais"][0].get("divergencia") is True,
           "1c) e a divergencia sobe no estado contado ao terra")

    # ---- 2) versao NOVA -> tenta de novo -------------------------------------------------------
    ag.aplicar_flag(pedido(8), "http://local", "http://terra", "tok", "emb1")
    exigir(len(chamadas) == 2,
           f"2) versao nova do desejo -> tenta de novo ({len(chamadas)} chamadas)")

    # ---- 3) TTL vencido -> confere de novo sem reiniciar ---------------------------------------
    ttl = getattr(ag, "TTL_DIVERGENCIA_S", None)
    exigir(ttl == 600.0, f"3a) o TTL declarado e' de 600 s (achei {ttl})")
    ag.DIVERGENCIAS_DE_ID["cam-02"]["t"] -= 601
    ag.aplicar_flag(pedido(8), "http://local", "http://terra", "tok", "emb1")
    exigir(len(chamadas) == 3,
           f"3b) TTL vencido -> reconfere sem reiniciar o bordo ({len(chamadas)} chamadas)")

    # ---- 4) a prova e' o CODIGO, nao a frase ---------------------------------------------------
    ag.DIVERGENCIAS_DE_ID.clear()
    resposta.clear()
    resposta.update({"erro": "a camera 'cam-02' nao faz parte deste cadastro",   # texto SEM a frase antiga
                     "codigo": "camera_nao_encontrada"})
    chamadas.clear()
    r = ag.aplicar_flag(pedido(9), "http://local", "http://terra", "tok", "emb1")
    exigir(len(chamadas) == 1 and r["reais"][0].get("divergencia") is True,
           "4) a divergencia e' provada pelo CODIGO estruturado (a frase mudou e continua sendo reconhecida)")
    ag.aplicar_flag(pedido(9), "http://local", "http://terra", "tok", "emb1")
    exigir(len(chamadas) == 1, "4b) e continua sendo declarada uma vez so'")

    # ---- 5) falha TRANSITORIA nao engole a tentativa ------------------------------------------
    ag.DIVERGENCIAS_DE_ID.clear()
    chamadas.clear()

    def local_fora_do_ar(local, acao, cam_id, tentativas=2):
        chamadas.append(cam_id)
        return (0, {"erro": "nao alcancei a API local (TimeoutError: timed out)"})

    ag._chamar_local = local_fora_do_ar
    for _ in range(3):
        r = ag.aplicar_flag(pedido(10), "http://local", "http://terra", "tok", "emb1")
    exigir(len(chamadas) == 3,
           f"5) falha transitoria (API local fora do ar) NAO vira divergencia: o agente tenta TODO ciclo ({len(chamadas)} chamadas)")
    exigir(r["reais"][0].get("divergencia") is not True, "5b) e o estado nao marca divergencia")

    # ---- 6) o codigo tem de existir na API local (CHG-002) -------------------------------------
    ing = carrega_modulo("ing_do_idlo", RAIZ / "ground" / "ingestao.py")
    ing._migrar_uma_vez = lambda: None
    ing.licenca_bloqueia_captura = lambda: ""
    ing.conexao = lambda: _Banco()
    saida = ing.ligar_camera("cam-que-nao-existe")
    exigir(saida.get("codigo") == "camera_nao_encontrada",
           f"6) `ligar_camera` de ID inexistente devolve o codigo estruturado (veio: {saida!r})")

    print()
    if falhas:
        print(f"VERMELHO — {len(falhas)} ponto(s) falhou/ falharam:")
        for f in falhas:
            print(" -", f)
        return 1
    print("TUDO VERDE — a divergencia de ID e' declarada uma vez, provada por codigo e sem laco.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
