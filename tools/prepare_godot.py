from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
import subprocess,struct,wave,math,shutil
subprocess.run(["python3","tools/art.py"],check=True)
out=Path("game/art");out.mkdir(parents=True,exist_ok=True)
for p in Path("generated").glob("*.rgba"):
    if p.stem in ("font","serif"):continue
    data=p.read_bytes();w,h=struct.unpack("<II",data[:8])
    Image.frombytes("RGBA",(w,h),data[8:]).save(out/(p.stem+".png"),optimize=True)
Image.open("res/drawable/app_icon.png").resize((192,192),Image.Resampling.LANCZOS).save(out/"app_icon.png")
for name in ("hero","client","helena"):
    im=Image.open("art/"+name+".png").convert("RGB")
    im.thumbnail((900,1500),Image.Resampling.LANCZOS)
    im.save(out/(name+"_portrait.jpg"),quality=94)
    if name=="hero":
        ImageOps.fit(im,(900,1250),Image.Resampling.LANCZOS,centering=(.5,0)).save(out/"hero_feature.jpg",quality=94)
    head=ImageOps.fit(im.crop((0,0,im.width,int(im.height*.42))),(256,256),centering=(.5,.16))
    mask=Image.new("L",(256,256));ImageDraw.Draw(mask).ellipse((1,1,254,254),fill=255)
    head=head.convert("RGBA");head.putalpha(mask);head.save(out/(name+"_head.png"))
im=Image.new("RGBA",(128,128))
im.putdata([(255,232,179,int(255*max(0,1-math.hypot(x-63.5,y-63.5)/64)**3)) for y in range(128) for x in range(128)])
im.save(out/"glow.png")
# Typography supplied by the runner's freely licensed DejaVu family.
shutil.copyfile("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",out/"editorial.ttf")
# The 3D renders replace the old flat placeholder artwork.
subprocess.run(["python3","tools/render_items.py"],check=True)
for name,notes in (("merge",(660,880)),("reward",(523,659,784,1047)),("tap",(440,))):
    samples=[];rate=22050
    for f in notes:
        dur=.095 if name!="tap" else .055
        for i in range(int(rate*dur)):
            t=i/rate;env=min(1,t/.008)*max(0,1-t/dur)**1.6
            samples.append(int(6500*env*(math.sin(2*math.pi*f*t)+.17*math.sin(4*math.pi*f*t))))
    with wave.open(str(out/(name+".wav")),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(struct.pack("<%dh"%len(samples),*samples))
print("Godot art",len(list(out.iterdir())),"files")
