# 046 — requirements

## Pedido (dono, verbatim, 10/12/2026)

*"não pode ser por tela preta, porque as que têm câmera às vezes pode ficar com a tela preta, já temos até
uma função para resetar, na área do admin eu devo poder marcar a câmera se transmite ou não"* — e, depois de
desativar e ver voltar: *"fiz a seleção de uma embarcação e apareceu novamente a AFN-USB na tela de
transmissões ao vivo"*.

## O que o dono quer

A marca **manual, por câmera, no admin** ("transmite / não transmite") e que ela **fique** — sem detecção
automática (a tela preta foi vetada).

## Medição (VPS, 10/12/2026)

| Fato | Onde |
|---|---|
| 12:35:21 `admin@lecsor.test` desativou a AFN-USB | `auditoria_acesso` |
| 12:38:41 o bordo reanunciou (`anuncio_bordo`) e a câmera voltou a `ativo=1` | `auditoria_acesso` |
| `SELECT ativo FROM cameras` da AFN-USB = **1** | `cameras` (VPS) |
| O `_anuncio_bordo` grava `ativo=excluded.ativo` (sobrescreve o admin) | `ground/api.py:7131` |
| Já existe o padrão "o admin decide" para o `tipo` | `ground/api.py:7111+`, `:7139` |

## Contrato

- `POST /api/cameras/<id>/ativo` — grava `ativo` **e** `ativo_definido_pelo_admin=1`.
- `POST /api/cameras/anuncio` (`_anuncio_bordo`) — só escreve `ativo` quando
  `ativo_definido_pelo_admin=0`; devolve o `ativo` **efetivo**.
- `GET /api/cameras` (cliente) — segue mostrando só `ativo=1` (nada a mudar).

## Não-objetivos

Detecção automática (tela preta), o teto (descartado), a grade (044), o seletor (045), o "ligar todas" (043).
