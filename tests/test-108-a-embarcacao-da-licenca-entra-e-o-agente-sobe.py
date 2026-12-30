#!/usr/bin/env python3
"""075 F16 — A EMBARCACAO DA PROPRIA LICENCA ENTRA (e o agente sobe sem o token do pacote).

Defeito medido em 30/12/2026 (dono + Muse), nas maquinas reais, tudo na 0.106.0: o bordo do notebook
NUNCA reportou ao terra anunciado do Servidor 2 (`/api/saude`: `tentativas={}`, `ultimo=""`) e na tela
do bordo o "agente de ordens" aparecia SEM SINAL. Duas causas de CODIGO, provadas aqui:

  1. `ground/varredura_do_bordo.py:117` (0.106.0) abortava a varredura inteira quando a embarcacao da
     licenca ainda nao existia no banco local — medido no log do bordo, 2x: *"a embarcacao 'Bancada
     testes 2' do pacote nao existe no banco desta maquina"*. Sem varredura nao ha' cadastro publicado
     — logo o terra nunca recebe tentativa nenhuma. A licenca diz `Bancada testes 2` (nome `Notebook`)
     e o banco local so' tinha `bancada`.
  2. `desktop/servidor.js:240-245` so' subia o `agente_de_ordens.py` com `LECSOR_TOKEN_INGESTAO` vindo
     do PACOTE. Depois da F15 o token nao vem mais do pacote: ele e' RETOMADO pela chave (`[api] bordo:
     token de ingestao retomado pela chave (...)`, medido no log). Resultado medido: so' o `api.py`
     ficava no ar — nenhum `agente_de_ordens.py`.

O que se prova aqui (ffmpeg de mentira: a bancada nao tem camera):

  1) com a embarcacao da licenca AUSENTE do banco local, a varredura NAO aborta: ela CADASTRA a
     embarcacao da licenca (id e nome da licenca) e segue cadastrando/publicando as cameras;
  2) a embarcacao PEDIDA (parametro) divergente da licenca continua RECUSADA — quem manda nesta maquina
     e' a licenca;
  3) o subidor sobe o agente de ordens com a maquina ATIVADA (licenca guardada) mesmo SEM token no
     pacote — e a mensagem diz por que quando nao ha' licenca nem token.

    python tests/test-108-a-embarcacao-da-licenca-entra-e-o-agente-sobe.py
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SERVIDOR = RAIZ / "desktop" / "servidor.js"
falhas: list[str] = []

LIC_EMB = "Bancada testes 2"          # o id da embarcacao desta maquina (a licenca manda)
LIC_NOME = "Notebook"                 # o NOME da mesma embarcacao (o que a tela mostra)
SEL_1 = r"@device_pnp_\\?\usb#vid_1bcf&pid_2c99#01#{65e8773d}"
SEL_2 = r"@device_pnp_\\?\usb#vid_0408&pid_4035#02#{65e8773d}"

# A corrente roda no processo do bordo: banco local com a embarcacao da licenca AUSENTE, licenca
# guardada (a fonte da embarcacao) e os modulos de rede de mentira (a prova nao sai para a internet).
CHAIN = r'''
import json, os, sys
sys.path.insert(0, "ground")
import api, licenca
import varredura_do_bordo as v

api.inicializar()     # banco limpo com o esquema da casa (sem semear demo)

# --- modulos de REDE de mentira: a publicacao em terra nao vai para a rede nesta prova
class _Repasse:
    tentativas = []
    @staticmethod
    def publicar_cadastro(camera):
        _Repasse.tentativas.append(camera["id"])
        return {"ok": True, "motivo": ""}
class _Supabase:
    @staticmethod
    def espelhar(camera):
        return {"ok": True}
sys.modules["repasse"] = _Repasse
sys.modules["supabase_escrita"] = _Supabase

EMB = "Bancada testes 2"
with api.conexao() as c:
    # o banco limpo traz a semente da casa ('bancada', 'psv-exemplo') — a embarcacao da LICENCA
    # NAO existe aqui, e e' exatamente esse o estado medido no bordo do notebook (30/12/2026)
    c.execute("INSERT OR REPLACE INTO clientes (id,nome) VALUES ('lecsor','LECSOR (teste)')")
    antes = {x["id"] for x in c.execute("SELECT id FROM embarcacoes").fetchall()}

saida = {"licenca": {k: v for k, v in licenca.resumo().items() if k != "chave"},
         "embarcacao_da_licenca_ja_existia": EMB in antes}

# ---- 1. a varredura com a embarcacao da licenca e a embarcacao PEDIDA (divergente) logo depois
saida["varredura"] = v.varrer()

# o que ficou no banco depois da varredura
with api.conexao() as c:
    saida["embarcacoes"] = [dict(x) for x in c.execute(
        "SELECT id,cliente_id,nome,estado FROM embarcacoes ORDER BY id").fetchall()]
    saida["cameras"] = [dict(x) for x in c.execute(
        "SELECT id,embarcacao_id,rotulo FROM cameras ORDER BY id").fetchall()]
    saida["auditoria"] = [dict(x) for x in c.execute(
        "SELECT acao,alvo FROM auditoria_acesso ORDER BY id").fetchall()]

# ---- 2. pedido de OUTRA embarcacao: continua recusado (a licenca e' quem manda)
saida["pedida_divergente"] = v.varrer(embarcacao_id="embarcacao-de-outro-armador")
saida["publicadas_na_rede"] = list(_Repasse.tentativas)

print(json.dumps(saida, ensure_ascii=False))
'''

# O subidor de verdade: `subir()` do `desktop/servidor.js` com a maquina ATIVADA e SEM token de pacote.
HARNESS = r"""
const servidor = require(process.argv[2]);
const repo = process.argv[3];
let saida;
try {
  const r = servidor.subir({ capturaLocal: true, servidorLocal: { ligado: true, repo, portaApi: 8799 },
                             base: 'http://127.0.0.1:1', destinoSrt: '' });
  saida = { estourou: false, ok: !!r.ok, ordens: String(r.ordens || ''), hd: String(r.hd || ''),
            subiu: r.subiu };
  servidor.parar();
} catch (e) {
  saida = { estourou: true, erro: String(e && e.message || e) };
  try { servidor.parar(); } catch (e2) {}
}
setTimeout(() => { console.log('RESULTADO ' + JSON.stringify(saida)); process.exit(0); }, 1200);
"""


def checar(nome: str, cond: bool, detalhe: str = "") -> None:
    print(("  OK   " if cond else "  FALHA") + f" {nome}" + (f" — {detalhe}" if detalhe else ""))
    if not cond:
        falhas.append(nome)


def licenca_de_mentira(caminho: pathlib.Path) -> None:
    """A licenca DESTA maquina: chave guardada, ativa, embarcacao que nao existe no banco local."""
    caminho.write_text(json.dumps({
        # chave FALSA de formato valido (XXXX-XXXX-XXXX-XXXX): nenhuma credencial real entra em prova
        "chave": "1234-5678-9ABC-DEFG", "status": "ativa", "validade_tipo": "indeterminada",
        "embarcacao_id": LIC_EMB, "embarcacao_nome": LIC_NOME, "cliente_id": "lecsor",
        "cliente_nome": "LECSOR (teste)", "terra_id": "servidor-2",
        "endereco": "http://10.10.100.25:8765",
    }, ensure_ascii=False), encoding="utf-8")


def escrever_fake_ffmpeg(caminho: pathlib.Path, devices) -> None:
    linhas = ["@echo off"]
    for nome, tipo, seletor in devices:
        linhas.append(f'echo [dshow @ 000] "{nome}" ({tipo}) 1>&2')
        if seletor:
            linhas.append(f'echo [dshow @ 000]   Alternative name "{seletor}" 1>&2')
    linhas.append("exit /b 1")
    caminho.write_bytes(("\r\n".join(linhas) + "\r\n").encode("latin-1"))


def repositorio_de_mentira(tmp: pathlib.Path) -> pathlib.Path:
    """O minimo que `faltando()` do subidor exige, para o caminho de subida rodar inteiro."""
    for rel, corpo in (("ground/api.py", "import time\ntime.sleep(600)\n"),
                       ("ground/agente_de_ordens.py", "import time\ntime.sleep(600)\n"),
                       ("ground/repasse.py", ""), ("ground/mediamtx.yml", "")):
        p = tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(corpo, encoding="utf-8")
    mtx = tmp / "tools" / "mediamtx" / "mediamtx.exe"
    mtx.parent.mkdir(parents=True, exist_ok=True)
    fonte = RAIZ / "tools" / "mediamtx" / "mediamtx.exe"
    if fonte.exists():
        shutil.copy2(fonte, mtx)
    else:
        mtx.write_text("", encoding="utf-8")
    return tmp


def parte_da_varredura() -> None:
    print("\n[1/2] a embarcacao da LICENCA entra no banco local (era o aborto que deixou o terra mudo)\n")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-f16-varredura-"))
    try:
        script = tmp / "corrente.py"
        script.write_text(CHAIN, encoding="utf-8")
        fake = tmp / "ffmpeg-falso.cmd"
        escrever_fake_ffmpeg(fake, [("Webcam de Boreste", "video", SEL_1),
                                    ("Optica de Bombordo", "video", SEL_2)])
        lic = tmp / "licenca.json"
        licenca_de_mentira(lic)
        env = dict(os.environ)
        env.update({"LECSOR_BANCO": str(tmp / "bordo.db"), "LECSOR_LICENCA": str(lic),
                    "LECSOR_FFMPEG": str(fake), "PYTHONIOENCODING": "utf-8"})
        env.pop("LECSOR_EMBARCACAO", None)          # a embarcacao tem de vir da LICENCA
        for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
                  "LECSOR_LADO_TERRA_API", "LECSOR_DESTINO_SRT", "LECSOR_TOKEN_INGESTAO"):
            env.pop(k, None)

        p = subprocess.run([sys.executable, str(script)], cwd=str(RAIZ), env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        if p.returncode != 0 or not (p.stdout or "").strip():
            print("  FALHA a corrente do bordo nao rodou")
            print("   stdout:", (p.stdout or "")[-1500:])
            print("   stderr:", (p.stderr or "")[-2500:])
            falhas.append("corrente do bordo")
            return
        d = json.loads((p.stdout or "").strip().splitlines()[-1])
        res = d.get("varredura") or {}
        na_rede = res.get("publicadas") or d.get("publicadas_na_rede") or []
        embs = {x["id"]: x for x in (d.get("embarcacoes") or [])}
        cams = [x for x in (d.get("cameras") or []) if x.get("embarcacao_id") == LIC_EMB]

        checar("o banco local NAO tinha a embarcacao da licenca antes da varredura (o estado medido)",
               d.get("embarcacao_da_licenca_ja_existia") is False,
               f"{d.get('embarcacao_da_licenca_ja_existia')}")
        checar("a varredura ROLOU (nao abortou) com a embarcacao da licenca ausente do banco local",
               bool(res.get("ok")) and not res.get("motivo", "").startswith("a embarcacao"),
               f"motivo={res.get('motivo')!r}")
        checar("a embarcacao da LICENCA foi adotada no banco local",
               LIC_EMB in embs, f"{sorted(embs)}")
        checar("e com o NOME da licenca, no cliente da licenca",
               (embs.get(LIC_EMB) or {}).get("nome") == LIC_NOME
               and (embs.get(LIC_EMB) or {}).get("cliente_id") == "lecsor",
               f"{embs.get(LIC_EMB)}")
        checar("a adocao fica na auditoria (acao nomeada, alvo = a embarcacao)",
               any(x.get("acao") == "embarcacao_da_licenca_adotada" and x.get("alvo") == LIC_EMB
                   for x in (d.get("auditoria") or [])),
               f"{[x.get('acao') for x in (d.get('auditoria') or [])]}")
        checar("as duas cameras do barramento nasceram NA embarcacao da licenca",
               len(cams) == 2 and all(x["embarcacao_id"] == LIC_EMB for x in cams), f"{cams}")
        checar("e as duas foram PUBLICADAS em terra (a entrega que o terra nunca recebia)",
               len(na_rede) == 2, f"publicadas={na_rede}")

        div = d.get("pedida_divergente") or {}
        checar("embarcacao PEDIDA divergente da licenca continua RECUSADA",
               not div.get("ok") and "nao e' a desta licenca" in str(div.get("motivo") or ""),
               f"motivo={div.get('motivo')!r}")
        checar("a recusa NAO publica nada em terra",
               len(d.get("publicadas_na_rede") or []) == 2, f"{d.get('publicadas_na_rede')}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def parte_do_subidor() -> None:
    print("\n[2/2] o subidor sobe o agente com a maquina ATIVADA — sem token no pacote\n")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-f16-subidor-"))
    try:
        repo = repositorio_de_mentira(tmp)
        licenca_de_mentira(tmp / "licenca.json")     # ao lado do LECSOR_BANCO: e' onde o app guarda
        h = tmp / "harness.js"
        h.write_text(HARNESS, encoding="utf-8")
        env = dict(os.environ)
        env.update({"LECSOR_PYTHON": sys.executable, "LECSOR_BANCO": str(tmp / "nao-usado.db"),
                    "LECSOR_LICENCA": str(tmp / "licenca.json")})
        env.pop("LECSOR_TOKEN_INGESTAO", None)
        env.pop("LECSOR_EMBARCACAO", None)

        r = subprocess.run(["node", str(h), str(SERVIDOR), str(repo)], capture_output=True, text=True,
                           timeout=180, env=env, errors="replace")
        saida = (r.stdout or "") + (r.stderr or "")
        dados = {}
        for linha in saida.splitlines():
            if linha.startswith("RESULTADO "):
                dados = json.loads(linha[len("RESULTADO "):])
        checar("o subidor rodou ate' o fim", not dados.get("estourou"), f"{saida[-300:]}")
        checar("o agente de ORDENS sobe com a licenca ativa e SEM token do pacote",
               str(dados.get("ordens") or "").startswith("agente de ordens: no ar"),
               f"ordens={dados.get('ordens')!r}")
        checar("e o agente entrou na lista de processos subidos", int(dados.get("subiu") or 0) >= 1,
               f"subiu={dados.get('subiu')}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    print("075 F16 — a embarcacao da licenca entra e o agente sobe sem o token do pacote.\n")
    parte_da_varredura()
    parte_do_subidor()
    print("")
    if falhas:
        print(f"FALHOU ({len(falhas)}):")
        for f in falhas:
            print("  - " + f)
        return 1
    print("PASSOU — a varredura adota a embarcacao da licenca e o subidor sobe o agente sem token de pacote.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
