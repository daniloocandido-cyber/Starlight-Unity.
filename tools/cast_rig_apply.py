# 3.34: rigs Bianca and Helena with Lia's Miora skeleton and plays Lia's clips on them.
# Usage: python tools/cast_rig_apply.py <optimized.glb> <source.glb> tools/cast/lia_rig.npz <lia3d.glb> <out.glb> <name>
# 1. The rival is normalised like Lia (height 1, feet at 0) and her arm lines, armpits, legs and torso are measured.
# 2. Lia's joints are carried onto her: each shoulder stands over the armpit as Lia's does, the arm runs from
#    there to her fingertip; the spine and legs follow her heights, leg centre lines and torso depth.
# 3. Lia's skinned mesh is bent bone by bone onto that skeleton; the rival takes the weights of the
#    nearest points of that bent Lia. Hair rides the head, neck and upper spine as on Lia. Arm weight
#    that is far from the arm over the surface goes back to the trunk, legs keep to their side, and the
#    weights are relaxed over the surface (wider around the shoulders). Fingers as on Lia.
# 4. Lia's clips play unchanged: the local rotations are the same, so every bone points where Lia's
#    does while the rival keeps her own bone lengths (hips move by the ratio of hip heights).
import sys, io, json, struct
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import lia_rig_apply as LRA


def q2m(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])


def m2q(m):
    t = np.trace(m)
    if t > 0:
        s = np.sqrt(t+1.0)*2; w = 0.25*s; x = (m[2, 1]-m[1, 2])/s; y = (m[0, 2]-m[2, 0])/s; z = (m[1, 0]-m[0, 1])/s
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = np.sqrt(1.0+m[0, 0]-m[1, 1]-m[2, 2])*2; w = (m[2, 1]-m[1, 2])/s; x = 0.25*s; y = (m[0, 1]+m[1, 0])/s; z = (m[0, 2]+m[2, 0])/s
    elif m[1, 1] > m[2, 2]:
        s = np.sqrt(1.0+m[1, 1]-m[0, 0]-m[2, 2])*2; w = (m[0, 2]-m[2, 0])/s; x = (m[0, 1]+m[1, 0])/s; y = 0.25*s; z = (m[1, 2]+m[2, 1])/s
    else:
        s = np.sqrt(1.0+m[2, 2]-m[0, 0]-m[1, 1])*2; w = (m[1, 0]-m[0, 1])/s; x = (m[0, 2]+m[2, 0])/s; y = (m[1, 2]+m[2, 1])/s; z = 0.25*s
    q = np.array([x, y, z, w]); return q/np.linalg.norm(q)


def rotmin(a, b):
    a = a/np.linalg.norm(a); b = b/np.linalg.norm(b); v = np.cross(a, b); c = float(a@b); s = np.linalg.norm(v)
    if s < 1e-9: return np.eye(3)
    k = v/s; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    ang = np.arctan2(s, c); return np.eye(3)+np.sin(ang)*K+(1-np.cos(ang))*K@K


def read_glb(path):
    raw = open(path, 'rb').read(); n = struct.unpack_from('<I', raw, 12)[0]; g = json.loads(raw[20:20+n])
    bn = struct.unpack_from('<I', raw, 20+n)[0]; b = raw[28+n:28+n+bn]
    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0)+a.get('byteOffset', 0)
        comp = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
        dt = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']]
        x = np.frombuffer(b, dtype=dt, count=a['count']*comp, offset=o)
        return x.reshape(a['count'], comp) if comp > 1 else x
    return g, acc


# ------------------------------------------------------------------ measuring the body
def torso_half(Q, y, band=0.006):
    xs = Q[np.abs(Q[:, 1]-y) < band, 0]
    if xs.size == 0: return 0.08
    edges = np.arange(-0.4, 0.4, 0.004); hist, _ = np.histogram(xs, bins=edges); c = np.searchsorted(edges, 0.0)-1
    l = r = c
    while l > 0 and hist[l-1] > 0: l -= 1
    while r < len(hist)-1 and hist[r+1] > 0: r += 1
    return max(abs(edges[l]), abs(edges[r+1]))


def measures(Q):
    m = {'cx': float(np.median(Q[(Q[:, 1] > 0.55) & (Q[:, 1] < 0.65), 0]))}
    th = torso_half(Q, 0.58)
    for s, side in ((1, 'L'), (-1, 'R')):
        # The forearm and lower upper arm stand clear of the torso and of long hair.
        pts = Q[(s*Q[:, 0] > th+0.035) & (Q[:, 1] > 0.46) & (Q[:, 1] < 0.65)]
        c = pts.mean(0); u = np.linalg.svd(pts-c, full_matrices=False)[2][0]
        if u[1] > 0: u = -u
        hand = Q[(s*Q[:, 0] > th+0.035) & (Q[:, 1] < 0.66) & (Q[:, 1] > 0.3)]
        m['u_'+side] = u; m['tip_'+side] = hand[np.argmax((hand-c)@u)]
    return m


def arm_len(m, side):
    u = m['u_'+side]; tip = m['tip_'+side]
    return abs(tip[0]-m['cx'])/np.sin(np.arctan2(abs(u[0]), -u[1]))


def armpit(Q, m, side, keep=None, step=0.003):
    """3.34: follows the gap between torso and arm up from the waist (front view) to where it closes.
    Returns (height, gap centre from the body's centre line) or None."""
    s = 1 if side == 'L' else -1
    cx = m['cx']; u = m['u_'+side]; tip = m['tip_'+side]
    use = np.ones(len(Q), bool) if keep is None else keep
    X = s*(Q[use, 0]-cx); Y = Q[use, 1]
    th = torso_half(Q[use], 0.58)
    gc = None; last = None; bw = 0.004
    for y in np.arange(0.52, 0.84, step):
        r = (np.abs(Y-y) < step/2) & (X > 0)
        xa = s*(tip[0]+(y-tip[1])/u[1]*u[0]-cx)
        occ = np.zeros(100, bool); occ[np.clip((X[r]/bw).astype(int), 0, 99)] = True
        lo_b = int(0.5*th/bw); hi_b = min(99, int((xa+0.03)/bw))
        runs = []; k = lo_b
        while k < hi_b:
            if not occ[k]:
                a = k
                while k < hi_b and not occ[k]: k += 1
                runs.append((a, k))
            k += 1
        runs = [(a*bw, b*bw) for a, b in runs if b < hi_b]
        if gc is None:
            runs = [rr for rr in runs if rr[0] > 0.7*th and rr[1] < xa]
            if not runs: continue
            rr = max(runs, key=lambda q: q[1]-q[0])
        else:
            cand = [rr for rr in runs if rr[0]-0.008 <= gc <= rr[1]+0.008]
            if not cand: break
            rr = min(cand, key=lambda q: abs((q[0]+q[1])/2-gc))
        gc = (rr[0]+rr[1])/2; last = (float(y), float(gc))
    return last


def armpits(Q, m, keep=None):
    # Both sides together (the bodies are near mirror images); one side found is enough.
    found = [a for a in (armpit(Q, m, 'L', keep), armpit(Q, m, 'R', keep)) if a is not None and 0.6 < a[0] < 0.78]
    if not found: return None
    return float(np.mean([a[0] for a in found])), float(np.mean([a[1] for a in found]))


def depth_centre(Q, y, band=0.01):
    b = Q[np.abs(Q[:, 1]-y) < band]
    if len(b) < 20: return None
    return (np.percentile(b[:, 2], 5)+np.percentile(b[:, 2], 95))/2


def leg_centre(Q, side, y, cx):
    s = 1 if side == 'L' else -1
    sl = Q[(np.abs(Q[:, 1]-y) < 0.006) & (s*(Q[:, 0]-cx) > 0.004)]
    if len(sl) < 10: return None
    return np.array([np.median(sl[:, 0]), y, np.median(sl[:, 2])])


ARM = ['Upperarm', 'UpperarmTwist01', 'UpperarmTwist02', 'Forearm', 'ForearmTwist01', 'ForearmTwist02', 'Hand']
LEG = ['Thigh', 'ThighTwist01', 'ThighTwist02', 'Calf', 'CalfTwist01', 'CalfTwist02', 'Foot', 'ToeBase']
TRUNK = ['Root', 'Hip', 'Pelvis', 'Waist', 'Spine01', 'Spine02', 'NeckTwist01', 'NeckTwist02', 'Head', 'L_Clavicle', 'R_Clavicle']


def fit_joints(Q, QL, JW, names, keep=None):
    idx = {n: i for i, n in enumerate(names)}
    mL = measures(QL); mR = measures(Q)
    out = JW.copy()
    sh = {}
    # 3.34: the shoulder stands over the armpit as Lia's does over hers (extending the forearm's line up
    # put a steeper arm's shoulder inside the neck); the arm then runs from that shoulder to her fingertip.
    aL = armpits(QL, mL); aR = armpits(Q, mR, keep)
    print('STARLIGHT_CAST_ARMPIT lia', None if aL is None else np.round(aL, 3).tolist(), 'rival', None if aR is None else np.round(aR, 3).tolist())
    for side in 'LR':
        s = 1 if side == 'L' else -1
        su = idx[side+'_Upperarm']; SL = JW[su]; TL = mL['tip_'+side]; TR_ = mR['tip_'+side]
        if aL is not None and aR is not None:
            SR = np.array([mR['cx']+s*(aR[1]-(aL[1]-s*(SL[0]-mL['cx']))), aR[0]+SL[1]-aL[0], SL[2]])
            zl = depth_centre(QL, SL[1]); zr = depth_centre(Q, SR[1])
            if zl is not None and zr is not None: SR[2] = zr+(SL[2]-zl)
            k = np.linalg.norm(TR_-SR)/np.linalg.norm(TL-SL); Rm = rotmin(TL-SL, TR_-SR)
            for n in ARM:
                p = JW[idx[side+'_'+n]]; out[idx[side+'_'+n]] = SR+k*(Rm@(p-SL))
        else:
            k = arm_len(mR, side)/arm_len(mL, side); Rm = rotmin(mL['u_'+side], mR['u_'+side])
            for n in ARM:
                p = JW[idx[side+'_'+n]]; out[idx[side+'_'+n]] = mR['tip_'+side]+Rm@((p-mL['tip_'+side])*k)
        sh[side] = out[su][1]
    sy_L = (JW[idx['L_Upperarm']][1]+JW[idx['R_Upperarm']][1])/2; vs = (sh['L']+sh['R'])/2/sy_L
    for n in TRUNK:
        p = JW[idx[n]].copy(); p[1] *= vs; p[0] += mR['cx']-mL['cx']
        if n != 'Root':
            zl = depth_centre(QL, JW[idx[n]][1]); zr = depth_centre(Q, p[1])
            if zl is not None and zr is not None: p[2] += zr-zl
        out[idx[n]] = p
    for side in 'LR':
        # The shoulder sits as deep in her torso as Lia's sits in hers; the upper-arm twists follow.
        su = idx[side+'_Upperarm']
        if aL is None or aR is None:
            zl = depth_centre(QL, JW[su][1]); zr = depth_centre(Q, out[su][1])
            if zl is not None and zr is not None: out[su][2] = zr+(JW[su][2]-zl)
        el = out[idx[side+'_Forearm']]
        for n, f in (('UpperarmTwist01', 0.0), ('UpperarmTwist02', None)):
            j = idx[side+'_'+n]
            if f is None:
                a = JW[idx[side+'_Upperarm']]; b = JW[idx[side+'_Forearm']]
                f = float(np.clip((JW[j]-a)@(b-a)/max((b-a)@(b-a), 1e-9), 0, 1))
            out[j] = out[su]+f*(el-out[su])
        for n in LEG:
            j = idx[side+'_'+n]; p = JW[j].copy(); y = p[1]*vs if p[1] > 0.03 else p[1]
            cR = leg_centre(Q, side, max(y, 0.06), mR['cx']); cL = leg_centre(QL, side, max(JW[j][1], 0.06), mL['cx'])
            q = p.copy(); q[1] = y
            if cR is not None and cL is not None: q[0] = p[0]+cR[0]-cL[0]; q[2] = p[2]+cR[2]-cL[2]
            out[j] = q
    return out, vs


# ------------------------------------------------------------------ bending Lia onto her
def targets(names):
    t = {'Root': 'Hip', 'Hip': 'Waist', 'Pelvis': None, 'Waist': 'Spine01', 'Spine01': 'Spine02', 'Spine02': 'NeckTwist01',
         'NeckTwist01': 'NeckTwist02', 'NeckTwist02': 'Head', 'Head': None}
    for s in 'LR':
        t.update({s+'_Clavicle': s+'_Upperarm', s+'_Upperarm': s+'_Forearm', s+'_UpperarmTwist01': s+'_UpperarmTwist02',
                  s+'_UpperarmTwist02': s+'_Forearm', s+'_Forearm': s+'_Hand', s+'_ForearmTwist01': s+'_ForearmTwist02',
                  s+'_ForearmTwist02': s+'_Hand', s+'_Hand': None, s+'_Thigh': s+'_Calf', s+'_ThighTwist01': s+'_ThighTwist02',
                  s+'_ThighTwist02': s+'_Calf', s+'_Calf': s+'_Foot', s+'_CalfTwist01': s+'_CalfTwist02', s+'_CalfTwist02': s+'_Foot',
                  s+'_Foot': s+'_ToeBase', s+'_ToeBase': None})
    return t


def depth_of(parents, k):
    d = 0
    while parents[k] >= 0: k = parents[k]; d += 1
    return d


# The trunk, neck, head and collarbones stand as Lia's do (only moved and stretched): turning them would
# tilt the rival's head and chest by the small differences in measured joint depth.
UPRIGHT = {'Root', 'Hip', 'Pelvis', 'Waist', 'Spine01', 'Spine02', 'NeckTwist01', 'NeckTwist02', 'Head', 'L_Clavicle', 'R_Clavicle'}


def bone_maps(JL, JR, names, parents):
    idx = {n: i for i, n in enumerate(names)}; tg = targets(names)
    R = [None]*len(names); K = np.ones(len(names)); D = [None]*len(names)
    for k in sorted(range(len(names)), key=lambda k: depth_of(parents, k)):
        t = tg.get(names[k])
        if names[k] in UPRIGHT:
            R[k] = np.eye(3)
            if t is not None:
                a = JL[idx[t]]-JL[k]; b = JR[idx[t]]-JR[k]
                if np.linalg.norm(a) > 1e-4:
                    D[k] = a/np.linalg.norm(a); K[k] = max(0.5, min(2.0, float(b@D[k])/np.linalg.norm(a)))
            continue
        if t is not None:
            a = JL[idx[t]]-JL[k]; b = JR[idx[t]]-JR[k]
            if np.linalg.norm(a) > 1e-4 and np.linalg.norm(b) > 1e-4:
                R[k] = rotmin(a, b); K[k] = np.linalg.norm(b)/np.linalg.norm(a); D[k] = a/np.linalg.norm(a); continue
        R[k] = R[parents[k]] if parents[k] >= 0 and R[parents[k]] is not None else np.eye(3)
    return R, K, D


def bend(PL, WL, JL, JR, R, K, D):
    out = np.zeros_like(PL)
    for k in range(WL.shape[1]):
        w = WL[:, k]; sel = w > 1e-6
        if not sel.any(): continue
        v = PL[sel]-JL[k]
        if D[k] is not None: v = v+(K[k]-1.0)*np.outer(v@D[k], D[k])
        out[sel] += w[sel, None]*(JR[k]+v@R[k].T)
    return out


def fk(parents, Rl, Tl):
    n = len(parents); WR = [None]*n; WP = [None]*n
    for k in sorted(range(n), key=lambda k: depth_of(parents, k)):
        r = q2m(Rl[k]); t = np.asarray(Tl[k], float)
        if parents[k] < 0: WR[k] = r; WP[k] = t
        else: WR[k] = WR[parents[k]]@r; WP[k] = WP[parents[k]]+WR[parents[k]]@t
    return np.array(WR), np.array(WP)


# ------------------------------------------------------------------ hair by colour
HAIR = {
    # caramel waves: orange-brown hue, saturated, above the waist
    'bianca': lambda hue, sat, val, y: (hue > 0.07) & (hue < 0.16) & (sat > 0.35) & (val > 0.22) & (val < 0.92) & (y > 0.56),
    # Helena's short hair and bun sit on the head: Lia's head weights already carry them.
}


def arm_geodesic_clamp(W, I, Q, JR, names, hm):
    """3.34: arm weights stay on the arm. The surface distance from the hand up the arm is compared with
    the distance along the bones: a point of the torso, back or hips that lies near an arm in space is
    reached over the surface only by way of the armpit or the shoulder, so it gives its arm weight back to
    the trunk bones it already rides. (Nearest-point transfer handed Helena's padded shoulders and
    Bianca's sides some arm weight, which tore the jacket when the arms moved.)"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra, connected_components
    idx = {n: i for i, n in enumerate(names)}
    key = np.round(Q*2e4).astype(np.int64)
    _, wid, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True); wid = wid.ravel(); nw = len(cnt)
    QW = np.zeros((nw, 3)); np.add.at(QW, wid, Q); QW /= cnt[:, None]
    hair = np.zeros(nw, bool); hair[wid[hm]] = True
    e = wid[np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]])]
    e = e[(e[:, 0] != e[:, 1]) & ~hair[e[:, 0]] & ~hair[e[:, 1]]]
    G = coo_matrix((np.linalg.norm(QW[e[:, 0]]-QW[e[:, 1]], axis=1)+1e-6, (e[:, 0], e[:, 1])), shape=(nw, nw)).tocsr()
    G = G.maximum(G.T)
    WW = np.zeros((nw, W.shape[1])); np.add.at(WW, wid, W); WW /= cnt[:, None]
    trunk = [idx[n] for n in TRUNK if n in idx]
    moved = 0
    for side in 'LR':
        UA, FA, HA = (JR[idx[side+'_'+n]] for n in ('Upperarm', 'Forearm', 'Hand'))
        l_ua = np.linalg.norm(FA-UA); l_fa = np.linalg.norm(HA-FA)
        hand_bones = [idx[n] for n in names if n == side+'_Hand']
        hw = WW[:, hand_bones].sum(1)
        tip = HA+0.9*(HA-FA)
        th = np.clip(((QW-HA)@(tip-HA))/max((tip-HA)@(tip-HA), 1e-9), 0, 1)
        near = np.linalg.norm(QW-(HA+th[:, None]*(tip-HA)), axis=1) < 0.06
        cand = (hw > 0.5) & near & ~hair
        if cand.sum() < 30: continue
        sub = G[cand][:, cand]; ncomp, lab = connected_components(sub, directed=False)
        big = np.argmax(np.bincount(lab)); seeds = np.nonzero(cand)[0][lab == big]
        geo = dijkstra(G, directed=False, indices=seeds, min_only=True, limit=0.6)
        def along(A, B, base):
            t = np.clip(((QW-A)@(B-A))/max((B-A)@(B-A), 1e-9), 0, 1); return base+(1-t)*np.linalg.norm(B-A)
        groups = (([n for n in ARM[:3]], along(UA, FA, l_fa)), ([n for n in ARM[3:6]], along(FA, HA, 0.0)), (['Hand'], np.zeros(nw)))
        for bones, exp in groups:
            ks = [idx[side+'_'+n] for n in bones]
            excess = geo-exp
            f = np.clip((excess-0.035)/0.04, 0, 1); f = f*f*(3-2*f)
            f[~np.isfinite(geo)] = 1.0
            f[hair] = 0.0
            take = WW[:, ks]*f[:, None]; amount = take.sum(1)
            sel = amount > 1e-4
            if not sel.any(): continue
            WW[:, ks] -= take
            rest = WW[sel][:, trunk]; tot = rest.sum(1)
            # back to the trunk bones the point already rides; otherwise the chest bone at its height
            fallback = np.where(QW[sel, 1] > JR[idx['Spine02']][1]-0.03, idx['Spine02'], idx['Spine01'])
            add = np.zeros((sel.sum(), len(trunk)))
            has = tot > 1e-3
            add[has] = rest[has]/tot[has, None]*amount[sel][has, None]
            WW[np.nonzero(sel)[0][has][:, None], np.array(trunk)[None, :]] += add[has]
            WW[np.nonzero(sel)[0][~has], fallback[~has]] += amount[sel][~has]
            moved += int(sel.sum())
    print('STARLIGHT_CAST_ARM_GEODESIC', moved, 'welded points gave arm weight back')
    return WW[wid]


def relax_weights(W, I, Q, iters=8, alpha=0.5, centres=None, radius=0.15):
    # 3.34: weights taken from the nearest points of another body are a little noisy and break at seams
    # where two parts of the surface touch (hair on a sleeve, the inside of the trouser legs, hems).
    # A few rounds of averaging over the welded surface make every boundary a soft blend.
    from scipy.sparse import coo_matrix, diags
    key = np.round(Q*2e4).astype(np.int64)
    _, wid, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True); wid = wid.ravel(); nw = len(cnt)
    G = np.zeros((nw, W.shape[1])); np.add.at(G, wid, W); G /= cnt[:, None]
    e = wid[np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]])]
    e = e[e[:, 0] != e[:, 1]]; e = np.concatenate([e, e[:, ::-1]])
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nw, nw)).tocsr(); A.data[:] = 1.0
    M = diags(1.0/np.maximum(np.asarray(A.sum(1)).ravel(), 1))@A
    a = alpha
    if centres is not None:
        # only around these joints, fading out to the radius
        QW = np.zeros((nw, 3)); np.add.at(QW, wid, Q); QW /= cnt[:, None]
        mask = np.zeros(nw)
        for c in centres: mask = np.maximum(mask, np.clip(1.0-np.linalg.norm(QW-c, axis=1)/radius, 0.0, 1.0))
        a = (alpha*np.sqrt(mask))[:, None]
    for _ in range(iters): G = G+a*(M@G-G)
    return G[wid]


def hsv(C):
    mx = C.max(-1); mn = C.min(-1); dd = mx-mn+1e-9
    hue = np.where(mx == C[..., 0], ((C[..., 1]-C[..., 2])/dd) % 6, np.where(mx == C[..., 1], (C[..., 2]-C[..., 0])/dd+2, (C[..., 0]-C[..., 1])/dd+4))/6
    return hue, dd/(mx+1e-9), mx


def hair_mask(name, P, Q, UV, I, tex):
    if name not in HAIR or 'base' not in tex: return np.zeros(len(P), bool)
    from PIL import Image
    im = np.asarray(Image.open(io.BytesIO(tex['base'][0])).convert('RGB')).astype(float)/255.0
    hh, ww = im.shape[:2]
    bary = np.array([[1/3, 1/3, 1/3], [0.6, 0.2, 0.2], [0.2, 0.6, 0.2], [0.2, 0.2, 0.6]])
    tuv = np.einsum('sk,tkc->tsc', bary, UV[I])
    Ct = im[np.clip((tuv[..., 1]*hh).astype(int), 0, hh-1), np.clip((tuv[..., 0]*ww).astype(int), 0, ww-1)]
    hue, sat, val = hsv(Ct)
    ty = Q[I].mean(1)[:, 1]
    th = (HAIR[name](hue, sat, val, ty[:, None]).sum(1) >= 3).astype(float)
    # per vertex from the hair area around it, over welded seams, then a few rounds over the surface
    area = np.linalg.norm(np.cross(P[I[:, 1]]-P[I[:, 0]], P[I[:, 2]]-P[I[:, 0]]), axis=1)+1e-12
    hs = np.zeros(len(P)); aw = np.zeros(len(P))
    for k in range(3): np.add.at(hs, I[:, k], area*th); np.add.at(aw, I[:, k], area)
    key = np.round(Q*2e4).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel()
    for arr in (hs, aw):
        g = np.zeros(wid.max()+1); np.add.at(g, wid, arr); arr[:] = g[wid]
    frac = hs/np.maximum(aw, 1e-12)
    nn = cKDTree(Q).query(Q, k=12)[1]
    frac = frac[nn].mean(1)
    return frac > 0.5


# ------------------------------------------------------------------ writing the glb
def write_glb(out, name, Q, N, UV, I, tex, z, top, tw, clips):
    blobs = []; views = []; accessors = []
    def add(data, target=None):
        blobs.append(data); views.append({'buffer': 0, 'byteLength': len(data), **({'target': target} if target else {})}); return len(views)-1
    def addacc(arr, ctype, typ, target=None, minmax=False):
        v = add(np.ascontiguousarray(arr).tobytes(), target)
        a = {'bufferView': v, 'componentType': ctype, 'count': int(arr.shape[0]), 'type': typ}
        if minmax: a['min'] = np.asarray(arr).min(0).tolist() if arr.ndim > 1 else [float(arr.min())]; a['max'] = np.asarray(arr).max(0).tolist() if arr.ndim > 1 else [float(arr.max())]
        accessors.append(a); return len(accessors)-1
    a_pos = addacc(Q.astype(np.float32), 5126, 'VEC3', 34962, True)
    a_nor = addacc(N.astype(np.float32), 5126, 'VEC3', 34962)
    a_uv = addacc(UV.astype(np.float32), 5126, 'VEC2', 34962)
    a_j = addacc(top.astype(np.uint8), 5121, 'VEC4', 34962)
    a_w = addacc(tw.astype(np.float32), 5126, 'VEC4', 34962)
    a_i = addacc(I.reshape(-1).astype(np.uint32), 5125, 'SCALAR', 34963)
    # 3.36: the same vertex layout as Lia (white colour, UV2 far from any eye), so the three meshes
    # import identically and take the same path through the renderer on the phone.
    a_c = add(np.full((len(Q), 4), 255, np.uint8).tobytes(), 34962)
    accessors.append({'bufferView': a_c, 'componentType': 5121, 'normalized': True, 'count': int(len(Q)), 'type': 'VEC4'}); a_c = len(accessors)-1
    a_uv2 = addacc(np.full((len(Q), 2), 3.0, np.float32), 5126, 'VEC2', 34962)
    a_ibm = addacc(z['ibm'].transpose(0, 2, 1).reshape(-1, 16).astype(np.float32), 5126, 'MAT4')
    names = [str(x) for x in z['joints']]; parents = z['parents']
    nodes = [{'name': 'Armature', 'children': [1]}, {'name': name, 'mesh': 0, 'skin': 0}]
    jnode = {}
    for k, nm in enumerate(names):
        jnode[k] = len(nodes); nodes.append({'name': nm, 'translation': z['bindT'][k].tolist(), 'rotation': z['bindR'][k].tolist()})
    for k in range(len(names)):
        if parents[k] < 0: nodes[0]['children'].append(jnode[k])
        else: nodes[jnode[parents[k]]].setdefault('children', []).append(jnode[k])
    images = []; textures = []; material = {'name': name+'_mat', 'pbrMetallicRoughness': {'metallicFactor': 0.0, 'roughnessFactor': 0.85}}
    for key, (data, mime) in tex.items():
        images.append({'bufferView': add(data), 'mimeType': mime}); textures.append({'source': len(images)-1, 'sampler': 0})
        if key == 'base': material['pbrMetallicRoughness']['baseColorTexture'] = {'index': len(textures)-1}
        else: material['normalTexture'] = {'index': len(textures)-1}
    anims = []
    for clip in clips:
        R = z[clip+'_R'].astype(np.float32); T = z[clip+'_T'].astype(np.float32)
        a_t = addacc((np.arange(len(R))/30.0).astype(np.float32), 5126, 'SCALAR', None, True)
        samplers = []; channels = []
        for k in range(len(names)):
            samplers.append({'input': a_t, 'output': addacc(R[:, k], 5126, 'VEC4'), 'interpolation': 'LINEAR'})
            channels.append({'sampler': len(samplers)-1, 'target': {'node': jnode[k], 'path': 'rotation'}})
            if np.abs(T[:, k]-T[0, k]).max() > 1e-5 or np.abs(T[0, k]-z['bindT'][k]).max() > 1e-5:
                samplers.append({'input': a_t, 'output': addacc(T[:, k], 5126, 'VEC3'), 'interpolation': 'LINEAR'})
                channels.append({'sampler': len(samplers)-1, 'target': {'node': jnode[k], 'path': 'translation'}})
        anims.append({'name': clip, 'samplers': samplers, 'channels': channels})
    buf = b''
    for k, data in enumerate(blobs):
        buf += b'\0'*((-len(buf)) % 4); views[k]['byteOffset'] = len(buf); buf += data
    buf += b'\0'*((-len(buf)) % 4)
    prim = {'attributes': {'POSITION': a_pos, 'NORMAL': a_nor, 'TEXCOORD_0': a_uv, 'JOINTS_0': a_j, 'WEIGHTS_0': a_w,
                           'COLOR_0': a_c, 'TEXCOORD_1': a_uv2}, 'indices': a_i, 'material': 0}
    g = {'asset': {'version': '2.0', 'generator': 'starlight-cast-rig'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': nodes,
         'meshes': [{'name': name, 'primitives': [prim]}],
         'skins': [{'joints': [jnode[k] for k in range(len(names))], 'inverseBindMatrices': a_ibm, 'skeleton': jnode[int(np.nonzero(parents < 0)[0][0])]}],
         'materials': [material], 'textures': textures, 'images': images, 'samplers': [{'magFilter': 9729, 'minFilter': 9987}],
         'animations': anims, 'accessors': accessors, 'bufferViews': views, 'buffers': [{'byteLength': len(buf)}]}
    js = json.dumps(g, separators=(',', ':')).encode(); js += b' '*((-len(js)) % 4)
    data = struct.pack('<III', 0x46546C67, 2, 28+len(js)+len(buf))+struct.pack('<II', len(js), 0x4E4F534A)+js+struct.pack('<II', len(buf), 0x004E4942)+buf
    open(out, 'wb').write(data)
    return len(data)


# ------------------------------------------------------------------ main
def main(src, source, rig, lia_glb, out, name):
    P, N, UV, I, tex = LRA.load(src)
    if source and 'base' in tex:
        P, N, UV, I = LRA.repair_uvs(P, N, UV, I, tex, source, None)
        tex = LRA.pad_texture(tex, source)
    fn = np.cross(P[I[:, 1]]-P[I[:, 0]], P[I[:, 2]]-P[I[:, 0]])
    inv = (fn*N[I].sum(1)).sum(1) < 0
    I = I.copy(); I[inv] = I[inv][:, [0, 2, 1]]
    z0 = dict(np.load(rig)); names = [str(x) for x in z0['joints']]; parents = z0['parents']; idx = {n: i for i, n in enumerate(names)}
    S = z0['src_pos'].astype(float); slo, shi = S.min(0), S.max(0)
    lo, hi = P.min(0), P.max(0); s = (shi[1]-slo[1])/(hi[1]-lo[1]); c = (lo+hi)/2; sc = (slo+shi)/2
    Q = (P-np.array([c[0], lo[1], c[2]]))*s+np.array([sc[0], slo[1], sc[2]])
    # Lia, as she ships: mesh and skin weights folded onto the 41 Miora bones (face and fingers to head and hands).
    g, acc = read_glb(lia_glb); pr = g['meshes'][0]['primitives'][0]
    PL = acc(pr['attributes']['POSITION']).astype(float); JLn = acc(pr['attributes']['JOINTS_0']).astype(int); WLn = acc(pr['attributes']['WEIGHTS_0']).astype(float)
    lnames = [g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
    fold = np.array([idx[n] if n in idx else idx[('R_Hand' if n.startswith('R_') else 'L_Hand') if n[:2] in ('R_', 'L_') else 'Head'] for n in lnames])
    WL = np.zeros((len(PL), len(names)))
    for m in range(4): np.add.at(WL, (np.arange(len(PL)), fold[JLn[:, m]]), WLn[:, m])
    JW = np.array([np.linalg.inv(m)[:3, 3] for m in z0['ibm']])
    hm = hair_mask(name, P, Q, UV, I, tex)
    JR, vs = fit_joints(Q, PL, JW, names, ~hm)
    R, K, D = bone_maps(JW, JR, names, parents)
    PM = bend(PL, WL, JW, JR, R, K, D)
    d, nn = cKDTree(PM).query(Q, k=6)
    w = 1.0/(d+1e-4)**2; w /= w.sum(1, keepdims=True)
    W = np.einsum('nk,nkj->nj', w, WL[nn])
    print('STARLIGHT_CAST_TRANSFER', name, 'verts', len(Q), 'median_gap_mm', round(float(np.median(d[:, 0]))*1000, 1), 'vertical_scale', round(vs, 3))
    # Rival bind skeleton: Lia's bone frames turned with each bone onto the rival's joints.
    BL_R, _ = fk(parents, z0['bindR'], z0['bindT'])
    BR = np.array([R[k]@BL_R[k] for k in range(len(names))])
    TR = np.zeros((len(names), 3)); RlR = np.zeros((len(names), 4)); ibm = np.zeros((len(names), 4, 4))
    for k in range(len(names)):
        if parents[k] < 0: TR[k] = JR[k]; RlR[k] = m2q(BR[k])
        else: p = parents[k]; TR[k] = BR[p].T@(JR[k]-JR[p]); RlR[k] = m2q(BR[p].T@BR[k])
        M = np.eye(4); M[:3, :3] = BR[k]; M[:3, 3] = JR[k]; ibm[k] = np.linalg.inv(M)
    z = {'joints': z0['joints'], 'parents': parents, 'bindT': TR, 'bindR': RlR, 'ibm': ibm}
    hip = idx['Hip']; ratio = JR[hip][1]/max(JW[hip][1], 1e-6)
    clips = [c_ for c_ in LRA.FACE_CLIPS if c_+'_R' in z0]
    for clip in clips:
        T = np.tile(TR[None], (len(z0[clip+'_R']), 1, 1))
        T[:, hip] = TR[hip]+(z0[clip+'_T'][:, hip]-z0['bindT'][hip])*ratio
        z[clip+'_R'] = z0[clip+'_R'].copy(); z[clip+'_T'] = T
    # Hair hangs from the head and rests on the neck and shoulders, as on Lia; never on the arms.
    if hm.any():
        jp = {n: JR[i] for i, n in enumerate(names)}
        HW = LRA.hair_weights(Q[hm], jp, names, len(names), None)
        W[hm] = HW
    print('STARLIGHT_CAST_HAIR', name, int(hm.sum()), 'verts')
    # Arms keep only what lies on them: weight far from the arm bones goes to the clavicle and chest.
    arm_bones = {}
    for side in 'LR':
        segs = [(side+'_Upperarm', side+'_Forearm', 0.075), (side+'_Forearm', side+'_Hand', 0.06), (side+'_Hand', None, 0.09)]
        for a_, b_, r_ in segs:
            A = JR[idx[a_]]; B = JR[idx[b_]] if b_ else A+(JR[idx[side+'_Hand']]-JR[idx[side+'_Forearm']])*0.9
            t = np.clip(((Q-A)@(B-A))/max((B-A)@(B-A), 1e-9), 0, 1); dist = np.linalg.norm(Q-(A+t[:, None]*(B-A)), axis=1)
            for n in names:
                if n.startswith(side+'_') and (n.startswith(a_) or (b_ is None and n == a_)):
                    arm_bones.setdefault(idx[n], []).append(dist/r_)
    moved = 0
    for k, ds in arm_bones.items():
        far = np.min(np.stack(ds), 0) > 1.0
        sel = far & (W[:, k] > 0)
        if sel.any():
            dest = idx['Spine02']
            W[sel, dest] += W[sel, k]; W[sel, k] = 0; moved += int(sel.sum())
    print('STARLIGHT_CAST_ARM_CLAMP', name, moved, 'weights moved off the arms')
    # Legs keep to their own side below the hips (trouser legs touch and share surface).
    cxs = (JR[idx['L_Thigh']][0]+JR[idx['R_Thigh']][0])/2
    below = Q[:, 1] < JR[idx['Hip']][1]-0.02
    for side, sign in (('L', 1), ('R', -1)):
        wrong = below & (sign*(Q[:, 0]-cxs) < -0.012)
        for n in LEG:
            k = idx[side+'_'+n]
            other = idx[('R_' if side == 'L' else 'L_')+n]
            W[wrong, other] += W[wrong, k]; W[wrong, k] = 0
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    W = arm_geodesic_clamp(W, I, Q, JR, names, hm)
    W = relax_weights(W, I, Q)
    # Wider shoulders than Lia's (padded jacket, puffed sleeves): the arm-to-chest blend gets a wider band.
    W = relax_weights(W, I, Q, 30, 0.5, [JR[idx['L_Upperarm']], JR[idx['R_Upperarm']]], 0.16)
    W = LRA.smooth_weights(W, I, Q, z)
    acc_w = LRA.add_finger_rig(z, W, Q, I)
    # A thumb whose pivot landed off its base (part of the palm read as thumb) stays rigid with the hand.
    jn2 = [str(x) for x in z['joints']]
    for side in 'LR':
        if side+'_Thumb1' not in jn2: continue
        k = jn2.index(side+'_Thumb1'); hb = jn2.index(side+'_Hand')
        piv = np.linalg.inv(z['ibm'][k])[:3, 3]; tw = acc_w[:, k].copy()
        if not (tw > 0.5).any(): continue
        near = float(np.linalg.norm(Q[tw > 0.5]-piv, axis=1).min()); spread = float(np.median(np.linalg.norm(Q[tw > 0.05]-piv, axis=1)))
        ok = near <= 0.016 and spread <= 0.03
        if not ok: acc_w[:, hb] += tw; acc_w[:, k] = 0.0
        print('STARLIGHT_CAST_THUMB', name, side, 'ok' if ok else 'kept rigid', round(near, 3), round(spread, 3))
    nb = acc_w.shape[1]
    top = np.argsort(-acc_w, 1)[:, :4]; tw = np.take_along_axis(acc_w, top, 1); tw /= np.maximum(tw.sum(1, keepdims=True), 1e-9)
    size = write_glb(out, name, Q, N, UV, I, tex, z, top, tw, clips)
    print('STARLIGHT_CAST_RIG_PASS', name, out, round(size/1e6, 1), 'MB bones', nb, 'clips', clips)


if __name__ == '__main__':
    main(*sys.argv[1:7])
