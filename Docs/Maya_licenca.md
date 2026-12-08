# Personagem convidada Maya — origem e uso

Maya é o nome ficcional usado no Starlight para uma coreógrafa convidada. A malha, o rig, as texturas e a animação de dança são do personagem **Michelle, Adobe Mixamo**, disponibilizado como exemplo pelo projeto three.js. Não é um novo modelo original de Lia.

## Arquivo incluído

`maya.glb` é uma cópia byte a byte do GLB de origem, com suas quatro texturas incorporadas e sem downloads em execução. Nenhuma geometria, material, rig ou keyframe foi alterado neste arquivo. O manifesto registra tamanho e SHA-256. O arquivo tem os clipes `SambaDance` e `TPose`; não contém morph targets de expressão ou sincronização labial.

O pôster `maya-poster.png` foi renderizado da mesma malha em Blender. Foram acrescentados apenas câmera, iluminação e piso na cena de renderização; esses elementos não alteram o GLB. O pôster serve de apresentação estática quando o renderizador 3D não estiver disponível.

## Fontes primárias

- Arquivo: https://github.com/mrdoob/three.js/blob/dev/examples/models/gltf/Michelle.glb
- Exemplo que identifica a origem Mixamo: https://threejs.org/examples/webgpu_skinning.html
- FAQ oficial Adobe: https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html
- FAQ de distribuição na comunidade Adobe: https://community.adobe.com/questions-696/mixamo-faq-licensing-royalties-ownership-eula-and-tos-589400?lang=en

Consultados em 8 de dezembro de 2026. A licença MIT do código three.js não é apresentada como licença deste personagem.

## Escopo desta entrega

A Adobe permite usar personagens e animações Mixamo sem royalties em jogos pessoais e comerciais. A orientação sobre distribuição permite que membros da equipe de um projeto acessem os arquivos de origem para colaborar, e proíbe distribuir os arquivos brutos como produto ou pacote de assets para terceiros.

O GLB fica incorporado ao jogo Starlight e este projeto completo é entregue de forma privada ao seu criador para desenvolvimento. Não oferecer `maya.glb` ou os clipes isoladamente como download público, pacote de personagens, template ou asset de loja. Se o código do jogo for futuramente publicado como projeto aberto, separar os assets Mixamo da distribuição pública do código.

Crédito recomendado no jogo: **Personagem e dança: Michelle, Adobe Mixamo. Integração como Maya no Starlight.**
