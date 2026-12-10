"""Starlight 3.22: decimates the Hunyuan3D Lia by vertex clustering, finer on the face.
python tools/decimate_cluster.py SRC.glb DST.glb TARGET_TRIS
Edge-collapse decimation (Blender) kept the thin skin/hair layers of the armpits and neck as a few
large triangles that fold over when the arms go up, and the hair behind showed through. Clustering
merges those layers like the full model behaves, and the face keeps near-full detail for the eyes."""
import sys, io, json, struct, os, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lia_rig_apply import load

def cluster(P, I, cell):
    q = np.floor((P-P.min(0))/cell[:, None]).astype(np.int64)
    lvl = np.round(np.log2(cell/cell.min())*4).astype(np.int64)
    _, lab, cnt = np.unique(np.c_[lvl, q], axis=0, return_inverse=True, return_counts=True)
    lab = lab.ravel()
    V = np.zeros((len(cnt), 3)); np.add.at(V, lab, P); V /= cnt[:, None]
    F = lab[I]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    keep = np.nonzero(ok)[0]
    _, first = np.unique(np.sort(F[keep], axis=1), axis=0, return_index=True)
    keep = keep[np.sort(first)]
    return V, F[keep], keep

def main(src, dst, target):
    P, N, UV, I, tex = load(src)
    lo, hi = P.min(0), P.max(0); H = hi[1]-lo[1]
    yn = (P[:, 1]-lo[1])/H; xn = (P[:, 0]-(lo[0]+hi[0])/2)/H; zn = (P[:, 2]-(lo[2]+hi[2])/2)/H
    # Face (front of the head between chin and brows) stays almost at full resolution.
    face = (yn > 0.80) & (yn < 0.93) & (np.abs(xn) < 0.075) & (zn > 0.03)
    fine = np.where(face, 1.0, 0.0)
    base = H/330
    for _ in range(10):
        cell = np.where(fine > 0, base*0.28, base)
        V, F, keep = cluster(P, I, cell)
        r = len(F)/target
        if 0.95 < r < 1.05: break
        base *= r**0.5
    used = np.unique(F); remap = -np.ones(len(V), np.int64); remap[used] = np.arange(len(used))
    V = V[used]; F = remap[F]
    cuv = UV[I[keep]].reshape(-1, 2)
    key = np.c_[F.reshape(-1, 1), np.round(cuv*65536).astype(np.int64)]
    uk, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    pos = V[uk[:, 0]].astype(np.float32); uv = (uk[:, 1:]/65536.0).astype(np.float32)
    idx = inv.reshape(-1, 3).astype(np.uint32)
    tri = V[F]; fn = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    vn = np.zeros_like(V)
    for k in range(3): np.add.at(vn, F[:, k], fn)
    vn /= np.linalg.norm(vn, axis=1, keepdims=True)+1e-12
    nor = vn[uk[:, 0]].astype(np.float32)
    im = Image.open(io.BytesIO(tex['base'][0])).convert('RGB')
    if max(im.size) > 2048: im = im.resize((2048, 2048), Image.LANCZOS)
    tb = io.BytesIO(); im.save(tb, 'JPEG', quality=90); jpg = tb.getvalue()
    blobs = [pos.tobytes(), nor.tobytes(), uv.tobytes(), idx.tobytes(), jpg]
    views, buf = [], b''
    for bb in blobs:
        buf += b'\0'*((-len(buf)) % 4)
        views.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(bb)}); buf += bb
    for k in range(3): views[k]['target'] = 34962
    views[3]['target'] = 34963
    g = {'asset': {'version': '2.0', 'generator': 'starlight-cluster'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
         'nodes': [{'mesh': 0, 'name': 'lia'}],
         'meshes': [{'name': 'lia', 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'indices': 3, 'material': 0}]}],
         'materials': [{'name': 'lia_mat', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0.0, 'roughnessFactor': 0.85}}],
         'textures': [{'source': 0, 'sampler': 0}], 'samplers': [{'magFilter': 9729, 'minFilter': 9987}],
         'images': [{'bufferView': 4, 'mimeType': 'image/jpeg'}],
         'accessors': [
            {'bufferView': 0, 'componentType': 5126, 'count': len(pos), 'type': 'VEC3', 'min': pos.min(0).tolist(), 'max': pos.max(0).tolist()},
            {'bufferView': 1, 'componentType': 5126, 'count': len(nor), 'type': 'VEC3'},
            {'bufferView': 2, 'componentType': 5126, 'count': len(uv), 'type': 'VEC2'},
            {'bufferView': 3, 'componentType': 5125, 'count': idx.size, 'type': 'SCALAR'}],
         'bufferViews': views, 'buffers': [{'byteLength': len(buf)}]}
    js = json.dumps(g, separators=(',', ':')).encode(); js += b' '*((-len(js)) % 4); buf += b'\0'*((-len(buf)) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 28+len(js)+len(buf))+struct.pack('<II', len(js), 0x4E4F534A)+js+struct.pack('<II', len(buf), 0x004E4942)+buf
    open(dst, 'wb').write(out)
    print('STARLIGHT_LIA_CLUSTER tris', len(idx), 'verts', len(pos), 'face_verts', int(face.sum()), 'MB', round(len(out)/1e6, 1))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
