# Onboarding — como testar a 030 pela primeira vez

1. Numa máquina limpa (Linux de preferência), rodar o instalador do terra e responder o endereço/porta/domínio.
2. Conferir que subiram: a API (`/admin` responde 200), o `mediamtx` e o serviço (reiniciar a máquina e ver se volta).
3. No admin, cadastrar/editar a embarcação com o **endereço do terra** e gerar a chave de licença.
4. No PC de captura, ativar com essa chave e conferir no log que ele passou a entregar no endereço novo.
5. No admin **do terra do cliente**, ver a embarcação no ar, abrir o vídeo e baixar um trecho.
6. Desligar a nossa VPS (ou bloquear o caminho) e repetir o passo 5: tem de continuar funcionando.
7. Na nossa administração, conferir que o terra do cliente continua acessível (D4).
