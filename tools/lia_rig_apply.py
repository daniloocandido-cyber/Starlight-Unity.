# 3.18: skins the optimized Hunyuan3D Lia with the Miora skeleton and writes her clips.
# Usage: python tools/lia_rig_apply.py <optimized.glb> tools/cast/lia_rig.npz <out.glb>
# The skeleton and skin weights come from Miora (Tencent) auto-rigging of a lighter copy of
# the same model; weights are transferred to the high-quality mesh by nearest point.
import sys, io, json, struct, numpy as np
from scipy.spatial import cKDTree

def q2m(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])

def node_matrix(nd):
    if 'matrix' in nd: return np.array(nd['matrix'], float).reshape(4, 4).T
    M = np.eye(4)
    M[:3, :3] = q2m(nd.get('rotation', [0, 0, 0, 1])) * np.array(nd.get('scale', [1, 1, 1]))
    M[:3, 3] = nd.get('translation', [0, 0, 0])
    return M

_SRC = {}
def load_source(path):
    if path not in _SRC: _SRC[path] = load(path)
    return _SRC[path]

def load(path):
    raw = open(path, 'rb').read(); n = struct.unpack_from('<I', raw, 12)[0]
    j = json.loads(raw[20:20+n]); bn = struct.unpack_from('<I', raw, 20+n)[0]; b = raw[28+n:28+n+bn]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0)+a.get('byteOffset', 0)
        comp = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        dt = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']]
        arr = np.frombuffer(b, dtype=dt, count=a['count']*comp, offset=o).astype(np.float64 if dt == '<f4' else np.int64)
        return arr.reshape(a['count'], comp) if comp > 1 else arr
    def image(ti):
        im = j['images'][j['textures'][ti]['source']]; v = j['bufferViews'][im['bufferView']]; o = v.get('byteOffset', 0)
        return b[o:o+v['byteLength']], im.get('mimeType', 'image/jpeg')
    parent = {c: i for i, nd in enumerate(j['nodes']) for c in nd.get('children', [])}
    def world(i):
        M = node_matrix(j['nodes'][i])
        return world(parent[i]) @ M if i in parent else M
    P, N, UV, I = [], [], [], []; mat = None; base = 0
    for ni, nd in enumerate(j['nodes']):
        if 'mesh' not in nd: continue
        W = world(ni); Wn = np.linalg.inv(W[:3, :3]).T
        for p in j['meshes'][nd['mesh']]['primitives']:
            at = p['attributes']; pos = acc(at['POSITION'])
            P.append(pos @ W[:3, :3].T + W[:3, 3]); N.append(acc(at['NORMAL']) @ Wn.T)
            UV.append(acc(at['TEXCOORD_0'])); I.append(acc(p['indices']).reshape(-1, 3)+base); base += len(pos)
            if mat is None and 'material' in p: mat = j['materials'][p['material']]
    P = np.concatenate(P); N = np.concatenate(N); N /= np.linalg.norm(N, axis=1, keepdims=True)+1e-12
    tex = {}
    if mat:
        pbr = mat.get('pbrMetallicRoughness', {})
        if 'baseColorTexture' in pbr: tex['base'] = image(pbr['baseColorTexture']['index'])
        if 'normalTexture' in mat: tex['normal'] = image(mat['normalTexture']['index'])
    return P, N, np.concatenate(UV), np.concatenate(I), tex

def smooth_weights(acc, I, Q, z, iters=24, alpha=0.6):
    # 3.20: relax skin weights around shoulders/armpits and elbows over the mesh surface.
    # Vertices split at UV seams are welded first so both sides of a seam move together.
    from scipy.sparse import coo_matrix, diags
    key = np.round(Q*2e4).astype(np.int64)
    _, wid, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    wid = wid.ravel(); nw = len(cnt)
    W = np.zeros((nw, acc.shape[1])); np.add.at(W, wid, acc); W /= cnt[:, None]
    WP = np.zeros((nw, 3)); np.add.at(WP, wid, Q); WP /= cnt[:, None]
    e = wid[np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]])]
    e = e[e[:, 0] != e[:, 1]]; e = np.concatenate([e, e[:, ::-1]])
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nw, nw)).tocsr(); A.data[:] = 1.0
    M = diags(1.0/np.maximum(np.asarray(A.sum(1)).ravel(), 1))@A
    names = [str(x) for x in z['joints']]; joint_pos = {nm: np.linalg.inv(z['ibm'][k])[:3, 3] for k, nm in enumerate(names)}
    mask = np.zeros(nw)
    for nm, radius in (('R_Upperarm', 0.11), ('L_Upperarm', 0.11), ('R_Forearm', 0.045), ('L_Forearm', 0.045)):
        if nm in joint_pos:
            d = np.linalg.norm(WP-joint_pos[nm], axis=1); mask = np.maximum(mask, np.clip(1.0-d/radius, 0.0, 1.0))
    a = (alpha*np.sqrt(mask))[:, None]
    for _ in range(iters): W = W+a*(M@W-W)
    print('STARLIGHT_LIA_WEIGHT_SMOOTH', int((mask > 0).sum()), 'welded verts relaxed')
    return W[wid]

def pad_texture(tex, source):
    """3.28: the generator's atlas has gutters full of blurred bits of other islands (white specks,
    dark dots). Any sample that lands a hair outside an island (seams, mipmaps, decimated UVs) showed
    them as frayed edges on the neckline, armholes and waistband. Every texel no island uses now
    takes the colour of the nearest texel that is used."""
    from PIL import Image
    from scipy.ndimage import binary_closing, distance_transform_edt
    _, _, S_UV, S_I, _ = load_source(source)
    im = np.asarray(Image.open(io.BytesIO(tex['base'][0])).convert('RGB')); h, w = im.shape[:2]
    used = np.zeros((h, w), bool)
    bary = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [1/3, 1/3, 1/3], [0.5, 0.5, 0], [0, 0.5, 0.5], [0.5, 0, 0.5],
                     [0.6, 0.2, 0.2], [0.2, 0.6, 0.2], [0.2, 0.2, 0.6]])
    for b in bary:
        uv = (S_UV[S_I]*b[None, :, None]).sum(1)
        used[np.clip((uv[:, 1]*h).astype(int), 0, h-1), np.clip((uv[:, 0]*w).astype(int), 0, w-1)] = True
    used = binary_closing(used, iterations=2)
    _, (iy, ix) = distance_transform_edt(~used, return_indices=True)
    out = im[iy, ix]
    buf = io.BytesIO(); Image.fromarray(out.astype(np.uint8)).save(buf, 'JPEG', quality=93)
    tex = dict(tex); tex['base'] = (buf.getvalue(), 'image/jpeg')
    print('STARLIGHT_LIA_PADDED', round(100*(1-used.mean()), 1), '% of the atlas was gutter')
    return tex

def smooth_hem(tex, UV, I, region_tris):
    """3.28: the painted edge of the tank top is ragged (teeth of skin in the fabric and back), which
    the recolouring made obvious. Inside the top's own triangles the fabric/skin border is smoothed:
    texels are repainted to the side a blurred mask puts them on."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import gaussian_filter
    im = Image.open(io.BytesIO(tex['base'][0])).convert('RGB'); a = np.asarray(im).astype(np.float32)/255.0
    h, w = a.shape[:2]
    reg = Image.new('L', (w, h), 0); dr = ImageDraw.Draw(reg)
    for t in region_tris:
        dr.polygon([(float(UV[v, 0]*w), float(UV[v, 1]*h)) for v in I[t]], fill=255)
    reg = np.asarray(reg) > 0
    lin = np.where(a <= 0.04045, a/12.92, ((a+0.055)/1.055)**2.4); rr = np.maximum(lin[..., 0], 0.02)
    fab = ((lin[..., 2]-lin[..., 1])/rr > 0.015) & ((lin[..., 0]-lin[..., 2])/rr > 0.3)
    skin = (~fab) & (a.max(2) > 0.55) & ((a[..., 0]-a[..., 2]) > 0.2)
    sm = gaussian_filter(fab.astype(np.float32), 2.5)
    def local_mean(m):
        num = np.stack([gaussian_filter(a[..., c]*m, 6) for c in range(3)], -1); den = gaussian_filter(m.astype(np.float32), 6)[..., None]
        return num/np.maximum(den, 1e-4), den[..., 0]
    fcol, fden = local_mean(fab); scol, sden = local_mean(skin)
    to_fab = reg & ~fab & (sm > 0.5) & (fden > 0.05) & ~(a.max(2) < 0.25)
    to_skin = reg & fab & (sm < 0.5) & (sden > 0.05)
    a[to_fab] = fcol[to_fab]; a[to_skin] = scol[to_skin]
    buf = io.BytesIO(); Image.fromarray(np.clip(a*255, 0, 255).astype(np.uint8)).save(buf, 'JPEG', quality=93)
    tex = dict(tex); tex['base'] = (buf.getvalue(), 'image/jpeg')
    print('STARLIGHT_LIA_HEM', int(to_fab.sum()), 'texels to fabric,', int(to_skin.sum()), 'to skin')
    return tex

EYE_R = 1.3      # eye-space panel half size (eye units)
EYE_S = 512      # texels per eye panel

def eye_coords(Nn, eyes):
    """3.30: signed eye coordinates (u right toward her left, v up) of every vertex in the nearer eye's
    ellipse, plus which eye. Vertices away from the eyes get a sentinel far outside (u = 3)."""
    best = np.full(len(Nn), 1e9); U = np.full(len(Nn), 3.0); V = np.full(len(Nn), 3.0)
    side = (Nn[:, 0] > float(np.mean(eyes[:, 0]))).astype(np.float32)
    order = np.argsort(eyes[:, 0])           # side 0 = eye at smaller x (her right), side 1 = her left
    for sd, k in enumerate(order):
        ex, ey, ez, rx, ry = eyes[k][:5]; ry_low = eyes[k][8] if len(eyes[k]) > 8 else ry
        u = (Nn[:, 0]-ex)/rx; dy = Nn[:, 1]-ey; v = np.where(dy > 0, dy/ry, dy/ry_low)
        r2 = u*u+v*v; ok = (Nn[:, 2] > ez-0.03) & (r2 < 2.25) & (r2 < best)
        best[ok] = r2[ok]; U[ok] = u[ok]; V[ok] = v[ok]; side[ok] = sd
    return U, V, side, best < 2.25

def bake_eyes(source, eyes, out_png):
    """3.30: the painted eyes become movable. Each eye is re-rendered from the full model into its own
    eye-space panel; the iris is cut out (and completed under the lids from its own radial pattern) so
    it can slide behind the eyelids, and the white of the eye is filled in where the iris was."""
    from PIL import Image
    from scipy.ndimage import distance_transform_edt, gaussian_filter, binary_fill_holes, binary_opening
    SP, _, SUV, SI, Stex = load_source(source)
    atlas = np.asarray(Image.open(io.BytesIO(Stex['base'][0])).convert('RGB')).astype(np.float32)/255.0
    ah, aw = atlas.shape[:2]
    lo, hi = SP.min(0), SP.max(0); Hh = hi[1]-lo[1]
    Nn = np.c_[(SP[:, 0]-(lo[0]+hi[0])/2)/Hh, (SP[:, 1]-lo[1])/Hh, (SP[:, 2]-(lo[2]+hi[2])/2)/Hh]
    def bilin(uv):
        x = uv[:, 0]*aw-0.5; y = uv[:, 1]*ah-0.5
        x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = (x-x0)[:, None]; fy = (y-y0)[:, None]
        def g(yy, xx): return atlas[np.clip(yy, 0, ah-1), np.clip(xx, 0, aw-1)]
        return (g(y0, x0)*(1-fx)+g(y0, x0+1)*fx)*(1-fy)+(g(y0+1, x0)*(1-fx)+g(y0+1, x0+1)*fx)*fy
    S = EYE_S; R = EYE_R
    out = np.zeros((2*S, 2*S, 4), np.float32)
    report = []
    for sd, k in enumerate(np.argsort(eyes[:, 0])):
        ex, ey, ez, rx, ry = eyes[k][:5]; ry_low = eyes[k][8] if len(eyes[k]) > 8 else ry
        u = (Nn[:, 0]-ex)/rx; dy = Nn[:, 1]-ey; v = np.where(dy > 0, dy/ry, dy/ry_low)
        tri = np.nonzero((Nn[SI, 2].min(1) > ez-0.03) & ((u[SI]**2+v[SI]**2).min(1) < 2.6))[0]
        img = np.zeros((S, S, 3), np.float32); zb = np.full((S, S), -1e9); filled = np.zeros((S, S), bool)
        for t in tri:
            a, b, c = SI[t]
            pu = (np.array([u[a], u[b], u[c]])+R)/(2*R)*S; pv = (R-np.array([v[a], v[b], v[c]]))/(2*R)*S
            x0 = int(max(0, np.floor(pu.min()))); x1 = int(min(S-1, np.ceil(pu.max()))); y0 = int(max(0, np.floor(pv.min()))); y1 = int(min(S-1, np.ceil(pv.max())))
            if x1 < x0 or y1 < y0: continue
            xs, ys = np.meshgrid(np.arange(x0, x1+1)+0.5, np.arange(y0, y1+1)+0.5)
            d = (pu[1]-pu[0])*(pv[2]-pv[0])-(pu[2]-pu[0])*(pv[1]-pv[0])
            if abs(d) < 1e-12: continue
            l1 = ((xs-pu[0])*(pv[2]-pv[0])-(pu[2]-pu[0])*(ys-pv[0]))/d
            l2 = ((pu[1]-pu[0])*(ys-pv[0])-(xs-pu[0])*(pv[1]-pv[0]))/d
            l0 = 1-l1-l2; m = (l0 >= -1e-3) & (l1 >= -1e-3) & (l2 >= -1e-3)
            if not m.any(): continue
            zz = l0*Nn[a, 2]+l1*Nn[b, 2]+l2*Nn[c, 2]
            yy = (ys[m]-0.5).astype(int); xx = (xs[m]-0.5).astype(int); up = zz[m] > zb[yy, xx]
            if not up.any(): continue
            yy = yy[up]; xx = xx[up]; L = np.c_[l0[m][up], l1[m][up], l2[m][up]]
            img[yy, xx] = bilin(L[:, 0:1]*SUV[a]+L[:, 1:2]*SUV[b]+L[:, 2:3]*SUV[c]); zb[yy, xx] = zz[m][up]; filled[yy, xx] = True
        _, (iy, ix) = distance_transform_edt(~filled, return_indices=True); img = img[iy, ix]
        mx = img.max(2); mn = img.min(2); sat = (mx-mn)/(mx+1e-6)
        dd = mx-mn+1e-6
        hue = np.where(mx == img[..., 0], ((img[..., 1]-img[..., 2])/dd) % 6, np.where(mx == img[..., 1], (img[..., 2]-img[..., 0])/dd+2, (img[..., 0]-img[..., 1])/dd+4))/6
        yy, xx = np.mgrid[0:S, 0:S]; eu = (xx+0.5)/S*2*R-R; evv = R-(yy+0.5)/S*2*R
        central = (np.abs(eu) < 0.9) & (evv < 0.5) & (evv > -1.0)
        sclera = central & (mx > 0.75) & (sat < 0.2)
        sclera = binary_opening(sclera, iterations=1)
        iris_c = central & (hue > 0.015) & (hue < 0.13) & (sat > 0.5) & (mx > 0.35)
        if sclera.sum() < 200 or iris_c.sum() < 200:
            print('STARLIGHT_LIA_EYE_BAKE skipped eye', sd); return False
        # iris: find the pupil row (widest non-white run around the iris centroid) and its left/right
        # edges against the white; the painted iris is a circle of that width
        cy0, cx0 = np.argwhere(iris_c).mean(0); cx0 = int(round(cx0)); cy0 = int(round(cy0))
        best = (0, cy0, cx0, cx0)
        for y in range(max(0, cy0-60), min(S, cy0+60)):
            if sclera[y, cx0]: continue
            l = cx0
            while l > 0 and not sclera[y, l-1]: l -= 1
            r_ = cx0
            while r_ < S-1 and not sclera[y, r_+1]: r_ += 1
            touches = l > 0 and r_ < S-1 and sclera[y, l-1] and sclera[y, r_+1]
            if touches and (r_-l) > best[0]: best = (r_-l, y, l, r_)
        width, cy, lx, rx_ = best
        if width < 20:
            print('STARLIGHT_LIA_EYE_BAKE skipped eye', sd, '(iris edges not found)'); return False
        cx = (lx+rx_)/2.0; r_out = width/2.0+1.0
        # eye opening: white extent; lids fitted across the iris from the columns where white shows
        cols = np.nonzero(sclera.any(0))[0]; xl, xr = int(cols.min()), int(cols.max())
        top = np.full(S, np.nan); bot = np.full(S, np.nan)
        for x in range(xl, xr+1):
            if abs(x-cx) < r_out+2: continue
            ys_ = np.nonzero(sclera[:, x])[0]
            if len(ys_): top[x] = ys_.min(); bot[x] = ys_.max()
        xsamp = np.arange(S).astype(float)
        def fitcurve(arr):
            ok = ~np.isnan(arr)
            return np.polyval(np.polyfit(xsamp[ok], arr[ok], 2), xsamp)
        topc = fitcurve(top); botc = fitcurve(bot)
        # never let the fitted lid cut into white that is really there
        for x in range(xl, xr+1):
            ys_ = np.nonzero(sclera[:, x])[0]
            if len(ys_): topc[x] = min(topc[x], ys_.min()); botc[x] = max(botc[x], ys_.max())
        M = (yy >= topc[None, :]-0.5) & (yy <= botc[None, :]+0.5) & (xx >= xl) & (xx <= xr)
        M = binary_fill_holes(M | sclera)
        Ms = gaussian_filter(M.astype(np.float32), 1.0)
        rr = np.sqrt((xx-cx)**2+(yy-cy)**2)
        # irisless base: white of the eye (row-wise colour of the visible white) where the iris was
        base = img.copy()
        row_col = np.zeros((S, 3), np.float32); have = np.zeros(S, bool)
        for y in range(S):
            sx = np.nonzero(sclera[y])[0]
            if len(sx) > 3: row_col[y] = np.median(img[y, sx], 0); have[y] = True
        idx = np.arange(S)
        for c in range(3): row_col[:, c] = np.interp(idx, idx[have], row_col[have, c])
        # the white replaces the iris out to a little past its painted outline, blending softly
        fw = np.clip((r_out+5.0-rr)/2.5, 0, 1)*M
        base = base*(1-fw[..., None])+row_col[yy]*fw[..., None]
        # iris layer: the painted iris where it shows, completed by its own radial pattern under the lids
        vis = (rr < r_out+0.5) & M & (Ms > 0.75)
        nb = int(r_out)+3; bins = np.clip(rr.astype(int), 0, nb-1)
        prof = np.zeros((nb, 3), np.float32); last = np.array([0.05, 0.03, 0.02], np.float32)
        for b in range(nb):
            mm = vis & (bins == b)
            if mm.sum() > 3: last = np.median(img[mm], 0)
            prof[b] = last
        iris = np.where(vis[..., None], img, prof[bins])
        ia = np.clip(r_out+0.5-rr, 0, 1).astype(np.float32)
        _, (jy, jx) = distance_transform_edt(ia <= 0.0, return_indices=True); iris = iris[jy, jx]
        comp = base*(1-ia[..., None])+iris*ia[..., None]
        err = float(np.abs(comp-img)[M & (Ms > 0.9)].mean())
        X0 = sd*S
        out[0:S, X0:X0+S, :3] = base; out[0:S, X0:X0+S, 3] = Ms
        out[S:2*S, X0:X0+S, :3] = iris; out[S:2*S, X0:X0+S, 3] = ia
        report.append({'eye': sd, 'iris_center': (round(cx/S*2*R-R, 3), round(R-cy/S*2*R, 3)), 'iris_r': round(r_out/S*2*R, 3),
                       'open_x': (round(xl/S*2*R-R, 3), round(xr/S*2*R-R, 3)), 'rest_error': round(err, 4)})
    Image.fromarray(np.clip(out*255+0.5, 0, 255).astype(np.uint8), 'RGBA').save(out_png)
    print('STARLIGHT_LIA_EYE_BAKE', out_png, report)
    return True

def repair_uvs(P, N, UV, I, tex, source, eyes=None):
    # 3.22: mesh decimation leaves some triangles whose UVs straddle two islands of the atlas, so they
    # show a patch of the wrong texture (dark hair in the armpits and on the neck when the pose opens
    # them up). Each triangle is checked against the full-resolution model at the same spot; the
    # ones that disagree get their own corners with UVs taken from the full-resolution surface.
    from PIL import Image
    S_P, _, S_UV, S_I, S_tex = load_source(source)
    def img(t): return np.asarray(Image.open(io.BytesIO(t['base'][0])).convert('RGB')).astype(np.float32)/255.0
    def samp(im, uv):
        h, w = im.shape[:2]; return im[np.clip((uv[..., 1]*h).astype(int), 0, h-1), np.clip((uv[..., 0]*w).astype(int), 0, w-1)]
    def norm(X, ref):
        lo, hi = ref.min(0), ref.max(0); return (X-lo)/(hi[1]-lo[1])
    simg = img(S_tex); dimg = img(tex)
    s_uv = S_UV[S_I].mean(1); s_col = samp(simg, s_uv)
    tree = cKDTree(norm(S_P[S_I].mean(1), S_P)); DP = norm(P, P)
    # Samples reach close to the corners and edges too: a sliver of gutter along one edge is enough
    # to draw a pale frayed line (waistband, pockets, neckline).
    bary = np.array([[1/3, 1/3, 1/3], [0.6, 0.2, 0.2], [0.2, 0.6, 0.2], [0.2, 0.2, 0.6],
                     [0.82, 0.09, 0.09], [0.09, 0.82, 0.09], [0.09, 0.09, 0.82],
                     [0.46, 0.46, 0.08], [0.46, 0.08, 0.46], [0.08, 0.46, 0.46]])
    def check(Itri, UVtri):
        pts = np.einsum('sk,tkc->tsc', bary, DP[Itri]).reshape(-1, 3)
        _, nn = tree.query(pts, k=3)
        ref = s_col[nn].mean(1).reshape(len(Itri), len(bary), 3)
        own = samp(dimg, np.einsum('sk,tkc->tsc', bary, UVtri))
        return (np.linalg.norm(own-ref, axis=2) > 0.22).sum(1) >= 2
    flag = check(I, UV[I])
    if eyes is not None:
        # The painted eyes are fine detail that both meshes place slightly differently: leave them alone.
        lo, hi = P.min(0), P.max(0); Hh = hi[1]-lo[1]; c = P[I].mean(1)
        Nn = np.c_[(c[:, 0]-(lo[0]+hi[0])/2)/Hh, (c[:, 1]-lo[1])/Hh, (c[:, 2]-(lo[2]+hi[2])/2)/Hh]
        for row in eyes:
            r2 = ((Nn[:, 0]-row[0])/row[3])**2+((Nn[:, 1]-row[1])/row[4])**2
            flag &= ~((r2 < 4.0) & (Nn[:, 2] > row[2]-0.04))
    bad = np.nonzero(flag)[0]
    if len(bad) == 0:
        print('STARLIGHT_LIA_UV_REPAIR 0 triangles'); return P, N, UV, I
    # New corners: UV of the nearest full-resolution triangle to each corner (pulled 30% inside).
    corners = P[I[bad]]; cen = corners.mean(1, keepdims=True); inner = corners*0.7+cen*0.3
    _, cn = tree.query(norm(inner.reshape(-1, 3), P), k=1)
    new_uv = s_uv[cn].reshape(-1, 3, 2)
    still = check(I[bad], new_uv)
    # Where the corners still land in different islands, paint the triangle with the texel at its centre.
    _, mn = tree.query(norm(cen[:, 0], P), k=1)
    new_uv[still] = s_uv[mn[still]][:, None, :]
    base = len(P); k = len(bad)
    P = np.concatenate([P, corners.reshape(-1, 3)]); N = np.concatenate([N, N[I[bad]].reshape(-1, 3)])
    UV = np.concatenate([UV, new_uv.reshape(-1, 2)])
    I = I.copy(); I[bad] = base+np.arange(3*k).reshape(k, 3)
    print('STARLIGHT_LIA_UV_REPAIR', k, 'triangles re-mapped,', int(still.sum()), 'painted flat')
    return P, N, UV, I

def hair_weights(H, jp, names, nj, eyes=None):
    # 3.22: hair hangs from the head but rests on the neck and shoulders. Between shoulder height and
    # ear height it blends head -> neck -> upper spine, and where it lies on a shoulder part of it rides
    # with that clavicle. A rigid head-only lock used to swing through the neck and armpits.
    y0 = jp['R_Upperarm'][1]-0.02
    y1 = float(np.mean(eyes[:, 1]))-0.01 if eyes is not None else jp['Head'][1]+0.09
    a = np.clip((H[:, 1]-y0)/(y1-y0), 0.0, 1.0); a = a*a*(3-2*a)
    W = np.zeros((len(H), nj))
    W[:, names.index('Head')] = a*a
    W[:, names.index('NeckTwist02')] = 2*a*(1-a)
    low = (1-a)**2
    nx = jp['NeckTwist01'][0]
    side = np.clip((np.abs(H[:, 0]-nx)-0.04)/0.05, 0.0, 1.0)*0.5
    W[:, names.index('Spine02')] = low*(1-side)
    for sd, sign in (('R', -1), ('L', 1)):
        on = np.sign(H[:, 0]-nx) == sign
        W[on, names.index(sd+'_Clavicle')] = (low*side)[on]
    return W

FACE_CLIPS = ('idle', 'idle2', 'calm', 'nails', 'glance', 'clap', 'cheer', 'wave', 'twirl', 'pose', 'look', 'hair')
# 3.26: expressions per clip: (smile, brows up, mouth open) at the peak of the gesture.
FACE_PEAK = {'clap': (1.0, 0.5, 0.6), 'cheer': (1.0, 0.9, 1.0), 'wave': (0.95, 0.6, 0.35), 'twirl': (1.0, 0.5, 0.7),
             'pose': (0.8, 0.25, 0.0), 'look': (0.45, 0.85, 0.15), 'hair': (0.75, 0.35, 0.1),
             'nails': (0.7, 0.3, 0.0), 'glance': (0.6, 0.55, 0.0)}

def shade_nostrils(tex, P, UV, I, z, lo, hi):
    """3.26: the generator painted the inside of the nostrils blood red; seen from below (chin up)
    it read as drips. Those texels become a soft skin shadow."""
    from PIL import Image, ImageDraw
    im = Image.open(io.BytesIO(tex['base'][0])).convert('RGB'); a = np.asarray(im).astype(np.float32)/255.0
    h, w = a.shape[:2]
    Hh = hi[1]-lo[1]; c = P[I].mean(1)
    Nn = np.c_[(c[:, 0]-(lo[0]+hi[0])/2)/Hh, (c[:, 1]-lo[1])/Hh, (c[:, 2]-(lo[2]+hi[2])/2)/Hh]
    eyes = z['eyes']; ex = float(eyes[:, 0].mean()); ey = float(eyes[:, 1].mean()); ez = float(eyes[:, 2].mean())
    sel = np.nonzero((np.abs(Nn[:, 0]-ex) < 0.022) & (Nn[:, 1] > ey-0.048) & (Nn[:, 1] < ey-0.018) & (Nn[:, 2] > ez-0.005))[0]
    mask = Image.new('L', (w, h), 0); dr = ImageDraw.Draw(mask)
    for t in sel:
        dr.polygon([(float(UV[v, 0]*w), float(UV[v, 1]*h)) for v in I[t]], fill=255)
    m = np.asarray(mask) > 0
    mx = a.max(2); red = m & ((a[..., 0]-a[..., 1]) > 0.28) & (mx < 0.75)
    skin = np.array([0.886, 0.62, 0.5])
    shadow = skin*0.74
    # keep the texel's own darkness, take the colour of shaded skin
    lum = a[red]@np.array([0.3, 0.59, 0.11])
    a[red] = shadow*np.clip(lum/0.35, 0.55, 1.05)[:, None]
    out = io.BytesIO(); Image.fromarray(np.clip(a*255, 0, 255).astype(np.uint8)).save(out, 'JPEG', quality=92)
    tex = dict(tex); tex['base'] = (out.getvalue(), 'image/jpeg')
    print('STARLIGHT_LIA_NOSTRILS', int(red.sum()), 'texels shaded')
    return tex

FINGERS = ('Index', 'Middle', 'Ring', 'Pinky')
NAILS_CURL = (62.0, 3.0, 38.0, 4.0, 18.0, 16.0)   # nails: knuckle, +per finger, middle joint, +per finger, thumb in, thumb bend

def qmul_xyzw(a, b):
    x1, y1, z1, w1 = a; x2, y2, z2, w2 = b
    return np.array([w1*x2+x1*w2+y1*z2-z1*y2, w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2, w1*w2-x1*x2-y1*y2-z1*z2])

def finger_curl(clip, t, dur, side, i, period=4.0):
    """3.31: curl of finger i (0 index .. 3 pinky) at the knuckle and the middle joint, in degrees, and
    for i == -1 the thumb (adduction toward the index, flexion toward the palm). Relaxed hands are softly
    curled (more toward the pinky) and breathe a little; open gestures open them; when she checks her
    nails the right hand curls in and the thumb rests against the index finger."""
    ph = 2*np.pi*t/period+0.7*max(i, 0)                  # a slow breath; the period fits the loop length
    if i < 0: m, p = 5.0+1.0*np.sin(ph), 7.0+1.5*np.sin(ph+0.5)
    else: m, p = 9.0+4.0*i+2.0*np.sin(ph), 15.0+5.0*i+2.0*np.sin(ph+0.5)
    def env(t0, t1, t2, t3):
        a = np.clip((t-t0)/max(t1-t0, 1e-6), 0, 1); b = np.clip((t3-t)/max(t3-t2, 1e-6), 0, 1); a = a*a*(3-2*a); b = b*b*(3-2*b)
        return np.minimum(a, b)
    if clip == 'nails' and side == 'R':
        e = env(0.3, 0.9, 2.85, 3.4)
        c = NAILS_CURL
        tm, tp = (c[4], c[5]) if i < 0 else (c[0]+c[1]*i, c[2]+c[3]*i)
        m = m+(tm-m)*e; p = p+(tp-p)*e
    elif clip in ('wave', 'cheer', 'clap', 'twirl') and not (clip == 'wave' and side == 'L'):
        e = env(0.0, 0.35, dur-0.5, dur)
        tm, tp = (0.0, 0.0) if i < 0 else (3.0, 5.0)
        m = m+(tm-m)*e; p = p+(tp-p)*e
    return m, p

def add_finger_rig(z, acc, Q, I):
    """3.31: finger bones. The four fingers of each hand are found on the mesh (they separate into four
    pieces past the webbing), each gets a knuckle bone and a middle-joint bone, skinned with soft ramps;
    the thumb stays with the hand. Every clip gets finger curl curves (finger_curl)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    names = [str(x) for x in z['joints']]
    key = np.round(Q*2e4).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel(); nw = wid.max()+1
    new_names = []; new_par = []; new_T = []; new_ibm = []; axes = []; added = []
    for side in ('R', 'L'):
        hb = names.index(side+'_Hand')
        Wb = np.linalg.inv(z['ibm'][hb]).astype(float); wrist = Wb[:3, 3]; Rb = Wb[:3, :3]/np.linalg.norm(Wb[:3, :3], axis=0)
        share = acc[:, hb]/np.maximum(acc.sum(1), 1e-9); hv = share > 0.3
        if hv.sum() < 300: print('STARLIGHT_LIA_FINGERS skipped', side); return acc
        c = Q[hv].mean(0); _, _, vt = np.linalg.svd(Q[hv]-c, full_matrices=False)
        f = vt[0]*np.sign(vt[0]@(c-wrist)); n = vt[2]
        P = Q-wrist; s = P@f; d = P@n
        smax = np.percentile(s[hv], 99.7)
        tips = hv & (s > 0.9*smax); midh = hv & (s > 0.45*smax) & (s < 0.6*smax)
        if d[tips].mean()-d[midh].mean() < 0: n = -n; d = -d          # n points to the palm (fingers curl that way)
        l = np.cross(f, n); t = P@l
        comps = None
        for scut in np.arange(0.5, 0.85, 0.025)*smax:
            sel = hv & (s > scut); tri = I[sel[I].all(1)]
            if len(tri) == 0: continue
            e = np.r_[wid[tri[:, [0, 1]]], wid[tri[:, [1, 2]]]]
            ncomp, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nw, nw)), directed=False)
            used = np.unique(wid[sel]); labs = lab[used]; cnt = np.bincount(labs)
            big = [b for b in np.argsort(-cnt)[:4] if cnt[b] >= 15]
            if len(big) == 4 and (np.sort(cnt)[::-1][4:5] < 15).all() if len(cnt) > 4 else len(big) == 4:
                comps = [(sel & np.isin(wid, used[labs == b])) for b in big]; break
        if comps is None: print('STARLIGHT_LIA_FINGERS skipped', side, '(fingers not separated)'); return acc
        tmean = [float(t[cm].mean()) for cm in comps]
        order = np.argsort(tmean)
        # the thumb is on the index side; the index is the finger next to it
        thumb_dir = 1.0 if (t[hv & (s < 0.45*smax)].max()+t[hv & (s < 0.45*smax)].min())/2 > np.mean(tmean) else -1.0
        order = order[::-1] if thumb_dir > 0 else order
        fits = []
        for k_ in order:
            cm = comps[k_]; ss = s[cm]
            At = np.c_[np.ones(cm.sum()), ss]
            ct = np.linalg.lstsq(At, t[cm], rcond=None)[0]; cd = np.linalg.lstsq(At, d[cm], rcond=None)[0]
            fits.append((ct, cd, float(np.percentile(ss, 99.5))))
        s_k = scut-0.17*smax                                          # knuckles a little before the webbing
        tcen = lambda k_, sv: fits[k_][0][0]+fits[k_][0][1]*sv
        region = hv & (s > s_k-0.12*smax)
        # thumb (beyond the index finger, before the webbing) stays rigid with the hand
        thumb = region & ((t-tcen(0, s))*thumb_dir > 0.09*smax) & (s < scut)
        region &= ~thumb
        dist = np.stack([np.abs(t-tcen(k_, s)) for k_ in range(4)], 1); fid = np.argmin(dist, 1)
        l_local = Rb.T@l
        for k_ in range(4):
            ct, cd, tip = fits[k_]; s_p = s_k+0.48*(tip-s_k)
            jm = wrist+s_k*f+(ct[0]+ct[1]*s_k)*l+(cd[0]+cd[1]*s_k)*n
            jp = wrist+s_p*f+(ct[0]+ct[1]*s_p)*l+(cd[0]+cd[1]*s_p)*n
            nm1 = side+'_'+FINGERS[k_]+'1'; nm2 = side+'_'+FINGERS[k_]+'2'
            base_idx = len(names)+len(new_names)
            new_names += [nm1, nm2]; new_par += [hb, base_idx]
            new_T += [(np.linalg.inv(Wb)@np.r_[jm, 1.0])[:3], Rb.T@(jp-jm)]
            for jpos in (jm, jp):
                Wn = np.eye(4); Wn[:3, :3] = Rb; Wn[:3, 3] = jpos; new_ibm.append(np.linalg.inv(Wn))
            phi = np.degrees(np.arctan(ct[1]))-np.degrees(np.arctan(fits[1][0][1]))   # spread of this finger from the middle one
            axes += [(l_local, Rb.T@n, phi), (l_local, None, 0.0)]
            vv = region & (fid == k_)
            a = np.clip((s[vv]-(s_k-0.07*smax))/(0.15*smax), 0, 1); a = a*a*(3-2*a)
            b = np.clip((s[vv]-(s_p-0.045*smax))/(0.09*smax), 0, 1); b = b*b*(3-2*b)
            added.append((np.nonzero(vv)[0], hb, base_idx, base_idx+1, a, b))
        # the thumb: past the index finger's line, separated from it by the web; it pivots at its base
        e_th = (t-tcen(0, s))*thumb_dir
        cand = hv & (e_th > 0.065*smax) & ~region
        tri = I[cand[I].all(1)]
        thumb_set = np.zeros(len(Q), bool)
        if len(tri):
            ee = np.r_[wid[tri[:, [0, 1]]], wid[tri[:, [1, 2]]]]
            _, lab = connected_components(coo_matrix((np.ones(len(ee)), (ee[:, 0], ee[:, 1])), shape=(nw, nw)), directed=False)
            used = np.unique(wid[cand]); labs = lab[used]
            best = None
            for b_ in np.unique(labs):
                mem = cand & np.isin(wid, used[labs == b_])
                if mem.sum() >= 30 and (best is None or e_th[mem].mean() > e_th[best].mean()): best = mem
            if best is not None: thumb_set = best
        th_w = None
        if thumb_set.sum() >= 30:
            base = thumb_set & (s < 0.17*smax)
            piv = Q[base].mean(0) if base.sum() >= 5 else Q[thumb_set][np.argsort(s[thumb_set])[:10]].mean(0)
            wv = np.clip((e_th[thumb_set]-0.065*smax)/(0.09*smax), 0, 1)*np.clip((s[thumb_set]+0.02*smax)/(0.2*smax), 0, 1)
            wv = wv*wv*(3-2*wv)
            nm = side+'_Thumb1'; base_idx = len(names)+len(new_names)
            new_names.append(nm); new_par.append(hb); new_T.append((np.linalg.inv(Wb)@np.r_[piv, 1.0])[:3])
            Wn = np.eye(4); Wn[:3, :3] = Rb; Wn[:3, 3] = piv; new_ibm.append(np.linalg.inv(Wn))
            axes.append((Rb.T@n, Rb.T@l, thumb_dir))
            added.append((np.nonzero(thumb_set)[0], hb, base_idx, base_idx, wv, np.zeros_like(wv)))
        print('STARLIGHT_LIA_THUMB', side, 'verts', int(thumb_set.sum()))
        print('STARLIGHT_LIA_SPREAD', side, [round(float(a_[2]), 1) for a_ in axes if len(a_) == 3 and a_[1] is not None and a_[0] is l_local and isinstance(a_[2], float) and a_[2] == a_[2]][-4:])
        print('STARLIGHT_LIA_FINGERS', side, 'fingers t', [round(tmean[k_], 4) for k_ in order], 'thumb verts', int(thumb.sum()),
              'finger verts', int(region.sum()), 'knuckle s', round(s_k, 4), 'tip s', round(smax, 4))
    nj0 = acc.shape[1]; acc = np.concatenate([acc, np.zeros((len(acc), len(new_names)))], 1)
    for idx_v, hb, b1, b2, a, b in added:
        h = acc[idx_v, hb].copy()
        acc[idx_v, hb] = h*(1-a)
        if b1 == b2: acc[idx_v, b1] += h*a
        else: acc[idx_v, b1] += h*a*(1-b); acc[idx_v, b2] += h*a*b
    z['joints'] = np.array(names+new_names); z['parents'] = np.r_[z['parents'], new_par]
    z['bindT'] = np.r_[z['bindT'], np.array(new_T)]; z['bindR'] = np.r_[z['bindR'], np.tile([0.0, 0.0, 0.0, 1.0], (len(new_names), 1))]
    z['ibm'] = np.r_[z['ibm'], np.array(new_ibm, dtype=z['ibm'].dtype)]
    def axq(ax, deg):
        ax = ax/np.linalg.norm(ax); h_ = np.radians(deg)/2; return np.r_[ax*np.sin(h_), np.cos(h_)]
    for clip in FACE_CLIPS:
        Rc = z[clip+'_R']; Tc = z[clip+'_T']; nf = len(Rc); tt = np.arange(nf)/30.0; dur = tt[-1] if nf > 1 else 1.0
        addR = np.zeros((nf, len(new_names), 4)); addT = np.tile(np.array(new_T)[None], (nf, 1, 1))
        loop = nf/30.0; period = loop/max(1, round(loop/4.0))
        for k_, nm in enumerate(new_names):
            side = nm[0]; joint = nm[-1]
            if nm[2:-1] == 'Thumb':
                n_l, l_l, tdir = axes[k_]
                for fr in range(nf):
                    ad, fx = finger_curl(clip, tt[fr], dur, side, -1, period)
                    addR[fr, k_] = qmul_xyzw(axq(n_l, ad*tdir), axq(l_l, fx))
                continue
            fi = FINGERS.index(nm[2:-1]); l_l, n_l, phi = axes[k_]
            for fr in range(nf):
                cm, cp = finger_curl(clip, tt[fr], dur, side, fi, period)
                if joint == '1':
                    # the more she curls, the closer the fingers come together (no claw)
                    k_add = float(np.clip((cm-9.0)/45.0, 0.0, 1.0))*0.85+0.15
                    addR[fr, k_] = qmul_xyzw(axq(n_l, phi*k_add), axq(l_l, cm))
                else:
                    addR[fr, k_] = axq(l_l, cp)
        z[clip+'_R'] = np.concatenate([Rc, addR], 1); z[clip+'_T'] = np.concatenate([Tc, addT], 1)
    return acc

def add_face_rig(z, acc, P, Q, C, lo, hi, S):
    """3.26: six face bones under the Head (mouth corners, brows, jaw) found from the painted face,
    skinned with soft falloffs, and expression curves written into every clip."""
    if C is None or 'eyes' not in z: return acc
    names = [str(x) for x in z['joints']]; head = names.index('Head')
    Hh = hi[1]-lo[1]; Nn = np.c_[(P[:, 0]-(lo[0]+hi[0])/2)/Hh, (P[:, 1]-lo[1])/Hh, (P[:, 2]-(lo[2]+hi[2])/2)/Hh]
    eyes = z['eyes']; ex = float(eyes[:, 0].mean()); ey = float(eyes[:, 1].mean()); ez = float(eyes[:, 2].mean())
    mx = C.max(1); sat = (mx-C.min(1))/(mx+1e-9); front = Nn[:, 2] > ez-0.02
    lips = front & (np.abs(Nn[:, 0]-ex) < 0.034) & (Nn[:, 1] > ey-0.075) & (Nn[:, 1] < ey-0.042) & ((C[:, 0]-C[:, 1]) > 0.33) & (sat > 0.35)
    if lips.sum() < 50: print('STARLIGHT_LIA_FACE skipped (lips not found)'); return acc
    L = Nn[lips]; xl, xr = np.percentile(L[:, 0], [2, 98]); my = float(np.median(L[:, 1]))
    def edge_y(x0): m = np.abs(L[:, 0]-x0) < 0.004; return float(np.median(L[m, 1])) if m.sum() > 3 else my
    def surf(x0, y0):
        m = front & (np.abs(Nn[:, 0]-x0) < 0.004) & (np.abs(Nn[:, 1]-y0) < 0.004)
        return float(Nn[m, 2].max()) if m.any() else ez+0.01
    marks = {'Mouth_R': (xl, edge_y(xl)), 'Mouth_L': (xr, edge_y(xr)), 'Jaw': ((xl+xr)/2, my-0.004)}
    brow = front & (Nn[:, 1] > ey+0.012) & (Nn[:, 1] < ey+0.045) & (mx < 0.45)
    for nm, row in (('Brow_R', eyes[int(np.argmin(eyes[:, 0]))]), ('Brow_L', eyes[int(np.argmax(eyes[:, 0]))])):
        b = brow & (np.abs(Nn[:, 0]-row[0]) < 0.026)
        bc = Nn[b].mean(0) if b.sum() > 20 else np.array([row[0], row[1]+0.025, row[2]])
        marks[nm] = (float(bc[0]), float(bc[1]))
    sH = S[:, 1].max()-S[:, 1].min(); sc = (S.min(0)+S.max(0))/2; off = np.array([sc[0], S[:, 1].min(), sc[2]])
    def toQ(n): return np.asarray(n)*sH+off
    Wh = np.linalg.inv(z['ibm'][head]).astype(float); Rh = Wh[:3, :3]/np.linalg.norm(Wh[:3, :3], axis=0)
    nj0 = len(names); new = ['Mouth_R', 'Mouth_L', 'Brow_R', 'Brow_L', 'Jaw']
    wcols = np.zeros((len(P), len(new)))
    for k, nm in enumerate(new):
        x0, y0 = marks[nm]
        dx = Nn[:, 0]-x0; dy = Nn[:, 1]-y0
        if nm.startswith('Mouth'):
            w = np.exp(-(dx*dx+dy*dy)/(2*0.0095**2))
        elif nm.startswith('Brow'):
            w = np.exp(-(dx*dx/(2*0.017**2)+dy*dy/(2*0.009**2)))
            w *= np.clip((Nn[:, 1]-(y0-0.012))/0.008, 0, 1)        # never pull the eyelids
        else:
            below = np.clip((y0+0.002-Nn[:, 1])/0.012, 0, 1); chin = np.clip((Nn[:, 1]-(y0-0.05))/0.015, 0, 1)
            w = below*chin*np.exp(-dx*dx/(2*0.022**2))
        w[~front | (w < 0.04)] = 0.0
        wcols[:, k] = w*0.95
    tot = np.clip(wcols.sum(1), 0, 0.95); scale = np.where(wcols.sum(1) > 0, tot/np.maximum(wcols.sum(1), 1e-9), 0)
    wcols *= scale[:, None]
    # only where the head owns the skin (face), never on the hair or the neck
    own = acc[:, head]/np.maximum(acc.sum(1), 1e-9); wcols *= (own > 0.9)[:, None]
    acc = np.concatenate([acc*(1-wcols.sum(1))[:, None], wcols*acc.sum(1)[:, None]], 1)
    # skeleton: bones under the Head, oriented like it
    bT = []; ibms = []
    for nm in new:
        x0, y0 = marks[nm]; pq = toQ([x0, y0, surf(x0, y0)-0.004])
        t = (np.linalg.inv(Wh)@np.r_[pq, 1.0])[:3]; bT.append(t)
        Wb = Wh.copy(); Wb[:3, 3] = pq; ibms.append(np.linalg.inv(Wb))
    z['joints'] = np.array(names+new); z['parents'] = np.r_[z['parents'], [head]*len(new)]
    z['bindT'] = np.r_[z['bindT'], np.array(bT)]; z['bindR'] = np.r_[z['bindR'], np.tile([0.0, 0.0, 0.0, 1.0], (len(new), 1))]
    z['ibm'] = np.r_[z['ibm'], np.array(ibms, dtype=z['ibm'].dtype)]
    # expression offsets (world, model height 1), turned into head space
    unit = {'Mouth_R': np.array([-0.0012, 0.0034, -0.0010]), 'Mouth_L': np.array([0.0012, 0.0034, -0.0010]),
            'Brow_R': np.array([0.0, 0.0030, 0.0003]), 'Brow_L': np.array([0.0, 0.0030, 0.0003]), 'Jaw': np.array([0.0, -0.0026, -0.0004])}
    for clip in FACE_CLIPS:
        Rc = z[clip+'_R']; Tc = z[clip+'_T']; n = len(Rc); t = np.arange(n)/30.0; dur = t[-1] if n > 1 else 1.0
        if clip in ('idle', 'idle2', 'calm'):
            ph = 2*np.pi*t/max(dur, 1e-6)
            smile = 0.38+0.10*np.sin(ph); brow = 0.10*np.clip(np.sin(2*ph+1.0), 0, 1)**4; jaw = 0.0*t
        else:
            ps, pb, pj = FACE_PEAK[clip]
            e = np.clip(t/0.35, 0, 1)*np.clip((dur-t)/0.5, 0, 1); e = e*e*(3-2*e)
            smile = 0.38+(ps-0.38)*e; brow = pb*e; jaw = pj*e
        amt = {'Mouth_R': smile, 'Mouth_L': smile, 'Brow_R': brow, 'Brow_L': brow, 'Jaw': jaw}
        addR = np.tile([0.0, 0.0, 0.0, 1.0], (n, len(new), 1))
        addT = np.stack([bT[k][None, :]+amt[nm][:, None]*(Rh.T@unit[nm])[None, :] for k, nm in enumerate(new)], 1)
        z[clip+'_R'] = np.concatenate([Rc, addR], 1); z[clip+'_T'] = np.concatenate([Tc, addT], 1)
    print('STARLIGHT_LIA_FACE bones', new, 'skinned verts', int((wcols.sum(1) > 0).sum()),
          'marks', {k: (round(v[0], 4), round(v[1], 4)) for k, v in marks.items()})
    return acc

def main(src, rig, out, source=None):
    P, N, UV, I, tex = load(src)
    if source and 'base' in tex:
        zz = np.load(rig)
        if 'eyes' in zz.files: bake_eyes(source, zz['eyes'], out.replace('.glb', '_eyes.png'))
        P, N, UV, I = repair_uvs(P, N, UV, I, tex, source, zz['eyes'] if 'eyes' in zz.files else None)
        tex = pad_texture(tex, source)
    # 3.22: triangles wound against their own vertex normals are culled as back faces and leave
    # pin holes (the wall shows through the skin). Turn them to face outwards like their neighbours.
    fn = np.cross(P[I[:, 1]]-P[I[:, 0]], P[I[:, 2]]-P[I[:, 0]])
    inv = (fn*N[I].sum(1)).sum(1) < 0
    I = I.copy(); I[inv] = I[inv][:, [0, 2, 1]]
    print('STARLIGHT_LIA_FLIPPED', int(inv.sum()), 'of', len(I), 'triangles turned outwards')
    z = dict(np.load(rig))
    S = z['src_pos'].astype(float)
    # Map the Hunyuan mesh into Miora's normalized space (height 1, centred, feet at 0).
    lo, hi = P.min(0), P.max(0); slo, shi = S.min(0), S.max(0)
    s = (shi[1]-slo[1])/(hi[1]-lo[1])
    c = (lo+hi)/2; sc = (slo+shi)/2
    Q = (P-np.array([c[0], lo[1], c[2]]))*s+np.array([sc[0], slo[1], sc[2]])
    skin_forced = np.zeros(len(P), bool)
    d, nn = cKDTree(S).query(Q, k=4)
    w = 1.0/(d+1e-5)**2; w /= w.sum(1, keepdims=True)
    J = z['src_joints'].astype(int); Wt = z['src_weights'].astype(float)
    nj = len(z['joints']); acc = np.zeros((len(Q), nj))
    for k in range(4):
        for m in range(4): np.add.at(acc, (np.arange(len(Q)), J[nn[:, k], m]), w[:, k]*Wt[nn[:, k], m])
    # 3.19: mark the pink top so the wardrobe can recolour it (vertex alpha 0 = top).
    top_mask = np.zeros(len(P), bool); hair_mask = np.zeros(len(P), bool); C = None
    if 'base' in tex:
        from PIL import Image
        im = np.asarray(Image.open(io.BytesIO(tex['base'][0])).convert('RGB')).astype(float)/255.0
        hh, ww = im.shape[:2]
        C = im[np.clip((UV[:, 1]*hh).astype(int), 0, hh-1), np.clip((UV[:, 0]*ww).astype(int), 0, ww-1)]
        mx = C.max(1); mn = C.min(1); dd = mx-mn+1e-9
        hue = np.where(mx == C[:, 0], ((C[:, 1]-C[:, 2])/dd) % 6, np.where(mx == C[:, 1], (C[:, 2]-C[:, 0])/dd+2, (C[:, 0]-C[:, 1])/dd+4))/6
        sat = dd/(mx+1e-9)
        yn = (P[:, 1]-lo[1])/(hi[1]-lo[1])
        top_mask = ((hue > 0.90) | (hue < 0.015)) & (sat > 0.25) & (mx > 0.3) & (yn > 0.50) & (yn < 0.80)
        # 3.22: hair is judged per triangle from texels inside it (vertex UVs sit on island borders,
        # where the atlas bleeds), then per vertex from the area of hair around it, then smoothed
        # over the 16 nearest surface points so isolated texels never decide.
        def classify(Cs):
            cmx = Cs.max(-1); cdd = cmx-Cs.min(-1)+1e-9
            ch = np.where(cmx == Cs[..., 0], ((Cs[..., 1]-Cs[..., 2])/cdd) % 6, np.where(cmx == Cs[..., 1], (Cs[..., 2]-Cs[..., 0])/cdd+2, (Cs[..., 0]-Cs[..., 1])/cdd+4))/6
            cs = cdd/(cmx+1e-9)
            return (ch < 0.09) & (cs > 0.55) & (cmx < 0.5), (ch > 0.02) & (ch < 0.12) & (cs < 0.55) & (cmx > 0.6)
        bary = np.array([[1/3, 1/3, 1/3], [0.6, 0.2, 0.2], [0.2, 0.6, 0.2], [0.2, 0.2, 0.6]])
        tuv = np.einsum('sk,tkc->tsc', bary, UV[I])
        Ct = im[np.clip((tuv[..., 1]*hh).astype(int), 0, hh-1), np.clip((tuv[..., 0]*ww).astype(int), 0, ww-1)]
        th, tsk = classify(Ct)
        t_hair = (th.sum(1) >= 3).astype(float); t_skin = (tsk.sum(1) >= 3).astype(float)
        area = np.linalg.norm(np.cross(P[I[:, 1]]-P[I[:, 0]], P[I[:, 2]]-P[I[:, 0]]), axis=1)+1e-12
        hs = np.zeros(len(P)); ss = np.zeros(len(P)); aw = np.zeros(len(P))
        for k in range(3):
            np.add.at(hs, I[:, k], area*t_hair); np.add.at(ss, I[:, k], area*t_skin); np.add.at(aw, I[:, k], area)
        key = np.round(P/(hi[1]-lo[1])*2e4).astype(np.int64)
        _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel()
        for arr in (hs, ss, aw):
            g = np.zeros(wid.max()+1); np.add.at(g, wid, arr); arr[:] = g[wid]
        hs /= np.maximum(aw, 1e-12); ss /= np.maximum(aw, 1e-12)
        _, kn = cKDTree(P).query(P, k=16)
        hair_mask = (hs[kn].mean(1) >= 0.5) & (ss < 0.5) & (yn > 0.6) & ~skin_forced
    # 3.22: hair never follows the arms. Miora bound the hair over the shoulders to the clavicles and
    # upper arms, so raised arms dragged dark strands into the armpits. Hair now hangs from the head,
    # blending into the upper spine where it rests on the shoulders.
    names0 = [str(x) for x in z['joints']]
    jp = {nm: np.linalg.inv(z['ibm'][k])[:3, 3] for k, nm in enumerate(names0)}
    if hair_mask.any():
        HW = hair_weights(Q[hair_mask], jp, names0, acc.shape[1], z['eyes'] if 'eyes' in z else None)
        acc[hair_mask] = HW
    print('STARLIGHT_LIA_HAIR', int(hair_mask.sum()), 'hair verts off the arms')
    # 3.20: the tank top belongs to the torso. Arm bones keep only a little influence on it,
    # the rest goes to the clavicle and upper spine, so raised arms no longer drag the fabric.
    names = [str(x) for x in z['joints']]
    for side in ('L', 'R'):
        arm = [names.index(side+'_'+b) for b in ('Upperarm', 'UpperarmTwist01', 'UpperarmTwist02', 'Forearm', 'ForearmTwist01', 'ForearmTwist02', 'Hand') if side+'_'+b in names]
        cl = names.index(side+'_Clavicle'); sp = names.index('Spine02')
        moved = acc[top_mask][:, arm].sum(1)*0.8
        sub = acc[top_mask]; sub[:, arm] *= 0.2; sub[:, cl] += moved*0.6; sub[:, sp] += moved*0.4; acc[top_mask] = sub
    acc = smooth_weights(acc, I, Q, z)
    if hair_mask.any():
        # The shoulder smoothing must not hand arm weight back to the hair.
        acc[hair_mask] = HW
        near = np.zeros(len(P), bool)
        for side in ('L', 'R'):
            near |= np.linalg.norm(Q-jp[side+'_Upperarm'], axis=1) < 0.09
        print('STARLIGHT_LIA_HAIR_SHOULDER', int((hair_mask & near).sum()), 'hair verts by the shoulders pinned to the head/spine')
    acc = add_face_rig(z, acc, P, Q, C, lo, hi, S)
    acc = add_finger_rig(z, acc, Q, I)
    if 'base' in tex and 'eyes' in z: tex = shade_nostrils(tex, P, UV, I, z, lo, hi)
    top = np.argsort(-acc, axis=1)[:, :4]; tw = np.take_along_axis(acc, top, 1); tw /= tw.sum(1, keepdims=True)
    # 3.22: alpha marks a slightly grown region around the top; the shader then picks the exact
    # fabric texels inside it by colour, so the garment edge follows the texture, not the triangles.
    _, kt = cKDTree(P).query(P, k=12)
    top_region = top_mask[kt].any(1)
    if 'base' in tex and top_region.any(): tex = smooth_hem(tex, UV, I, np.nonzero(top_region[I].any(1))[0])
    colors = np.full((len(P), 4), 255, np.uint8); colors[top_region, 3] = 0
    uv2 = np.zeros((len(P), 2), np.float32)
    # 3.30: UV2 = signed eye coordinates (u, v + 8 * eye side); the shader derives the eyelids and the
    # moving irises from them. Normalised like the full model so they line up with the baked eye panels.
    if 'eyes' in z:
        if source:
            SPs = load_source(source)[0]; nlo, nhi = SPs.min(0), SPs.max(0)
        else:
            nlo, nhi = lo, hi
        Hn = nhi[1]-nlo[1]
        Nn = np.c_[(P[:, 0]-(nlo[0]+nhi[0])/2)/Hn, (P[:, 1]-nlo[1])/Hn, (P[:, 2]-(nlo[2]+nhi[2])/2)/Hn]
        eu, ev_, eside, eok = eye_coords(Nn, z['eyes'])
        uv2[:, 0] = np.clip(eu, -3, 3); uv2[:, 1] = np.clip(ev_, -3, 3)+8.0*eside
        print('STARLIGHT_LIA_EYES', int(((eu**2+ev_**2) < 1.0).sum()), 'eye verts')
    print('STARLIGHT_LIA_TOP_MASK', int(top_mask.sum()), 'verts')
    print('STARLIGHT_LIA_TRANSFER verts', len(Q), 'tris', len(I), 'scale', round(s, 4), 'median_dist_mm', round(float(np.median(d[:, 0]))*1000, 2))
    blobs = []; views = []; accessors = []
    def add(data, target=None):
        blobs.append(data); views.append({'buffer': 0, 'byteLength': len(data), **({'target': target} if target else {})}); return len(views)-1
    def addacc(arr, ctype, typ, target=None, minmax=False, normalized=False):
        v = add(np.ascontiguousarray(arr).tobytes(), target)
        a = {'bufferView': v, 'componentType': ctype, 'count': int(arr.shape[0]), 'type': typ}
        if minmax: a['min'] = np.asarray(arr).min(0).tolist() if arr.ndim > 1 else [float(arr.min())]; a['max'] = np.asarray(arr).max(0).tolist() if arr.ndim > 1 else [float(arr.max())]
        accessors.append(a); return len(accessors)-1
    a_pos = addacc(Q.astype(np.float32), 5126, 'VEC3', 34962, True)
    a_nor = addacc(N.astype(np.float32), 5126, 'VEC3', 34962)
    a_uv = addacc(UV.astype(np.float32), 5126, 'VEC2', 34962)
    a_j = addacc(top.astype(np.uint8), 5121, 'VEC4', 34962)
    a_w = addacc(tw.astype(np.float32), 5126, 'VEC4', 34962)
    a_c = addacc(colors, 5121, 'VEC4', 34962)
    a_uv2 = addacc(uv2, 5126, 'VEC2', 34962)
    accessors[a_c]['normalized'] = True
    a_i = addacc(I.reshape(-1).astype(np.uint32), 5125, 'SCALAR', 34963)
    ibm = z['ibm'].transpose(0, 2, 1).reshape(-1, 16).astype(np.float32)
    a_ibm = addacc(ibm, 5126, 'MAT4')
    names = [str(x) for x in z['joints']]; parents = z['parents']
    nodes = [{'name': 'Armature', 'children': []}, {'name': 'lia', 'mesh': 0, 'skin': 0}]
    nodes[0]['children'].append(1)
    jnode = {}
    for k, nm in enumerate(names):
        jnode[k] = len(nodes)
        nodes.append({'name': nm, 'translation': z['bindT'][k].tolist(), 'rotation': z['bindR'][k].tolist()})
    for k in range(len(names)):
        if parents[k] < 0: nodes[0]['children'].append(jnode[k])
        else: nodes[jnode[parents[k]]].setdefault('children', []).append(jnode[k])
    images = []; textures = []; material = {'name': 'lia_mat', 'pbrMetallicRoughness': {'metallicFactor': 0.0, 'roughnessFactor': 0.85}}
    for key, (data, mime) in tex.items():
        images.append({'bufferView': add(data), 'mimeType': mime}); textures.append({'source': len(images)-1, 'sampler': 0})
        if key == 'base': material['pbrMetallicRoughness']['baseColorTexture'] = {'index': len(textures)-1}
        else: material['normalTexture'] = {'index': len(textures)-1}
    anims = []
    for clip in FACE_CLIPS:
        R = z[clip+'_R'].astype(np.float32); T = z[clip+'_T'].astype(np.float32)
        times = (np.arange(len(R))/30.0).astype(np.float32)
        a_t = addacc(times, 5126, 'SCALAR', None, True)
        samplers = []; channels = []
        for k in range(len(names)):
            samplers.append({'input': a_t, 'output': addacc(R[:, k], 5126, 'VEC4'), 'interpolation': 'LINEAR'})
            channels.append({'sampler': len(samplers)-1, 'target': {'node': jnode[k], 'path': 'rotation'}})
            if np.abs(T[:, k]-T[0, k]).max() > 1e-5:
                samplers.append({'input': a_t, 'output': addacc(T[:, k], 5126, 'VEC3'), 'interpolation': 'LINEAR'})
                channels.append({'sampler': len(samplers)-1, 'target': {'node': jnode[k], 'path': 'translation'}})
        anims.append({'name': clip, 'samplers': samplers, 'channels': channels})
    buf = b''
    for k, data in enumerate(blobs):
        buf += b'\0'*((-len(buf)) % 4); views[k]['byteOffset'] = len(buf); buf += data
    buf += b'\0'*((-len(buf)) % 4)
    prim = {'attributes': {'POSITION': a_pos, 'NORMAL': a_nor, 'TEXCOORD_0': a_uv, 'JOINTS_0': a_j, 'WEIGHTS_0': a_w, 'COLOR_0': a_c, 'TEXCOORD_1': a_uv2}, 'indices': a_i, 'material': 0}
    g = {'asset': {'version': '2.0', 'generator': 'starlight-lia-rig'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': nodes,
         'meshes': [{'name': 'lia', 'primitives': [prim]}], 'skins': [{'joints': [jnode[k] for k in range(len(names))], 'inverseBindMatrices': a_ibm, 'skeleton': jnode[int(np.nonzero(parents < 0)[0][0])]}],
         'materials': [material], 'textures': textures, 'images': images, 'samplers': [{'magFilter': 9729, 'minFilter': 9987}],
         'animations': anims, 'accessors': accessors, 'bufferViews': views, 'buffers': [{'byteLength': len(buf)}]}
    js = json.dumps(g, separators=(',', ':')).encode(); js += b' '*((-len(js)) % 4)
    data = struct.pack('<III', 0x46546C67, 2, 28+len(js)+len(buf))+struct.pack('<II', len(js), 0x4E4F534A)+js+struct.pack('<II', len(buf), 0x004E4942)+buf
    open(out, 'wb').write(data)
    print('STARLIGHT_LIA_RIG_PASS', out, round(len(data)/1e6, 1), 'MB clips', [a['name'] for a in anims])

if __name__ == '__main__':
    main(*sys.argv[1:5])
