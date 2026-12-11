# Starlight Studio 3.33 - O Festival
Android merge and fashion game (Godot 4.5 + C++ GDExtension). Lia runs the Ateliê Aurora: merge sewing and beauty items, deliver client orders, dress her in the 3D fitting room, follow the story and compete in the Desfile.

- Merge board with two chains (sewing, beauty), three client orders and selling for coins.
- Story in five acts (25 scenes) with two choices; two seasons of missions.
- Player levels from XP (merges, deliveries, missions, story, contests) with a prize at every level.
- Desfile: six rotating themes weigh elegance, glamour and boldness; the outfit and accessory she wears set her score, three judges vote, rivals Bianca and Helena compete, the podium pays coins, stars, XP and trophies.
- Daily gift with a 7-day streak.
- Music and sound effects are synthesized by `tools/make_audio.py` (numpy, scipy, ffmpeg) into `game/audio`.
- Lia is rigged on the Miora skeleton with finger bones added by `tools/lia_rig_apply.py`; her clips are authored in `tools/anim`.

CI builds the extension, rigs Lia, runs the native and in-engine tests, exports the signed APK and publishes it as a release.
