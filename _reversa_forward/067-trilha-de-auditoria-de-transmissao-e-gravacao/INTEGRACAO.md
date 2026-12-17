# Guia de Integração — Fase 5: Hooks em eventos reais (T037-T043)

Este guia mostra **onde** cada hook deve ser chamado em `ground/api.py` para que
toda mudança de estado nas tabelas do sistema gere um evento na trilha de auditoria.

**Atenção:** esta integração exige modificar arquivos em `ground/`
(`allowLegacyEdits=true`), sujeito a aprovação do dono. Até lá, os hooks
existem em `_reversa_forward/067-*/hooks.py` e podem ser chamados manualmente
em testes ou por um script de ponte.

---

## Setup (uma vez, no startup)

No final do `__init__` ou no `main()` da API (`ground/api.py`), depois que
`BANCO = caminho_banco()` for resolvido:

```python
from hooks import instalar_trilha
instalar_trilha(BANCO)
```

Idempotente — pode chamar toda vez que a API subir.

---

## T037 — Hook transmissoes

**Arquivo:** `ground/api.py`

### Onde chamar

| Operação | Localização | Como chamar |
|---|---|---|
| INSERT (nova transmissão) | Linha ~7133 (`INSERT INTO transmissoes`) | Após o `c.execute(...)`, antes do `conn.commit()` |
| UPDATE estado | Linha ~861 (`UPDATE transmissoes SET estado=...`) | Após o `c.execute(...)`, antes do `conn.commit()` |
| UPDATE no_ar por flag de estado | Linha ~1021 (`UPDATE transmissoes SET estado='no_ar'`) | Após o `c.execute(...)` |
| UPDATE no_ar por ordem atendida | Linha ~7412 (`UPDATE transmissoes SET estado='no_ar'`) | Após o `c.execute(...)` |

### Código sugerido

```python
from hooks import hook_transmissao

# Após INSERT:
depois = {  # montar com os valores inseridos
    'id': tid, 'embarcacao_id': emb, 'camera_id': cam_id,
    'fluxo_id': fluxo, 'usuario_email': email,
    'segundos_max': seg_max, 'estado': 'pedida',
    'criada_em': criada_em, 'batimento_em': batimento_em,
}
hook_transmissao(BANCO, antes=None, depois=depois)

# Após UPDATE:
antes = {  # o estado ANTES da mudança (se tiver)
    'id': tid, 'estado': estado_antigo, 'camera_id': cam_id,
    'embarcacao_id': emb, 'criada_em': criada_em,
}
depois = {**antes, 'estado': estado_novo,
          'encerrada_em': encerrada_em, 'motivo': motivo}
hook_transmissao(BANCO, antes=antes, depois=depois)
```

---

## T038 — Hook gravacoes

**Arquivo:** `ground/api.py`, `ground/gravacao.py`

### Onde chamar

| Operação | Localização | Como chamar |
|---|---|---|
| INSERT | api.py ~3331 (`INSERT INTO gravacoes`) | Após o `c.execute(...)` |
| pronta_em | api.py ~3340 (`UPDATE gravacoes SET bytes=..., pronta_em=...`) | Após o `c.execute(...)` |
| avisada_em | api.py ~3378 (`UPDATE gravacoes SET avisada_em=...`) | Após o `c.execute(...)` |
| baixada_em | api.py ~5150 (`UPDATE gravacoes SET baixada_em=...`) | Após o `c.execute(...)` |
| apagada_em | api.py ~3395, ~3487, ~7302 (`UPDATE gravacoes SET apagada_em=...`) | Após o `c.execute(...)` |

### Código sugerido

```python
from hooks import hook_gravacao

# Após INSERT:
depois = {
    'transmissao_id': tid, 'embarcacao_id': emb,
    'usuario_email': email, 'camera_id': cam_id,
    'comecou_em': comecou_em,
}
hook_gravacao(BANCO, antes=None, depois=depois)

# Após UPDATE (ex.: pronta_em):
antes = {'transmissao_id': tid, 'camera_id': cam_id,
         'embarcacao_id': emb, 'pronta_em': ''}
depois = {**antes, 'pronta_em': em_iso(), 'bytes': bytes_, 'segundos': seg}
hook_gravacao(BANCO, antes=antes, depois=depois)
```

---

## T039 — Hook ordens_do_bordo

**Arquivo:** `ground/api.py`

### Onde chamar

| Operação | Localização | Como chamar |
|---|---|---|
| INSERT | api.py ~846 (`INSERT INTO ordens_do_bordo`) | Após o `c.execute(...)` |
| UPDATE → entregue | api.py ~1222, ~5177 (`UPDATE ... SET estado='entregue'`) | Após o `c.execute(...)` |
| UPDATE → atendida | api.py ~1027, ~7406 (`UPDATE ... SET estado='atendida'`) | Após o `c.execute(...)` |
| UPDATE → erro | api.py ~7406 (`UPDATE ... SET estado=?, atendida_em=?, resultado=?`) | Após o `c.execute(...)` |

### Código sugerido

```python
from hooks import hook_ordem_bordo

# Após INSERT:
depois = {
    'id': oid, 'embarcacao_id': emb, 'camera_id': cam_id,
    'fluxo_id': fluxo, 'acao': acao,
    'transmissao_id': tid, 'motivo': motivo, 'estado': 'pedido',
}
hook_ordem_bordo(BANCO, antes=None, depois=depois)

# Após UPDATE:
antes = {'id': oid, 'estado': estado_antigo}
depois = {**antes, 'estado': estado_novo, 'resultado': resultado}
hook_ordem_bordo(BANCO, antes=antes, depois=depois)
```

---

## T040 — Hook desejo_camera

**Arquivo:** `ground/api.py`

### Onde chamar

| Operação | Localização | Como chamar |
|---|---|---|
| INSERT / UPSERT | api.py ~943 (`INSERT INTO desejo_camera ... ON CONFLICT DO UPDATE`) | Após o `c.execute(...)` |
| INSERT / UPSERT (admin) | api.py ~6345 | Após o `c.execute(...)` |
| UPDATE manual | api.py ~3634, ~7147 | Após o `c.execute(...)` |

### Código sugerido

```python
from hooks import hook_desejo_camera

# Após INSERT/UPSERT:
antes = None  # ou o estado anterior, se disponível
depois = {
    'camera_id': cam_id, 'embarcacao_id': emb,
    'desejo': desejo, 'versao': versao,
    'motivo': motivo, 'transmissao_id': tid,
    'manual': manual or '',
}
hook_desejo_camera(BANCO, antes=antes, depois=depois)

# Se for UPDATE (com estado anterior disponível):
antes = {'camera_id': cam_id, 'embarcacao_id': emb,
         'desejo': desejo_antigo, 'versao': versao_antiga,
         'manual': manual_antigo}
hook_desejo_camera(BANCO, antes=antes, depois=depois)
```

---

## T041 — Hook config_bordo

**Arquivo:** `ground/api.py`

### Onde chamar

| Operação | Localização | Como chamar |
|---|---|---|
| INSERT / UPSERT | api.py ~1653 (`INSERT INTO config_bordo ... ON CONFLICT DO UPDATE`) | Após o `c.execute(...)` |

### Código sugerido

```python
from hooks import hook_config_bordo

# Após INSERT/UPSERT:
antes = None  # None para INSERT
depois = {
    'embarcacao_id': emb, 'camera_id': cam_id,
    'chave': chave, 'valor': valor,
    'versao': versao, 'origem': origem,
}
hook_config_bordo(BANCO, antes=antes, depois=depois)

# Se for UPDATE (com valor anterior):
antes = {'embarcacao_id': emb, 'camera_id': cam_id,
         'chave': chave, 'valor': valor_antigo, 'versao': v_antiga}
hook_config_bordo(BANCO, antes=antes, depois=depois)
```

---

## Testes

```bash
# Suíte de hooks (23 testes):
python3 run-tests.py

# Regressão da Fase 1 (4 cenários):
python3 test-regressao-fase1.py

# Todos os testes da Fase 1 (12 testes, requer pytest):
# pytest test-trilha.py -v
```

---

## Aceite do dono (T043)

Após a integração em `ground/api.py`:

1. Subir a API com `instalar_trilha(BANCO)` no startup
2. Fazer uma transmissão real pelo /app (pedir, ver ao vivo, encerrar)
3. Verificar `/admin/trilha` — eventos aparecem com cores por tipo
4. Verificar indicador de integridade no topo — verde "chain íntegra (N entradas)"
5. Verificar que adulteração manual de uma linha no banco acende o alerta vermelho
6. Sessão de 30 min com o dono para aprovação final

## Integração no sistema real (medida em 17/12/2026 — T005)

O que os hooks fazem NO SISTEMA (não no pacote):

- `ground/api.py` importa a ponte (`_reversa_forward/067-*/ponte_api.py`) no boot. Sem o pacote, um
  stub silencioso mantém a API de pé e NADA registra (`_TrilhaDesligada`).
- A tabela `eventos_auditoria` nasce junto do esquema, dentro de `inicializar()` — o mesmo lugar em
  que o banco do bordo é criado.
- Os eventos são registrados na **mesma conexão/transação** da operação (`antes_de`/`depois_de` no
  `api.py`): rollback da operação desfaz o evento, e falha da trilha nunca derruba a operação.
- Rotas servidas pelo próprio `ground/api.py`: `GET /api/trilha`, `GET /api/trilha/alertas`,
  `GET /api/trilha/integridade`, `POST /api/trilha/reparar` (200 reparou / 409 já estava íntegra).
- A tela vive no /admin real: item de menu "Trilha de auditoria" (`admin/index.html`) + a tela em
  `admin/admin.js` (`telaTrilha`, `carregarTrilha`, `pintarTrilha`, `atualizarBadgeDaTrilha`), com
  selo de integridade, contadores, alertas em cor, SOM quando o conjunto de alertas MUDÁ, contador no
  menu e o botão de reparo com recado.

Evidência: `audit/T005-prova-da-fase-5-20261217.txt` (probes `audit/probe-hooks-api-real-fase5.py`,
`audit/probe-rotas-trilha-api-real-fase5.py`, `audit/prova-admin-real-fase5-cdp.py`).
