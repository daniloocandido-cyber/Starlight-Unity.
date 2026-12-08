# Starlight — Aurora / reboot

Base nova, em Unity 6000.3.0f1, Android em retrato.

## Escopo desta entrega

- Menu principal nativo com arte incorporada, composição vertical e área segura.
- Interface interativa, ícones próprios sombreados e navegação.
- Tabuleiro merge 7×8, combinação e movimentação de peças, energia, pedidos e recompensas.
- Primeiro diálogo da história e uma coleção ilustrada com favorito.
- Novo armazenamento local, independente do protótipo anterior.
- Sem glTFast, importação dinâmica de modelos, pacotes gráficos externos ou manipulação de shaders.
- Nenhum arquivo do Hollywood Merge foi utilizado. Os prints orientam apenas o tipo de experiência.

## Limites e origem da arte

A imagem original de Lia já pertencente ao Starlight foi preservada exclusivamente como arte de apresentação, sob o novo caminho Art/LiaAurora. O menu é ilustrado (2D com aparência de render 3D), não uma personagem 3D animável. Os modelos, os scripts e os cenários procedurais anteriores não foram mantidos. Uma nova personagem 3D rigada e roupas intercambiáveis exigem uma etapa própria de produção de assets.

O repositório antigo fica preservado no ramo archive/pre-reboot-2026-12-08, fora da versão principal, para permitir reversão. A configuração externa do Unity Cloud permanece; a assinatura Android e o identificador existentes são mantidos.

## Build

Unity Cloud usa o hook StarlightSetup.PrepareScene. O APK deve ser validado no Android antes de afirmar que está funcionando. Não há captura real nem teste visual nesta entrega de código.
