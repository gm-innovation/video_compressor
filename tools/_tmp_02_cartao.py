#!/usr/bin/env python3
"""Acoes do cartao da camera passam a atualizar SO' o cartao (nao a tela toda).

O `admin.js` e' CRLF: as trocas sao feitas no arquivo lido em binario, com \r\n explicito.
"""
import pathlib
import sys

ALVO = pathlib.Path(__file__).resolve().parents[1] / "admin" / "admin.js"
texto = ALVO.read_bytes().decode("utf-8")

TROCAS = [
    # 1. salvar nome
    ("    // ATUALIZA PRIMEIRO: o recado vive dentro da tela e o redesenho o apagaria (a tela mostra o nome\r\n"
     "    // novo do cartao e o aviso fica na cara do admin).\r\n"
     "    await atualizar();\r\n",
     "    // REFAZ SO' ESTE CARTAO: o recado vive dentro da tela e o redesenho o apagaria, e a tela do\r\n"
     "    // usuario (a rolagem, os outros cartoes) nao pode ser remontada por baixo dele.\r\n"
     "    await refazerCartao(c.id);\r\n"),
    # 2. ativar / desativar
    ("{ ativo: !c.ativo }) });\r\n    await atualizar();\r\n",
     "{ ativo: !c.ativo }) });\r\n    await refazerCartao(c.id);\r\n"),
    # 3. aplicar qualidade
    ("chave: 'alvo_kbps', valor: sel.value }) });\r\n    await atualizar();\r\n",
     "chave: 'alvo_kbps', valor: sel.value }) });\r\n    await refazerCartao(c.id);\r\n"),
    # 4. aplicar tipo
    ("JSON.stringify({ tipo: tipo.value }) });\r\n    await atualizar();\r\n",
     "JSON.stringify({ tipo: tipo.value }) });\r\n    await refazerCartao(c.id);\r\n"),
    # 5. desligar o envio
    ("camera_id: c.id }) });\r\n      await atualizar();\r\n",
     "camera_id: c.id }) });\r\n      await refazerCartao(c.id);\r\n"),
    # 6. remover (a camera sai da lista -> o cartao nao existe mais e a tela toda e' redesenhada)
    ("{ method: 'POST', body: JSON.stringify({}) });\r\n      await atualizar();\r\n",
     "{ method: 'POST', body: JSON.stringify({}) });\r\n      await refazerCartao(c.id);\r\n"),
]

for i, (antes, depois) in enumerate(TROCAS, 1):
    n = texto.count(antes)
    if n != 1:
        print(f"ABORTA: troca {i}: esperava 1 ocorrencia, achei {n}")
        sys.exit(1)
    texto = texto.replace(antes, depois)
    print(f"troca {i}: ok")

ALVO.write_bytes(texto.encode("utf-8"))
print("admin.js atualizado (6 acoes do cartao agora recarregam so' o cartao)")
