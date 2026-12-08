"""Original icon and font asset generation; used only during the build."""
from PIL import Image,ImageDraw,ImageFilter,ImageFont,ImageOps,ImageChops
import os,struct,math
from pathlib import Path
OUT=Path('generated')
OUT.mkdir(exist_ok=True)
def raw(name,im):
    im=im.convert('RGBA')
    (OUT/(name+'.rgba')).write_bytes(struct.pack('<II',*im.size)+im.tobytes())
def rgb(c):
    return tuple(bytes.fromhex(c.lstrip('#')))
# Keep the 144-unit drawing grid; render at 4x and export sharper textures.
S=4; N=192; P=144*S
def make_icon(name):
    im=Image.new('RGBA',(P,P))
    def coords(box): return tuple(round(v*S) for v in box)
    def mask(kind,box=None,pts=None,r=0):
        m=Image.new('L',(P,P));d=ImageDraw.Draw(m)
        if kind=='ellipse':d.ellipse(coords(box),fill=255)
        if kind=='round':d.rounded_rectangle(coords(box),radius=int(r*S),fill=255)
        if kind=='poly':d.polygon([coords(p) for p in pts],fill=255)
        return m
    def shadow(m,blur=4,dx=0,dy=5,a=100):
        z=Image.new('L',(P,P));z.paste(m,(round(dx*S),round(dy*S)));z=z.filter(ImageFilter.GaussianBlur(blur*S))
        z=z.point(lambda q:q*a//255);c=Image.new('RGBA',(P,P),(62,32,44,0));c.putalpha(z);im.alpha_composite(c)
    def paint(m,hi,lo,edge=None,depth=False):
        if depth:
            shadow(m,7,0,8,62)
            shadow(m,3,1,4,115)
        box=m.getbbox()
        if box is None:return
        a,b=rgb(hi),rgb(lo);g=Image.new('RGBA',(P,P))
        d=ImageDraw.Draw(g);h=max(1,box[3]-box[1])
        for y in range(box[1],box[3]):
            t=(y-box[1])/h
            q=tuple(int(a[i]*(1-t)+b[i]*t) for i in range(3))
            d.line((box[0],y,box[2],y),fill=(*q,255))
        if edge:
            outline=Image.new('RGBA',(P,P),(*rgb(edge),0));outline.putalpha(m.filter(ImageFilter.MaxFilter(2*S+1)))
            im.alpha_composite(outline)
        g.putalpha(m);im.alpha_composite(g)
        # Simulated directional bevel on each painted volume, with a soft rim light
        # and an occlusion edge. The icons are 2D render assets, not 3D meshes.
        soft=m.filter(ImageFilter.GaussianBlur(1.5*S))
        shifted=ImageChops.offset(soft,2*S,2*S)
        lit=ImageChops.multiply(ImageChops.subtract(soft,shifted),m).point(lambda q:min(255,int(q*.82)))
        dark=ImageChops.multiply(ImageChops.subtract(shifted,soft),m).point(lambda q:min(255,int(q*.70)))
        highlight=Image.new('RGBA',(P,P),(255,249,220,0));highlight.putalpha(lit)
        shade=Image.new('RGBA',(P,P),(48,21,39,0));shade.putalpha(dark)
        im.alpha_composite(shade);im.alpha_composite(highlight)
    def e(box,hi,lo,edge=None,depth=False):paint(mask('ellipse',box),hi,lo,edge,depth)
    def r(box,rad,hi,lo,edge=None,depth=False):paint(mask('round',box,r=rad),hi,lo,edge,depth)
    def poly(pts,hi,lo,edge=None,depth=False):paint(mask('poly',pts=pts),hi,lo,edge,depth)
    def line(pts,color,width=2):
        ImageDraw.Draw(im).line([coords(p) for p in pts],fill=(*rgb(color),255),width=round(width*S),joint='curve')
    def arc(box,start,end,color,width=2):
        ImageDraw.Draw(im).arc(coords(box),start,end,fill=(*rgb(color),255),width=round(width*S))
    def star(cx,cy,rad,hi,lo,edge):
        pts=[(cx+math.cos(-math.pi/2+i*math.pi/5)*(rad if i%2==0 else rad*.46),cy+math.sin(-math.pi/2+i*math.pi/5)*(rad if i%2==0 else rad*.46)) for i in range(10)]
        poly(pts,hi,lo,edge,True)
    def glint(x,y,s=1):
        poly([(x,y-8*s),(x+2*s,y-2*s),(x+8*s,y),(x+2*s,y+2*s),(x,y+8*s),(x-2*s,y+2*s),(x-8*s,y),(x-2*s,y-2*s)],'fffef2','ffe7b5')
    if name=='coin':
        e((17,22,132,133),'c37d31','8c4524','713d2a',True)
        e((12,10,126,125),'fff1a6','d89a35','9f5b25')
        e((22,20,116,115),'c28b36','ffe4a3','b67b2c')
        e((27,25,111,110),'ffeeb1','e2ae51')
        star(69,66,34,'fff7bc','c78429','b47d2c');arc((19,16,118,116),200,285,'ffffe7',3);glint(26,27,.7)
    elif name=='energy':
        poly([(68,7),(18,78),(58,78),(43,137),(125,53),(80,53),(101,7)],'fff4a1','d9841c','b66a23',True)
        poly([(68,9),(32,68),(67,68),(80,53),(102,8)],'ffffd1','ffd260');glint(77,18,.65)
    elif name=='star':
        star(72,69,61,'fff6c1','d38c28','9c5f2b');star(69,66,40,'fffbe2','f6c365','e6ad4a');glint(56,33,.8)
    elif name=='home':
        r((26,58,119,132),9,'ffebcf','c48b72','91604e',True)
        poly([(9,66),(70,10),(135,66),(123,78),(70,35),(21,78)],'e9a4b9','9c3f64','74304f',True)
        r((57,81,89,132),5,'dda37a','a3634b','85503d')
        r((34,75,51,99),3,'d5efee','6b9f9e','8b6459');glint(42,80,.5)
    elif name=='orders':
        r((24,19,125,136),12,'c98f68','855038','714030',True)
        r((31,26,118,126),7,'fff9ed','e5cfaf','ab8868')
        r((49,10,100,34),7,'fff2b2','cf9744','a26a34')
        for y in [48,72,96]:
            line([(43,y+5),(49,y+11),(61,y-5)],'449a81',4)
            line([(70,y+2),(105,y+2)],'a8937f',3)
            line([(70,y+9),(96,y+9)],'c9b49b',2)
    elif name=='book':
        r((9,22,135,131),10,'d4859b','7d3454','55243f',True)
        poly([(16,28),(63,21),(72,31),(72,120),(63,112),(16,117)],'fff7e2','e0bc99','b7916f')
        poly([(72,31),(82,21),(128,28),(128,117),(82,112),(72,120)],'fffaf0','ebcaaa','b7916f')
        for y in [45,58,71,84,97]:
            line([(24,y),(59,y-2)],'bd9b82',2);line([(86,y-2),(120,y)],'bd9b82',2)
        poly([(95,22),(109,24),(109,68),(102,59),(95,68)],'db8095','9e3e62','a95d68')
    elif name=='dress':
        poly([(44,12),(62,18),(72,37),(82,18),(100,12),(92,45),(84,60),(132,127),(112,136),(72,132),(32,136),(12,127),(60,60),(52,45)],'f6b5c7','9d3e68','73304e',True)
        poly([(61,61),(22,126),(43,131),(69,68)],'f3bfd1','bd6689')
        poly([(79,64),(99,132),(118,129),(87,61)],'e996b5','a14873')
        poly([(60,58),(85,58),(91,67),(53,67)],'fff0c5','c9a05e','ad784c')
        for x,y in [(48,103),(72,88),(99,117),(35,126),(79,120)]:glint(x,y,.38)
    elif name=='bag':
        arc((41,13,103,77),180,360,'6f423c',10);arc((42,15,102,77),180,360,'e8b7a1',6)
        r((17,47,130,132),17,'dba596','96556a','713d50',True)
        poly([(22,54),(125,54),(124,86),(72,99),(22,86)],'f5c6b0','ba7784','9c6269')
        r((59,83,86,105),5,'fff0b7','c59c50','946e38');r((66,89,79,99),2,'ab7068','8b4f61')
        for x in range(26,125,12):line([(x,121),(x+4,121)],'f0c1ad',1)
    elif name=='spool':
        e((34,18,111,45),'ffe1b2','c0895f','915d42',True)
        r((45,29,101,118),10,'efb4d1','9f3766','863452')
        for y in range(39,114,6):line([(46,y),(99,y+3)],'f5c4d8',2)
        e((33,108,113,132),'f0ca9c','a46b4b','87513b')
        e((32,14,114,40),'fff0ce','d1a175','986b49')
        e((61,21,85,33),'9c6a4c','55382c','9c6a4c');glint(49,23,.5)
    elif name=='fabric':
        poly([(19,47),(69,15),(131,37),(134,103),(86,134),(19,107)],'c8e6df','509c9e','3d7379',True)
        poly([(19,47),(85,70),(131,37),(69,15)],'e1f5ed','93cbc3','75aaa5')
        poly([(85,70),(131,37),(134,103),(86,134)],'8bc8c1','3e838a','3d7379')
        for y in [64,77,90,103]:line([(22,y),(82,y+23)],'b5ded5',2)
        for x in range(34,80,8):line([(x,46),(x+25,29)],'b8dbd3',1)
    elif name=='bow':
        poly([(15,30),(58,52),(66,79),(12,100),(24,66)],'f7c1d4','b64c79','8a3b61',True)
        poly([(129,30),(86,52),(78,79),(132,100),(120,66)],'f7c1d4','b64c79','8a3b61',True)
        poly([(63,76),(75,82),(56,132),(42,119),(28,126)],'e89ebc','ad4575','923e65')
        poly([(81,76),(70,82),(88,132),(102,119),(116,126)],'f4b9cc','b85b83','923e65')
        r((58,48,86,86),7,'ffdae5','c56a91','963f69')
        line([(22,43),(50,62)],'ffe2ee',3);line([(121,43),(94,62)],'ffe2ee',3)
    elif name=='kit':
        arc((48,9,97,64),180,360,'7c487c',10);arc((50,11,95,62),180,360,'edc1df',6)
        r((13,44,131,130),14,'cfa9e2','78518d','533a68',True)
        r((10,39,134,77),12,'f0d9ef','af80c0','7c5696')
        r((59,64,85,93),5,'fff0b3','d3a14a','967039')
        r((66,72,78,84),2,'d0a8bc','80527e')
        line([(24,111),(120,111)],'e6bbdf',2);glint(29,49,.6)
    elif name=='perfume':
        r((30,54,114,133),16,'ffdece','d382a2','9b5c79',True)
        r((37,61,107,123),12,'ffe6d9','c66d8e','d58ba5')
        r((59,33,85,59),5,'fff1b2','c99c51','956f37')
        r((47,12,97,40),7,'ffefd0','b9873c','88612f')
        r((46,77,98,110),5,'fff5e6','e7c4b1','bd9881')
        line([(54,86),(89,86)],'b68169',2);star(72,97,8,'e1bb72','bd8545','a57b45');glint(43,69,.9)
    elif name=='ring':
        arc((26,37,120,135),0,360,'8e572c',18);arc((25,34,117,130),0,360,'e5b563',14)
        arc((26,34,116,129),190,330,'fff2bf',5)
        poly([(43,35),(55,15),(91,15),(103,35),(73,62)],'c5f4ff','7ab8cc','526f8a',True)
        poly([(55,15),(73,36),(91,15)],'f7ffff','b8e2ee')
        poly([(43,35),(73,36),(73,62)],'aedbe7','6ca8c4')
        poly([(73,36),(103,35),(73,62)],'e0f4fa','8ac3d7');glint(64,25,.9)
    elif name=='generator':
        r((17,35,127,130),13,'c48770','8b514c','6d3e3d',True)
        r((25,43,119,120),8,'f5d5b4','cc9e87','ae7a66')
        poly([(16,36),(39,14),(106,14),(128,36)],'f4c9aa','be7e66','a26c58')
        line([(72,44),(72,118)],'a97867',3)
        r((58,75,67,93),3,'fff0aa','c39b4d','9b7443')
        r((78,75,87,93),3,'fff0aa','c39b4d','9b7443')
        star(111,114,21,'fff2b2','df9d33','b37a2c')
    elif name=='locked':
        r((16,47,128,130),13,'dfc09a','b28866','8e6b51',True)
        poly([(16,47),(34,21),(107,21),(128,47),(72,62)],'f4dfbc','ceb08a','aa8a65')
        poly([(59,23),(79,23),(94,51),(94,130),(76,130),(76,58)],'c5a283','98795e')
        r((52,74,94,112),6,'e6ca9c','a88762','88694b')
        arc((62,58,85,86),180,360,'9d7d5a',5)
        e((69,85,77,94),'85664d','6b5341')
    else:
        star(72,70,54,'fff6c2','d19b43','a67432')
    return im.resize((N,N),Image.Resampling.LANCZOS)
names=['coin','energy','star','home','orders','book','dress','bag','spool','fabric','bow','kit','perfume','ring','generator','locked']
for name in names:raw(name,make_icon(name))
# Preserve artwork from the original project, not competitor assets.
hero=Image.open('art/hero.png').convert('RGB')
hero.thumbnail((1200,1800),Image.Resampling.LANCZOS)
raw('hero',hero)
blur=ImageOps.fit(hero,(320,640)).filter(ImageFilter.GaussianBlur(14))
raw('backdrop',blur)
client=Image.open('art/client.png').convert('RGB')
raw('client',ImageOps.fit(client,(160,160),centering=(.5,.18)))
# Two raster font atlases with Portuguese Latin-1 characters.
for name,fontpath in [('font','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),('serif','/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf')]:
    font=ImageFont.truetype(fontpath,64)
    cw,ch=88,96; img=Image.new('RGBA',(16*cw,16*ch)); d=ImageDraw.Draw(img); adv=[]
    for i in range(256):
        c=chr(i) if (32<=i<127 or 160<=i<=255) else ' '
        adv.append(float(font.getlength(c)))
        d.text(((i%16)*cw+3,(i//16)*ch+69),c,font=font,fill=(255,255,255,255),anchor='ls')
    raw(name,img); (OUT/(name+'.metrics')).write_bytes(struct.pack('<256f',*adv))
Path('res/drawable').mkdir(parents=True,exist_ok=True)
logo=Image.new('RGBA',(144,144),(70,29,53,255));logo.alpha_composite(make_icon('star').resize((144,144),Image.Resampling.LANCZOS));logo.save('res/drawable/app_icon.png')
print('Generated',len(list(OUT.iterdir())),'assets')
