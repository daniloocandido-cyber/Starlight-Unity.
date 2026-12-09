"""Build and validate rigged human GLBs with the pinned MakeHuman-based Ara CLI.
No credentials are used. Do not substitute the old static mannequin on failure."""
from pathlib import Path
import json, struct, subprocess, shutil, hashlib
VERSION="0.25.0"
SOURCE=Path("tools/characters")
OUT=Path("/tmp/starlight-humans")
DEST=Path("game/art/characters")
OUT.mkdir(parents=True,exist_ok=True)
DEST.mkdir(parents=True,exist_ok=True)
def gltf_doc(p):
    b=p.read_bytes()
    if len(b)<10000 or b[:4]!=b"glTF" or struct.unpack_from("<II",b,4)!=(2,len(b)):
        raise RuntimeError("Invalid binary glTF: "+str(p))
    length,kind=struct.unpack_from("<II",b,12)
    if kind!=0x4e4f534a:raise RuntimeError("Missing GLB JSON")
    return json.loads(b[20:20+length]),b
for f in sorted(SOURCE.glob("*.json")):
    target=OUT/f.stem
    if target.exists():shutil.rmtree(target)
    target.mkdir()
    subprocess.run(["npx","--yes","ara3d@"+VERSION,"export","--params",str(f),"--detail","medium","--formats","zip","--animations","idle,walk","--out",str(target)],check=True,timeout=360)
    # Keep full license and provenance from the exported bundle.
    import zipfile
    bundles=list(target.rglob("*.zip"))
    if len(bundles)!=1:raise RuntimeError("Expected one model ZIP: "+f.stem)
    with zipfile.ZipFile(bundles[0]) as z:
        names=[n for n in z.namelist() if n.lower().endswith(".glb") and not n.endswith("/")]
        if len(names)!=1:raise RuntimeError("Expected one GLB: "+f.stem)
        p=DEST/(f.stem+".glb")
        p.write_bytes(z.read(names[0]))
        license_dir=Path("out/character-licenses")/f.stem
        license_dir.mkdir(parents=True,exist_ok=True)
        for name in z.namelist():
            if any(s in Path(name).name.lower() for s in ("license","licence","readme","params")) and not name.endswith("/"):
                (license_dir/Path(name).name).write_bytes(z.read(name))
    doc,b=gltf_doc(p)
    joints=max((len(s.get("joints",[])) for s in doc.get("skins",[])),default=0)
    names=[a.get("name","") for a in doc.get("animations",[])]
    if joints<40 or not any("idle" in n.lower() for n in names) or not any("walk" in n.lower() for n in names):
        raise RuntimeError(f"Unrigged or missing clips: {f.stem}, {joints} joints, {names}")
    if not any("JOINTS_0" in q.get("attributes",{}) and "WEIGHTS_0" in q.get("attributes",{}) for m in doc.get("meshes",[]) for q in m.get("primitives",[])):
        raise RuntimeError("No weighted mesh: "+f.stem)
    triangles=sum(doc["accessors"][q["indices"]]["count"]//3 if "indices" in q else doc["accessors"][q["attributes"]["POSITION"]]["count"]//3 for m in doc.get("meshes",[]) for q in m.get("primitives",[]) if q.get("mode",4)==4)
    if triangles>130000 or len(b)>30*1024*1024:raise RuntimeError("Mobile asset budget exceeded: "+f.stem)
    print("RIG_VALIDATED",f.stem,"joints",joints,"triangles",triangles,"bytes",len(b),"clips",names,"sha256",hashlib.sha256(b).hexdigest(),flush=True)
print("STARLIGHT_RIGGED_HUMANS_PASS",flush=True)
