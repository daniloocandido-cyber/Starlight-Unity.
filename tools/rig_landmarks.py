"""Find humanoid joints on an A-pose character mesh (pure numpy, used inside Blender).
Coordinates: Blender convention, X lateral (+X = character's left), Y depth (-Y = front), Z up, feet at z=0."""
import numpy as np


def _central_extent(xs, bin_w):
    """Contiguous occupied x-range around x=0 (torso without the separated arms)."""
    if xs.size == 0:
        return 0.08
    edges = np.arange(-1.0, 1.0 + bin_w, bin_w)
    hist, _ = np.histogram(xs, bins=edges)
    c = np.searchsorted(edges, 0.0) - 1
    l = r = c
    while l > 0 and hist[l - 1] > 0:
        l -= 1
    while r < len(hist) - 1 and hist[r + 1] > 0:
        r += 1
    return max(abs(edges[l]), abs(edges[r + 1]))


def find(V):
    V = np.asarray(V, float)
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    H = z.max()
    out = {"H": H}
    # torso half width at the waist, ignoring the arms that hang away from the body
    band = np.abs(z - 0.60 * H) < 0.012 * H
    torso = _central_extent(x[band], 0.004)
    chest_band = np.abs(z - 0.70 * H) < 0.012 * H
    torso_chest = min(_central_extent(x[chest_band], 0.004), torso * 1.6)
    out["torso_half"] = torso
    yc = np.median(y[np.abs(z - 0.65 * H) < 0.02 * H])
    out["y_center"] = yc
    for s, side in ((1, "L"), (-1, "R")):
        tip = V[np.argmax(s * x)]
        # Fit a line through clearly separated arm points and follow it into the shoulder.
        arm = V[(s * x > torso + 0.05 * H) & (z > 0.42 * H) & (z < 0.86 * H)]
        far = arm[np.linalg.norm(arm - tip, axis=1) > 0.10 * H]
        if len(far) < 50:
            far = arm
        c = far.mean(0)
        u = np.linalg.svd(far - c, full_matrices=False)[2][0]
        if u[2] > 0:
            u = -u
        def line_x(zz):
            t = (zz - c[2]) / (u[2] if abs(u[2]) > 1e-6 else -1e-6)
            return (c + t * u)[0]
        # Armpit: scanning down, the first slice (mid-depth) with an empty gap between torso and arm.
        mid = np.abs(y - yc) < 0.035 * H
        armpit = 0.70 * H
        for zz in np.arange(0.86 * H, 0.50 * H, -0.003 * H):
            lx = s * line_x(zz)
            sl = s * x[mid & (np.abs(z - zz) < 0.003 * H) & (s * x > 0)]
            lo_x, hi_x = torso * 0.7, lx - 0.015 * H
            if hi_x - lo_x < 0.01 * H or sl.size == 0:
                continue
            edges = np.arange(lo_x, hi_x, 0.004 * H)
            if len(edges) < 3:
                continue
            hist, _ = np.histogram(sl, bins=edges)
            if (hist == 0).any() and (sl > hi_x).any():
                armpit = zz
                break
        # Blend the measured armpit with the usual stylised proportion (hair can hide the armpit).
        sz = 0.5 * (0.755 * H + float(np.clip(armpit + 0.05 * H, 0.72 * H, 0.79 * H)))
        shoulder = np.array([s * min(abs(line_x(sz)) - 0.01 * H, torso * 1.25), yc, sz])
        out["armpit_" + side] = armpit
        d = tip - shoulder
        elbow = shoulder + 0.42 * d
        wrist = shoulder + 0.80 * d
        # use the actual arm depth around each joint
        for p in (elbow, wrist):
            near = arm[np.linalg.norm(arm - p, axis=1) < 0.04 * H]
            if len(near) > 20:
                p[1] = np.median(near[:, 1])
        out["shoulder_" + side] = shoulder
        out["elbow_" + side] = elbow
        out["wrist_" + side] = wrist
        out["tip_" + side] = tip
        out["arm_angle_" + side] = float(np.degrees(np.arctan2(abs(d[0]), -d[2])))
    # crotch: highest point of the gap between the legs
    zc = 0.47 * H
    for zz in np.arange(0.15 * H, 0.62 * H, 0.004 * H):
        sl = (np.abs(z - zz) < 0.003 * H) & (np.abs(x) < 0.012 * H) & (np.abs(y - yc) < 0.08 * H)
        if sl.sum() > 0:
            zc = zz
            break
    zc = max(zc, 0.38 * H)  # wide trousers close the leg gap low; never put hips below this
    out["crotch_z"] = zc
    for s, side in ((1, "L"), (-1, "R")):
        leg = V[(s * x > 0.0) & (np.abs(z - (zc - 0.10 * H)) < 0.01 * H)]
        lx = np.median(leg[:, 0]) if len(leg) else s * 0.08 * H
        ly = np.median(leg[:, 1]) if len(leg) else yc
        hip = np.array([lx, ly, zc + 0.05 * H])
        ankle_band = V[(s * x > 0.0) & (np.abs(z - 0.06 * H) < 0.01 * H)]
        ax = np.median(ankle_band[:, 0]) if len(ankle_band) else lx
        ay = np.median(ankle_band[:, 1]) if len(ankle_band) else ly
        ankle = np.array([ax, ay, 0.06 * H])
        knee = (hip + ankle) / 2
        kn = V[(s * x > 0.0) & (np.abs(z - knee[2]) < 0.01 * H)]
        if len(kn):
            knee[0] = np.median(kn[:, 0]); knee[1] = np.median(kn[:, 1])
        foot = V[(s * x > 0.0) & (z < 0.05 * H)]
        toe = foot[np.argmin(foot[:, 1])] if len(foot) else ankle + np.array([0, -0.06 * H, -0.05 * H])
        toe = np.array([ankle[0], toe[1], 0.015 * H])
        out["hip_" + side] = hip
        out["knee_" + side] = knee
        out["ankle_" + side] = ankle
        out["toe_" + side] = toe
    sh_z = (out["shoulder_L"][2] + out["shoulder_R"][2]) / 2
    out["pelvis"] = np.array([0, yc, zc + 0.07 * H])
    out["spine"] = np.array([0, yc, zc + 0.07 * H + 0.35 * (sh_z - zc - 0.07 * H)])
    out["chest"] = np.array([0, yc, zc + 0.07 * H + 0.70 * (sh_z - zc - 0.07 * H)])
    neck_z = sh_z + 0.03 * H
    head_z = max(neck_z + 0.04 * H, H - 0.20 * H)
    hy = np.median(y[(z > head_z) & (np.abs(x) < 0.05 * H)]) if ((z > head_z) & (np.abs(x) < 0.05 * H)).any() else yc
    out["neck"] = np.array([0, yc, neck_z])
    out["head"] = np.array([0, hy, head_z])
    out["head_top"] = np.array([0, hy, H])
    return out


BONES = [
    # name, head key, tail key, parent
    ("hips", "pelvis", "spine", None),
    ("spine", "spine", "chest", "hips"),
    ("chest", "chest", "neck", "spine"),
    ("neck", "neck", "head", "chest"),
    ("head", "head", "head_top", "neck"),
    ("upper_arm.L", "shoulder_L", "elbow_L", "chest"),
    ("forearm.L", "elbow_L", "wrist_L", "upper_arm.L"),
    ("hand.L", "wrist_L", "tip_L", "forearm.L"),
    ("upper_arm.R", "shoulder_R", "elbow_R", "chest"),
    ("forearm.R", "elbow_R", "wrist_R", "upper_arm.R"),
    ("hand.R", "wrist_R", "tip_R", "forearm.R"),
    ("thigh.L", "hip_L", "knee_L", "hips"),
    ("shin.L", "knee_L", "ankle_L", "thigh.L"),
    ("foot.L", "ankle_L", "toe_L", "shin.L"),
    ("thigh.R", "hip_R", "knee_R", "hips"),
    ("shin.R", "knee_R", "ankle_R", "thigh.R"),
    ("foot.R", "ankle_R", "toe_R", "shin.R"),
]


def seg_dist(V, a, b):
    ab = b - a
    t = np.clip(((V - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
    return np.linalg.norm(V - (a + t[:, None] * ab), axis=1)


def hair_mask(V, L, C):
    """Hair hanging below the chin, found by texture colour (only when it differs from the sleeves)."""
    V = np.asarray(V, float); C = np.asarray(C, float)
    z = V[:, 2]; H = L["H"]
    top = z > 0.95 * H
    hair_c = np.median(C[top], axis=0)
    sleeve = np.zeros(len(V), bool)
    for side in ("L", "R"):
        sleeve |= np.linalg.norm(V - L["elbow_" + side], axis=1) < 0.04 * H
    sleeve_c = np.median(C[sleeve], axis=0) if sleeve.any() else hair_c
    if np.linalg.norm(hair_c - sleeve_c) < 0.18:
        return np.zeros(len(V), bool)
    close = np.linalg.norm(C - hair_c, axis=1) < 0.16
    return close & (z < L["head"][2]) & (z > 0.45 * H)


def weights(V, L, hair=None):
    """Per-vertex bone weights (top 4) from distance to bone segments, with anatomical masks."""
    V = np.asarray(V, float)
    x, z = V[:, 0], V[:, 2]
    H = L["H"]
    n = len(V)
    names = [b[0] for b in BONES]
    W = np.zeros((n, len(BONES)))
    sh_z = (L["shoulder_L"][2] + L["shoulder_R"][2]) / 2
    for i, (name, hk, tk, _) in enumerate(BONES):
        d = seg_dist(V, L[hk], L[tk])
        w = 1.0 / (d + 0.004 * H) ** 4
        if name.startswith(("upper_arm", "forearm", "hand")):
            s = 1 if name.endswith(".L") else -1
            arm_r = 0.07 * H
            ok = (s * x > L["torso_half"] * 0.55) & (d < arm_r) & (z < sh_z + 0.06 * H)
            if hair is not None:
                ok &= ~hair
            w = np.where(ok, w, 0.0)
        elif name.startswith(("thigh", "shin", "foot")):
            s = 1 if name.endswith(".L") else -1
            ok = (s * x > -0.01 * H) & (z < L["crotch_z"] + 0.06 * H)
            w = np.where(ok, w, 0.0)
        elif name == "head":
            w = np.where(z > L["neck"][2] + 0.01 * H, w, 0.0)
        elif name == "neck":
            w = np.where((z > sh_z - 0.04 * H) & (z < L["head"][2] + 0.05 * H), w, 0.0)
        elif name in ("hips", "spine", "chest"):
            w = np.where(z < sh_z + 0.05 * H, w, 0.0)
        W[:, i] = w
    # everything above the chin belongs to the head (hair, glasses, earrings)
    hi = z > L["head"][2]
    W[hi] = 0
    W[hi, names.index("head")] = 1
    # keep the 4 strongest influences
    idx = np.argsort(-W, axis=1)[:, :4]
    top = np.take_along_axis(W, idx, axis=1)
    top = top / np.maximum(top.sum(1, keepdims=True), 1e-12)
    return names, idx, top
