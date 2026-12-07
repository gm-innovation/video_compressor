# Investigation — 030

## Pesquisa de fundo
- O repo **já sabe** montar o pacote de terra para Windows: `desktop/package.json:57-113` embute servidor,
  fronts, banco e ferramentas; `desktop/baixar-servidor.sh:91-95` exige esse código.
- O que **não** existe: um alvo Linux, um serviço que se instale sozinho e o endereço do terra como dado.

## Alternativas avaliadas
| Alternativa | Prós | Contras |
|---|---|---|
| Instalador por script (`curl \| bash`) | simples de escrever e de atualizar | menos verificável para o cliente; exige confiança no nosso host |
| Pacote `.deb`/`.rpm` + `.msi` (build por sistema) | instalação nativa, desinstalação limpa | mais trabalho de build e de assinatura |
| Container Docker para o terra | um só artefato, roda em NAS com Docker | nem todo NAS do cliente aceita (medir ANTES) |
| **Serviço + arquivos (o que o pacote atual já faz no Windows)** | reusa o que existe e o que já é medido | exige dois caminhos de serviço (Linux/Windows) |

## Padrões aplicáveis
- O desenho de **"a licença é o provisionamento"** já é o do produto (a chave que o admin gera e o bordo digita).
- O `systemd` da VPS medido (`ExecStart`, `WorkingDirectory`, `EnvironmentFile`) é o molde do serviço Linux.
