# 025 — a agulha no inicio do trecho ao finalizar (o ciclo)

- **R-A.** Ao alcançar o `ate` marcado, o player volta ao PRIMEIRO bloco do trecho (ciclo D-1) e a AGULHA e o VIDEO tem de voltar ao `de` — dentro do trecho marcado.
- **R-B.** Vale nos dois desenhos: o trecho dentro de UM BLOCO SO' e o trecho cruzando DOIS (ou mais) blocos.
- **R-C.** A agulha NUNCA pode passar do `ate` (regra da 022, preservada).
- **R-D.** O conserto NAO pode reintroduzir o defeito da 020: um re-render do mesmo bloco no MEIO do trecho nao pode arrastar o `<video>` de volta ao `de`.

Fonte: dono, 04/12/2026 — *"a agulha continua retornando fora do trecho selecionado quando o finaliza"*.
Prova: `tests/e2e-a-agulha-no-inicio-do-trecho-ao-ciclar.py`.
