"""Starlight 3.24: keeps Lia's hands out of her body in every clip.
python tools/anim/declip.py tools/cast/lia_rig.npz
Each frame is skinned on the Miora mesh; where a hand sinks into the hips, thighs or belly, the arm
is swung out at the shoulder just enough (plus a small gap), smoothed over time so it never pops."""
import sys, numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d, maximum_filter1d

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import q2m, m2q          # quaternions are stored x, y, z, w
def rotv(v):
    a = np.linalg.norm(v)
    if a < 1e-9: return np.eye(3)
    k = v/a; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K

def main(path):
    z = dict(np.load(path)); names = [str(n) for n in z['joints']]; par = z['parents']; nj = len(names)
    ibm = z['ibm'].astype(float); idx = {n: k for k, n in enumerate(names)}
    def depth(k):
        d = 0
        while par[k] >= 0: k = par[k]; d += 1
        return d
    order = sorted(range(nj), key=depth)
    roots = [k for k in range(nj) if par[k] < 0]
    A = {}
    for k in roots:
        M = np.eye(4); M[:3, :3] = q2m(z['bindR'][k]); M[:3, 3] = z['bindT'][k]
        A[k] = np.linalg.inv(ibm[k])@np.linalg.inv(M)      # the armature node above the skeleton
    def fk(R, T):
        W = [None]*nj
        for k in order:
            M = np.eye(4); M[:3, :3] = q2m(R[k]); M[:3, 3] = T[k]
            W[k] = A[k]@M if par[k] < 0 else W[par[k]]@M
        return W
    W0 = fk(z['bindR'], z['bindT'])
    err = max(np.abs(W0[k]@ibm[k]-np.eye(4)).max() for k in range(nj))
    P = z['src_pos'].astype(float); Jn = z['src_joints'].astype(int); Wt = z['src_weights'].astype(float)
    dom = Jn[np.arange(len(P)), Wt.argmax(1)]
    body_b = [idx[n] for n in names if n in ('Hip', 'Pelvis', 'Waist', 'Spine01', 'Spine02') or n.split('_', 1)[-1].startswith(('Thigh', 'Calf'))]
    body = np.nonzero(np.isin(dom, body_b))[0]
    rng = np.random.default_rng(0); body = rng.choice(body, min(len(body), 30000), replace=False)
    # rest normals of the body samples from the local neighbourhood, oriented away from the body axis
    tree = cKDTree(P[body]); _, nb = tree.query(P[body], k=12)
    Nr = np.zeros((len(body), 3))
    for i in range(len(body)):
        X = P[body][nb[i]]-P[body][nb[i]].mean(0); _, _, vt = np.linalg.svd(X, full_matrices=False); Nr[i] = vt[2]
    axis_pts = np.array([W0[b][:3, 3] for b in body_b])
    c = axis_pts[np.argmin(np.linalg.norm(P[body][:, None]-axis_pts[None], axis=2), axis=1)]
    out = P[body]-c; out[:, 1] *= 0.3
    Nr *= np.sign((Nr*out).sum(1))[:, None]
    hands = {s: np.nonzero(dom == idx[s+'_Hand'])[0] for s in 'RL'}
    def skin(ids, Ws, normals=None):
        M = np.stack([Ws[k]@ibm[k] for k in range(nj)])
        A = (M[Jn[ids]]*Wt[ids][:, :, None, None]).sum(1)
        p = np.einsum('nij,nj->ni', A[:, :3, :3], P[ids])+A[:, :3, 3]
        if normals is None: return p
        n = np.einsum('nij,nj->ni', A[:, :3, :3], normals); return p, n/np.linalg.norm(n, axis=1, keepdims=True)
    GAP = 0.012
    report = {}
    for clip in [k[:-2] for k in z if k.endswith('_R')]:
        R = z[clip+'_R'].copy(); T = z[clip+'_T']; nf = len(R); loop = clip in ('idle', 'idle2')
        total = 0.0
        for it in range(3):
            corr = {s: np.zeros((nf, 3)) for s in 'RL'}
            worst = 0.0
            for f in range(nf):
                Ws = fk(R[f], T[f]); bp, bn = skin(body, Ws, Nr); tr = cKDTree(bp)
                for s in 'RL':
                    hp = skin(hands[s], Ws)
                    d, j = tr.query(hp, k=1)
                    near = d < 0.05
                    if not near.any(): continue
                    depth = GAP-((hp[near]-bp[j[near]])*bn[j[near]]).sum(1)
                    if depth.max() <= 0: continue
                    i = np.argmax(depth); push = bn[j[near][i]]*depth[i]
                    S = Ws[idx[s+'_Upperarm']][:3, 3]; H = hp.mean(0)
                    arm = H-S; ax = np.cross(arm, push)
                    if np.linalg.norm(ax) < 1e-9: continue
                    ang = np.arctan2(np.linalg.norm(push), np.linalg.norm(arm))
                    corr[s][f] = ax/np.linalg.norm(ax)*ang; worst = max(worst, depth[i])
            if worst <= 0.0015: break
            total = max(total, worst)
            for s in 'RL':
                v = corr[s]; mag = np.linalg.norm(v, axis=1)
                mode = 'wrap' if loop else 'nearest'
                env = gaussian_filter1d(maximum_filter1d(mag, 9, mode=mode), 3.0, mode=mode)
                dirs = gaussian_filter1d(v, 3.0, axis=0, mode=mode)
                dn = np.linalg.norm(dirs, axis=1, keepdims=True)
                v = np.where(dn > 1e-9, dirs/np.maximum(dn, 1e-9), 0)*env[:, None]*1.1
                ku = idx[s+'_Upperarm']
                for f in range(nf):
                    if np.linalg.norm(v[f]) < 1e-6: continue
                    Ws = fk(R[f], T[f]); Wp = Ws[par[ku]][:3, :3]; Wu = Ws[ku][:3, :3]
                    Rl = Wp.T@rotv(v[f])@Wu; q = m2q(Rl); q /= np.linalg.norm(q)
                    if np.dot(q, R[f, ku]) < 0: q = -q
                    R[f, ku] = q
        z[clip+'_R'] = R; report[clip] = round(total*1000, 1)
    np.savez_compressed(path, **z)
    print('STARLIGHT_DECLIP fk_err', float(err), 'worst hand depth fixed (mm):', report)

if __name__ == '__main__':
    main(sys.argv[1])
