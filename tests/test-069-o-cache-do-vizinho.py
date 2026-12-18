#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""069 — O CACHE DO VIZINHO (D6, aprovado pelo dono em 18/12/2026): as TRÊS TRAVAS, provadas.

A proposta do dono: manter a pré-busca do vizinho anterior/posterior, mas em arquivos temporários — "não por
sete dias, mas apenas durante o uso, por alguns momentos, para a utilização ficar mais fluida" — e SÓ na tela
"Gravado do HD" (a transmissão ao vivo não tem vizinho nem cache). As travas dele, verbatim:

  1. "Cache não vira guarda por acidente: promover para 7 dias só pela ação deliberada de guardar, que muda a
     origem e registra quem promoveu. Linha de cache nunca aparece na lista de ninguém, nem do dono."
  2. "Expiração provada, não prometida: apagar ao sair da tela/sem batimento e na subida da API é o caminho
     certo, mas a guarda atual também tinha regra escrita e não executava. Teste que mata o batimento e confere
     arquivo e linha sumidos, igual ao teste de expurgo da Fase 4."
  3. "Teto além de 1 para cada lado: limite por sessão e total no disco, porque várias sessões abertas ao mesmo
     tempo multiplicam o cache. E a banda: pré-busca cancela ao trocar de trecho/câmera e não compete com o vivo."

Esta prova sobe a API de verdade e mede, no BANCO **e** NO DISCO:

  A) a linha de cache NÃO aparece na lista — nem para o DONO do pedido, nem para o admin
  B) "guardar" é o ÚNICO caminho para a guarda: muda a origem, grava QUEM promoveu e o trecho sobrevive
  C) matar o batimento apaga ARQUIVO **E LINHA** do cache (e o pedido de verdade, no mesmo instante, mantém a
     linha — só é cancelado: a trilha é imutável)
  D) na SUBIDA da API nenhum cache sobrevive
  E) a JANELA por sessão (1 vizinho para cada lado = 3) e o TETO TOTAL no disco (200 MB)

    python tests/test-069-o-cache-do-vizinho.py
"""
from __future__ import annotations

import datetime as dt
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
AGORA = dt.datetime.now(dt.timezone.utc)
falhas: list[str] = []
MB = 1024 * 1024


def checar(texto: str, cond, detalhe: str = "") -> None:
    print(("  OK   " if cond else "  FALHA ") + texto + (f" — {detalhe}" if detalhe and not cond else ""))
    if not cond:
        falhas.append(texto)


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(url: str, cookie: str = "", corpo: dict | None = None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    cab = {"Cookie": f"sessao={cookie}"} if cookie else {}
    if dados:
        cab["Content-Type"] = "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=dados, headers=cab), timeout=40) as f:
            return f.status, json.loads(f.read() or b"{}")
    except urllib.error.HTTPError as e:
        cru = e.read() or b"{}"
        try:
            return e.code, json.loads(cru)
        except Exception:
            return e.code, {}


def ler(banco: pathlib.Path, sql: str, args=()) -> list[tuple]:
    con = sqlite3.connect(str(banco))
    try:
        return con.execute(sql, args).fetchall()
    finally:
        con.close()


def inserir(banco: pathlib.Path, tabela: str, **campos) -> None:
    con = sqlite3.connect(str(banco))
    try:
        cols = [r[1] for r in con.execute(f"PRAGMA table_info({tabela})")]
        usar = {k: v for k, v in campos.items() if k in cols}
        con.execute(f"INSERT OR REPLACE INTO {tabela} ({','.join(usar)}) "
                    f"VALUES ({','.join('?' * len(usar))})", tuple(usar.values()))
        con.commit()
    finally:
        con.close()


def sessao_de(banco: pathlib.Path, uid: str, email: str, papel: str, cliente_id) -> str:
    salt = os.urandom(16).hex()
    senha = hashlib.pbkdf2_hmac("sha256", b"senha-de-teste", bytes.fromhex(salt), 200_000).hex()
    inserir(banco, "usuarios", id=uid, email=email, nome=uid, papel=papel, cliente_id=cliente_id,
            senha_hash=senha, salt=salt, interacoes=200000, ativo=1)
    tok = "tok-" + uid
    inserir(banco, "sessoes", token=tok, usuario_id=uid, user_agent="teste-069-cache",
            expira_em=(AGORA + dt.timedelta(hours=1)).isoformat(timespec="seconds"))
    return tok


def main() -> int:  # noqa: C901
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-069-cache-"))
    banco = tmp / "terra.db"
    hd = tmp / "gr" / "hd"
    hd.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update({"LECSOR_BANCO": str(banco), "LECSOR_BIND": "127.0.0.1",
                "LECSOR_GRAVACOES_DIR": str(tmp / "gr"), "PYTHONIOENCODING": "utf-8"})
    for k in ("LECSOR_SUPABASE_URL", "LECSOR_SUPABASE_ANON_KEY", "LECSOR_SUPABASE_SERVICE_KEY",
              "LECSOR_LADO_TERRA_API", "LECSOR_EMBARCACAO", "LECSOR_DESTINO_SRT",
              "LECSOR_CAPTURA_LOCAL", "LECSOR_HD_DIR", "LECSOR_TOKEN_INGESTAO"):
        env.pop(k, None)
    porta = porta_livre()
    base = f"http://127.0.0.1:{porta}"

    def sobe() -> subprocess.Popen:
        p = subprocess.Popen([sys.executable, str(RAIZ / "ground" / "api.py"), str(porta)],
                             cwd=str(RAIZ), env=env, stdout=(tmp / "api.log").open("ab"),
                             stderr=subprocess.STDOUT)
        for _ in range(80):
            if p.poll() is not None:
                break
            try:
                with urllib.request.urlopen(base + "/api/saude", timeout=3):
                    return p
            except Exception:
                time.sleep(0.5)
        print("FALHA a API nao subiu:", (tmp / "api.log").read_text(errors="replace")[-800:])
        p.terminate()
        raise SystemExit(1)

    api = sobe()
    try:
        # ---- elenco: uma empresa, QUATRO cameras (uma por vizinho/teto), o cliente dono e um admin
        inserir(banco, "clientes", id="alfa", nome="Alfa Navegacao")
        inserir(banco, "embarcacoes", id="emb-alfa", cliente_id="alfa", nome="Alfa 1")
        for n in (1, 2, 3, 4):
            inserir(banco, "cameras", id=f"cam-{n}", embarcacao_id="emb-alfa", rotulo=f"Radar {n}",
                    tipo="radar", fluxo_id="", local=1, ativo="", ip="", porta="", protocolo="rtsp",
                    canal="", alvo="300k")
        tok_cli = sessao_de(banco, "cli-a1", "a1@alfa.test", "cliente", "alfa")
        tok_adm = sessao_de(banco, "adm", "adm@lecsor.test", "admin", None)
        bloco = lambda h: f"bloco-20261218-{h:06d}.mp4"
        ids_em = lambda corpo: sorted(str(p.get("id")) for p in (corpo.get("pedidos") or []))

        # ================= A) a lista não mostra cache — nem para o dono, nem para o admin
        st, r1 = pedir(f"{base}/api/hd/pedir", tok_cli, {"camera_id": "cam-1", "arquivo": bloco(120000)})
        checar("A0 o pedido de verdade entra (201)", st == 201, f"status={st} {r1}")
        pid_real = r1.get("id")
        st, r2 = pedir(f"{base}/api/hd/pedir", tok_cli,
                       {"camera_id": "cam-1", "arquivo": bloco(120100), "origem": "cache"})
        checar("A1 o vizinho entra como cache (201)", st == 201 and r2.get("origem") == "cache",
               f"status={st} {r2}")
        pid_cache = r2.get("id")
        linha = ler(banco, "SELECT origem FROM hd_pedidos WHERE id=?", (pid_cache,))
        checar("A2 a LINHA do vizinho nasceu com origem='cache'",
               bool(linha) and linha[0][0] == "cache", f"origem={linha[0][0] if linha else '?'!r}")
        # o parcial do cache no disco, com o nome real da produção: `<id>-<bloco>.mp4`
        parcial = hd / f"{pid_cache}-{bloco(120100)}"
        parcial.write_bytes(b"\x00" * 2048)
        _, lista_cli = pedir(f"{base}/api/hd/catalogo?embarcacao_id=emb-alfa", tok_cli)
        _, lista_adm = pedir(f"{base}/api/hd/catalogo?embarcacao_id=emb-alfa", tok_adm)
        checar("A3 o DONO não vê a linha do cache na lista", pid_cache not in ids_em(lista_cli),
               f"pedidos={ids_em(lista_cli)}")
        checar("A4 o ADMIN também não (nem o dono vê cache)", pid_cache not in ids_em(lista_adm),
               f"pedidos={ids_em(lista_adm)}")
        checar("A5 o pedido de verdade continua na lista", pid_real in ids_em(lista_cli),
               f"pedidos={ids_em(lista_cli)}")

        # ================= B) GUARDAR é o único caminho para a guarda de 7 dias
        st, rg = pedir(f"{base}/api/hd/pedir", tok_cli,
                       {"camera_id": "cam-2", "arquivo": bloco(130000), "origem": "cache"})
        pid_guarda = rg.get("id")
        st, res = pedir(f"{base}/api/hd/guardar", tok_cli, {"id": pid_guarda})
        checar("B1 guardar promove o cache para guarda (200)", st == 200 and res.get("origem") == "guarda",
               f"status={st} {res}")
        linha = ler(banco, "SELECT origem FROM hd_pedidos WHERE id=?", (pid_guarda,))
        checar("B2 a origem virou 'guarda' no banco",
               bool(linha) and linha[0][0] == "guarda", f"origem={linha[0][0] if linha else '?'!r}")
        quem = ler(banco, "SELECT email,alvo FROM auditoria_acesso WHERE acao='trecho_do_hd_guardado'")
        checar("B3 a auditoria registra QUEM promoveu", bool(quem) and quem[0][0] == "a1@alfa.test",
               f"={quem}")
        _, lista_cli = pedir(f"{base}/api/hd/catalogo?embarcacao_id=emb-alfa", tok_cli)
        checar("B4 o trecho guardado PASSA a aparecer na lista (não é mais cache)",
               pid_guarda in ids_em(lista_cli), f"pedidos={ids_em(lista_cli)}")

        # ================= C) matar o batimento: cache sai inteiro, pedido de verdade só é cancelado
        velho = (AGORA - dt.timedelta(minutes=5)).isoformat(timespec="seconds")
        con = sqlite3.connect(str(banco))
        try:
            con.execute("UPDATE hd_pedidos SET batimento_em=? WHERE id IN (?,?)", (velho, pid_real, pid_cache))
            con.commit()
        finally:
            con.close()
        _, _ = pedir(f"{base}/api/hd/catalogo?embarcacao_id=emb-alfa", tok_adm)   # a leitura fecha os vencidos
        checar("C1 a LINHA do cache sumiu do banco",
               not ler(banco, "SELECT 1 FROM hd_pedidos WHERE id=?", (pid_cache,)))
        checar("C2 o ARQUIVO do cache sumiu do disco", not parcial.exists(), f"{parcial.name}")
        checar("C3 a auditoria registrou o cache expirado",
               ler(banco, "SELECT COUNT(*) FROM auditoria_acesso WHERE acao='trecho_do_hd_cache_expirado'"
                          )[0][0] >= 1)
        linha = ler(banco, "SELECT estado FROM hd_pedidos WHERE id=?", (pid_real,))
        checar("C4 o pedido de VERDADE mantém a linha (a trilha é imutável) e só é cancelado",
               bool(linha) and linha[0][0] == "cancelado", f"estado={linha[0][0] if linha else '?'!r}")
        linha = ler(banco, "SELECT origem FROM hd_pedidos WHERE id=?", (pid_guarda,))
        checar("C5 o trecho GUARDADO sobrevive ao batimento morto (não é cache)",
               bool(linha) and linha[0][0] == "guarda", f"={linha}")

        # ================= E1) a JANELA da sessão: 1 vizinho para cada lado (3 no total)
        for h in (140000, 140100, 140200, 140300):
            pedir(f"{base}/api/hd/pedir", tok_cli, {"camera_id": "cam-3", "arquivo": bloco(h),
                                                    "origem": "cache"})
        n_cam3 = ler(banco, "SELECT COUNT(*) FROM hd_pedidos WHERE camera_id='cam-3' "
                            "AND COALESCE(origem,'pedido')='cache'")[0][0]
        checar("E1 a janela segura 3 linhas de cache na sessão (o foco + 1 para cada lado)",
               n_cam3 == 3, f"linhas={n_cam3}")

        # ================= E2) o TETO TOTAL no disco (200 MB), sem tocar na janela
        for n in (1, 2, 4):
            pid = f"c-grande-{n}"
            arquivo = hd / f"{pid}.mp4"
            with open(arquivo, "wb") as f:      # esparso: 80 MB de tamanho, sem escrever 80 MB
                f.truncate(80 * MB)
            inserir(banco, "hd_pedidos", id=pid, embarcacao_id="emb-alfa", camera_id=f"cam-{n}",
                    arquivo=f"{pid}.mp4", trecho=f"{pid}.mp4", usuario_email="a1@alfa.test",
                    estado="enviado", origem="cache", bytes=80 * MB, criado_em=velho, pronto_em=velho,
                    batimento_em=velho)
        total_antes = ler(banco, "SELECT COUNT(*) FROM hd_pedidos WHERE COALESCE(origem,'pedido')='cache'")[0][0]
        pedir(f"{base}/api/hd/pedir", tok_cli, {"camera_id": "cam-4", "arquivo": bloco(150000),
                                                "origem": "cache"})   # dispara a varredura do teto
        restantes = ler(banco, "SELECT id,trecho FROM hd_pedidos WHERE COALESCE(origem,'pedido')='cache'")
        nomes = [r[1] for r in restantes]
        soma = sum((hd / t).stat().st_size for t in nomes if t and (hd / t).is_file())
        checar("E2 o teto total derrubou o mais antigo (o cache ficou abaixo de 200 MB)",
               soma <= 200 * MB, f"soma={soma // MB} MB de {total_antes} linhas")
        checar("E3 o mais antigo dos grandes saiu (arquivo E linha)",
               not (hd / "c-grande-1.mp4").exists()
               and not ler(banco, "SELECT 1 FROM hd_pedidos WHERE id='c-grande-1'"))

        # ================= D) na SUBIDA da API nenhum cache sobrevive
        cache_antes = ler(banco, "SELECT COUNT(*) FROM hd_pedidos WHERE COALESCE(origem,'pedido')='cache'")[0][0]
        checar("D0 havia cache vivo antes do reinicio", cache_antes > 0, f"linhas={cache_antes}")
        api.terminate()
        try:
            api.wait(timeout=15)
        except Exception:
            api.kill()
        api = sobe()
        restou = ler(banco, "SELECT COUNT(*) FROM hd_pedidos WHERE COALESCE(origem,'pedido')='cache'")[0][0]
        checar("D1 na subida da API o cache saiu INTEIRO (linhas)", restou == 0, f"linhas={restou}")
        checar("D2 e os ARQUIVOS do cache saíram do disco",
               not any(p.name.startswith("c-grande-") for p in hd.glob("*.mp4")))
        checar("D3 o pedido de verdade e o guardado continuam no banco",
               len(ler(banco, "SELECT 1 FROM hd_pedidos WHERE id IN (?,?)", (pid_real, pid_guarda))) == 2)
    finally:
        try:
            api.terminate()
            api.wait(timeout=10)
        except Exception:
            api.kill()

    print("\n" + ("VERDE — as tres travas do cache do vizinho estao de pe" if not falhas
                  else f"VERMELHO — {len(falhas)} falha(s): " + "; ".join(falhas)))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
