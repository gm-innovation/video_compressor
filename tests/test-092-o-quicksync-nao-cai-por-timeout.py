"""074 (prova) — sonda do QuickSync: timeout NAO derruba o teto, e o encoder vigente e' declarado.

MEDIDO por Muse no PC de captura (DESKTOP-78DSH57, 28/12/2026 10:41): a sonda do `h264_qsv` estourou
timeout na SUBIDA do app, sob carga; o resultado ficou cacheado pelo processo inteiro (sem retry), o teto
caiu para o do software (2) e o bordo passou a RECUSAR envio — a Cam1 foi recusada com Radar e Cam2 no ar,
CPU a 100% por software. Rodando a MESMA sonda a mao, ela passa em 890 ms (720p em 857 ms), GPU Intel UHD
driver 31.0.101.2140: o hardware estava bom; quem falhou foi a sonda.

O que esta prova mede:
  (1) sonda que estoura timeout na PRIMEIRA tentativa e passa na segunda -> QuickSync VIGENTE e teto 6;
  (2) a recusa por teto RE-SONDA antes de recusar (mecanismo medido + ordem no codigo);
  (3) so' declara INDISPONIVEL com erro real e REPETIDO (3 tentativas), com o motivo nomeado;
  (4) a recusa por teto DECLARA encoder vigente, motivo da queda e teto vigente ("teto de 2" explicado);
  (5) a tela do bordo declara o encoder (`/api/bordo` publica `encode`, o painel mostra).

Tem de FALHAR antes do conserto (na base `HEAD`, um timeout na primeira tentativa derruba o teto para 2).
"""
from __future__ import annotations

import os
import pathlib
import subprocess as _subprocess
import sys
import types

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

os.environ["LECSOR_ENCODE"] = "h264_qsv"
os.environ["LECSOR_SONDAGENS_QSV"] = "3"
os.environ["LECSOR_SONDA_TIMEOUT"] = "1"
os.environ["LECSOR_ESPERAS_DA_SONDA"] = "0,0"        # a prova nao espera de verdade
os.environ.pop("LECSOR_MAX_ENVIOS", None)

import ingestao as ing  # noqa: E402

falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


class Falso:
    """Falso `subprocess` do modulo `ingestao` — conta as tentativas e responde o roteiro dado."""

    TimeoutExpired = _subprocess.TimeoutExpired

    def __init__(self, roteiro: list):
        self.roteiro = list(roteiro)
        self.chamadas = 0

    def run(self, *a, **k):
        self.chamadas += 1
        acao = self.roteiro[min(self.chamadas - 1, len(self.roteiro) - 1)]
        if acao == "timeout":
            raise _subprocess.TimeoutExpired(cmd="ffmpeg", timeout=1)
        if acao == "erro":
            return types.SimpleNamespace(returncode=1, stderr=b"Error creating a MFX session: device lost")
        return types.SimpleNamespace(returncode=0, stderr=b"")


def zera():
    ing._qsv_ok, ing._qsv_motivo, ing._qsv_ultimo_erro, ing._qsv_sondagens = None, "", "", 0


print("(1) timeout na PRIMEIRA tentativa e passa na segunda -> QuickSync VIGENTE (teto 6)")
zera()
falso = Falso(["timeout", "ok"])
ing.subprocess = falso
qsv = ing._qsv_funciona()
teto = ing.max_envios()
try:
    est = ing.estado_do_encode()
except AttributeError as e:
    print(f"  ...  MEDIDO: o codigo NAO tem `estado_do_encode` ({e})")
    est = {}
    falhas.append("o codigo nao declara o encoder vigente (estado_do_encode)")
print(f"  ...  sonda: {falso.chamadas} tentativa(s) -> qsv={qsv} teto={teto} "
      f"encoder={est.get('encoder')!r} medido={est.get('medido')}")
ok(teto == 6, f"o teto NAO caiu por causa do timeout (veio {teto} — 2 aqui e' o defeito de 28/12)")
ok(falso.chamadas == 2, f"a sonda TENTOU DE NOVO depois do timeout (2 tentativas, veio {falso.chamadas})")
ok(qsv is True, "o QuickSync e' declarado VIGENTE (o timeout nao derrubou o hardware)")
ok(est.get("teto") in (None, 6), f"o estado declara o teto do hardware (veio {est.get('teto')})")
ok(est.get("encoder") == "h264_qsv", f"o encoder vigente e' o QuickSync (veio {est.get('encoder')!r})")
ok(bool(est.get("texto")) and "QuickSync" in str(est.get("texto")), "o estado tem texto para a tela")
ok(ing.max_envios() == 6, f"max_envios() = 6 (veio {ing.max_envios()})  <- o defeito era 2")

print("\n(2) a recusa por teto RE-SONDA antes de recusar")
zera()
falso2 = Falso(["timeout", "erro", "erro"])
ing.subprocess = falso2
ing._qsv_funciona()                       # 1a sonda: 1 timeout + 2 erros -> INDISPONIVEL (teto 2)
ok(ing.max_envios() == 2, f"sem hardware o teto cai para 2 (veio {ing.max_envios()})")
falso3 = Falso(["ok"])                    # o hardware voltou: a re-sonda antes da recusa acha
ing.subprocess = falso3
est2 = ing.resondar_antes_de_recusar()
print(f"  ...  re-sonda antes de recusar -> hardware={est2.get('hardware')} teto={est2.get('teto')} "
      f"sondagens={est2.get('sondagens')}")
ok(falso3.chamadas >= 1, "a re-sonda RODOU antes de recusar")
ok(est2.get("hardware") is True and est2.get("teto") == 6,
   f"o teto volta a 6 com o QuickSync (veio teto={est2.get('teto')} hardware={est2.get('hardware')})")

fonte = (RAIZ / "ground" / "ingestao.py").read_text(encoding="utf-8")
pos_re = fonte.find("_est = resondar_antes_de_recusar()")     # a chamada, dentro do `ao_vivo`
pos_err = fonte.find("no teto de carga")                      # o retorno da recusa, logo depois
ok(pos_re > 0 and pos_err > pos_re, "no `ao_vivo` a re-sonda vem ANTES do retorno de recusa por teto")

print("\n(3) so' declara INDISPONIVEL com erro real e REPETIDO, nomeado")
zera()
falso4 = Falso(["erro", "erro", "erro"])
ing.subprocess = falso4
qsv4 = ing._qsv_funciona()
est4 = ing.estado_do_encode()
print(f"  ...  {falso4.chamadas} tentativas -> qsv={qsv4} teto={est4.get('teto')} "
      f"motivo={str(est4.get('motivo'))[:110]!r}")
ok(falso4.chamadas == 3, f"a sonda tentou as 3 vezes antes de desistir (veio {falso4.chamadas})")
ok(qsv4 is False, "sem hardware de verdade, declara software")
ok(est4.get("teto") == 2, f"o teto do software e' 2 (veio {est4.get('teto')})")
ok("MFX session" in str(est4.get("motivo") or "") or "rc=1" in str(est4.get("motivo") or ""),
   f"o motivo NOMEIA o erro real ({str(est4.get('motivo'))[:80]!r})")

print("\n(4) a recusa por teto declara encoder vigente, motivo e teto")
zera()
ing.subprocess = Falso(["erro", "erro", "erro"])
ing._qsv_funciona()
ing.envios_vivos = lambda **k: 6          # ja' sao 6 no ar: o teto do software (2) e' estourado
r = ing.ao_vivo(tipo="sintetica", fluxo_id="cam-1", camera_id="cam-1")
erro = str((r or {}).get("erro") or "")
print(f"  ...  erro -> {erro[:200]!r}")
ok("teto de carga" in erro and "(2 envios" in erro, "recusa por teto declarado, com o numero")
ok("Encoder vigente" in erro, "a recusa DECLARA o encoder vigente")
ok("software" in erro, "diz que o encoder vigente e' o software")
ok("motivo do software" in erro and ("MFX" in erro or "rc=1" in erro),
   "e da' o MOTIVO da queda (teto de 2 nunca aparece sem explicacao)")

print("\n(5) a tela do bordo declara o encoder")
front = (RAIZ / "bordo" / "index.html").read_text(encoding="utf-8")
ok("data-encoder" in front, "o painel do bordo marca o encoder vigente (data-encoder)")
ok("encoder vigente" in front, "o painel do bordo diz 'encoder vigente'")
api = (RAIZ / "ground" / "api.py").read_text(encoding="utf-8")
ok("_encode_do_bordo" in api and '"encode":' in api, "o `/api/bordo` publica o encode")
ok("estado_do_encode" in api, "o `/api/bordo` le' o estado do encode do produto")

print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou — o timeout da sonda nao derruba o teto (ha retry e re-sonda antes de "
      "recusar), so' declara indisponivel com erro real e repetido, e o encoder vigente, o motivo e o teto "
      "aparecem na recusa e na tela")
