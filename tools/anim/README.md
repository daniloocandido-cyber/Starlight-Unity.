# Offline animation tools (3.18+)

Built locally from the Miora downloads (not run in CI):

- `build_clips.py`: reads the Miora rigged GLB (Clap/Cheer) and the Miora Idle FBX, retargets the idle,
  authors wave/twirl/pose/look/hair and the mirrored idle, writes `lia_clips.npz`.
- The CI step `tools/lia_rig_apply.py` skins the optimized Hunyuan Lia with that skeleton and writes the clips.
- 3.31: the nails gesture is authored with `('handf', ...)`: the hand keeps its modelled wrist and only turns
  with the forearm (within the human range) so the palm faces her eyes; the clip rises and lowers along
  one smooth arc (`arc_clip`). Finger and thumb bones are not in this skeleton: `lia_rig_apply.py` finds
  the fingers on the mesh, adds the bones and writes their curl curves into every clip.
- After building: merge `calm`/`nails`/`glance` into `tools/cast/lia_rig.npz`, then run `footlock.py`
  and `declip.py` on it.
