using System;
using System.Collections.Generic;
using UnityEngine;

namespace Starlight.Reboot
{
    // Authored, original shaded icon artwork. No emoji fonts or competitor textures.
    internal sealed class StudioSkin
    {
        internal static readonly Color Ink = Hex(0x432031), Wine = Hex(0x65283D), Plum = Hex(0x401C34);
        internal static readonly Color Cream = Hex(0xFFF4E5), Gold = Hex(0xE5B76C), Rose = Hex(0xA94F65);
        internal static Color Hex(int value)
        { return new Color32((byte)(value >> 16), (byte)(value >> 8), (byte)value, 255); }

        readonly Dictionary<string, Sprite> cache = new Dictionary<string, Sprite>();
        internal Sprite Panel(string kind)
        {
            if (cache.TryGetValue("panel:"+kind, out var saved)) return saved;
            const int n=128;
            Color top=Hex(0xFFF8EC), bottom=Hex(0xE8C6A6), line=Hex(0xB67B46);
            if(kind=="wine") {top=Hex(0xA35472);bottom=Hex(0x4C1E3B);line=Hex(0xEBC788);}
            if(kind=="gold") {top=Hex(0xFFF1B7);bottom=Hex(0xD9973D);line=Hex(0x9D602D);}
            if(kind=="dark") {top=Hex(0x5D3145);bottom=Hex(0x311827);line=Hex(0xC9A26A);}
            if(kind=="cell") {top=Hex(0xFFF9EC);bottom=Hex(0xF0D9BE);line=Hex(0xD7B08D);}
            if(kind=="selected") {top=Hex(0xFFEDB5);bottom=Hex(0xE9AE57);line=Hex(0xB36B2F);}
            if(kind=="match") {top=Hex(0xE9FFE6);bottom=Hex(0xA9DDA3);line=Hex(0x5E9E5A);}
            var px=new Color[n*n];
            for(int y=0;y<n;y++)for(int x=0;x<n;x++){
                float dx=Mathf.Max(Mathf.Abs(x-63.5f)-38,0);
                float dy=Mathf.Max(Mathf.Abs(y-63.5f)-38,0);
                float d=25-Mathf.Sqrt(dx*dx+dy*dy);
                float a=Mathf.Clamp01(d+.5f);
                float u=y/127f;
                Color c=Color.Lerp(bottom,top,u);
                if(d<3.7f)c=Color.Lerp(line,c,Mathf.Clamp01((d-1)/2.7f));
                if(d>3.5f && d<6.2f)c=Color.Lerp(c,Color.white,.24f);
                c=Color.Lerp(c,Color.white,.12f*Mathf.Exp(-Mathf.Pow((u-.84f)*9,2)));
                c.a=a;px[y*n+x]=c;
            }
            var tex=new Texture2D(n,n,TextureFormat.RGBA32,false);tex.wrapMode=TextureWrapMode.Clamp;
            tex.SetPixels(px);tex.Apply(false,true);
            var sp=Sprite.Create(tex,new Rect(0,0,n,n),new Vector2(.5f,.5f),100,0,SpriteMeshType.FullRect,new Vector4(29,29,29,29));
            cache["panel:"+kind]=sp;return sp;
        }

        internal Sprite Fade(bool top)
        {
            string key=top?"fadeTop":"fadeBottom";
            if(cache.TryGetValue(key,out var sp))return sp;
            var t=new Texture2D(2,128,TextureFormat.RGBA32,false);
            for(int y=0;y<128;y++){
                float a=Mathf.SmoothStep(0,1,top?y/127f:1-y/127f);
                for(int x=0;x<2;x++)t.SetPixel(x,y,new Color(0.15f,.06f,.11f,a));
            }
            t.wrapMode=TextureWrapMode.Clamp;t.Apply(false,true);
            sp=Sprite.Create(t,new Rect(0,0,2,128),new Vector2(.5f,.5f));cache[key]=sp;return sp;
        }

        const int N=112;
        Color[] pixels;
        void Paint(Func<Vector2,float> sdf, int light, int dark, int outline, float shine=.08f)
        {
            Color hi=Hex(light),lo=Hex(dark),ed=Hex(outline);
            for(int y=0;y<N;y++)for(int x=0;x<N;x++){
                var q=new Vector2((x+.5f)/N,(y+.5f)/N);
                float d=sdf(q),a=Mathf.Clamp01(.5f+d*N);
                if(a<=0)continue;
                float f=Mathf.Clamp01(.15f+q.y*.65f+(1-q.x)*.25f);
                Color c=Color.Lerp(lo,hi,f);
                c=Color.Lerp(ed,c,Mathf.Clamp01(d*N/2.2f));
                c=Color.Lerp(c,Color.white,shine*Mathf.Exp(-((q.x-.34f)*(q.x-.34f)+(q.y-.72f)*(q.y-.72f))*18));
                int i=y*N+x;Color bg=pixels[i];float resultA=a+bg.a*(1-a);
                if(resultA>.00001f) {
                    c.r=(c.r*a+bg.r*bg.a*(1-a))/resultA;
                    c.g=(c.g*a+bg.g*bg.a*(1-a))/resultA;
                    c.b=(c.b*a+bg.b*bg.a*(1-a))/resultA;
                }
                c.a=resultA;pixels[i]=c;
            }
        }
        void Oval(float x,float y,float rx,float ry,int hi,int lo,int edge)
        { Paint(q=>(1-new Vector2((q.x-x)/rx,(q.y-y)/ry).magnitude)*Mathf.Min(rx,ry),hi,lo,edge,.15f); }
        void Rounded(float x,float y,float w,float h,float r,int hi,int lo,int edge)
        { Paint(q=>{var d=new Vector2(Mathf.Abs(q.x-x)-w*.5f+r,Mathf.Abs(q.y-y)-h*.5f+r);return r-(new Vector2(Mathf.Max(d.x,0),Mathf.Max(d.y,0)).magnitude+Mathf.Min(Mathf.Max(d.x,d.y),0));},hi,lo,edge); }
        void Poly(int hi,int lo,int edge,params float[] a)
        {
            var p=new Vector2[a.Length/2];for(int i=0;i<p.Length;i++)p[i]=new Vector2(a[i*2],a[i*2+1]);
            Paint(q=>{float d=2;bool inside=false;for(int i=0,j=p.Length-1;i<p.Length;j=i++){
                Vector2 u=p[j],v=p[i],e=v-u;float t=Mathf.Clamp01(Vector2.Dot(q-u,e)/Mathf.Max(.000001f,e.sqrMagnitude));
                d=Mathf.Min(d,(q-u-t*e).magnitude);
                if((u.y>q.y)!=(v.y>q.y) && q.x<(v.x-u.x)*(q.y-u.y)/(v.y-u.y)+u.x)inside=!inside;
            }return inside?d:-d;},hi,lo,edge);
        }
        void Line(float x,float y,float xx,float yy,float r,int hi,int lo,int edge)
        {var a=new Vector2(x,y);var e=new Vector2(xx-x,yy-y);Paint(q=>r-(q-a-e*Mathf.Clamp01(Vector2.Dot(q-a,e)/Mathf.Max(.000001f,e.sqrMagnitude))).magnitude,hi,lo,edge);}
        void Star(float cx,float cy,float outer,float inner,int hi,int lo,int edge)
        {var a=new float[20];for(int i=0;i<10;i++){float ang=Mathf.PI*.5f+i*Mathf.PI/5;float r=i%2==0?outer:inner;a[2*i]=cx+Mathf.Cos(ang)*r;a[2*i+1]=cy+Mathf.Sin(ang)*r;}Poly(hi,lo,edge,a);}
        internal Sprite Icon(string kind)
        {
            string k="icon:"+kind;
            if(cache.TryGetValue(k,out var saved))return saved;
            pixels=new Color[N*N];
            switch(kind)
            {
                case "coin":
                    Oval(.51f,.46f,.40f,.39f,0xE6B659,0xAA652A,0x75421D);
                    Oval(.47f,.52f,.38f,.38f,0xFFF2A4,0xD99B38,0xAD6728);
                    Oval(.47f,.52f,.29f,.29f,0xE9B252,0xFFE0A0,0xBB7730);
                    Star(.47f,.52f,.22f,.10f,0xFFF6BF,0xD89D3A,0xA86B29);
                    break;
                case "energy":
                    Poly(0xFFF3A6,0xEBA329,0xA66526,.53f,.95f,.13f,.46f,.43f,.46f,.30f,.06f,.87f,.63f,.55f,.63f,.72f,.95f);
                    break;
                case "star":
                    Star(.5f,.5f,.46f,.22f,0xFFF4B6,0xDEAA43,0x95612D);
                    Star(.48f,.54f,.27f,.12f,0xFFFDE1,0xF4C76D,0xD09A44);
                    break;
                case "home":
                    Rounded(.5f,.36f,.62f,.53f,.06f,0xFFF1D7,0xD49B78,0x995A43);
                    Poly(0xD9879D,0x913C61,0x5B2542,.05f,.55f,.5f,.95f,.95f,.55f,.84f,.47f,.5f,.74f,.16f,.47f);
                    Rounded(.5f,.27f,.19f,.31f,.035f,0xD49D69,0x84513C,0x653B34);
                    Rounded(.29f,.45f,.13f,.15f,.02f,0xBCE0DB,0x74A7AB,0x805B56);
                    break;
                case "book":
                    Rounded(.49f,.47f,.80f,.73f,.07f,0xB95B73,0x713052,0x42203A);
                    Rounded(.30f,.52f,.36f,.61f,.035f,0xFFF6DF,0xE2C6A0,0xA48168);
                    Rounded(.68f,.52f,.36f,.61f,.035f,0xFFF6DF,0xE2C6A0,0xA48168);
                    for(int j=0;j<3;j++){Line(.19f,.67f-j*.12f,.40f,.67f-j*.12f,.012f,0xC38F72,0xA67B62,0xA67B62);Line(.58f,.67f-j*.12f,.79f,.67f-j*.12f,.012f,0xC38F72,0xA67B62,0xA67B62);}
                    break;
                case "orders":
                    Rounded(.5f,.43f,.73f,.73f,.07f,0xBA705E,0x784833,0x553225);
                    Rounded(.5f,.45f,.60f,.61f,.03f,0xFFF9E8,0xE7CCAA,0xB0845D);
                    Rounded(.5f,.81f,.36f,.17f,.04f,0xFEE5A4,0xC99448,0x8B602E);
                    for(int j=0;j<3;j++){Line(.29f,.58f-j*.15f,.34f,.54f-j*.15f,.017f,0x82C7B2,0x348D79,0x348D79);Line(.34f,.54f-j*.15f,.42f,.63f-j*.15f,.018f,0x82C7B2,0x348D79,0x348D79);Line(.48f,.58f-j*.15f,.75f,.58f-j*.15f,.014f,0xCDB8A7,0xA68473,0xA68473);}
                    break;
                case "dress":
                    Poly(0xECA3B5,0x9B365A,0x62223D,.30f,.89f,.43f,.85f,.50f,.72f,.57f,.85f,.70f,.89f,.65f,.62f,.59f,.50f,.91f,.13f,.70f,.06f,.50f,.10f,.30f,.06f,.09f,.13f,.41f,.50f,.35f,.62f);
                    Poly(0xF8C4CF,0xB95075,0xA04664,.47f,.52f,.26f,.12f,.39f,.09f,.55f,.50f);
                    Poly(0xFFF2D0,0xE9C177,0xB57D45,.39f,.55f,.61f,.55f,.64f,.49f,.36f,.49f);
                    for(int j=0;j<4;j++)Oval(.34f+j*.11f,.19f+(j%2)*.09f,.018f,.018f,0xFFF5DD,0xE9CAAC,0xD9AFA3);
                    break;
                case "bag":
                    Oval(.5f,.69f,.27f,.23f,0xF5C5AB,0x985844,0x65352B);
                    Oval(.5f,.71f,.18f,.15f,0xFFF0D1,0x9D644F,0x65352B);
                    // Cut out the handle interior before painting the bag body.
                    Paint(q=>-1,0,0,0);
                    Rounded(.5f,.37f,.78f,.56f,.08f,0xD89B91,0xA15261,0x703044);
                    Rounded(.5f,.44f,.78f,.25f,.06f,0xF4C7AF,0xBE7872,0x865354);
                    Rounded(.5f,.37f,.17f,.14f,.025f,0xFFF0AB,0xC99B50,0x956831);
                    break;
                case "spool":
                    Rounded(.51f,.50f,.48f,.59f,.06f,0xE99CB4,0x973A69,0x62274C);
                    for(int i=0;i<8;i++)Line(.29f,.27f+i*.064f,.73f,.30f+i*.064f,.011f,0xF3BAD0,0xB86491,0xA54B77);
                    Oval(.51f,.22f,.33f,.10f,0xF2D2A6,0xB98253,0x815438);
                    Oval(.51f,.78f,.33f,.11f,0xFFF2CE,0xD0A475,0x94603E);
                    Oval(.51f,.78f,.115f,.045f,0x9D684B,0x59392F,0x59392F);
                    break;
                case "fabric":
                    Poly(0xBFE1DC,0x4B9D9D,0x2F646D,.12f,.26f,.68f,.16f,.89f,.37f,.89f,.70f,.35f,.87f,.12f,.64f);
                    Poly(0xD6EDE6,0x72B2AE,0x487F81,.12f,.64f,.64f,.47f,.89f,.70f,.35f,.87f);
                    Poly(0x88C5BF,0x3D8A8E,0x356C72,.64f,.47f,.64f,.18f,.89f,.37f,.89f,.70f);
                    Line(.15f,.38f,.62f,.26f,.012f,0xD8EBE7,0x9FCBC5,0x78B0B0);
                    break;
                case "bow":
                    Poly(0xF5A7BF,0xB24872,0x873650,.10f,.79f,.44f,.63f,.40f,.45f,.08f,.35f,.15f,.56f);
                    Poly(0xF5A7BF,0xB24872,0x873650,.90f,.79f,.56f,.63f,.60f,.45f,.92f,.35f,.85f,.56f);
                    Poly(0xD97EA4,0xA73F65,0x873650,.43f,.50f,.52f,.44f,.44f,.10f,.30f,.17f,.32f,.07f);
                    Poly(0xE797B4,0xB45077,0x873650,.57f,.50f,.48f,.44f,.57f,.10f,.70f,.17f,.68f,.07f);
                    Rounded(.5f,.55f,.20f,.24f,.055f,0xFFD0DF,0xBD567C,0x86395C);
                    break;
                case "kit":
                    Rounded(.51f,.42f,.78f,.58f,.065f,0xCFA9E2,0x76518F,0x4B346C);
                    Rounded(.51f,.60f,.82f,.26f,.05f,0xEBD0ED,0xA97BBB,0x785482);
                    Rounded(.51f,.49f,.18f,.16f,.035f,0xFFF1BD,0xD4A45D,0x8E6537);
                    Line(.35f,.78f,.68f,.78f,.035f,0xF7DA9F,0xCA9454,0x9D663F);
                    break;
                case "heart":
                    Oval(.30f,.63f,.24f,.25f,0xF5B1BE,0xB84A71,0x7F3052);
                    Oval(.70f,.63f,.24f,.25f,0xF5B1BE,0xB84A71,0x7F3052);
                    Poly(0xF4A9BD,0xAA365F,0x7F3052,.08f,.60f,.50f,.13f,.92f,.60f,.71f,.72f,.50f,.57f,.29f,.72f);
                    break;
                default:Star(.5f,.5f,.43f,.20f,0xFFF4C8,0xCE9A4C,0x966139);break;
            }
            var tex=new Texture2D(N,N,TextureFormat.RGBA32,false);tex.SetPixels(pixels);
            tex.wrapMode=TextureWrapMode.Clamp;tex.Apply(false,true);pixels=null;
            var result=Sprite.Create(tex,new Rect(0,0,N,N),new Vector2(.5f,.5f));
            cache[k]=result;return result;
        }
    }
}
