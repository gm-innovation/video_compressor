#!/usr/bin/env python3
"""A CAMERA DO GRAVADOR TEM DE LER O RELE' (E NUNCA SOLTAR O DISPOSITIVO) — prova da rodada 058.

Dono, 11/12/2026 (verbatim): "estrou tentando testar a câmera do radar de óleo e não está rodando!" e
"pro cliente também não está subindo a imagem do radar de óleo, é um problema crítico!".

Medido nos logs do PC de captura (D:\\log), 11/12/2026:
  * `…vid-345f…-1796994561.log` (10:09) e `…-1796997288.log` (10:54):
      `Could not run graph (sometimes caused by a device already in use by other application)` —
      o vivo abriu o `video=@device_pnp_…vid_345f…`, que o GRAVADOR ja' segurava;
  * `repasse-…-345f….log`: o envio do rele' ao terra medido (`saida 1285 kbps`) para no MESMO minuto
      (10:54:49), e nunca volta;
  * `ingestoes` 207 DO TERRA alimentava a tela do CLIENTE com "esta maquina nao e' a de captura".

A causa: `ligar_camera` NAO passava o `camera_id` do cadastro para o `ao_vivo` — e sem ele o vivo nao
sabia que a camera era a do gravador, caia em `liberar_camera()` (que mata quem segura o dispositivo) e
abria o `dshow` direto. A regra do produto ("gravar e transmitir ao mesmo tempo") so' vale pelo RELE'.

O que se mede aqui (sem rede, sem camera):

  1) `ligar_camera` passa `camera_id=cam["id"]` para o `ao_vivo` (o cadastro, nunca o `fluxo_id`);
  2) a camera do GRAVADOR nunca passa por `liberar_camera` — nem com o laco caido (`_camera_do_gravador`);
  3) com o gravador de pe', a fonte do vivo e' o RELE' da camera CERTA (`_args_fonte_viva`);
  4) o `resumo(nome)` publica o rele' DA CAMERA (`fluxo_do_relay(nome)`/`url_do_relay(nome)`);
  5) o `/api/cameras` do terra conta o motivo pelo ESTADO DO BORDO e nao mostra o recado local
     "esta maquina nao e' a de captura" (o cliente lia o defeito do terra como se fosse do bordo).

    python tests/test-radar-do-gravador-le-o-rele.py
"""
from __future__ import annotations

import pathlib
import re
import sys
import types

RAIZ = pathlib.Path(__file__).resolve().parents[1]
GROUND = RAIZ / "ground"
falhas: list[str] = []


def checar(nome: str, cond: bool, detalhe: str = "") -> None:
    print(("  OK   " if cond else "  FALHA") + f" {nome}" + (f" — {detalhe}" if detalhe else ""))
    if not cond:
        falhas.append(nome)


def fonte(rel: str) -> str:
    return (GROUND / rel).read_text(encoding="utf-8", errors="replace")


# ---------------------------------------------------------------------------------------------------
print("\n1) o `ligar_camera` passa o ID DO CADASTRO para o `ao_vivo`")
ing = fonte("ingestao.py")
m = re.search(r"def ligar_camera\(.*?\n(?=def )", ing, re.S)
bloco = m.group(0) if m else ""
# a chamada CERTA: a do `tipo="camera"` (o `dshow`), nao a da camera de rede (que ja' levava o id)
m2 = re.search(r'return ao_vivo\(tipo="camera".*?embarcacao_id=cam\["embarcacao_id"\][^\n]*\)', bloco, re.S)
chamada = m2.group(0) if m2 else ""
checar("a chamada do dshow (tipo=\"camera\") leva `camera_id=cam[\"id\"]`",
       'camera_id=cam["id"]' in chamada, "sem ele o vivo nao reconhece a camera do gravador")

# ---------------------------------------------------------------------------------------------------
print("\n2) a camera do GRAVADOR nunca passa por `liberar_camera` (a regra dura)")
ordem_rele = ing.find('if tipo == "camera" and _rele_do_gravador(camera_id):')
ordem_dura = ing.find('elif tipo == "camera" and _camera_do_gravador(camera_id):')
ordem_livre = ing.find('elif tipo == "camera":\n        # a webcam do Windows (dshow) so abre UMA vez.')
checar("existe a regra dura da camera do gravador", ordem_dura > 0)
checar("a regra dura vem ANTES do caminho que chama `liberar_camera`",
       -1 < ordem_rele < ordem_dura < ordem_livre,
       f"rele={ordem_rele} dura={ordem_dura} livre={ordem_livre}")
_trecho = "\n".join(l for l in ing[ordem_dura:ordem_livre].splitlines() if not l.strip().startswith("#"))
checar("o caminho da regra dura NAO chama `liberar_camera`",
       "liberar_camera(" not in _trecho)

# ---------------------------------------------------------------------------------------------------
print("\n3) com o gravador de pe', a fonte do vivo e' o RELE' da camera certa")
sys.path.insert(0, str(GROUND))
fake = types.ModuleType("gravacao_continua")
CHAMADAS: dict[str, list] = {"url_do_relay": [], "dono_da_camera": [], "nome": []}
fake.relay_ligado = lambda: True
ALVO = "cam-device-pnp-usb-vid-345f"


def _dono(cam):
    CHAMADAS["dono_da_camera"].append(cam)
    return str(cam or "") == ALVO


def _nome_do_cadastro(cam):
    return "radar" if str(cam or "").startswith("cam-device-pnp-usb-vid-345f") else "outra-camera"


fake.dono_da_camera = _dono
fake.url_do_relay = lambda cam="": (CHAMADAS["url_do_relay"].append(cam),
                                    f"rtsp://127.0.0.1:8554/gravador-{cam or 'radar'}")[1]
fake.fluxo_do_relay = lambda cam="": f"gravador-{cam or 'radar'}"
fake.cameras_de_gravacao = lambda: ["radar"]
fake.nome_da_camera_do_cadastro = _nome_do_cadastro
fake.gravador_de_pe = lambda nome="": True
sys.modules["gravacao_continua"] = fake
try:
    import ingestao  # noqa: E402
    args = ingestao._args_fonte_viva("camera", "video=xxx", "1280x720", 30, camera_id="cam-device-pnp-usb-vid-345f")
    checar("a fonte montada e' o RELE' (rtsp no mediamtx local), nunca `-f dshow`",
           "rtsp://" in " ".join(args) and "-f" not in args[:3] and "dshow" not in " ".join(args),
           f"args={' '.join(args)}")
    checar("o rele' pedido foi o DA CAMERA", CHAMADAS["url_do_relay"] == ["cam-device-pnp-usb-vid-345f"],
           f"{CHAMADAS['url_do_relay']}")
    checar("`_camera_do_gravador` reconhece a camera do gravador",
           ingestao._camera_do_gravador("cam-device-pnp-usb-vid-345f") is True)
    checar("`_camera_do_gravador` NAO reconhece camera alheia",
           ingestao._camera_do_gravador("cam-de-outra-maquina") is False)
except Exception as e:  # noqa: BLE001
    checar("importar `ingestao` e medir a fonte do vivo", False, f"{type(e).__name__}: {e}")

# ---------------------------------------------------------------------------------------------------
print("\n4) o `resumo(nome)` publica o rele' DA CAMERA (nao o da camera de sempre)")
gco = fonte("gravacao_continua.py")
checar("`relay_fluxo` passa o `nome`", 'fluxo_do_relay(nome) if relay_ligado()' in gco)
checar("`relay_url` passa o `nome`", 'url_do_relay(nome) if relay_ligado()' in gco)
checar("`gravador_de_pe` passa o `nome`", 'gravador_de_pe(nome)' in gco.replace("def gravador_de_pe(nome", ""))

# ---------------------------------------------------------------------------------------------------
print("\n5) o `/api/cameras` conta o motivo pelo ESTADO DO BORDO")
api = fonte("api.py")
# A prova nasceu em 058 lendo a string literal `SELECT estado, motivo FROM estado_bordo`; em 073/D7
# (`66b2bd1`) a mesma consulta passou a trazer mais colunas (gravando/gravando_medido/atualizado_em) e a
# assercao literal virou vermelha SEM o codigo ter piorado — a intencao (o motivo sai do `estado_bordo`,
# por camera) continuava verdadeira. Aqui a prova mede a INTENCAO, nao o texto de uma versao.
checar("o motivo le' o `estado_bordo` da camera (a fonte e' o bordo, nao a tabela local do terra)",
       bool(re.search(r"FROM estado_bordo\s+WHERE camera_id=\?[^\)]*ORDER BY atualizado_em DESC", api)))
checar('o bordo dizendo "no ar" com o fluxo ausente vira MEDIDA, nao "no ar"',
       "mas o fluxo não chegou ao terra" in api)
checar('o recado local "nao e\' a de captura" NAO vai para a tela do cliente',
       'ult["erro"] and "de captura" not in ult["erro"]' in api)
checar("o recado local continua sendo o ULTIMO recurso (nao sumiu)",
       "nenhum envio registrado para esta câmera" in api)

# ---------------------------------------------------------------------------------------------------
print()
if falhas:
    print(f"FALHOU: {len(falhas)} — " + "; ".join(falhas))
    sys.exit(1)
print("TUDO VERDE (o radar do gravador le' o rele' da camera dele e o cliente nao le' o defeito do terra)")
