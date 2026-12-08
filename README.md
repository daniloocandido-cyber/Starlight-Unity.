# Starlight — protótipo Unity

Projeto privado do jogo Starlight (moda, merge, passarela, história e relacionamentos).

**Estado atual:** a versão Unity é um protótipo em C# que ainda não foi compilado ou testado no Unity Editor. A versão Android 0.20 (WebView) é separada: não a desinstale; os saves ainda não migram.

## Enviar pelo celular

1. No ChatGPT, baixe o arquivo **Starlight_Unity_01_Projeto.zip** (aproximadamente 3,9 MB).
2. Neste repositório, toque em **Add file → Upload files**. Se essa opção não aparecer no celular, ative **Site para computador** no Chrome.
3. Escolha o ZIP inteiro. **Não extraia o ZIP no Android.** Mantenha o nome `Starlight_Unity_01_Projeto.zip`.
4. Confirme com **Commit changes**.
5. Abra a aba **Actions → Importar projeto Unity a partir do ZIP**. A automação extrai `Assets/`, `Packages/`, `ProjectSettings/` e `Docs/` para a raiz do repositório e faz um novo commit.

Se o ZIP tiver outro nome ou não for enviado à raiz, a importação não acontecerá.

## Próxima fase — build Unity Android

Quando as pastas `Assets`, `Packages` e `ProjectSettings` aparecerem no repositório, conectaremos o projeto no Unity Cloud Build Automation (target Android, editor Unity 6.3). A compilação pode precisar de correções, pois este protótipo ainda não foi executado no Editor.

**Importante:** criar o repositório e enviar o ZIP não cria um APK automaticamente. A build é uma etapa posterior.

## Direitos

Não foram importados arquivos proprietários do Hollywood Merge. A Maya é um recurso Mixamo usado dentro do jogo; veja os termos em `Docs/Maya_licenca.md` após a extração.
