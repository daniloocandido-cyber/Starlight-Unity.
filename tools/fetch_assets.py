"""Acquire specifically selected CC0 GLBs. Reject non-GLB responses.
Never replace a failed character download with the previous primitive mannequin."""
import concurrent.futures,hashlib,json,pathlib,struct,subprocess
sources=json.loads(pathlib.Path("tools/asset_sources.json").read_text())
out=pathlib.Path("/tmp/starlight-source");out.mkdir(exist_ok=True)
def get(pair):
    name,info=pair
    dest=out/(name+".glb")
    subprocess.run(["curl","-fL","--retry","3","--retry-all-errors","--connect-timeout","20","--max-time","100","--user-agent","StarlightStudio/3.1 asset import","-o",str(dest),info["url"]],check=True)
    b=dest.read_bytes()
    if len(b)<10000 or b[:4]!=b"glTF" or struct.unpack_from("<II",b,4)!=(2,len(b)):
        raise RuntimeError("Not a complete glTF binary: "+name)
    digest=hashlib.sha256(b).hexdigest()
    if digest!=info["sha256"] or len(b)!=info["bytes"]:
        raise RuntimeError("Source changed since verified download: "+name)
    print(name,len(b),digest,info["source"],flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(get,sources.items()))
