# 067 — Pedido de liberação do gate para a Fase 5 (T037-T043)

**Para:** Alexandre (dono)
**Data:** 17/12/2026
**Estado do trabalho:** Fases 1 a 4 fechadas e provadas (commits locais `576b5dc`, `b4ab82d`,
`70bcd49`, `d099717`), **nada empurrado** — `origin/main` segue em `611bc53`.

A Fase 5 é a única que precisa mexer em código legado (ligar os hooks no caminho real
das operações e colocar o widget no painel `/admin`). É o ato que a regra reserva ao dono,
por isso este pedido em vez de execução.

---

## 1. Estado do gate, medido hoje

`.reversa/reversa-config.json` no clone local (idêntico a `origin/main`):

```json
{
  "version": 1,
  "allowLegacyEdits": true,
  "allowedPaths": [
    "ground/agente_de_ordens.py",
    "ground/ingestao.py",
    "tests/test-bug-pcap-a-placa-de-captura-dorme.py",
    "tests/test-bug-reen-ligar-camera-apos-reenumeracao.py",
    "tests/test-bug-idlo-divergencia-de-id-sem-laco.py"
  ]
}
```

Ou seja: hoje está permissivo (`true`) e a lista não cobre nada do que a Fase 5 precisa.
Nenhum arquivo fora de `_reversa_forward/067-*/` foi tocado até agora.

## 2. O que a Fase 5 precisa editar

### 2.1 `ground/api.py` — ligar os hooks (T037-T041) e montar a trilha

Todos os 21 pontos abaixo foram conferidos linha a linha contra o `ground/api.py`
atual (HEAD `611bc53`); as linhas do `INTEGRACAO.md` batem 21/21.

| Ação | Operação | Linha de hoje |
|---|---|---|
| startup | após `BANCO` resolvido: `instalar_trilha(BANCO)` (idempotente) | `__init__`/`main` |
| T037 | `INSERT INTO transmissoes` | 7133 |
| T037 | `UPDATE transmissoes SET estado=?, motivo=?, encerrada_em=?` | 861 |
| T037 | `UPDATE transmissoes SET estado='no_ar'` (por flag) | 1021 |
| T037 | `UPDATE transmissoes SET estado='no_ar'` (por ordem atendida) | 7412 |
| T038 | `INSERT INTO gravacoes` | 3331 |
| T038 | `UPDATE gravacoes SET bytes=?, segundos=?, pronta_em=?` | 3340 |
| T038 | `UPDATE gravacoes SET avisada_em=?` | 3378 |
| T038 | `UPDATE gravacoes SET apagada_em=?` | 3395, 3487, 7302 |
| T038 | `UPDATE gravacoes SET baixada_em=?` | 5150 |
| T039 | `INSERT INTO ordens_do_bordo` | 846 |
| T039 | `UPDATE ordens_do_bordo SET estado='entregue'` | 1222, 5177 |
| T039 | `UPDATE ordens_do_bordo SET estado='atendida'` | 1027, 1032 |
| T039 | `UPDATE ordens_do_bordo SET estado=?, atendida_em=?, resultado=?` | 7406 |
| T040 | `INSERT INTO desejo_camera ... ON CONFLICT DO UPDATE` | 943, 6345 |
| T040 | `UPDATE desejo_camera SET manual=''` | 3634, 7147, 7149 |
| T041 | `INSERT INTO config_bordo ... ON CONFLICT DO UPDATE` | 1653 |
| rotas | montar `/api/trilha`, `/api/trilha/tipos`, `/integridade`, `/csv`, `/alertas`, `/sincronizar`, `/fragmento`, `POST /reparar` — delegando para `rotas.py` do pacote | tabela de rotas do handler |
| página | servir `/admin/trilha` (hoje `/admin/*` sai de `admin/`, linha 4563-4564) | 4561-4564 |

Padrão de cada hook: **depois** do `c.execute(...)` e **antes** do `conn.commit()`,
com os valores que a própria operação já tem em mãos. O hook é `try/except` interno
(`_registrar_seguro`): se a trilha falhar, **a operação de vídeo não cai** — há teste
para isso (`test_hook_nao_quebra_operacao_em_erro`). Custo por chamada: um INSERT local
em SQLite na mesma conexão, sem I/O de rede.

Detalhe de import: `hooks.py` mora no pacote; na subida da API entra um
`sys.path.insert(0, <pacote>)` (2 linhas, dentro do próprio `ground/api.py`) ou
`importlib.util.spec_from_file_location`. É a única "cola" nova no legado.

### 2.2 `admin/admin.js` + `admin/index.html` — o painel (T011 restante + T019)

- badge de alerta no menu (o que já funciona dentro de `/admin/trilha`) com o número de
  alertas ativos, buscando `GET /api/trilha/alertas`;
- entrada de menu para `/admin/trilha`;
- widget de alertas + toast no dashboard principal (mesmo CSS/JS já provados em
  `admin.html` do pacote — é mover, não redesenhar).

### 2.3 `ground/gravacao.py` — só se o dono quiser

`T038` cita o gravador. O caminho crítico de `gravacoes` já é coberto por `api.py`;
mexer em `gravacao.py` é opcional (deixo de fora, salvo ordem em contrário).

## 3. allowedPaths pedidos (para `allowLegacyEdits: false`)

```
ground/api.py
admin/admin.js
admin/index.html
_reversa_forward/067-trilha-de-auditoria-de-transmissao-e-gravacao/**
```

**Não serão tocados** (e o gate deve continuar barrando): `db/`, `tests/`, `desktop/`,
`entrada/`, `portal/`, `app/app.js`, `ground/gravacao.py` (salvo autorização explícita).

## 4. Como fica a execução, depois do "liberado"

1. `allowLegacyEdits: false` + os 4 caminhos acima (ato do dono ou autorizado por ele);
2. só então: ligar os 21 pontos + as rotas + o painel, em commits pequenos por hook;
3. suíte completa verde (hoje 111) + os 29 testes de hook;
4. subir a API e conferir que uma operação real (pedir → no ar → encerrar) gera os
   eventos esperados e que o `/admin/trilha` mostra a cadeia íntegra;
5. **T043 (aceite)**: sessão de 30 min no bordo real, com o dono olhando — é o único
   critério que fecha a feature.

## 5. O que eu peço

**Liberação do gate para a Fase 5**, com os 4 caminhos da seção 3. Se preferir, diga
apenas "liberado" que eu sigo na ordem acima (e reporto cada commit).
