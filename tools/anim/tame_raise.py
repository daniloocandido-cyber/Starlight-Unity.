"""Starlight 3.27: arms raised straight overhead tear the armpit skin of a single-mesh character.
Where a hand goes above the shoulder, the upper arm and clavicle ease back toward the idle by up to
22%, so the arms end high but slightly open, like a real cheer.
python tools/anim/tame_raise.py tools/cast/lia_rig.npz"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from footlock import q2m
def slerp(a, b, t):
    if np.dot(a, b) < 0: b = -b
    d = np.clip(np.dot(a, b), -1, 1); th = np.arccos(d)
    if th < 1e-5: return a
    return (np.sin((1-t)*th)*a+np.sin(t*th)*b)/np.sin(th)
def main(path):
    import footlock
    z = dict(np.load(path)); names = [str(n) for n in z['joints']]; par = z['parents']; nj = len(names); idx = {n: k for k, n in enumerate(names)}
    ibm = z['ibm'].astype(float)
    def depth(k):
        d = 0
        while par[k] >= 0: k = par[k]; d += 1
        return d
    order = sorted(range(nj), key=depth); A = {}
    for k in range(nj):
        if par[k] < 0:
            M = np.eye(4); M[:3, :3] = q2m(z['bindR'][k]); M[:3, 3] = z['bindT'][k]; A[k] = np.linalg.inv(ibm[k])@np.linalg.inv(M)
    def fk(R, T):
        W = [None]*nj
        for k in order:
            M = np.eye(4); M[:3, :3] = q2m(R[k]); M[:3, 3] = T[k]; W[k] = A[k]@M if par[k] < 0 else W[par[k]]@M
        return W
    ref = z['idle_R'][0]; rep = {}
    for clip in [k[:-2] for k in z if k.endswith('_R') and k[:-2] not in ('idle', 'idle2', 'hair')]:
        R = z[clip+'_R'].copy(); T = z[clip+'_T']; mx = 0.0
        for f in range(len(R)):
            Ws = fk(R[f], T[f])
            for s in 'LR':
                sh = Ws[idx[s+'_Upperarm']][:3, 3]; hd = Ws[idx[s+'_Hand']][:3, 3]
                L = np.linalg.norm(hd-sh); up = np.clip((hd[1]-sh[1])/max(L, 1e-6), 0, 1)
                t = 0.22*up*up; mx = max(mx, t)
                for b in (s+'_Upperarm', s+'_Clavicle'):
                    k = idx[b]; R[f, k] = slerp(R[f, k], ref[k], t)
        z[clip+'_R'] = R; rep[clip] = round(mx, 3)
    np.savez_compressed(path, **z)
    print('STARLIGHT_TAME_RAISE', rep)
if __name__ == '__main__':
    main(sys.argv[1])
