# 062 — Ações (o que mudou de verdade)

## `ground/api.py` — `_desejo_das_cameras` (o motivo deixa de ser genérico)

**Antes** (`ground/api.py:898`): sem sessão viva, `desejo, motivo, tid = "parar", "ninguem esta' assistindo", ""`.
A tela e o bordo pintam **este** campo — era ele que fazia o dono ler *"parada (ninguém assistindo)"* sem
nunca saber **qual** das duas regras (ou a tela do cliente) havia encerrado.

**Depois:** o motivo nomeia a **última sessão encerrada** daquela câmera:

```sql
SELECT motivo FROM transmissoes
 WHERE camera_id=? AND estado NOT IN ('pedida','no_ar')
 ORDER BY COALESCE(NULLIF(encerrada_em,''), criada_em) DESC, rowid DESC LIMIT 1
```

→ `"ninguem esta' assistindo — a tela do cliente foi fechada"` (o motivo cru do `transmissoes.motivo`).
Sem nenhuma sessão na história, continua o genérico.

**Por que é seguro:** só o TEXTO do motivo muda; o `desejo` (ligar/parar), o `versao` e o `transmissao_id`
seguem iguais, então o bordo continua agindo na diferença como antes.

## `tests/test-062-a-transmissao-que-cai-e-a-gravacao-que-nao-desliga.py` (novo)

Prova de mesa, sem navegador: sobe o `ground/api.py` de verdade num banco próprio e chama a regra real.

1. sessão com batimento em dia e dentro do tempo **NÃO** cai — OK
2. sair da tela > 60 s encerra e o motivo **nomeia a regra dos 60 s** — OK
3. bater o tempo encerra (`expirada`) e o motivo **nomeia o tempo** — OK
4. **[era o defeito]** o desejo traz o **motivo real** do encerramento, não o genérico — OK depois do fix

## Verificação

- `tests/test-062-*.py` → **TUDO VERDE** (4/4).
- `tests/test-agente-de-ordens.py` → OK (o agente do bordo não mudou de comportamento).
- `tests/e2e-a-banda-e-o-ninguem-acompanhando-no-hd.py` → OK (o motivo do ao vivo segue igual).
- `tests/test-a-camera-que-o-admin-desativou-nao-volta.py` → OK.
- `tests/test-envio-ao-vivo-publica.py` → OK.
- `tests/test-ao-vivo-do-admin-ligar-parar-e-gravando-a-bordo.py` → **já falhava no HEAD** (conferido com
  `git stash`): não é regressão da 062.

## Aberto (não feito nesta rodada)

- Fase 4: o envio da câmera do gravador **ler o relé** (item 3) — a medir no PC de captura.
- Fase 3 (item 4): o painel do admin só dizer "no ar" com **quadro chegando**.
