# Instalar o LADO TERRA do LECSOR Pipeline de Vídeo (Linux)

Este é o passo a passo para instalar **a ponta que recebe o vídeo do barco e serve as telas** (admin e
cliente) num servidor, VPS ou NAS Linux do cliente. Quem instala é o cliente ou o técnico — não precisa
saber programar.

O pacote é um único arquivo `.tar.gz` (`lecsor-terra-<versão>-linux-<amd64|arm64>.tar.gz`) e já traz
**tudo** embutido: o servidor, o **mediamtx** (a parte que recebe o vídeo), o **Python** e o **ffmpeg/
ffprobe**. **A máquina do cliente não precisa ter nada instalado** — nem Python, nem ffmpeg.

## Antes de começar

- Uma máquina Linux (x86_64 ou ARM64). Não precisa de Python nem de ffmpeg — vêm no pacote.
  **Com systemd**, o instalador registra os serviços. **Sem systemd** (um NAS, por exemplo), ele avisa e
  você sobe na mão com `/opt/lecsor-terra/lecsor-terra.sh start`.
- Um **endereço** para este lado terra — por exemplo `https://terra.suaempresa.com.br`. É por ele que o
  barco entrega o vídeo e o cliente abre a tela. Você precisa apontar o DNS desse endereço para este
  servidor (ou usar o IP/hostname interno, se for só na sua rede).
- Portas liberadas (a maioria são para o vídeo):
  - **8085/tcp** — a API e as telas
  - **8890/udp** — entrada do vídeo (SRT)
  - **8889/tcp+udp** e **8189/udp** — vídeo ao vivo (WebRTC)
  - **8888/tcp** — vídeo ao vivo (HLS)
  - **443/tcp** — só se você escolher o HTTPS embutido

## Instalar (5 passos)

1. Copie o arquivo `.tar.gz` para o servidor (por `scp`, pendrive ou o gerenciador de arquivos).

2. Descompacte:
   ```
   tar -xzf lecsor-terra-<versão>-linux-amd64.tar.gz
   cd lecsor-terra-<versão>-linux-amd64
   ```

3. Rode o instalador com `sudo`:
   ```
   sudo bash instalar-terra.sh
   ```
   Ele **pergunta duas coisas**:
   - o **endereço público** (ex.: `https://terra.suaempresa.com.br`);
   - o **modo de TLS**: `declarado` (você já tem um proxy/HTTPS próprio) ou `embutido` (o instalador
     gera um certificado auto-assinado e põe o HTTPS na frente).

   Para instalar sem perguntas (útil em script), passe por variável:
   ```
   sudo LECSOR_ENDERECO=https://terra.suaempresa.com.br LECSOR_TLS=declarado bash instalar-terra.sh
   ```
   Quer só conferir o que ele faria, sem mexer em nada?
   ```
   bash instalar-terra.sh --ensaio     # não cria usuário nem sobe serviço
   ```

4. No fim ele mostra o resultado e testa a API sozinho. Se aparecer
   `OK: a API respondeu em http://127.0.0.1:8085/api/saude`, está no ar.

5. No **app do admin** (na tela da embarcação), ponha **este mesmo endereço** no campo **“Lado terra”**.
   É ele que viaja dentro da chave de licença até o PC de captura do barco.

## O que ele instala, e onde

| O quê | Onde |
|---|---|
| O código (servidor) | `/opt/lecsor-terra/app` |
| O **Python** do pacote (não use o do sistema) | `/opt/lecsor-terra/app/python` |
| O **ffmpeg/ffprobe** do pacote | `/opt/lecsor-terra/app/tools/ffmpeg` |
| O **ambiente** (endereço, TLS, porta, o ffmpeg) | `/opt/lecsor-terra/ambiente` |
| Os lançadores (API e HTTPS) | `/opt/lecsor-terra/iniciar-api.sh`, `iniciar-tls.sh` |
| Certificado (modo embutido) | `/opt/lecsor-terra/tls/` |
| As unidades systemd | `lecsor-mediamtx`, `lecsor-terra` (+ `lecsor-terra-tls` no modo embutido) |
| Os logs | `/var/log/lecsor-terra.log`, `/var/log/lecsor-mediamtx.log` |

Detalhe importante: o **endereço, o TLS e o ffmpeg ficam no `ambiente`, fora do código**. Por isso,
atualizar o app não mexe nas suas configurações.

## Sem systemd (NAS, container, VPS sem systemd)

Se a máquina não tem systemd, o instalador **não** registra serviço: ele avisa e você sobe na mão:

```
sudo /opt/lecsor-terra/lecsor-terra.sh start      # sobe o mediamtx, a API e o HTTPS (se houver)
sudo /opt/lecsor-terra/lecsor-terra.sh status     # o que está rodando + a API respondeu?
sudo /opt/lecsor-terra/lecsor-terra.sh stop       # desce tudo
sudo /opt/lecsor-terra/lecsor-terra.sh restart
```

Os pid e os logs ficam em `/opt/lecsor-terra/run/` e `/opt/lecsor-terra/log/`. Para subir sozinho no
boot, ponha o `start` no seu agendador (cron `@reboot`, `rc.local`, a tarefa do NAS…).

## Atualizar a versão depois

1. Baixe o pacote novo e descompacte.
2. Copie o código novo por cima:
   ```
   sudo cp -a lecsor-terra-<versão-nova>/servidor/. /opt/lecsor-terra/app/
   ```
3. Reinicie:
   ```
   sudo systemctl restart lecsor-terra lecsor-mediamtx        # com systemd
   sudo /opt/lecsor-terra/lecsor-terra.sh restart             # sem systemd
   ```
   (No modo embutido, reinicie também `lecsor-terra-tls`.)

O `/opt/lecsor-terra/ambiente` **não se perde** — o endereço continua o mesmo.

## Comandos úteis

```
sudo systemctl status lecsor-terra lecsor-mediamtx    # está rodando? (com systemd)
sudo journalctl -u lecsor-terra -n 50                 # o que aconteceu de errado
sudo /opt/lecsor-terra/lecsor-terra.sh status         # sem systemd: o que está rodando
curl -s http://127.0.0.1:8085/api/saude               # a API responde?
```

## No Windows (quem tem servidor Windows)

O mesmo lado terra existe para Windows, com o equivalente ao serviço do Linux: **Tarefas Agendadas no
BOOT**, rodando **sem janela nenhuma** (nenhum console piscando). O pacote é um `.zip`
(`lecsor-terra-<versão>-windows.zip`) e já traz o **Python** e o **mediamtx** dentro — não precisa
instalar nada.

1. Descompacte o `.zip` inteiro numa pasta (ex.: `C:\lecsor-terra-pacote`).
2. Abra o **PowerShell como Administrador** nessa pasta e rode:
   ```
   powershell -ExecutionPolicy Bypass -File instalar-terra.ps1
   ```
   Ele pergunta as mesmas duas coisas do Linux (**endereço público** e **modo de TLS**).
   Para só conferir, sem registrar nada:
   ```
   powershell -ExecutionPolicy Bypass -File instalar-terra.ps1 -Ensaio
   ```
3. No fim ele mostra o resultado e testa a API sozinho.
4. No **app do admin**, ponha o mesmo endereço no campo **“Lado terra”** da embarcação.

| O quê | Onde |
|---|---|
| O código (servidor) | `C:\lecsor-terra\app` |
| O **ambiente** (`ambiente.json`: endereço, TLS, porta) | `C:\lecsor-terra\app\ambiente.json` |
| Certificado (modo embutido) | `C:\lecsor-terra\tls\` |
| As tarefas agendadas | `LECSOR-Terra`, `LECSOR-Mediamtx` (+ `LECSOR-Terra-TLS` no modo embutido) |
| Os arquivos das tarefas | `C:\lecsor-terra\unidades\` |

Para ver se está rodando: `schtasks /Query /TN LECSOR-Terra /V /FO LIST`.

## Perguntas comuns

**Preciso de Docker?** Não. O mediamtx vai embutido e roda como serviço comum.

**Preciso instalar Python ou ffmpeg?** Não. Os dois vão **dentro** do pacote — o lado terra nunca usa o
que estiver na máquina. (É por isso que o `.tar.gz` é grande, na casa das centenas de MB.)

**O pacote serve para ARM (NAS ARM, Raspberry)?** Sim — há um pacote `arm64` além do `amd64`. Baixe o da
arquitetura da máquina (`uname -m`: `x86_64` → `amd64`; `aarch64` → `arm64`).

**Preciso de nginx?** Não. Se você já tem um proxy/HTTPS, escolha o modo `declarado`; se não tem, escolha
`embutido` e o próprio instalador põe um HTTPS simples na frente.

**O navegador avisa que o certificado não é confiável.** Normal no modo `embutido` (auto-assinado): é seu
próprio servidor. Se quiser um certificado “de verdade” (Let’s Encrypt, por exemplo), use o modo
`declarado` com o proxy que você já tem.

**Como desinstalar?**
```
sudo systemctl disable --now lecsor-terra lecsor-mediamtx lecsor-terra-tls
sudo rm /etc/systemd/system/lecsor-terra*.service /etc/systemd/system/lecsor-mediamtx.service
sudo systemctl daemon-reload
sudo rm -rf /opt/lecsor-terra
```
