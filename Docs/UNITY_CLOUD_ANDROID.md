# Unity Cloud — primeira compilação Android (somente celular)

## Estado verificado
- Repositório privado `daniloocandido-cyber/Starlight-Unity.` (o ponto final faz parte do nome).
- Projeto Unity extraído no ramo `main` (pastas `Assets`, `Packages`, `ProjectSettings` na raiz).
- `ProjectSettings/ProjectVersion.txt`: `6000.3.0f1`.
- **Ainda não existe APK Unity validado**. A compilação pode falhar e exigir mudanças no projeto.

## Unity Cloud
1. No Chrome Android, abra https://cloud.unity.com/ e selecione o projeto Starlight.
2. Vá a **Development → Build Automation → Configurations**. Se não existir o atalho, use o botão **+** em Development.
3. Se for solicitado configurar Source Control, escolha **GitHub**. O repositório é **privado**.
4. Para autorizar, use no campo da Unity um token GitHub **fine-grained**, limitado ao repositório `Starlight-Unity.`, com permissão **Contents: Read-only**. Para não criar webhooks nem exigir permissão adicional, deixe **Auto-build** desligado. Alternativamente, token clássico exige `repo`, mas concede acesso mais amplo. **NUNCA coloque o token no ChatGPT, em issues ou em arquivos do GitHub.**
5. Escolha o repositório correto e salve a configuração de Source Control.
6. Crie uma build target de **Android**, ramo `main`. Como o projeto está na raiz, deixe Project subfolder path vazio.
7. Selecione **Unity 6000.3.0f1** ou use detecção automática. Para APK de teste, mantenha **Build App Bundles (.aab)** desativado. Em credentials, escolha **Auto-generated debug keystore (for development only)**, se disponível.
8. **Importante:** ainda não temos uma cena `.unity` versionada no repositório. Em **Advanced Settings → Script hooks → Pre-export method**, digite exatamente `StarlightSetup.PrepareScene`, para gerar a cena e configurar PlayerSettings antes da compilação.
9. Salve e inicie a primeira build. Confira **Build history / Logs** antes de tentar instalar o APK.

## Limitações e alertas
- O protótipo nativo ainda não foi compilado no Unity; pacotes ou scripts podem falhar ao compilar.
- A opção Pre-export depende da configuração correta do Build Automation; se o serviço rejeitar uma cena não criada previamente, precisaremos corrigir o projeto.
- Um APK com assinatura de debug é adequado para **teste**, mas não para publicar.
- O APK Unity tem package ID próprio (`br.com.starlight.unityprototype`) e não substitui o APK WebView 0.20 nem importa seus saves automaticamente.

## Referências oficiais
- https://docs.unity.com/en-us/build-automation/get-started-with-build-automation/connect-your-version-control-system
- https://docs.unity.com/en-us/build-automation/basic-build-configuration/overview
- https://docs.unity.com/en-us/build-automation/advanced-build-configuration/run-custom-scripts-during-the-build-process
- https://docs.unity.com/en-us/build-automation/sign-build-artifacts/sign-an-android-application
