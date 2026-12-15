# Registro de Bugs (Reversa Bugs)

> Gerado pelo Reversa em 15/12/2026. Este arquivo é o contrato do registro de bugs deste projeto.
> Source of truth: cada `<contexto>/bugs/<ID>/bug.md`. Tudo em `generated/` é projeção regenerável.

## Configuração do projeto

```yaml
closure_policy: production-service   # ASSUMIDA nesta primeira execução (produto roda no bordo de campo + terra);
                                     # confirme na primeira execução completa do /reversa-debugger
control_mode: gated                  # supervised | gated | autonomous
```

- `closure_policy` define o que "resolvido" exige:
  - `local-software`: testes de regressão passando + veredito de spec
  - `package`: anterior + merge + versão corrigida publicada (+ backports requeridos)
  - `production-service`: anterior + entrega + janela de observação sem recorrência
- `control_mode: gated` (padrão): leitura, reprodução isolada e diagnóstico fluem sem aprovação;
  gate obrigatório para aplicar testes, aplicar change set, alterar spec efetiva, usar harness
  externo com acesso ao projeto e qualquer operação destrutiva.

## Estrutura

Os bugs são agrupados por **contexto** (feature, módulo ou caso de uso, na linguagem de quem reporta).
Cada contexto é uma pasta agregadora com TUDO daquela área: bugs, inspeções e views.

```text
_reversa_bugs/
├── README.md                    este contrato
├── taxonomy.yaml                vocabulário controlado de area/module/feature
└── <contexto>/                  ex.: bordo-transmissao-ao-vivo/
    ├── bugs/BUG-<data>-<sufixo>-<slug>/   pasta única do bug (endereço IMUTÁVEL)
    ├── inspections/<varredura>/
    └── generated/               views do contexto
```

## Ciclo de vida

`status`: `open` → `active` → `resolved`. `phase` detalha a etapa dentro de `active`.
Bloqueio é condição (`blocking:`), nunca status. Todo fechamento tem `resolution_kind`.

**Trava de conclusão:** ao satisfazer a closure policy, o bug recebe `DONE.md` na pasta e vira
SOMENTE LEITURA. Reabertura: remover a trava, ou registrar um bug novo com `regression-of`.

## Regra de rastreabilidade

Todo bug DEVE identificar a seção de spec (spec efetiva = original + adendos vigentes), o código
afetado e, após investigação, a causa raiz (com estado epistemológico), os testes de reprodução e de
regressão. Sem spec, o bug carrega o label `spec-gap`.

## Protocolo dos agentes

1. Registrar (`/reversa-debugger`) NUNCA corrige. Corrigir (`/reversa-debugger-fix`) segue dois gates.
2. A spec original NUNCA é editada. Mudança de spec vira adendo em `<output_folder>/addenda/bug-<ID>-vNNN.md`.
3. Diff do código e diff/adendo da spec ficam JUNTOS na Resolution do bug.
4. Bugs com `visibility: restricted` ficam fora das views.
5. Relação e causa raiz têm estado epistemológico: hipótese não é fato.
