"""074 F8 (prova) — o ENCODER tem card proprio, e a ATENCAO tem motivo nomeado na mesma linha.

Medido no aceite da 0.88.0 (Muse, 28/12/2026 12:48): "encoder vigente: QuickSync (hardware) — teto de 6
envio(s) ao vivo ao mesmo tempo" aparecia SOLTO em verde entre os cards, quebrando a grade (foto do dono).
A linha nasce em `painel.appendChild(encLinha)` com `className='fraco'`, FORA de qualquer card
(`bordo/index.html:1123-1133`).

Registro que fica: o painel dizia "Maquina em atencao" com ponto verde e nada transmitindo, sem nomear o
motivo (`bordo/index.html:894-908`). Dono: *"se esta' em atencao, o motivo tem que estar nomeado na mesma
linha; se nao ha' motivo, nao e' atencao."*

Esta prova mede:
  (1) o encoder entra como CARD no painel (nao ha' texto solto) e o marcador `data-encoder` continua;
  (2) o encoder e o TETO aparecem escritos dentro do card (nada de "teto de ?" sem explicacao);
  (3) `motivosDaAtencao()` existe e a ATENCAO so' e' "Maquina em atencao" com motivo medido; sem motivo, a
      tela diz "Estado nao medido" — e o ponto nao fica verde;
  (4) o motivo entra na MESMA linha do titulo;
  (5) a funcao, rodada no node, nomeia o motivo de verdade (sinal em atencao) e nao inventa motivo quando
      esta' tudo ok.

Tem de FALHAR antes do conserto e passar depois.
"""
from __future__ import annotations

import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
FRONT = (RAIZ / "bordo" / "index.html").read_text(encoding="utf-8")
falhas: list[str] = []


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


print("(1) o encoder entra como CARD no painel")
ok("painel.appendChild(encLinha)" not in FRONT, "nao ha' mais texto solto do encoder no painel (appendChild direto)")
ok("data-encoder" in FRONT, "o marcador `data-encoder` continua na tela (a prova da F7 nao quebra)")
m_enc = re.search(r"const enc = d\.encode \|\| \{\};.*?\n  \}", FRONT, re.S)
bloco = m_enc.group(0) if m_enc else ""
ok(bool(bloco), "achei o bloco do encoder no front")
ok("tile(" in bloco, f"o encoder vira CARD (`tile(...)`) — veio {bloco[:160]!r}")
ok("encTile.setAttribute('data-encoder'" in bloco or 'setAttribute("data-encoder"' in bloco,
   "o card carrega o `data-encoder`")
ok("painel.appendChild(encTile)" in bloco, "o CARD e' que vai para o painel")

print("\n(2) o encoder vigente E o teto vigente aparecem escritos, dentro do card")
ok("teto de" in bloco, "o teto continua escrito com nome (\"teto de N envios\")")
ok("encoder vigente" in bloco or "enc.texto" in bloco, "o encoder vigente continua nomeado")

print("\n(3) a ATENCAO so' acontece com motivo medido")
m_fn = re.search(r"/\* motivosDaAtencao:inicio \*/(.*?)/\* motivosDaAtencao:fim \*/", FRONT, re.S)
fonte = m_fn.group(1) if m_fn else ""
ok(bool(fonte.strip()), "existe `motivosDaAtencao()` no front (acao e prova no mesmo lugar)")
ok("motivosDaAtencao(" in FRONT.replace(fonte, ""), "o titulo da tela USA os motivos medidos")
titulo = re.search(r"const titulo = (.*?);\n", FRONT, re.S)
titulo_txt = titulo.group(1) if titulo else ""
ok("motivos.length" in titulo_txt, f"o titulo depende de haver motivo (veio {titulo_txt[:160]!r})")
ok("'Estado não medido'" in titulo_txt, "sem motivo, o titulo diz \"Estado nao medido\"")
ok("'Estado não medido'" in FRONT and "'Máquina em atenção'" in FRONT,
   "as duas saidas existem no front (atencao com motivo / nao medido)")
ok("semMotivo ? 'neutro'" in FRONT,
   "o PONTO nao fica verde/atencao quando nao ha' motivo medido")

print("\n(4) o motivo entra na MESMA linha do titulo")
ok("atenção: " in FRONT or "motivos.join" in FRONT, "os motivos medidos vao escritos na linha do titulo")

print("\n(5) rodando a funcao de verdade no node")
NODE = shutil.which("node")
if not NODE:
    falhas.append("nao achei o node para rodar a prova funcional")
    print("  FALHA nao achei o node")
else:
    arnq = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-074-f8-node-")) / "prova.js"
    harn = ("function motivosDaAtencao" + fonte.split("function motivosDaAtencao", 1)[1]) \
        if "function motivosDaAtencao" in fonte else fonte
    casos = {
        "sinal em atencao": ({"resumo": {"medido": True},
                              "sinais": [{"sinal": "disco_pct", "estado": "atencao",
                                          "o_que_fazer": "libere espaco na pasta de gravacao"}]}, []),
        "tudo ok": ({"resumo": {"medido": True}, "sinais": [{"sinal": "cpu_pct", "estado": "ok",
                                                             "o_que_fazer": "ok"}]}, []),
        "sem medida": ({"resumo": {"medido": False, "motivo": "psutil ausente"}, "sinais": []}, []),
    }
    corpo = harn + "\nconst casos = " + json.dumps(casos) + ";\n" + """
for (const [nome, [s, proc]] of Object.entries(casos)) {
  console.log(nome + '|' + JSON.stringify(motivosDaAtencao(s, proc)));
}
"""
    arnq.write_text(corpo, encoding="utf-8")
    p = subprocess.run([NODE, str(arnq)], capture_output=True, text=True, timeout=60)
    saida = (p.stdout or "").strip()
    print(f"  ...  node (rc={p.returncode}): {saida!r} {p.stderr.strip()[:200]!r}")
    ok(p.returncode == 0, "a funcao roda no node sem erro")
    mapa = dict(linha.split("|", 1) for linha in saida.splitlines() if "|" in linha)
    try:
        em_atencao = json.loads(mapa.get("sinal em atencao", "[]"))
        tudo_ok = json.loads(mapa.get("tudo ok", "[]"))
        sem_medida = json.loads(mapa.get("sem medida", "[]"))
    except Exception as e:  # noqa: BLE001
        em_atencao, tudo_ok, sem_medida = [], [], []
        falhas.append(f"nao consegui ler a saida da prova funcional ({e})")
    print(f"  ...  em atencao -> {em_atencao}")
    print(f"  ...  tudo ok    -> {tudo_ok}")
    print(f"  ...  sem medida -> {sem_medida}")
    ok(len(em_atencao) >= 1 and any("disco" in str(x) for x in em_atencao),
       "com sinal em atencao, a funcao NOMEIA o sinal e o que fazer")
    ok(tudo_ok == [], "com tudo ok, NAO inventa motivo (nao ha' atencao)")
    ok(len(sem_medida) >= 1, "sem medida de saude, a funcao diz que nao ha' medida (nao fica mudo)")

print()
if falhas:
    print(f"RESULTADO: {len(falhas)} falha(s) — VERMELHO")
    for f in falhas:
        print("  -", f)
    sys.exit(1)
print("RESULTADO: tudo passou — o encoder tem card proprio com o teto escrito, a atencao nomeia o motivo medido "
      "na mesma linha e, sem motivo, a tela diz que nao ha' medida")
