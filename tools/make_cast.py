# Starlight 3.12: Lia sculpt by Meshy AI (free plan download), painted from its own concept image.
"""Paint the Meshy Lia sculpt from its concept image and derive Bianca and Helena.
Writes GLBs with linear COLOR_0 (alpha = 0 marks the top garment for runtime outfit tint)."""
import json, struct, sys, os, colorsys
import numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/cast')
from glbview import load, splat

OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/cast'
os.makedirs(OUT, exist_ok=True)
SRC = os.path.dirname(os.path.abspath(__file__)) + '/cast'
P, N, I, g, acc = load(SRC + '/lia_meshy.glb')
I = I.astype(np.uint32)
from PIL import ImageFilter
_src = Image.open(SRC + '/concept.png').convert('RGB')
# Mild sharpening keeps eyes, brows and lips crisp after projection.
img = np.asarray(_src.filter(ImageFilter.UnsharpMask(radius=1.0, percent=45, threshold=2))).astype(float)
mask = np.load(SRC + '/mask.npy')
# Erode the silhouette so side surfaces never sample the light anti-aliased edge.
mask = ndimage.binary_fill_holes(mask)  # eye whites are close to the backdrop grey
core_mask = ndimage.binary_erosion(mask, iterations=6)
_, (iy, ix) = ndimage.distance_transform_edt(~core_mask, return_indices=True)
x0, x1, y0, y1 = 206, 818, 34, 1002  # silhouette bbox in the 1024 px Meshy concept
lo = P.min(0); hi = P.max(0)
px = x0 + (P[:, 0] - lo[0]) / (hi[0] - lo[0]) * (x1 - x0)
py = y0 + (hi[1] - P[:, 1]) / (hi[1] - lo[1]) * (y1 - y0)
pxi = np.clip(np.round(px).astype(int), 0, img.shape[1] - 1)
pyi = np.clip(np.round(py).astype(int), 0, img.shape[0] - 1)
C = img[iy[pyi, pxi], ix[pyi, pxi]].copy()
x, y, z = P[:, 0], P[:, 1], P[:, 2]

# --- back of the head: take hair colour from the nearest dark hair pixel on the same image row
lum_img = img @ np.array([.299, .587, .114])
hairpix = mask & (lum_img < 75)
# never borrow eye, brow or lip pixels: exclude the face box of the concept image
hairpix[81:242, 435:585] = False
back_head = (y > 0.40) & (z < -0.02) & (np.abs(x) < 0.30)
# hair tips that hang behind the shoulders
back_head |= (z < -0.17) & (y > 0.25) & (np.abs(x) < 0.32)
# also hair at the very top and sides of the head behind the face plane
for k in np.nonzero(back_head)[0]:
    row = pyi[k]
    cols = np.nonzero(hairpix[row])[0]
    if cols.size == 0:
        for dr in range(1, 40):
            for rr in (row - dr, row + dr):
                if 0 <= rr < hairpix.shape[0]:
                    cols = np.nonzero(hairpix[rr])[0]
                    if cols.size: row = rr; break
            if cols.size: break
    if cols.size:
        c = cols[np.argmin(np.abs(cols - pxi[k]))]
        C[k] = img[row, c]

# --- classify regions
rgb = C / 255.0
hsv = np.array([colorsys.rgb_to_hsv(*c) for c in rgb])
h, s, v = hsv[:, 0] * 360, hsv[:, 1], hsv[:, 2]
lum = rgb @ np.array([.299, .587, .114])
# Inner leg surfaces project onto the shadowy gap between the legs: give them denim.
legzone = (y > -0.80) & (y < 0.10) & (np.abs(x) < 0.30)
denim = legzone & (h > 190) & (h < 250) & (s > 0.2)
greyish = legzone & ~denim
if denim.any():
    med = np.median(rgb[denim], axis=0)
    l_med = np.median(lum[denim]) + 1e-4
    rgb[greyish] = np.clip(med[None, :] * np.clip(lum[greyish] / l_med, 0.55, 1.15)[:, None], 0, 1)
    hsv = np.array([colorsys.rgb_to_hsv(*c) for c in rgb]); h, s, v = hsv[:, 0] * 360, hsv[:, 1], hsv[:, 2]
    lum = rgb @ np.array([.299, .587, .114])
face = (z > 0.10) & (np.abs(x) < 0.12) & (y > 0.60) & (y < 0.80)
face_core = (z > 0.11) & (np.abs(x) < 0.095) & (y > 0.64) & (y < 0.82)
jeans = ((h > 190) & (h < 250) & (s > 0.18) & (y < 0.25)) | ((y < 0.12) & (y > -0.80) & (np.abs(x) < 0.30))
shoes = (y < -0.80) & ~jeans
torso = (y > 0.10) & (y < 0.56) & (np.abs(x) < 0.20)
top = torso & (((h > 330) | (h < 12)) & (s > 0.25)) & ~face
skinlike = (h > 4) & (h < 42) & (s > 0.18) & (s < 0.72) & (v > 0.55)
neck = (np.abs(x) < 0.07) & (y < 0.66) & (z > 0.05)
hair = (y > 0.38) & ~face_core & ~top & ~neck & ((lum < 0.34) | ~skinlike) & ~((y < 0.56) & skinlike)
hair |= back_head
skin = ~(jeans | shoes | top | hair)

# --- 3.14: robust regions + clean base colours on surfaces the concept view cannot see.
from scipy.spatial import cKDTree
HAIR, SKIN, TOP, JEANS, SHOES = 0, 1, 2, 3, 4
nz = N[:, 2] / np.maximum(np.linalg.norm(N, axis=1), 1e-6)
reliable = nz > 0.55
label = np.full(len(P), SKIN)
for k, m in ((HAIR, hair), (TOP, top), (JEANS, jeans), (SHOES, shoes)):
    label[m] = k
seed = reliable | back_head
tree = cKDTree(P[seed])
_, nn = tree.query(P[~seed], k=1)
label[~seed] = label[seed][nn]
# geometric overrides that never depend on colour
label[back_head] = HAIR
label[(y < -0.82)] = SHOES
label[legzone & (label != SHOES)] = JEANS
# hair locks hanging over the shoulders are never the top garment
label[(label == TOP) & (y > 0.34) & (np.abs(x) > 0.13)] = HAIR
label[(label == TOP) & (y > 0.52)] = HAIR
label[(y > 0.10) & (y < 0.52) & (np.abs(x) < 0.16) & (label == SKIN) & (z < 0.0) & (y < 0.40)] = TOP
base = {}
for k in (HAIR, SKIN, TOP, JEANS, SHOES):
    m = seed & (label == k)
    base[k] = np.median(rgb[m], axis=0) if m.any() else np.median(rgb[label == k], axis=0)
# How much of the projected concept detail each vertex keeps.
w = np.clip((nz - 0.50) / 0.35, 0.0, 1.0)
w[label == HAIR] *= 0.75
w[label == SHOES] *= 0.5
w[back_head] = np.minimum(w[back_head], 0.25)
hands = (np.abs(x) > 0.42)
w[hands] *= 0.35
flat = np.stack([base[k] for k in label])
# keep a hint of the projected light and dark on the flat colour so it does not look plastic
lum_proj = rgb @ np.array([.299, .587, .114])
lum_base = np.array([base[k] @ np.array([.299, .587, .114]) for k in range(5)])[label]
ratio = np.clip(lum_proj / np.maximum(lum_base, 1e-3), 0.8, 1.15)
flat = np.clip(flat * np.where(reliable, ratio, 1.0)[:, None], 0, 1)
rgb = flat * (1 - w[:, None]) + rgb * w[:, None]
hair, skin, top, jeans, shoes = (label == HAIR), (label == SKIN), (label == TOP), (label == JEANS), (label == SHOES)
lum = rgb @ np.array([.299, .587, .114])
print('labels', {n: int((label == k).sum()) for n, k in (('hair', HAIR), ('skin', SKIN), ('top', TOP), ('jeans', JEANS), ('shoes', SHOES))}, flush=True)
print({n: int(m.sum()) for n, m in dict(jeans=jeans, shoes=shoes, top=top, hair=hair, skin=skin, face=face).items()})


def tint(base, region, target, keep=0.0):
    """Recolour a region preserving its shading (luminance ratio to the region median)."""
    out = base.copy()
    l = base[region] @ np.array([.299, .587, .114])
    ref = np.median(l) + 1e-4
    t = np.array(target, float) / 255.0
    new = np.clip(t[None, :] * np.clip(l / ref, 0.35, 1.45)[:, None], 0, 1)
    out[region] = base[region] * keep + new * (1 - keep)
    return out


def srgb_to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def write_glb(path, P, N, rgb, alpha, I):
    col = np.concatenate([srgb_to_linear(np.clip(rgb, 0, 1)), alpha[:, None]], 1).astype('<f4')
    bufs = [P.astype('<f4').tobytes(), N.astype('<f4').tobytes(), col.tobytes(), I.astype('<u4').tobytes()]
    data = bytearray(); views = []
    for b in bufs:
        data.extend(b'\0' * ((-len(data)) % 4)); views.append({'buffer': 0, 'byteOffset': len(data), 'byteLength': len(b)}); data.extend(b)
    views[3]['target'] = 34963
    for v in views[:3]: v['target'] = 34962
    gl = {'asset': {'version': '2.0', 'generator': 'Starlight cast painter'},
          'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': os.path.basename(path)[:-4], 'mesh': 0}],
          'meshes': [{'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'COLOR_0': 2}, 'indices': 3, 'material': 0}]}],
          'materials': [{'name': 'cast_vertex_color', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': .62}}],
          'accessors': [
              {'bufferView': 0, 'componentType': 5126, 'count': len(P), 'type': 'VEC3', 'min': P.min(0).tolist(), 'max': P.max(0).tolist()},
              {'bufferView': 1, 'componentType': 5126, 'count': len(P), 'type': 'VEC3'},
              {'bufferView': 2, 'componentType': 5126, 'count': len(P), 'type': 'VEC4'},
              {'bufferView': 3, 'componentType': 5125, 'count': int(I.size), 'type': 'SCALAR'}],
          'bufferViews': views, 'buffers': [{'byteLength': len(data)}]}
    js = json.dumps(gl, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4)
    data.extend(b'\0' * ((-len(data)) % 4))
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(data)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(data), 0x004E4942) + data)
    print('wrote', path, os.path.getsize(path))


def torus_mesh(center, R, r, axis_normal, seg=48, rs=12):
    """Torus whose ring lies in the plane perpendicular to axis_normal (z here)."""
    verts = []; norms = []; tris = []
    for i in range(seg):
        a = i / seg * 2 * np.pi
        for j in range(rs):
            b = j / rs * 2 * np.pi
            cx, cy = np.cos(a), np.sin(a)
            n = np.array([cx * np.cos(b), cy * np.cos(b), np.sin(b)])
            p = np.array([cx * R, cy * R, 0]) + n * r
            verts.append(center + p); norms.append(n)
    for i in range(seg):
        for j in range(rs):
            a0 = i * rs + j; a1 = ((i + 1) % seg) * rs + j; b0 = i * rs + (j + 1) % rs; b1 = ((i + 1) % seg) * rs + (j + 1) % rs
            tris += [[a0, a1, b1], [a0, b1, b0]]
    return np.array(verts), np.array(norms), np.array(tris)


def cylinder_between(p0, p1, r, seg=16):
    d = p1 - p0; L = np.linalg.norm(d); d /= L
    u = np.cross(d, [0, 0, 1.0]);
    if np.linalg.norm(u) < 1e-3: u = np.cross(d, [0, 1.0, 0])
    u /= np.linalg.norm(u); w = np.cross(d, u)
    verts = []; norms = []; tris = []
    for k in range(2):
        for i in range(seg):
            a = i / seg * 2 * np.pi; n = u * np.cos(a) + w * np.sin(a)
            verts.append((p0 if k == 0 else p1) + n * r); norms.append(n)
    for i in range(seg):
        a, b = i, (i + 1) % seg
        tris += [[a, b, seg + b], [a, seg + b, seg + a]]
    return np.array(verts), np.array(norms), np.array(tris)


def surface_z(xc, yc, rad=0.02):
    m = (np.abs(x - xc) < rad) & (np.abs(y - yc) < rad) & (z > 0)
    return z[m].max() if m.any() else 0.2


def build(name, colors, alpha_top=True, extra=None):
    rgb = rgb0.copy()
    for region, target, keep in colors:
        rgb = tint(rgb, region, target, keep)
    alpha = np.where(top, 0.0, 1.0)
    PP, NN, II, RGB, AL = P, N, I.reshape(-1), rgb, alpha
    if extra:
        for v, n, t, c in extra:
            II = np.concatenate([II, (t + len(PP)).astype(np.uint32).reshape(-1)])
            PP = np.concatenate([PP, v]); NN = np.concatenate([NN, n])
            RGB = np.concatenate([RGB, np.tile(np.array(c) / 255.0, (len(v), 1))]); AL = np.concatenate([AL, np.ones(len(v))])
    write_glb(f'{OUT}/{name}.glb', PP, NN, RGB, AL, II.reshape(-1))
    return PP, NN, RGB


rgb0 = rgb.copy()
# Lia: as painted, gently cleaned hair and shoes
lia = build('lia3d', [(shoes, (236, 236, 240), 0.3)])

# Bianca: honey-blonde hair, lighter skin, coral top, light denim
bianca = build('bianca3d', [(hair, (226, 156, 84), 0.0), (skin & ~face, (238, 190, 160), 0.35), (skin & face, (238, 190, 160), 0.55),
                            (top, (255, 122, 92), 0.0), (jeans, (150, 182, 228), 0.0), (shoes, (232, 205, 190), 0.0)])

# Helena: plum-black hair, deep brown skin, wine top, charcoal trousers, black shoes, gold glasses
eye_y = hi[1] - (156 - y0) / (y1 - y0) * (hi[1] - lo[1])
exl = lo[0] + (480 - x0) / (x1 - x0) * (hi[0] - lo[0])
exr = lo[0] + (542 - x0) / (x1 - x0) * (hi[0] - lo[0])
zf = max(surface_z(exl, eye_y), surface_z(exr, eye_y)) + 0.012
R = abs(exr - exl) * 0.31
parts = []
for ex in (exl, exr):
    v, n, t = torus_mesh(np.array([ex, eye_y, zf]), R, R * 0.09, 'z'); parts.append((v, n, t, (214, 168, 74)))
v, n, t = cylinder_between(np.array([exl + R, eye_y + R * .2, zf]), np.array([exr - R, eye_y + R * .2, zf]), R * 0.07); parts.append((v, n, t, (214, 168, 74)))
for ex, sgn in ((exl, -1), (exr, 1)):
    p0 = np.array([ex + sgn * R, eye_y + R * .2, zf]); p1 = np.array([ex + sgn * R * 1.25, eye_y + R * .35, zf - 0.11])
    v, n, t = cylinder_between(p0, p1, R * 0.06); parts.append((v, n, t, (214, 168, 74)))
helena = build('helena3d', [(hair, (70, 34, 64), 0.0), (skin & ~face, (138, 90, 62), 0.25), (skin & face, (138, 90, 62), 0.45),
                            (top, (128, 26, 62), 0.0), (jeans, (58, 56, 66), 0.0), (shoes, (34, 30, 34), 0.0)], extra=parts)

if os.environ.get('CAST_PREVIEW'):
    # previews for review
    sheet = Image.new('RGB', (2100, 2000))
    for row, (PP, NN, RGB) in enumerate([lia, bianca, helena]):
        for i, a in enumerate((0, np.pi / 2, np.pi)):
            pass
    faces = Image.new('RGB', (2100, 700))
    for i, (PP, NN, RGB) in enumerate([lia, bianca, helena]):
        faces.paste(splat(PP, NN, RGB * 255, 0, 700, 700, crop=(0.5, 1.0)), (i * 700, 0))
    faces.save('/tmp/cast_faces.png')
    full = Image.new('RGB', (2100, 1000))
    for i, (PP, NN, RGB) in enumerate([lia, bianca, helena]):
        full.paste(splat(PP, NN, RGB * 255, 0), (i * 700, 0))
    full.save('/tmp/cast_full.png')
    back = Image.new('RGB', (2100, 1000))
    for i, (PP, NN, RGB) in enumerate([lia, bianca, helena]):
        back.paste(splat(PP, NN, RGB * 255, np.pi), (i * 700, 0))
    back.save('/tmp/cast_back.png')
print('STARLIGHT_MESHY_CAST_PASS', flush=True)
