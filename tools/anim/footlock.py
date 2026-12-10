"""Starlight 3.26: plants Lia's feet. Every clip is solved so each ankle stays where it stands in the
rest pose (relative to the Root, so the twirl still turns on the spot) and each foot stays flat.
python tools/anim/footlock.py tools/cast/lia_rig.npz"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import q2m, m2q

def rot_between(a, b):
    a = a/np.linalg.norm(a); b = b/np.linalg.norm(b); v = np.cross(a, b); c = float(np.dot(a, b))
    if np.linalg.norm(v) < 1e-9: return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3)+K+K@K*(1/(1+c))

def main(path):
    z = dict(np.load(path)); names = [str(n) for n in z['joints']]; par = z['parents']; nj = len(names)
    ibm = z['ibm'].astype(float); idx = {n: k for k, n in enumerate(names)}
    def depth(k):
        d = 0
        while par[k] >= 0: k = par[k]; d += 1
        return d
    order = sorted(range(nj), key=depth)
    A = {}
    for k in range(nj):
        if par[k] < 0:
            M = np.eye(4); M[:3, :3] = q2m(z['bindR'][k]); M[:3, 3] = z['bindT'][k]; A[k] = np.linalg.inv(ibm[k])@np.linalg.inv(M)
    def fk(R, T):
        W = [None]*nj
        for k in order:
            M = np.eye(4); M[:3, :3] = q2m(R[k]); M[:3, 3] = T[k]
            W[k] = A[k]@M if par[k] < 0 else W[par[k]]@M
        return W
    def setworld(R, T, k, Rw):
        Ws = fk(R, T); q = m2q(Ws[par[k]][:3, :3].T@Rw); q /= np.linalg.norm(q)
        if np.dot(q, R[k]) < 0: q = -q
        R[k] = q
    root = idx['Root']
    Wb = fk(z['bindR'], z['bindT'])
    # One stance for every clip (so crossfades never slide): where the feet stand on average in the idle.
    rest = {}
    for s in 'LR':
        Ms = []
        for f in range(len(z['idle_R'])):
            Wf = fk(z['idle_R'][f], z['idle_T'][f]); Ms.append(np.linalg.inv(Wf[root])@Wf[idx[s+'_Foot']])
        Ms = np.array(Ms); M = np.eye(4); M[:3, 3] = Ms[:, :3, 3].mean(0)
        # 3.27: feet point the way they were modelled (the idle's average turned them out like slippers)
        Wr = np.linalg.inv(Wb[root])@Wb[idx[s+'_Foot']]
        M[:3, :3] = Wr[:3, :3]/np.linalg.norm(Wr[:3, :3], axis=0)
        rest[s] = (M, )
    report = {}
    for clip in [k[:-2] for k in z if k.endswith('_R')]:
        R = z[clip+'_R'].copy(); T = z[clip+'_T']; worst = 0.0
        for f in range(len(R)):
            for s in 'LR':
                th, ca, ft = idx[s+'_Thigh'], idx[s+'_Calf'], idx[s+'_Foot']
                Ws = fk(R[f], T[f])
                goal = Ws[root]@rest[s][0]; tgt = goal[:3, 3]
                worst = max(worst, np.linalg.norm(Ws[ft][:3, 3]-tgt))
                Hp = Ws[th][:3, 3]; Kp = Ws[ca][:3, 3]; Fp = Ws[ft][:3, 3]
                a = np.linalg.norm(Kp-Hp); b = np.linalg.norm(Fp-Kp)
                d = np.clip(np.linalg.norm(tgt-Hp), abs(a-b)+1e-4, a+b-1e-4)
                n = (tgt-Hp)/np.linalg.norm(tgt-Hp)
                pole = Kp-Hp; pole -= np.dot(pole, n)*n; pole /= max(np.linalg.norm(pole), 1e-9)
                x = (a*a-b*b+d*d)/(2*d); h = np.sqrt(max(a*a-x*x, 0)); K2 = Hp+n*x+pole*h
                # thigh: aim the knee
                Rt = rot_between(Kp-Hp, K2-Hp)@Ws[th][:3, :3]; setworld(R[f], T[f], th, Rt)
                Ws = fk(R[f], T[f]); Kp = Ws[ca][:3, 3]; Fp = Ws[ft][:3, 3]
                Rc = rot_between(Fp-Kp, tgt-Kp)@Ws[ca][:3, :3]; setworld(R[f], T[f], ca, Rc)
                # foot flat as in the rest pose
                setworld(R[f], T[f], ft, goal[:3, :3]/np.linalg.norm(goal[:3, :3], axis=0))
        for f in range(1, len(R)):
            for k in range(nj):
                if np.dot(R[f, k], R[f-1, k]) < 0: R[f, k] = -R[f, k]
        z[clip+'_R'] = R; report[clip] = round(worst*1000, 1)
    np.savez_compressed(path, **z)
    print('STARLIGHT_FOOTLOCK foot slide removed (max mm before):', report)

if __name__ == '__main__':
    main(sys.argv[1])
