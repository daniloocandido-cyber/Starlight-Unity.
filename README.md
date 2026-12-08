# Starlight Native
Android C++17 / NDK / OpenGL ES 3.0. No Unity, Gradle, Java/Kotlin gameplay, WebView, or online asset downloads. Uses Android's built-in NativeActivity. This private test build has its own application ID and save data.

## Included
- Portrait-oriented, fully interactive fashion atelier menu using original Starlight illustration.
- Native gradient and texture renderer, custom icon artwork, Portuguese type, touch and drag input.
- 7x8 merge board, seven levels, generator, locked cells, progression, energy regeneration, orders, local saves.
- Interactive real-time 3D ray-marched accessory preview (perfume, ring, bag), purchase and rotation.
- First story chapter with a single-use reward.

The main heroine is a 2D illustration from the prior Starlight repository, not a fully rigged 3D character. Accessory visualization is genuine real-time 3D SDF shading. The graphical direction uses original assets and the genre references only. No Hollywood Merge source or artwork is included.

The GitHub Actions workflow builds arm64-v8a, armeabi-v7a and x86_64 APK, runs native game-state tests, verifies ZIP alignment and the development signature. The cached debug keystore is private test-only; cache loss may require uninstall/reinstall. It is not a production signing setup. Actual launch and visual quality must be tested on device; build success is not a visual test.
