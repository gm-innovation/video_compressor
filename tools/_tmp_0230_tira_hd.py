"""Fase 1 da 0.23.0: tira a tela 'Imagens gravadas a bordo' da AREA DO ADMIN.

Dono (26/11/2026): "'imagens gravadas a bordo' nao faz sentido, so' preciso no monitoramento saber se
esta' sendo gravado a bordo". As ROTAS (/api/hd/*) ficam: servem o cliente (Radar de oleo/HD) e o
observador (Petrobras/IBAMA).

Idempotente: rodar de novo nao muda nada. Preserva CRLF (o admin.js e' CRLF).
"""
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
ADMIN = RAIZ / "admin" / "admin.js"
HTML = RAIZ / "admin" / "index.html"


def ler(p):
    with open(p, "r", encoding="utf-8", newline="") as f:
        return f.read()


def gravar(p, texto):
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(texto)


def tira_funcao(texto):
    """Remove a funcao `telaHdDoBordo` inteira (do comentario dela ate' a chave que a fecha)."""
    inicio = texto.find("/* ==================================== IMAGENS GRAVADAS A BORDO")
    if inicio < 0:
        return texto, False
    # a funcao comeca depois do comentario e termina na primeira linha que e' so' "}" no comeco da linha
    corpo = texto.find("async function telaHdDoBordo(t) {", inicio)
    if corpo < 0:
        return texto, False
    fim = texto.find("\n}", corpo)
    if fim < 0:
        return texto, False
    fim += 3  # come a chave + a quebra
    return texto[:inicio] + texto[fim:], True


def main():
    mudou = []

    texto = ler(ADMIN)
    antes = texto

    # 1) a funcao inteira
    texto, tirou = tira_funcao(texto)
    if tirou:
        mudou.append("funcao telaHdDoBordo removida")

    # 2) a legenda da tela no SUBS
    linha = ("  hd_bordo: ['Imagens gravadas a bordo', 'O HD do computador de captura, embarcação por "
             "embarcação: o que ele gravou (o radar de óleo grava o tempo todo), pesquisável por data e hora. "
             "O pedido vai ao bordo e o download abre quando o trecho chega em terra.'],\r\n")
    if linha in texto:
        texto = texto.replace(linha, "")
        mudou.append("legenda hd_bordo fora do SUBS")

    # 3) o despacho
    alvo = "    saude_bordo: telaSaudeDoBordo, saude: telaSaude,\r\n    hd_bordo: telaHdDoBordo };"
    if alvo in texto:
        texto = texto.replace(alvo, "    saude_bordo: telaSaudeDoBordo, saude: telaSaude };")
        mudou.append("despacho hd_bordo removido")

    # 4) a tela de formulario (auto-refresh nao repinta)
    alvo2 = "const TELAS_DE_FORMULARIO = { empresas: 1, envios: 1, hd_bordo: 1, usuarios: 1, licencas: 1,"
    if alvo2 in texto:
        texto = texto.replace(alvo2, "const TELAS_DE_FORMULARIO = { empresas: 1, envios: 1, usuarios: 1, licencas: 1,")
        mudou.append("hd_bordo fora de TELAS_DE_FORMULARIO")

    # 5) o estado A.hd da tela (so' ela usava)
    if "A.hd" in texto:
        print("AVISO: ainda ha' A.hd no admin.js — conferir a mao")

    if texto != antes:
        gravar(ADMIN, texto)
    print("admin.js:", "; ".join(mudou) if mudou else "nada a mudar")

    # ---- index.html: o item de menu
    h = ler(HTML)
    antes_h = h
    bloco = ('    <!-- IMAGENS GRAVADAS A BORDO (plano único, 25/11/2026 — dono: "ainda não consigo acessar '
             'as imagens\r\n         na área do admin, precisa resolver isso"): o HD do computador de captura, '
             'no admin. -->\r\n    <button class="item" data-tela="hd_bordo"><span class="ic">🛰</span>Imagens '
             'gravadas a bordo</button>\r\n')
    if bloco in h:
        h = h.replace(bloco, "")
        mudou.append("item de menu fora do index.html")
    if h != antes_h:
        gravar(HTML, h)
    print("index.html:", "item de menu removido" if h != antes_h else "nada a mudar")

    # ---- conferencia
    junto = ler(ADMIN) + ler(HTML)
    for proibido in ("Imagens gravadas a bordo", "telaHdDoBordo", "hd_bordo"):
        if proibido in junto:
            print(f"FALHOU: ainda existe {proibido!r}")
            return 1
    print("CONFERIDO: nenhuma sobra de 'Imagens gravadas a bordo'/telaHdDoBordo/hd_bordo no admin")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
