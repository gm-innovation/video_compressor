"""Insere a NOTA da 0.21.0 em tools/publicar-releases.py (o arquivo e' CRLF e a nota e' uma linha
unica com \\n escapado, como as outras)."""
import io

CAMINHO = r"C:/Users/EngenhariaGoogleMari/lecsor-pipeline-video/tools/publicar-releases.py"

NOTA = """**Qualidade de envio com 3,0 / 2,5 / 2,0 Mbps de verdade, e a tela "Configuração do bordo" sai do caminho: o teto da embarcação vai para o cartão da embarcação e a qualidade de envio mora no cartão da câmera.**

Pedido do dono (26/11/2026): "inclua no plano mais possibilidades de qualidade de envio, 2mbps, 2,5mbps e 3mbps" · "o bloco de seleção de qualidade de envio sumiu da tela de configuração de bordo" · "se eu consigo editar empresa, embarcação e câmeras em 'Empresas e configuração', é necessário 'Configuração do bordo'?" · "não daria pra mudar para essa outra tela e remover configuração do bordo? precisamos deixar tudo mais simples".

**1. A lista de qualidade ganhou 3,0 / 2,5 / 2,0 Mbps** — passou de 6 para 9 níveis, exibidos do maior para o menor (3000 / 2500 / 2000 / 1500 / 1200 / 1000 / 800 / 500 / 300 kbps). A lista continua FECHADA — o servidor recusa qualquer valor fora dela — e agora é UMA fonte só: o admin deriva de uma constante única e `tests/test-lista-de-alvos-igual-ao-servidor.py` compara as duas listas. A escada de sugestão de qualidade, que estava copiada à mão e parava em 1500k, passa a sair da própria lista do produto.

**2. O TETO de transmissão da embarcação foi para o cartão da embarcação**, em "Empresas e configuração" → "Abrir" na empresa, ao lado de "editar embarcação": campo em minutos, botão "Publicar teto" e o estado (publicado / aplicado pelo bordo). Mesma chave (`teto_s`, `camera_id` vazio), mesma rota (`POST /api/config`) e mesmo comportamento do bordo.

**3. A tela "Configuração do bordo" saiu do menu.** Ela era só do admin e o que tinha de único era o teto; o ajuste por câmera (qualidade de envio, tipo, ligar/desligar) já morava no cartão da câmera desde a 0.20.0. Com isso o defeito que a tabela dela mostrava — chamar de "RECUSADO" o que o bordo confirmou — desaparece junto, e a tabela de configuração e as rotas continuam as mesmas para o bordo.

**4. O menu da qualidade nunca mais abre em branco.** O seletor de qualidade do cartão da câmera era o único campo do cartão que aparecia vazio quando a câmera não tinha qualidade publicada (era o que o dono via no print): agora a primeira opção (o padrão do produto) fica escolhida, e um valor fora da lista continua visível como "(fora da lista)".

**5. O que continua igual:** a lista é fechada no servidor (`VALORES_DE_ALVO` / `ALVOS_DE_QUALIDADE`), o bordo recebe a configuração por publicação do admin e confirma o que aplicou, o lado terra nunca abre conexão para o bordo, e nome/tipo da câmera seguem no cartão dela.

**Ficou fora, esperando a sua decisão:** botão para EXCLUIR câmera. A rota existe e é testada (`POST /api/cameras/<id>/remover`, só admin, tira da operação sem apagar histórico) — o que não existe é o botão no cartão da câmera. Falta escolher se "excluir" é desativar (o que já existe) ou remover de verdade.

Provas: `tests/test-lista-de-alvos-igual-ao-servidor.py` (**novo** — as duas listas idênticas, ordem do maior para o menor, nenhuma cópia antiga de volta e a tela removida que não volta) e `tests/e2e-qualidade-e-teto-em-empresas.py` (**novo** — navegador de verdade: o menu sem "Configuração do bordo", o teto no cartão da embarcação, os 9 níveis no cartão da câmera, publicar 3,0 Mbps e o teto gravando no banco, e o servidor aceitando 3000k e recusando 4000k), mais `tools/regressao-0130.py` (39 provas) e `python -m unittest discover -s tests -p "test_*.py"`."""

fonte = NOTA.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
linha = '    "0.21.0": "%s",\n' % fonte

with io.open(CAMINHO, "r", encoding="utf-8", newline="") as f:
    s = f.read()
if '"0.21.0": ' in s:
    print("ABORTA: a nota da 0.21.0 ja' esta' no arquivo")
    raise SystemExit(1)
alvo = "NOTAS = {\n".replace("\n", "\r\n")
if s.count(alvo) != 1:
    print("ABORTA: nao achei 'NOTAS = {' (%d)" % s.count(alvo))
    raise SystemExit(1)
s = s.replace(alvo, alvo + linha.replace("\n", "\r\n"))
with io.open(CAMINHO, "w", encoding="utf-8", newline="") as f:
    f.write(s)
print("nota da 0.21.0 inserida (%d chars)" % len(fonte))
