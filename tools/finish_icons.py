"""Uniform readable inventory art, with original silhouettes and transparent shadows."""
from pathlib import Path
from PIL import Image,ImageEnhance,ImageFilter
import numpy as np
art=Path("game/art")
raw=Path("/tmp/starlight-renders")
names=("spool","fabric","bow","kit","perfume","bag","dress","lipstick","brush","compact","polish","heels","necklace","crown","generator","locked","ring")
for name in names:
    p=raw/(name+".png")
    im=Image.open(p if p.exists() else art/(name+".png")).convert("RGBA")
    alpha=im.getchannel("A")
    bbox=alpha.point(lambda v:255 if v>18 else 0).getbbox()
    if not bbox:raise RuntimeError("Empty item: "+name)
    im=im.crop(bbox)
    im.thumbnail((304,300),Image.Resampling.LANCZOS)
    a=im.getchannel("A")
    rgb=ImageEnhance.Color(im.convert("RGB")).enhance(1.17)
    rgb=ImageEnhance.Contrast(rgb).enhance(1.07).filter(ImageFilter.UnsharpMask(radius=1.0,percent=90,threshold=3))
    rgb.putalpha(a)
    canvas=Image.new("RGBA",(336,336))
    x=(336-im.width)//2;y=(336-im.height)//2-3
    yy,xx=np.mgrid[0:336,0:336]
    shadow=np.clip(82*np.exp(-((xx-168)/(max(26,im.width*.36)))**2-((yy-(y+im.height-2))/10)**2),0,255).astype("uint8")
    sh=Image.new("RGBA",(336,336),(57,28,66,0));sh.putalpha(Image.fromarray(shadow))
    canvas.alpha_composite(sh)
    canvas.alpha_composite(rgb,(x,y))
    canvas.save(art/(name+".png"),optimize=True)
for i in range(3):
    p=raw/("lia_"+str(i)+"_outfit.png")
    im=Image.open(p).convert("RGBA");im.thumbnail((256,256),Image.Resampling.LANCZOS);im.save(art/("outfit_"+str(i)+".png"),optimize=True)
for source,target in (("lia_0","hero"),("bianca","client"),("helena","helena")):
    p=raw/(source+"_head.png")
    im=Image.open(p).convert("RGBA").resize((256,256),Image.Resampling.LANCZOS)
    im.save(art/(target+"_head.png"),optimize=True)
print("STARLIGHT_ICON_PASS: 17 assets normalized; eight imported props")
