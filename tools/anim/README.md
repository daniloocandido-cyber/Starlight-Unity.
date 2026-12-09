# Offline animation tools (3.18+)

Built locally from the Miora downloads (not run in CI):

- `build_clips.py`: reads the Miora rigged GLB (Clap/Cheer) and the Miora Idle FBX, retargets the idle,
  authors wave/twirl/pose/look/hair and the mirrored idle, writes `lia_clips.npz`.
- The CI step `tools/lia_rig_apply.py` skins the optimized Hunyuan Lia with that skeleton and writes the clips.
