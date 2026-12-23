# Plano — assinatura de código na 073 (Controle Inteligente de Aplicativos bloqueia a instalação)

Entrada (dono, 23/12/2026, verbatim): *"defeito novo medido no Servidor 2: o Controle Inteligente de Aplicativos
do Windows bloqueou a instalação do LECSOR-Terra 0.87.1 por falta de assinatura digital. Desinstalei a versão
antiga, a reinstalação não passa e o app ficou fora — licença e dados preservados. Cliente em campo vai bater no
mesmo bloqueio, então assinatura de código entra na 073 pelo Reversa antes de qualquer código: requirements,
clarify e plano com as rotas reais — Azure Trusted Signing, certificado OV e EV — com custo anual, requisitos de
identidade da empresa, tempo de reputação no SmartScreen/Controle Inteligente e o que cada rota resolve de fato.
Assinar instaladores bordo e terra e os executáveis internos, com timestamp, verificação da assinatura no
pipeline de release e prova de instalação limpa em máquina com Controle Inteligente ligado. Nenhuma compra de
certificado sem decisão do Alexandre — traga as opções com custo e recomendação para ele escolher. Release só
depois de validado, sem deploy na VPS."*

**Status deste plano:** proposto, **aguardando decisão do dono** (rota + compra). Nada de código nem de compra
antes do "aprovado".

---

## 1. Defeito e o que ele realmente é

Medido pelo dono no **Servidor 2**: o **Controle Inteligente de Aplicativos** (*Smart App Control*, SAC) do
Windows 11 bloqueou a instalação do `LECSOR-Terra-0.87.1-x64.exe` por **falta de assinatura digital**. A versão
antiga foi desinstalada, a reinstalação não passa e **o app ficou fora** (licença e dados preservados).

Não é um defeito de código: é **falta de assinatura Authenticode** no que publicamos. Como o cliente em campo usa
Windows 11 com SAC ligado, ele bate no mesmo bloqueio.

Fatos verificados (documentação Microsoft, consultada 23/12/2026):

- SAC bloqueia aplicativos **não assinados ou com assinatura inválida**; se o serviço de inteligência **não
  consegue prever** se o app é seguro, SAC **deixa rodar quando há assinatura válida de uma CA do Microsoft
  Trusted Root Program** (`learn.microsoft.com/windows/security/application-security/application-control/smart-app-control`).
- A própria Microsoft orienta: *"developers should sign all their application code with a code signing
  certificate from any certificate authority in the Microsoft Trusted Root Program"* — **incluindo** exe, dll,
  instalador, arquivos temporários, scripts e **desinstalador**.
- SAC existe **só em instalações limpas do Windows 11** e é **desativado em dispositivos gerenciados por
  empresa** (nesse caso o caminho é *App Control for Business*, política de TI).
- **SmartScreen é outra coisa**: mesmo assinado, o binário novo pode mostrar aviso até acumular reputação
  (*"several weeks and hundreds of clean installs"*). Reputação liga a **hash do arquivo** e ao **certificado do
  editor**; assinar releases em sequência, com a mesma identidade, deixa a reputação do certificado acumular.
- **EV não dá mais bypass**: *"EV certificates no longer bypass SmartScreen"* — comportamento removido em 2024
  (a doc de distribuição da Microsoft registra que a mudança veio no Trusted Root Program de 2024, removendo os
  OIDs específicos de EV). Para o defeito do SAC, EV **não** vale o preço maior.

## 2. Estado medido do pacote (o que está sem assinatura hoje)

Medido nesta bancada (Windows 11 Pro build 26300), com `Get-AuthenticodeSignature` sobre o **pacote 0.87.1**:

| Pacote | exe/dll | `Valid` | `NotSigned` |
| --- | --- | --- | --- |
| Bordo (`desktop/dist/unico/win-unpacked`) | 21 | 11 | **10** |
| Terra (`desktop/dist/terra/win-unpacked`) | 21 | 11 | **10** |
| Terra instalado (`%LOCALAPPDATA%\Programs\LECSOR-Terra`) | 22 | 11 | **11** (entra o desinstalador) |
| Payload do zip do terra (`dist/terra-windows/lecsor-terra-0.87.1-windows.zip`) | 13 | 11 | **2** (`ffmpeg.exe`, `ffprobe.exe`, `mediamtx.exe`) |

Sem assinatura (bordo e terra): `LECSOR.exe` / `LECSOR-Terra.exe`, `ffmpeg.exe`, `ffprobe.exe`, `mediamtx.exe`,
`elevate.exe`, `ffmpeg.dll`, `libEGL.dll`, `libGLESv2.dll`, `vk_swiftshader.dll`, `vulkan-1.dll`; e ainda o
**desinstalador** (`Uninstall LECSOR-Terra.exe`) e os **dois instaladores** (`LECSOR-Terra-0.87.1-x64.exe`,
`LECSOR-0.87.1-x64.exe`).

Assinados (11): os do **Python portátil** (Python Software Foundation), `vcruntime140*.dll`
(Microsoft), `d3dcompiler_47.dll` (Microsoft) — esses já entram no Trusted Root Program e não dependem de nós.

Ferramentas na bancada: `signtool` **ausente** (sem Windows SDK), `osslsigncode` **ausente**, `dotnet` presente,
`az` ausente. O `Controle Inteligente` desta bancada está **desligado** (`VerifiedAndReputablePolicyState = 0`)
— logo **esta bancada não serve** para a prova de instalação com SAC ligado; a prova exige máquina/VM com SAC em
**modo de imposição** (`= 1`), verificável por esse mesmo registro.

## 3. As rotas reais (custos e exigências verificados em 23/12/2026)

| Rota | Custo | Quem pode comprar / identidade exigida | Reputação (SmartScreen) | O que resolve de fato |
| --- | --- | --- | --- | --- |
| **Azure Artifact Signing** (ex-*Trusted Signing*) | **$9,99/mês** (Basic: 5.000 assinaturas/mês, 1 perfil de cada tipo); **$99,99/mês** (Premium: 100.000); extra $0,005/assinatura | Organizações dos **EUA, Canadá, UE e Reino Unido** (doc MSIX/MS Learn) — outra página oficial cita também Austrália, NZ, Japão, Coreia do Sul, Singapura, Suíça, Noruega e Israel; **exige 3+ anos de histórico fiscal verificável**. Indivíduos: só EUA e Canadá. **O Brasil não consta** → entidade brasileira **não** é elegível hoje. Validação de identidade: nome legal, site, identificador de empresa, endereço e e-mail no domínio; 1–20 dias úteis | Aviso inicial esperado; **reputação acumula por identidade verificada** (não por certificado) entre releases | **Resolve o bloqueio do SAC** (assinatura válida) + nome do editor; **não** dá trust instantâneo no SmartScreen. Rota mais barata e a mais simples para CI — **indisponível para nós** enquanto não houver entidade elegível |
| **OV (CA tradicional)** | 1 ano: **$129** (SSL.com), $345–536 (Sectigo), $438–696 (DigiCert); Microsoft lista **$150–300/ano**. Chave em hardware é obrigatória (desde 1/6/2023: FIPS 140-2 L2+ / EAL4+): **eSigner cloud $15/mês** (Tier 1: 240 assinaturas, 1 credencial), **YubiKey $249–379**, ou HSM próprio (atestação $75–1.500) | **Mundial** — vale para empresa brasileira. Exige verificação da organização: nome legal, **registro/documentação da empresa**, endereço físico comercial, telefone listado (callback) e e-mail no domínio; assinatura de contrato por pessoa autorizada. Validação padrão 3–5 dias úteis | Aviso inicial esperado; acumula com o tempo (Microsoft: *semanas e centenas de instalações*; SSL.com: certificado renovado costuma firmar em *poucos dias ou algumas centenas de downloads limpos*) | **Resolve o bloqueio do SAC** + nome verificado do editor. É a rota que **atende empresa brasileira** e o defeito medido |
| **EV** | 1 ano: **$349** (SSL.com) a $1.272 (DigiCert); Microsoft: **$400+/ano** | Mundial; exige verificação **estendida**: existência legal, presença física e **existência operacional** (método: 3+ anos registrados, ou listagem em QIIS/QTIS, ou carta profissional — CA/B Forum EV Guidelines §11.6) | **Não dá mais bypass** (removido em 2024): mesmo comportamento do OV | Para este defeito, **nada além do OV**; valor só em procurement/enterprise |
| **ICP-Brasil (A1/A3 e-CNPJ)** | (não cotado — rota descartada) | — | — | **Descartada**: a listagem de participantes do Microsoft Trusted Root Program marca *Autoridade Certificadora Raiz Brasileira (ICP-Brasil)* como **Code Signing: No**, e o aviso de implantação de **agosto/2025** da Microsoft **desativa** as raízes ICP-Brasil v1/v2. Não serve para o Trusted Root Program |

Fontes: `learn.microsoft.com/windows/apps/package-and-deploy/code-signing-options` e
`.../smartscreen-reputation`; `learn.microsoft.com/windows/security/application-security/application-control/smart-app-control`;
`learn.microsoft.com/windows/msix/package/signing-package-overview`; `azure.microsoft.com/products/artifact-signing`;
`ssl.com/products/software-integrity/code-signing/ov/` e `.../signing-service/`; `cabforum.org` (Code Signing BR §3.2.2.2 e EV
Guidelines §11.6); `learn.microsoft.com/security/trusted-root/2025/august-2025`.

### Recomendação (para decisão do dono — nenhuma compra antes do "aprovado")

**OV de CA, com assinatura na nuvem** — p.ex. **SSL.com OV $129/ano + eSigner Tier 1 $15/mês ≈ $309/ano**, ou
**Certum OV ~€209/ano** com *SimplySign* incluído. Motivos: (a) é a única rota que atende **empresa brasileira**
hoje; (b) resolve o **bloqueio do SAC**, que é o defeito medido; (c) mostra o **nome verificado** no UAC/SmartScreen;
(d) EV **não acrescenta** para o defeito (perdeu o bypass em 2024) e custa 3–4×; (e) Azure Artifact Signing seria a
mais barata, mas **não aceita entidade brasileira**. Custo não cotado em BRL: **não sei** o câmbio/IOF faturado —
fica para a proposta do fornecedor.

## 4. Fases (prioridade marcada dentro de cada fase)

### Fase 1 — Decisão e habilitação (P0) — **dono**
- **T101 (P0)** — dono escolhe a rota (OV recomendado; EV e Azure só com motivo).
- **T102 (P0)** — levantar com o dono os dados de identidade que a CA vai pedir: razão social, **CNPJ**,
  endereço comercial físico, telefone com callback, e-mail no domínio, contrato social/cartão CNPJ, pessoa
  autorizada a assinar. *(Não tenho esses dados — pergunto, não invento.)*
- **T103 (P1)** — comprar o certificado **somente após** o "aprovado" e registrar a decisão na evidência.

### Fase 2 — Onde a chave vive e como o pipeline assina (P0)
- **T104 (P0)** — chave privada **nunca** no agente nem no repositório: eSigner/SimplySign (nuvem) ou token
  físico em máquina de build; credenciais em segredo do pipeline.
- **T105 (P0)** — `tools/assinar-artefatos.sh`: assina com **timestamp RFC 3161** (`/tr http://timestamp.digicert.com`
  ou `http://ts.ssl.com`) todos os PE do pacote — **instaladores** (`LECSOR-Terra-*-x64.exe`, `LECSOR-*-x64.exe`),
  **desinstalador**, `LECSOR(-Terra).exe`, `ffmpeg.exe`, `ffprobe.exe`, `mediamtx.exe`, `elevate.exe`,
  `ffmpeg.dll`, `libEGL.dll`, `libGLESv2.dll`, `vk_swiftshader.dll`, `vulkan-1.dll` — usando `signtool`
  (Windows SDK) ou `osslsigncode` (atual: **ambos ausentes na bancada** — instalar primeiro).
- **T106 (P0)** — decidir, com medição, o caso dos binários de terceiros (ffmpeg/mediamtx/Electron dlls):
  re-assinar com o nosso certificado **ou** trocar por build já assinado. Não sei ainda o efeito de cada
  arquivo no SAC — **medir** na Fase 4 antes de escolher.

### Fase 3 — Verificação no pipeline de release (P0)
- **T107 (P0)** — `tools/verificar-assinaturas.py`: falha o release se qualquer `*.exe/*.dll` do pacote não
  estiver `Valid`, se o **timestamp** estiver ausente, ou se o signatário não for o nosso nome legal; roda
  depois do build e **antes** da publicação (mesmo lugar do `verif-pacote-*`).
- **T108 (P0)** — o mesmo verificador entra na evidência da release (lista arquivo → status → signatário).

### Fase 4 — Prova de instalação limpa com Controle Inteligente ligado (P0)
- **T109 (P0)** — máquina/VM **nova** (Windows 11 limpo, SAC em imposição: `VerifiedAndReputablePolicyState = 1`)
  — esta bancada está com SAC **desligado** (`= 0`), então **não serve**.
- **T110 (P0)** — prova: instalar o pacote **assinado** numa máquina com SAC ligado, com o **antes** documentado
  (mesmo pacote sem assinatura → bloqueio) — o vermelho/verde que o dono pede.
- **T111 (P1)** — registrar o bloqueio atual do Servidor 2 como o "vermelho" real do campo (evidência do dono).

### Fase 5 — Reputação e operação (P1/P2)
- **T112 (P1)** — acompanhar SmartScreen por release: manter **a mesma identidade** de assinatura (reputação
  acumula); expectativa: **semanas / centenas de instalações**; reportar quando o aviso sumir.
- **T113 (P1)** — renovação: calendário de validade do certificado no runbook (assinatura com timestamp continua
  válida após a expiração).
- **T114 (P2)** — avaliar EV só se algum cliente/edital exigir (não por SmartScreen).

## 5. Regras que este plano herda (não negociáveis)
- **Nenhuma compra** de certificado sem decisão do dono; **nenhum código** antes do "aprovado".
- **Release só depois de validado**; **deploy da VPS parado** (RN-23).
- Assinatura verificada **no pipeline**, nunca "a olho"; prova **programática** por arquivo:status.
- Chave privada e credenciais **nunca** em repositório, log ou conversa.
