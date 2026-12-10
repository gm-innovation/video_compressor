# 045 — roadmap

## 1. Objetivo

O cliente escolhe **uma, várias ou todas** as embarcações que já pode ver (abrindo com todas marcadas; sem
seletor quando só há uma), e o admin define o **endereço do lado terra** por embarcação **ou** por empresa,
podendo corrigi-lo depois de criada.

## 2. Contexto medido

Ver `requirements.md` (tabela, 16 linhas). Resumo: o seletor é single-choice e abre na primeira; `/api/cameras`
já devolve o escopo inteiro quando o parâmetro `embarcacao` não vem; o campo `terra_url` existe na embarcação
e o "editar embarcação" já o salva, mas o cartão não o mostra quando vazio; a empresa não tem endereço; e a
chave é quem leva o endereço ao bordo (`api.py:7803`, D3) — o bordo **não** descobre endereço novo.

## 3. Contrato (interfaces)

- `GET /api/cameras?embarcacao=<a,b,c>` — `IN (...)`; sem o parâmetro, todas as visíveis; a permissão por
  câmera continua no Python (`pode_ver_camera`). Vírgula no id não existe (ids são `[a-z0-9-]`).
- `GET /api/transmissao?embarcacao=<a,b,c>` — a união das sessões das embarcações pedidas; a permissão é
  conferida **por** embarcação.
- `POST /api/clientes` e `POST /api/clientes/<id>/editar` — aceitam `terra_url` (como a embarcação).
- `endereco_do_terra(embarcacao_id) -> str` — embarcação → empresa → `""` (o padrão da instalação).
- A chave (D3) passa a embutir o **efetivo** (`api.py:7803`).

## 4. Decisões

- **D1** — O controle múltiplo é um botão-pílula com a lista e caixas de marcar (não um `<select multiple>`,
  que exigiria Ctrl+clique). Cabe no `.pil` que já existe.
- **D2** — "Todas" e "Nenhuma" são atalhos dentro da lista; **nenhuma marcada** = a tela pede que marque
  (não volta sozinha para "todas") — o cliente vê que ele desmarcou tudo.
- **D3** — A herança do endereço é a da medição: **embarcação vence a empresa; a empresa vence o padrão**.
  Não há trava: quem quiser "por empresa" preenche só a empresa (as embarcações ficam vazias).
- **D4** — O bordo **não** ganha mecanismo de redescobrir endereço: o achado (`licenca.py:210-216`) entra no
  cartão como aviso — trocar o endereço exige reemitir a chave e refazer o vínculo.

## 5. Fases

- **F1 — o seletor** (A1-A6): `app/index.html`, `app/app.js`, `fronts/vms.css`, `ground/api.py`.
- **F2 — o endereço** (B1-B4): `ground/api.py` (coluna + `endereco_do_terra` + chave), `admin/admin.js`.
- **F3 — prova e publicação**: os testes, a prova vermelha, a regressão 042/043, o deploy e o vault.

## 6. Arquivos

`app/index.html` · `app/app.js` · `fronts/vms.css` · `ground/api.py` · `admin/admin.js` · `tests/` ·
`_reversa_forward/045-…/`.

## 7. Riscos

| Risco | Mitigação |
|---|---|
| O seletor múltiplo mexe na grade e na transmissão | regressão 042/043 verde antes de publicar |
| A coluna nova em `clientes` | migração idempotente (mesmo padrão do `terra_url`, `api.py:3078`) |
| A lista na URL | ids são `[a-z0-9-]`; o `IN` é montado com `?` por item |

## 8. Não-objetivos

O bordo (só envia), o cadastro de câmera (só no app de captura), o teto, o formato da chave, a grade (044).

## 9. Dúvidas

Nenhuma aberta: o dono respondeu com *"prossiga"* depois do plano (`.hermes/plans/2026-12-09-o-seletor-de-embarcacoes-e-o-endereco-do-terra.md`).

## 10. Critério de pronto

- [x] **A1** 1 embarcação → sem controle, nome como texto. — `e2e-o-seletor` A (o `#embarcacao` é `DIV`, sem botão/caixas).
- [x] **A2/A3** ≥2 → controle, abrindo com todas marcadas. — `e2e-o-seletor` B (rótulo "2 embarcações", 2 caixas marcadas, grade com as duas).
- [x] **A4** a lista de câmeras segue o marcado; o quadro nomeia a embarcação com mais de uma na tela. — `e2e-o-seletor` B/C (`nomeDaEmbarcacaoDaCamera`); `test-a-uniao` A/B.
- [x] **A5** o observador tem o mesmo controle. — `e2e-observador-do-radar` (adaptada: o `<select>` → a lista de caixas; abre com as 4 marcadas).
- [x] **A6** `/api/cameras?embarcacao=a,b` devolve a união; o fora do escopo continua fora. — `test-a-uniao` B/C/D/E (403 cross-empresa).
- [x] **B1** o cartão mostra o endereço efetivo + a origem. — `admin.js` (2967 "Lado terra da empresa", 3171 "Lado terra desta embarcação"); `test-o-endereco` B.
- [x] **B2/B3** empresa com campo; embarcação vence a empresa; os dois vazios → o padrão. — `test-o-endereco` A/B/C/D.
- [x] **B4** a chave carrega o efetivo. — `test-o-endereco` E.
- [x] **R** rodadas 042 e 043 verdes. — `test-teto-por-camera-e-sem-limite`, `test-o-botao-ligar-todas-a-carteira`, `e2e-ligam-todas-as-cameras` ✅.
- [x] **prova vermelha** antes do verde (os dois lados). — §2 do `audit.md` (3 provas vermelhas no código antigo).
