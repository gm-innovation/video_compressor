"""MEDICAO da queixa 2 do dono (26/11/2026): "do nada a pagina pisca e eu perco o que estou fazendo".

O auto-refresh do admin (admin.js:103) chama `atualizar()` a cada 15 s e repinta a tela toda
(`desenhar()`) quando a "impressao digital" (`assinaturaTelas`, admin.js:176) muda. Esta medicao
reproduz ESSA impressao digital em Python: pega os mesmos 9 payloads, tira os campos de RUIDO_TELA e
compara duas leituras separadas por alguns segundos. Campo que muda sozinho = a tela repinta sozinha.

Nao inventa: se nada mudar na bancada, diz que nao reproduziu aqui.
"""
import http.cookiejar
import json
import os
import sys
import time
import urllib.error
import urllib.request

PORTA = int(os.environ.get("LECSOR_PORTA_MEDIR", "8771"))
BASE = "http://127.0.0.1:%d" % PORTA
ADMIN = ("admin@lecsor.test", "bancada-2026")
ESPERA = int(os.environ.get("LECSOR_ESPERA_PISCA", "20"))
RUIDO = {"gerado_em", "uptime_s", "idade_s", "atualizado_em", "lido_em", "agora"}

cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))


def pegar(rota):
    req = urllib.request.Request(BASE + rota)
    try:
        with op.open(req, timeout=20) as r:
            return json.loads(r.read().decode() or "{}")
    except Exception:  # noqa: BLE001
        return None


def login():
    req = urllib.request.Request(BASE + "/api/entrar", data=json.dumps(
        {"email": ADMIN[0], "senha": ADMIN[1]}).encode(),
        headers={"Content-Type": "application/json"})
    with op.open(req, timeout=20) as r:
        return json.loads(r.read().decode() or "{}")


def instantaneo():
    """Os mesmos 9 payloads do `atualizar()` do admin.js, na mesma ordem da assinatura."""
    return {
        "resumo": pegar("/api/resumo"),
        "embarcacoes": pegar("/api/embarcacoes"),
        "cameras": pegar("/api/cameras"),
        "clientes": pegar("/api/clientes"),
        "usuarios": pegar("/api/usuarios"),
        "sistema": pegar("/api/sistema"),
        "cameras/detalhe": pegar("/api/cameras/detalhe"),
        "prontidao": pegar("/api/cameras/prontidao"),
        "licencas": pegar("/api/licencas"),
    }


def sem_ruido(no, caminho=""):
    """A mesma poda do `RUIDO_TELA` (replacer do JSON.stringify): tira as chaves de relogio."""
    if isinstance(no, dict):
        return {k: sem_ruido(v, caminho + "/" + k) for k, v in no.items() if k not in RUIDO}
    if isinstance(no, list):
        return [sem_ruido(x, caminho + "[]") for x in no]
    return no


def diferencas(a, b, caminho=""):
    """Onde exatamente as duas leituras diferem (para dizer QUAL campo faz a tela piscar)."""
    if type(a) is not type(b):
        return ["%s: %r -> %r" % (caminho, a, b)]
    if isinstance(a, dict):
        fora = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                fora.append("%s/%s: %s" % (caminho, k, "apareceu" if k not in a else "sumiu"))
            else:
                fora += diferencas(a[k], b[k], caminho + "/" + k)
        return fora
    if isinstance(a, list):
        if len(a) != len(b):
            return ["%s: lista %d -> %d" % (caminho, len(a), len(b))]
        fora = []
        for i, (x, y) in enumerate(zip(a, b)):
            fora += diferencas(x, y, "%s[%d]" % (caminho, i))
        return fora
    return [] if a == b else ["%s: %r -> %r" % (caminho, a, b)]


def principal():
    print("== bancada %s ==" % BASE)
    print("login:", json.dumps(login(), ensure_ascii=False)[:120])
    p1 = instantaneo()
    a1 = json.loads(json.dumps(sem_ruido(p1)))
    print("1a leitura: %s bytes de assinatura" % len(json.dumps(a1)), flush=True)
    print("aguardando %ds (o mesmo intervalo do auto-refresh e' 15s)..." % ESPERA, flush=True)
    time.sleep(ESPERA)
    p2 = instantaneo()
    a2 = json.loads(json.dumps(sem_ruido(p2)))
    d = diferencas(a1, a2)
    if not d:
        print(">>> NAO reproduziu na bancada: nada que a assinatura olha mudou em %ds." % ESPERA)
        print(">>> (a bancada nao tem bordo batendo o coracao nem transmissao no ar)")
        return 0
    print(">>> A ASSINATURA MUDA SOZINHA (%d campo(s)) -> o admin repinta a tela toda:" % len(d))
    for x in d[:25]:
        print("   ", x[:200])
    return 0


if __name__ == "__main__":
    sys.exit(principal())
