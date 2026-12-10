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
    # 3.25: contact is allowed (a hand resting on the hip), only sinking is corrected. A relaxed arm first
    # bends a little more at the elbow (the hand comes slightly forward, off the thigh), the wrist turns
    # at most a few degrees, and the shoulder only takes what is left: the arms keep hanging close to the
    # body instead of opening like a doll's.
    GAP = 0.0
    LIMIT = {'elbow': np.radians(12.0), 'wrist': np.radians(6.0), 'shoulder': np.radians(10.0)}
    FWD = np.array([0.0, 0.0, 1.0])
    report = {}
    def measure(Ws, s, bp, bn, tr):
        hp = skin(hands[s], Ws)
        d, j = tr.query(hp, k=1)
        near = d < 0.05
        if not near.any(): return 0.0, None, None
        depth = GAP-((hp[near]-bp[j[near]])*bn[j[near]]).sum(1)
        i = int(np.argmax(depth))
        if depth[i] <= 0: return 0.0, None, None
        return float(depth[i]), hp[near][i], bn[j[near][i]]
    def smooth(v, loop):
        mode = 'wrap' if loop else 'nearest'
        mag = np.linalg.norm(v, axis=1)
        env = gaussian_filter1d(maximum_filter1d(mag, 5, mode=mode), 2.0, mode=mode)
        dirs = gaussian_filter1d(v, 2.0, axis=0, mode=mode); dn = np.linalg.norm(dirs, axis=1, keepdims=True)
        return np.where(dn > 1e-9, dirs/np.maximum(dn, 1e-9), 0)*env[:, None]
    def apply(R, T, f, bone, v):
        if np.linalg.norm(v) < 1e-7: return
        Ws = fk(R[f], T[f]); Wp = Ws[par[bone]][:3, :3]; Wb = Ws[bone][:3, :3]
        q = m2q(Wp.T@rotv(v)@Wb); q /= np.linalg.norm(q)
        if np.dot(q, R[f, bone]) < 0: q = -q
        R[f, bone] = q
    for clip in [k[:-2] for k in z if k.endswith('_R')]:
        R = z[clip+'_R'].copy(); T = z[clip+'_T']; nf = len(R); loop = clip in ('idle', 'idle2')
        first = 0.0; last = 0.0
        stages = ['shoulder', 'shoulder', 'shoulder'] if clip == 'pose' else ['elbow', 'elbow', 'elbow', 'wrist', 'shoulder', 'shoulder']
        for it, stage in enumerate(stages):
            bone_of = {'elbow': '_Forearm', 'wrist': '_Hand', 'shoulder': '_Upperarm'}[stage]
            corr = {s: np.zeros((nf, 3)) for s in 'RL'}; worst = 0.0
            for f in range(nf):
                Ws = fk(R[f], T[f]); bp, bn = skin(body, Ws, Nr); tr = cKDTree(bp)
                for s in 'RL':
                    dep, pt, nrm = measure(Ws, s, bp, bn, tr)
                    if dep <= 0: continue
                    worst = max(worst, dep)
                    pivot = Ws[idx[s+bone_of]][:3, 3]; arm = pt-pivot
                    if stage == 'elbow':
                        ax = np.cross(arm, FWD)
                        ang = np.arctan2(dep*1.6, np.linalg.norm(arm))
                    else:
                        ax = np.cross(arm, nrm); ang = np.arctan2(dep, np.linalg.norm(arm))
                    if np.linalg.norm(ax) < 1e-9: continue
                    corr[s][f] = ax/np.linalg.norm(ax)*min(ang, LIMIT[stage])
            if it == 0: first = worst
            last = worst
            if worst <= 0.003: break
            for s in 'RL':
                v = smooth(corr[s], loop); bone = idx[s+bone_of]
                for f in range(nf): apply(R, T, f, bone, v[f])
        # measure what remains after the last stage
        if last > 0.003:
            worst = 0.0
            for f in range(nf):
                Ws = fk(R[f], T[f]); bp, bn = skin(body, Ws, Nr); tr = cKDTree(bp)
                for s in 'RL': worst = max(worst, measure(Ws, s, bp, bn, tr)[0])
            last = worst
        z[clip+'_R'] = R; report[clip] = (round(first*1000, 1), round(last*1000, 1))
    np.savez_compressed(path, **z)
    print('STARLIGHT_DECLIP fk_err', float(err), 'hand depth mm before/after:', report)

if __name__ == '__main__':
    main(sys.argv[1])
