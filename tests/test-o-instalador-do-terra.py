#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""O INSTALADOR DO LADO TERRA monta o terra no Linux de fato — e vai com TUDO que ele precisa.

A decisão do dono (030/T009-T011), VERBATIM: *"D2 - prepara para linux e windows"* e *"D3 - sim, chave de
licença, configuro a embarcação com o endereço e a chave já leva o endereço"*.

A regra do dono que a rodada 040 mede (09/12/2026, VERBATIM): *"o instalador já deve ir com tudo que for
necessário, da mesma forma que o app de captura, não podemos depender do que o cliente tem, se ele for
instalar, precisa ser fácil, instalar apenas o nosso sistema, ele já leva empacotado tudo precisa"*.
Antes disto o pacote do Linux exigia `python3 >= 3.10` do cliente e usava o ffmpeg do PATH dele.

Esta prova roda o instalador DE VERDADE, no modo ensaio (não cria usuário nem sobe serviço), sobre um
pacote de mentira igual ao que o `desktop/construir-instalador-terra.sh` produz, e cobra:

  A) o instalador copia o servidor, grava o AMBIENTE (endereço público + modo de TLS + porta) e monta as
     unidades systemd já com os caminhos certos (nenhum `__MARCADOR__` sobrando); a API sobe pelo
     `iniciar-api.sh` (que usa o Python do pacote);
  B) endereço que não é http(s) é RECUSADO — nada é instalado;
  C) TLS `declarado` NÃO gera a unidade de HTTPS; TLS `embutido` gera, e (havendo openssl) o certificado;
  D) um pacote COM o Python e o ffmpeg embutidos: o instalador usa os DOIS do pacote (nunca o do
     cliente) e grava `LECSOR_FFMPEG`/`LECSOR_FFPROBE` no ambiente;
  E) SEM systemd (NAS): o `lecsor-terra.sh` vai junto, é executável e responde ao `status`.

    python tests/test-o-instalador-do-terra.py
"""
from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SL = RAIZ / "desktop" / "servidor-linux"
FALHAS: list[str] = []


def exigir(cond, texto: str) -> None:
    print(("  OK   " if cond else "  FALHA ") + texto)
    if not cond:
        FALHAS.append(texto)


def _script(caminho: pathlib.Path, conteudo: str) -> None:
    caminho.write_text(conteudo, encoding="utf-8")
    caminho.chmod(0o755)


def montar_pacote(onde: pathlib.Path, embutido: bool = False) -> pathlib.Path:
    """Um pacote falso, com a mesma forma do que o construir-instalador-terra.sh produz.

    `embutido=True` simula o pacote da 040: com o Python e o ffmpeg DENTRO (é o que o
    `baixar-python-linux.sh`/`baixar-ffmpeg-linux.sh` põem no build).
    """
    pacote = onde / "pacote"
    (pacote / "servidor" / "ground").mkdir(parents=True)
    (pacote / "servidor" / "ground" / "api.py").write_text("# api de mentira\n", encoding="utf-8")
    mmtx = pacote / "servidor" / "tools" / "mediamtx"
    mmtx.mkdir(parents=True)
    _script(mmtx / "mediamtx", "#!/bin/sh\nexit 0\n")
    (pacote / "servidor" / "VERSION").write_text("0.67.0\n", encoding="utf-8")
    (pacote / "servidor" / "servidor-linux").mkdir(parents=True)
    for f in ("instalar-terra.sh", "lecsor-terra.service", "lecsor-mediamtx.service",
              "lecsor-terra-tls.service", "iniciar-api.sh", "iniciar-tls.sh", "lecsor-terra.sh"):
        shutil.copy2(SL / f, pacote / f)
    shutil.copy2(SL / "proxy-tls.py", pacote / "servidor" / "servidor-linux" / "proxy-tls.py")

    if embutido:
        # o Python portátil: um script de mentira que responde ao `-V` e ao `-c "import psutil"`
        pbin = pacote / "servidor" / "python" / "bin"
        pbin.mkdir(parents=True)
        _script(pbin / "python3", '#!/bin/sh\ncase "${1:-}" in -V) echo "Python 3.12.16";; *) exit 0;; esac\n')
        sp = pacote / "servidor" / "python" / "lib" / "python3.12" / "site-packages"
        (sp / "psutil").mkdir(parents=True)
        (sp / "psutil" / "__init__.py").write_text("", encoding="utf-8")
        # o ffmpeg/ffprobe embutidos
        ff = pacote / "servidor" / "tools" / "ffmpeg"
        ff.mkdir(parents=True)
        _script(ff / "ffmpeg", "#!/bin/sh\nexit 0\n")
        _script(ff / "ffprobe", "#!/bin/sh\nexit 0\n")
    return pacote


def posix(p: pathlib.Path) -> str:
    """O caminho como o instalador o recebe de verdade: no destino (Linux) é POSIX, sem `\\` (o `\\U` do
    caminho do Windows é diretiva do sed e corromperia o ensaio — em produção não existe)."""
    return str(p).replace("\\", "/")


def rodar(pacote: pathlib.Path, destino: pathlib.Path, extras: dict) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["LECSOR_DESTINO"] = posix(destino)
    env.update(extras)
    return subprocess.run(["bash", str(pacote / "instalar-terra.sh"), "--ensaio"],
                          capture_output=True, text=True, env=env, timeout=180)


def ler(caminho: pathlib.Path) -> str:
    return caminho.read_text(encoding="utf-8", errors="replace") if caminho.exists() else ""


def principal() -> int:
    base = pathlib.Path(tempfile.mkdtemp(prefix="lecsor-terra-prova-"))
    pacote = montar_pacote(base)
    END = "https://terra.do-cliente.com.br"

    print("A) ensaio de verdade: o servidor é copiado, o ambiente gravado e as unidades montadas")
    destino = base / "destino-a"
    p = rodar(pacote, destino, {"LECSOR_ENDERECO": END, "LECSOR_TLS": "embutido",
                                "LECSOR_PORTA": "18085", "LECSOR_PORTA_TLS": "18443"})
    exigir(p.returncode == 0, "o instalador rodou sem erro (exit %d)" % p.returncode)
    exigir((destino / "app" / "ground" / "api.py").exists(), "o servidor foi copiado para <destino>/app")
    exigir((destino / "app" / "tools" / "mediamtx" / "mediamtx").exists(),
           "o mediamtx EMBUTIDO foi para dentro do app (T005, fora do Docker)")
    amb = ler(destino / "ambiente")
    exigir("LECSOR_TERRA_ENDERECO=%s" % END in amb, "o ambiente gravou o ENDEREÇO público")
    exigir("LECSOR_TERRA_TLS=embutido" in amb, "o ambiente gravou o modo de TLS")
    exigir("LECSOR_PORTA_API=18085" in amb, "o ambiente gravou a porta da API")
    terra = ler(destino / "unidades" / "lecsor-terra.service")
    exigir(terra and "__" not in terra, "a unidade da API foi renderizada SEM marcador sobrando")
    exigir(posix(destino) in terra, "a unidade da API aponta para o destino real")
    exigir("ExecStart=%s/iniciar-api.sh" % posix(destino) in terra,
           "a unidade da API sobe pelo iniciar-api.sh (não por um python3 do sistema)")
    med = ler(destino / "unidades" / "lecsor-mediamtx.service")
    exigir(posix(destino / "app" / "tools" / "mediamtx" / "mediamtx") in med,
           "a unidade do mediamtx executa o binário embutido no app")
    tls = ler(destino / "unidades" / "lecsor-terra-tls.service")
    exigir("ExecStart=%s/iniciar-tls.sh" % posix(destino) in tls, "a unidade de HTTPS sobe pelo iniciar-tls.sh")
    tls_ini = ler(destino / "iniciar-tls.sh")
    exigir("18443" in tls_ini, "e o iniciar-tls.sh usa a porta de TLS pedida (18443)")
    exigir("18085" in tls_ini, "encaminhando para a porta da API (18085)")
    launcher = ler(destino / "iniciar-api.sh")
    exigir(launcher and "python/bin/python3" in launcher,
           "o iniciar-api.sh prefere o Python DO PACOTE (cai no do sistema só se faltar)")
    exigir("LECSOR_FFMPEG" in launcher and "ffmpeg" in launcher,
           "e aponta o LECSOR_FFMPEG/FFPROBE para o ffmpeg do pacote")
    crt = destino / "tls" / "lecsor.crt"
    if shutil.which("openssl"):
        exigir(crt.exists() and crt.stat().st_size > 0, "o certificado auto-assinado foi gerado")
    else:
        print("  (nota) sem openssl nesta máquina — o certificado não foi cobrado")

    print("B) endereço que não é http(s) é RECUSADO e nada é instalado")
    destino_b = base / "destino-b"
    p = rodar(pacote, destino_b, {"LECSOR_ENDERECO": "ftp://terra.invalid", "LECSOR_TLS": "declarado"})
    exigir(p.returncode != 0, "o instalador recusou o endereço (exit %d)" % p.returncode)
    exigir("http" in (p.stderr + p.stdout), "e explicou por quê [%r]" % (p.stderr.strip().splitlines()[-1:] or [""]))
    exigir(not (destino_b / "ambiente").exists(), "e não gravou ambiente nenhum")

    print("C) TLS declarado não gera a unidade de HTTPS (o proxy é do cliente)")
    destino_c = base / "destino-c"
    p = rodar(pacote, destino_c, {"LECSOR_ENDERECO": "http://terra.interno.local:8085", "LECSOR_TLS": "declarado"})
    exigir(p.returncode == 0, "o instalador rodou (exit %d)" % p.returncode)
    exigir("LECSOR_TERRA_TLS=declarado" in ler(destino_c / "ambiente"), "o ambiente diz 'declarado'")
    exigir(not (destino_c / "unidades" / "lecsor-terra-tls.service").exists(),
           "e NÃO há unidade de HTTPS — o cliente usa o proxy dele")
    exigir((destino_c / "unidades" / "lecsor-terra.service").exists(), "mas a unidade da API existe")

    print("D) com o Python e o ffmpeg EMBUTIDOS: o instalador usa os DOIS do pacote")
    pacote_cheio = montar_pacote(base / "cheio", embutido=True)
    destino_d = base / "destino-d"
    p = rodar(pacote_cheio, destino_d, {"LECSOR_ENDERECO": "https://terra.cheio.com.br", "LECSOR_TLS": "declarado"})
    exigir(p.returncode == 0, "o instalador rodou com o pacote cheio (exit %d)" % p.returncode)
    exigir("python do pacote: Python 3.12.16" in p.stdout,
           "o instalador mediu o Python embutido (e não o do sistema) [%r]"
           % [l for l in p.stdout.splitlines() if "python do pacote" in l][:1])
    exigir((destino_d / "app" / "python" / "bin" / "python3").exists(), "o Python do pacote foi instalado")
    exigir((destino_d / "app" / "tools" / "ffmpeg" / "ffprobe").exists(), "o ffmpeg/ffprobe do pacote também")
    amb_d = ler(destino_d / "ambiente")
    exigir("LECSOR_FFMPEG=%s/app/tools/ffmpeg/ffmpeg" % posix(destino_d) in amb_d,
           "o ambiente aponta LECSOR_FFMPEG para o ffmpeg do pacote")
    exigir("LECSOR_FFPROBE=%s/app/tools/ffmpeg/ffprobe" % posix(destino_d) in amb_d,
           "e LECSOR_FFPROBE para o ffprobe do pacote")
    exigir("nao veio no pacote" not in p.stdout, "o instalador não reclamou de pacote incompleto")

    print("E) SEM systemd: o lecsor-terra.sh vai junto e responde")
    ini = destino_d / "lecsor-terra.sh"
    exigir(ini.exists() and os.access(ini, os.X_OK), "o lecsor-terra.sh está instalado e é executável")
    s = subprocess.run(["bash", str(ini), "status"], capture_output=True, text=True, timeout=60)
    exigir(s.returncode == 0, "o `status` sem systemd roda sem erro (exit %d)" % s.returncode)
    exigir("parado" in s.stdout, "e diz que nada está rodando (a prova não sobe serviço) [%r]"
           % s.stdout.strip().splitlines()[:2])

    print()
    if FALHAS:
        print("RESULTADO: %d falha(s):" % len(FALHAS))
        for f in FALHAS:
            print("  - " + f)
        return 1
    print("RESULTADO: tudo passou — o instalador do lado terra monta o terra no Linux de verdade: copia o "
          "servidor, grava o endereço e o TLS no ambiente (fora do código), embute o mediamtx, o Python e o "
          "ffmpeg (o cliente não instala nada) e sobe por systemd ou pelo lecsor-terra.sh; endereço "
          "inválido é recusado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
