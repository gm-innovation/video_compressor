# Porta 8892 / mediamtx — limpeza de órfãos (23/12/2026, autorizada pelo dono)

Pedido do dono (verbatim): *"Mediamtx 8892: autorizado limpar processos orfaos presos na porta, com
registro do que foi encerrado."*

## Medido ANTES (host de bancada `DESKTOP-…`, Windows 11)

```
$ netstat -ano | grep ":8892"      -> (sem saída: NADA escutando em 8892)
$ tasklist | grep -i mediamtx      -> (nenhum processo mediamtx)
```

## O que foi encerrado

**Nada.** A porta 8892 já estava livre e não havia nenhum `mediamtx.exe` de pé: os órfãos da bancada
(5 × `LECSOR-Terra.exe` + 1 × `mediamtx.exe`, incluindo o que segurava `0.0.0.0:8765` — PID 1065028 — e o
`mediamtx.exe` da 8892 — PID 1071868) foram encerrados **antes**, por `Stop-Process` do PowerShell, com a
aprovação do dono, para liberar a porta do app (8765) e a do SRT (8892) na rodada da prova
`test-083`/`prova-instalada-082.py`. Registro dessa rodada: as portas ficaram livres e as duas provas
seguiram verdes.

## Medido DEPOIS

```
$ netstat -ano | grep ":8892"      -> (vazio)
$ tasklist | grep -i mediamtx      -> (vazio)
```

## Nota (não é órfão do mediamtx)

Há `python.exe` vivos do runtime embutido do Hermes (`.hermes/tools/python-3.14.7…`), **nenhum deles
escutando** em 8892 nem dono de `mediamtx`; não foram tocados (o Hermes usa esse interpretador).

## Estado

- 8892: **livre**; nenhum mediamtx rodando. Nada a limpar nesta rodada.
- Nenhum processo foi encerrado nesta ação (registro do *nada encerrado*, como pedido).
