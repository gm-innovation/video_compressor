import os
import tarfile

p = "dist/terra-linux-amd64/lecsor-terra-0.75.0-linux-amd64.tar.gz"
print("arquivo:", p, os.path.getsize(p), "bytes")
alvos = {
    "servidor/ground/agente_de_ordens.py": ["or 10.0", "max(10.0, v)"],
    "servidor/ground/api.py": ['"atencao": 60.0, "problema": 180.0'],
    "servidor/admin/admin.js": ["auto-refresh 10 s", "sem novidade desde", "_baldeDaIdade", "}, 10000);"],
}
with tarfile.open(p) as tf:
    nomes = tf.getnames()
    print("entradas:", len(nomes), "| trilha.py presente:", any(n.endswith("trilha.py") for n in nomes))
    for alvo, ags in alvos.items():
        hit = next((n for n in nomes if n.endswith(alvo)), None)
        if not hit:
            print(alvo, "AUSENTE")
            continue
        t = tf.extractfile(hit).read().decode("utf-8", "replace")
        print(alvo, {a: t.count(a) for a in ags})
print("OK")
