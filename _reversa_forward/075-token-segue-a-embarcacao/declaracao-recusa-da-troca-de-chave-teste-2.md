# Declaração — a RECUSA da troca de chave do teste 2 (dono, 30/12/2026 09:50)

**Medido em 30/12/2026, antes de qualquer código.** Texto do dono: *"A nova chave não foi aceita: nao falei com
o SERVIDOR CENTRAL — @url:`http://187.127.60.250:8085` em 0.0s: esta chave é de outra identidade: ela aponta
para um terra diferente desta máquina (teto de 15s por tentativa); a chave atual continua valendo"*.

## 1. Onde a recusa NASCE (medido no log de auditoria do central)

`auditoria_acesso` do diretório (VPS), **30/12/2026 12:49:30**, IP `189.1.136.122` (a saída do Servidor 2):

```
licenca_recusada_no_terra | identidade esperada vps-principal x respondida servidor-2 (a180869295e54639)
licenca_ativada           | lic-be16a59b23eb -> Bancada testes 2 (a180869295e54639)
```

A recusa nasce **no CENTRAL**, em `_assentar_no_terra` (**`ground/api.py:10558-10580`**), que o diretório roda
ao atender `POST /api/licenca/ativar` (rota **`ground/api.py:7549`**) porque ele também é lado terra
(`sou_o_lado_terra()`). O Servidor 2 só **repassou** a validação (`_trocar_licenca` →
`_validar_chave_no_central`, **`ground/api.py:10728-10775`**) e recebeu o 403 de volta — foi ele que montou o
texto "nao falei com o SERVIDOR CENTRAL — <url> em 0.0s: <motivo do central>".

## 2. Qual regra compara `terra_id` da chave com a máquina

- **`ground/licenca.py:650-660`** — `conferir_terra_esperado(esperado, respondido)`: recusa **só quando os dois
  são preenchidos e diferentes**; sem identidade esperada, não recusa.
- Chamada por **`ground/api.py:10564-10566`** com:
  - `esperado` = `ja_sou` = env `LECSOR_TERRA_ID` (**não definida** no diretório — medido) **ou** o `terra_id` do
    `licenca.json` do próprio diretório = **`vps-principal`** (medido em `/opt/pipeline/app/db/licenca.json`:
    `embarcacao_id=bancada`, `terra_id=vps-principal`, `maquina=srv1918673-726d5789`);
  - `respondido` = o `terra_id` da chave NOVA, que o diretório resolve pela **embarcação da chave** —
    `embarcacoes.terra_id` de **`Bancada testes 2` = `servidor-2`** (medido).
- Laço de identidade medido: a chave `…7UBN` é da embarcação `Bancada testes 2` (nome **Notebook**), cujo terra
  é **`servidor-2`** — **a própria máquina que pediu a troca**; quem comparou foi o DIRETÓRIO, contra a
  identidade DELE (`vps-principal`). Ou seja, o texto "aponta para um terra diferente desta máquina" é falso do
  ponto de vista da máquina que pediu: a chave aponta exatamente para ela.
- A mesma regra existe no lado terra local (`ground/api.py:10795-10805`, caminho sem lado terra configurado) —
  e ela é a certa **quando quem compara é a máquina de destino**; errada quando quem compara é o diretório.

## 3. O que a troca legítima de embarcação exige (derivado do medido)

1. **Quem compara identidade é o terra de DESTINO, não o diretório.** Com `esperado = respondido = servidor-2`
   a regra `conferir_terra_esperado` passa (ela só recusa quando diferem).
2. **O diretório não pode usar a identidade dele (`vps-principal`) como referência** para uma ativação pedida por
   outro terra — hoje todo pedido passa por `_assentar_no_terra` e é comparado com `vps-principal`.
3. **RN-45 x id de terra:** a identidade desta máquina é `DESKTOP-83326N1-50f06fba` (nome próprio), enquanto o
   terra registrado no diretório é `servidor-2`; a troca tem de resolver **qual dos dois** a chave espera, sem
   trocar um pelo outro em silêncio (RN-43: divergência se declara).
4. **Reativação da identidade desta máquina na nova embarcação, com auditoria** — o diretório já grava
   `licenca_ativada` (medido, mesmo segundo) e `licenca_recusada_no_terra`; falta o registro da troca ACEITA.
5. **`maquinas_max = 1` — o que já está contado (medido em `licenca_usos`):**
   - chave `…VR9U` (`lic-e1c47dea0350`): `DESKTOP-78DSH57-dd02cbca` (desde 23/11) **e**
     `DESKTOP-83326N1-50f06fba` (desde 29/12) → **2 máquinas**;
   - chave `…7UBN` (`lic-be16a59b23eb`): `Engenharia01-e4b018b7` (desde 22/12) **e**
     `DESKTOP-83326N1-50f06fba` (desde 22/12 15:07, **último uso 30/12 12:49:30 — o próprio ato da troca recusada
     somou o uso**, porque a ativação roda com `contar=True` antes de conferir a identidade).
   → a troca recusada **já gravou uso** na chave nova sem ter trocado nada: o efeito colateral está medido.
6. **O teste 1 não pode quebrar:** a `…VR9U` (bancada) segue carregada na VPS/bancada; a troca do Servidor 2 é
   só daquele terra.

## 4. O que NÃO sei

- Não li o `licenca.json` do Servidor 2 (sem acesso à máquina: `8765`/`22`/`3389` fechados; só `445` sem
  credencial) — o `esperado` medido é o do lado que comparou (o diretório).
- Não sei por que a linha `vps-principal` de `terras` anuncia `http://10.10.100.25:8765` (o endereço do Servidor
  2), anunciada em 30/12 12:47:21 — declarado como divergência, não resolvido.
