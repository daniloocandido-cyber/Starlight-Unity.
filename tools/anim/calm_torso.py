"""Starlight 3.28: the cheer from Miora throws the hips 4 cm down and leans the torso ~50 degrees;
with the feet planted that bent the legs into an X. The hip drop and the torso lean are halved
(relative to the clip's first frame), then the feet are planted again by footlock.py.
python tools/anim/calm_torso.py tools/cast/lia_rig.npz cheer 0.5"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tame_raise import slerp
def main(path, clip, k):
    z = dict(np.load(path)); names = [str(n) for n in z['joints']]; idx = {n: i for i, n in enumerate(names)}
    R = z[clip+'_R'].copy(); T = z[clip+'_T'].copy()
    for b in ('Hip', 'Waist', 'Spine01', 'Spine02'):
        j = idx[b]
        for f in range(len(R)): R[f, j] = slerp(R[f, j], R[0, j], k)
        T[:, j] = T[0, j]+(T[:, j]-T[0, j])*(1-k)
    z[clip+'_R'] = R; z[clip+'_T'] = T
    np.savez_compressed(path, **z); print('STARLIGHT_CALM_TORSO', clip, k)
if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]))
