# 026 — o fuso do bloco, a cota do HD e as câmeras que gravam (tudo no admin)

- **R-A.** O eixo do tempo é UM só: o nome do bloco carrega a hora **LOCAL** do bordo; o bordo passa a **carimbar o fuso** no `inicio` (`_quando().astimezone()`) e o terra lê o fuso do próprio dado — ou, em catálogo velho sem fuso, o do **BORDO** (`_fuso_do_bordo()`, padrão `-03:00`, corrigível por `LECSOR_FUSO_BORDO`).
- **R-B.** A **cota do HD aparece sempre** no admin (o `hd_cota_gb` deixa de ficar escondido atrás do caso "mais de um disco").
- **R-C.** A escolha das **câmeras que gravam** é do **ADMIN**: a lista mora na `config.json` do HD (`hd_cameras`), entra no `CHAVES_DE_CONFIG` e no `/api/hd/escolher`, e a **escolha do admin VENCE a instalação** (`LECSOR_HD_CAMERAS`).
- **R-D.** Nada de bump/release antes do teste do dono: a versão só sobe quando ele finalizar (*"só vamos atualizar a versão quando ela for finalizada"*). Corrigir a **web** (VPS) não é release.
- **R-E.** O painel do HD no admin tem que ser **legível**: DOIS cartões (disco/cota e câmeras), com o caminho do disco quebrando dentro do cartão, o **nome de cada câmera visível** e a ação numa linha própria — nada pendurado como coluna solta da `.linha-form`.

Fonte: dono, 07/12/2026 — *"tem algo errado… a hora que ele está fornecendo tem um erro de 3h, um deve estar em utc e outro em brt, o bloco selecionado é de minutos atrás, não de horas"* · *"o admin pode selecionar as câmeras que serão gravadas além do radar de óleo"* · *"só vamos atualizar a versão quando ela for finalizada"*.

Medição (VPS, 07/12/2026 11:37 UTC): `saude_bordo.retrato.gerado_em = "2026-12-07T08:37:18-03:00"` (BRT) × `recebido_em = "2026-12-07T11:37:19+00:00"` (UTC) = **3 h exatos**; bloco mais novo `bloco-20261207-083600` (nome = hora **local**).

Provas (vermelhas antes do fix, verdes depois): `tests/test-o-fuso-do-bloco-e-do-dono.py` · `tests/test-as-cameras-que-gravam-e-o-admin.py`.
