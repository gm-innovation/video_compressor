#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""091 — a TELA DO TERRA mostra UM bordo só (Fase 8 da 075, 29/12/2026).

Defeito medido pelo dono no aceite da 0.97.0 (29/12/2026 15:56 e 16:01, Servidor 2, terra 0.97.0):

    "parece que ele está misturando os dois bordos" ... "Grade mistura câmeras: Cam1 «sem gravação»,
     Radar de Óleo «gravando», Cam2 «sem gravação» e um segundo «Radar» genérico" ... "grade ao vivo com
     2 embarcações e vivo-standby-1901 da Notebook «conectando» sem ninguém assistindo" ... "este terra:
     vps-principal em máquina física".

Causa por arquivo:linha (medida):
  * `ground/api.py:9798-9810` (`_buscar_do_lado_terra`) lê SÓ `/api/licenca`, `/api/saude`, `/api/sistema`,
    `/api/bordo/serie`, `/api/saude-do-bordo` (+`/api/frota-resumo`) DESTA instalação; câmeras, radar, terras
    e auditoria vão para o LADO TERRA — no Servidor 2, o servidor CENTRAL, cujo cadastro tem TODA a frota;
  * `ground/api.py:7076-7081` — sem o parâmetro `embarcacao=` a listagem de câmeras é `ativo=1` (**todas**);
  * `ground/api.py:6074-6084` — `/api/embarcacoes/radar` SEM `embarcacao_id` usa `embarcacoes[0]` (a
    primeira por NOME): o "segundo radar" é o radar de OUTRA embarcação;
  * `ground/front_do_terra.py:203` chama o radar SEM o parâmetro; `:429-432` desenha `terra_id` do payload da
    chave ("vps-principal"), não a identidade desta máquina.

Regras que esta prova fixa (fechadas pelo dono em 29/12/2026, `requirements.md §3.5`):
  RN-41 chave de isolamento = embarcação da chave + equipamento (uid); RN-43 declarar conflito;
  RN-45 nome e identidade DESTA máquina, nunca o que veio dentro da chave.

Rode:  python tests/test-091-a-tela-do-terra-mostra-um-bordo-so.py
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ground"))

LONGE = tempfile.mkdtemp(prefix="lecsor-prova-091-")
BANCO_CENTRAL = os.path.join(LONGE, "central.db")     # o lado terra (VPS): cadastro de TODA a frota
BANCO_TERRA = os.path.join(LONGE, "terra-do-dono.db")  # a instalação do dono (Servidor 2)
LIC_TERRA = os.path.join(LONGE, "licenca-terra.json")

CHAVE = "QW7T-3BKN-8MDX-VR9U"          # a chave da embarcação da bancada (a que o dono trocou)
NOSSA = "emb-bancada"
OUTRA = "emb-alfa"
TERRA_ID_DA_CHAVE = "vps-principal"     # o que veio DENTRO da chave (o defeito de identidade, 8.7)
NOSSO_FLUXO = "cam-nossa-1"
falhas: list[str] = []


def portas_livres(quantas: int) -> list[int]:
    soquetes, portas = [], []
    for _ in range(quantas):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.bind(("127.0.0.1", 0))
        soquetes.append(s)
        portas.append(s.getsockname()[1])
    for s in soquetes:
        s.close()
    return portas


PORTA_CENTRAL, PORTA_TERRA = portas_livres(2)
BASE_CENTRAL = f"http://127.0.0.1:{PORTA_CENTRAL}"
BASE_TERRA = f"http://127.0.0.1:{PORTA_TERRA}"


def ok(cond: bool, rotulo: str) -> None:
    print(f"  {'OK  ' if cond else 'FALHA'} {rotulo}")
    if not cond:
        falhas.append(rotulo)


def pedir(url: str, timeout: float = 30.0) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            return e.code, ""
    except Exception as e:  # noqa: BLE001
        return 0, f"{type(e).__name__}: {e}"


def json_de(texto: str) -> dict:
    try:
        return json.loads(texto or "{}")
    except Exception:  # noqa: BLE001
        return {}


def semear_central(caminho: str) -> None:
    """O cadastro do lado terra: DUAS embarcações (a nossa e OUTRA), câmeras das duas e o radar de OUTRA."""
    import terras  # noqa: PLC0415
    c = sqlite3.connect(caminho)
    c.row_factory = sqlite3.Row
    c.execute("INSERT OR REPLACE INTO clientes (id,nome,ativo) VALUES ('emp','Empresa Exemplo',1)")
    # O radar genérico da tela vem de `embarcacoes[0]` (ORDER BY nome) — de propósito OUTRA vem primeiro.
    c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado,radar_fonte,radar_modo,radar_taxa,"
              "radar_alvo) VALUES (?,'emp','Alfa Outra (não é a nossa)','ativa','tcp://10.9.9.9:6000','imagem',"
              "'alta','radar')", (OUTRA,))
    c.execute("INSERT OR REPLACE INTO embarcacoes (id,cliente_id,nome,estado,radar_fonte,radar_modo,radar_taxa,"
              "radar_alvo) VALUES (?,'emp','Bancada testes 2','ativa','/dados/sinal-radar.drq','imagem','media',"
              "'radar')", (NOSSA,))
    tid_nossa = terras.criar(c, "Servidor 2", "fisico", terra_id="servidor-2")["terra"]["id"]
    tid_outra = terras.criar(c, "Alfa", "fisico", terra_id="alfa-1")["terra"]["id"]
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id=?", (tid_nossa, NOSSA))
    c.execute("UPDATE embarcacoes SET terra_id=? WHERE id=?", (tid_outra, OUTRA))
    c.execute("UPDATE terras SET endereco=?, estado='anunciado' WHERE id=?", (BASE_TERRA, tid_nossa))
    c.execute("UPDATE terras SET endereco='http://10.9.9.9:8765', estado='anunciado' WHERE id=?", (tid_outra,))
    # Câmeras: as NOSSAS (Cam1/Cam2/Radar de Óleo) e a de OUTRA (que a tela não pode desenhar).
    for cid, emb, fluxo, rotulo, tipo in (
            ("c-nos-1", NOSSA, NOSSO_FLUXO, "Cam1", "camera"),
            ("c-nos-2", NOSSA, "cam-nossa-2", "Cam2", "camera"),
            ("c-nos-3", NOSSA, "cam-nossa-radar", "Radar de Óleo", "radar"),
            ("c-out-1", OUTRA, "cam-outra-1", "Cam1 (da outra)", "camera")):
        c.execute("INSERT OR REPLACE INTO cameras (id,embarcacao_id,fluxo_id,rotulo,tipo,ativo,local)"
                  " VALUES (?,?,?,?,?,1,'')", (cid, emb, fluxo, rotulo, tipo))
    # A DECLARAÇÃO do bordo (estado_bordo) casa por fluxo_id. O bordo desta embarcação declara no fluxo
    # DELE (`cam-nossa-1`) que está gravando — e o cadastro da Cam1 tem esse mesmo fluxo: casa.
    # A DECLARAÇÃO DE GRAVAÇÃO desta câmera, como ela FICA no banco depois de DUAS máquinas entregarem o
    # MESMO fluxo_id: `estado_bordo.camera_id` é ÚNICO e a entrega faz `ON CONFLICT(camera_id) DO UPDATE
    # SET embarcacao_id=excluded.embarcacao_id, …` (`ground/api.py:1889-1898`) — quem entrega por último
    # sobrescreve a linha INTEIRA, inclusive a embarcação. Aqui a linha é da OUTRA instalação (o dono:
    # "instalação anterior 7UBN"), com `gravando=0`. A grade lê `WHERE camera_id=?` SEM filtro de
    # embarcação/equipamento (`ground/api.py:7091-7095`) e desenha "Cam1 sem gravação" — com o bordo
    # gravando (Muse mediu gravando=True e 2.943 blocos no mesmo minuto). RN-41: isolar por embarcação+uid.
    c.execute("INSERT INTO estado_bordo (camera_id,embarcacao_id,estado,motivo,gravando,gravando_medido,"
              "atualizado_em) VALUES (?,?,'parado','instalação anterior',0,0,'2026-12-29T18:59:00+00:00')",
              (NOSSO_FLUXO, OUTRA))
    # A NOSSA declaração da Cam2 (fluxo `cam-nossa-2`), fresca e gravando: é ela que a tela tem de desenhar.
    c.execute("INSERT INTO estado_bordo (camera_id,embarcacao_id,estado,motivo,gravando,gravando_medido,"
              "atualizado_em) VALUES (?,?,'no_ar','',1,1,'2026-12-29T18:58:00+00:00')",
              ("cam-nossa-2", NOSSA))
    ch = __import__("licenca").normalizar(CHAVE)
    c.execute("INSERT OR REPLACE INTO licencas (id,chave,embarcacao_id,status,chave_hash,chave_ultimos4,"
              "validade_tipo,maquinas_max) VALUES ('lic-bancada',?,?,'ativa',?,?,'indeterminada',1)",
              (ch, NOSSA, hashlib.sha256(ch.encode()).hexdigest(), ch[-4:]))
    c.commit()
    c.close()


def escrever_licenca(caminho: str) -> None:
    """A licença DESTA instalação, como o dono mediu: `terra_id` e `endereco` vieram DENTRO da chave."""
    pathlib.Path(caminho).write_text(json.dumps({
        "chave": __import__("licenca").normalizar(CHAVE), "licenca_id": "lic-bancada",
        "embarcacao_id": NOSSA, "embarcacao_nome": "Bancada de testes (propria)", "cliente_id": "emp",
        "cliente_nome": "Empresa Exemplo", "validade_tipo": "indeterminada", "validade_em": "",
        "status": "ativa", "motivo": "", "maquina": socket.gethostname().upper() + "-50f06fba",
        "terra_id": TERRA_ID_DA_CHAVE, "diretorio": BASE_CENTRAL, "endereco": BASE_CENTRAL,
        "terra_cache_endereco": BASE_CENTRAL, "ativada_em": "2026-12-29T18:00:00+00:00",
        "conferida_em": "2026-12-29T18:00:00+00:00", "origem": "terra"}, ensure_ascii=False, indent=2),
        encoding="utf-8")


def subir(banco: str, porta: int, log: str, licenca: str, lado_terra: str,
          papel: str = "") -> subprocess.Popen:
    env = dict(os.environ, LECSOR_BANCO=banco, LECSOR_BIND="127.0.0.1", LECSOR_PORTA_API=str(porta),
               LECSOR_SEM_AMBIENTE="1", LECSOR_AMBIENTE_ARQUIVO=os.path.join(LONGE, f"amb-{porta}.json"),
               LECSOR_LICENCA=licenca, LECSOR_LADO_TERRA_API=lado_terra,
               LECSOR_LICENCA_ONZE="", PYTHONUNBUFFERED="1")
    for fora in ("LECSOR_TERRA_ID", "LECSOR_EMBARCACAO", "LECSOR_ENDERECO_PUBLICO", "LECSOR_TOKEN_INGESTAO"):
        env.pop(fora, None)
    if papel:
        env["LECSOR_PAPEL"] = papel
    arq = open(log, "wb")
    return subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)], cwd=str(RAIZ),
                            env=env, stdout=arq, stderr=subprocess.STDOUT)


def esperar(base: str, vezes: int = 60) -> bool:
    for _ in range(vezes):
        if pedir(base + "/api/saude", timeout=3)[0] == 200:
            return True
        time.sleep(0.5)
    return False


def esperar_banco(banco: str) -> None:
    for _ in range(60):
        try:
            with sqlite3.connect(banco) as c:
                c.execute("SELECT 1 FROM clientes LIMIT 1")
            return
        except sqlite3.Error:
            time.sleep(0.5)


print("subindo o LADO TERRA (cadastro de 2 embarcações) e a instalação do dono ...")
pc = subir(BANCO_CENTRAL, PORTA_CENTRAL, os.path.join(LONGE, "central.log"), os.path.join(LONGE, "sem.json"), "",
           papel="terra")
pt = subir(BANCO_TERRA, PORTA_TERRA, os.path.join(LONGE, "terra.log"), LIC_TERRA, BASE_CENTRAL)
processos = [pc, pt]
try:
    ok(esperar(BASE_CENTRAL), "o lado terra (cadastro da frota) subiu")
    esperar_banco(BANCO_CENTRAL)
    semear_central(BANCO_CENTRAL)
    escrever_licenca(LIC_TERRA)
    ok(esperar(BASE_TERRA), "a instalação do dono subiu")
    esperar_banco(BANCO_TERRA)
    print(f"  ...  lado terra em {BASE_CENTRAL} (nossa={NOSSA} × outra={OUTRA}); terra do dono em {BASE_TERRA}")

    _, txt = pedir(BASE_TERRA + "/terra/dados")
    d = json_de(txt)
    ident = d.get("identidade") or {}
    eq = d.get("equipamentos") or []
    print("\n== os seis blocos que a TELA desenha ==")
    print("  identidade:", json.dumps(ident, ensure_ascii=False)[:400])
    print("  equipamentos (grade):", json.dumps(eq, ensure_ascii=False)[:600])

    # ---- 8.7/RN-45: a identidade é a DESTA máquina, nunca o que veio dentro da chave
    ok(bool(ident.get("terra_id")) and ident.get("terra_id") != TERRA_ID_DA_CHAVE,
       "8.7/RN-45: a tela NÃO desenha o terra_id que veio dentro da chave (vps-principal) como se fosse desta máquina")
    ok(bool(ident.get("maquina")) and ident.get("maquina") != ident.get("terra_id"),
       "8.7/RN-45: a identidade desta máquina aparece separada do terra_id")

    # ---- 8.2/RN-41: a grade traz as câmeras DESTA embarcação com o estado declarado PELO NOSSO bordo
    nomes = [str(e.get("nome") or e.get("rotulo") or "") for e in eq]
    ok(all(n in nomes for n in ("Cam1", "Cam2", "Radar de Óleo")),
       f"8.2: a grade desenha as câmeras desta embarcação (Cam1/Cam2/Radar de Óleo); achou {nomes}")
    cam1 = [e for e in eq if (e.get("nome") or e.get("rotulo")) == "Cam1"]
    ok(bool(cam1) and cam1[0].get("gravando") is not False,
       "8.2/RN-41: a Cam1 NÃO desenha a declaração de OUTRA máquina (a linha do fluxo é da instalação anterior)")
    cam2 = [e for e in eq if (e.get("nome") or e.get("rotulo")) == "Cam2"]
    ok(bool(cam2) and cam2[0].get("gravando") is True,
       "8.2/RN-41: a Cam2 aparece GRAVANDO — a declaração do NOSSO bordo é a que a tela desenha")

    # ---- 8.11/RN-41: o radar desenhado é a configuração DESTA embarcação
    # A leitura que a TELA faz (o front manda a embarcação desta licença — `front_do_terra.py:213` e, de
    # reforço, o escopo injetado em `api.py:_buscar_do_lado_terra`): o radar do lado terra responde o NOSSO.
    _, txt_radar = pedir(BASE_CENTRAL + "/api/embarcacoes/radar?embarcacao_id=" + NOSSA)
    radar = json_de(txt_radar)
    ok("10.9.9.9" not in json.dumps(radar, ensure_ascii=False),
       "8.11/RN-41: a leitura de radar com o escopo desta licença NÃO traz a configuração da outra embarcação")
    ok("/dados/sinal-radar.drq" in json.dumps(radar, ensure_ascii=False),
       "8.11/RN-41: com o escopo desta licença, a leitura de radar devolve a fonte do NOSSO radar")

    # ---- 8.10/RN-41: nenhuma linha de OUTRA embarcação na grade
    alheias = [e for e in eq if "outra" in json.dumps(e, ensure_ascii=False).lower()]
    ok(not alheias, f"8.10/RN-41: a grade não traz linha de outra embarcação (achou {len(alheias)})")

    # ---- 8.3/8.11/RN-41: UM radar — o da NOSSA embarcação, sem linha genérica duplicada
    radares = [e for e in eq if "radar" in str(e.get("tipo") or "").lower()
               or "radar" in str(e.get("nome") or e.get("rotulo") or "").lower()]
    ok(len(radares) <= 1, f"8.11: a grade tem no máximo UM radar (achou {len(radares)}: "
                          f"{[r.get('nome') or r.get('rotulo') for r in radares]})")
    dono_do_radar = json.dumps(radares, ensure_ascii=False).lower() if radares else ""
    ok(not radares or "alfa" not in dono_do_radar,
       "8.11/RN-41: o radar desenhado NÃO é o da primeira embarcação da tabela (Alfa Outra)")

    # ---- a rota crua: sem o parâmetro, a lista NÃO pode trazer a frota inteira para a tela do terra
    _, txt_cams = pedir(BASE_TERRA + "/api/cameras")
    cams = json_de(txt_cams).get("cameras") or []
    de_outra = [c for c in cams if str(c.get("embarcacao_id") or "") == OUTRA]
    ok(not de_outra, f"8.10/RN-41: `/api/cameras` sem parâmetro na tela do terra não lista outra "
                     f"embarcação (achou {len(de_outra)})")
finally:
    for p in processos:
        try:
            p.terminate()
            p.wait(timeout=10)
        except Exception:  # noqa: BLE001
            pass

print("\n== resultado ==")
if falhas:
    print(f"FALHOU ({len(falhas)}):")
    for f in falhas:
        print(f"  - {f}")
    sys.exit(1)
print("OK — a tela do terra mostra UM bordo só, com a identidade desta máquina.")
