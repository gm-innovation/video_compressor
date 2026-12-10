# 052 — requirements

## Pedido (dono, verbatim, 10/12/2026, com print da tela real da VPS)

> *"estou clicando em redefinir senha e não consigo, nada acontece"*

## O que o dono quer, em uma frase

Clicar em **redefinir senha** tem de **dar sinal de vida**: dizer que funcionou e **mostrar a senha nova** onde
ele está olhando — e dizer, com todas as letras, quando **não** deu.

## Aceite

1. Clicar em "redefinir senha" numa linha produz um aviso **visível na área em que o admin está** (a tabela), não
   no topo da página.
2. O aviso traz a **senha nova** legível, com botão de copiar, e diz que ela aparece **uma única vez**.
3. O aviso **não é apagado** pelo redesenho da tela que a própria ação dispara.
4. Falha (HTTP != 200) também avisa, com o motivo.
5. Se o Supabase não recebeu a credencial (`sem_chave_servico` / `falhou…`), o aviso diz que o login pode falhar.
6. "desativar/ativar" e "salvar escopo" respondem pelo mesmo caminho — nunca um `alert`.
7. Nada de autorização, rota ou banco muda.

## Fora de escopo

Auto-sumir o aviso; histórico de senhas; envio da senha por e-mail/WhatsApp (a regra de credencial continua: não
circula em chat, e-mail ou repositório).
