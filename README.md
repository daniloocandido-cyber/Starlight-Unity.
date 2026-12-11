# Starlight Studio 3.35 - Coleção Acessórios
Android merge and fashion game (Godot 4.5 + C++ GDExtension). Lia runs the Ateliê Aurora: merge sewing and beauty items, deliver client orders, dress her in the 3D fitting room, follow the story and compete in the Desfile.

- Merge board with three chains (sewing, beauty and, from level 4, accessories from a jewel box), three client orders and selling for coins.
- Story in five acts (25 scenes) with two choices; two seasons of missions.
- Player levels from XP (merges, deliveries, missions, story, contests) with a prize at every level.
- Desfile: six rotating themes weigh elegance, glamour and boldness; the outfit and accessory she wears set her score. Bianca and Helena walk the runway first, Lia closes the show, three judges vote and the podium pays coins, stars, XP and trophies.
- Daily gift with a 7-day streak.
- Music and sound effects are synthesized by `tools/make_audio.py` (numpy, scipy, ffmpeg) into `game/audio`.
- Lia is rigged on the Miora skeleton with finger bones added by `tools/lia_rig_apply.py`; her clips are authored in `tools/anim`.
- Bianca and Helena carry the same skeleton and clips (`tools/cast_rig_apply.py`): joints fitted to their bodies (shoulders placed over the armpits), weights from Lia's bent mesh, arm weights kept on the arms by surface distance, and a gesture on each of their story lines.

CI builds the extension, rigs Lia, Bianca and Helena, runs the native and in-engine tests, exports the signed APK and publishes it as a release.
