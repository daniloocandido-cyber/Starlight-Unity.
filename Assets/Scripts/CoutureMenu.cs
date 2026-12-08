using System;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.Events;

namespace StarlightUnity
{
    // Dedicated portrait layout. Original vector-like artwork, no competitor assets.
    public sealed class CoutureMenu
    {
        readonly GameController game;
        readonly Font font;
        readonly RectTransform root, safe;
        readonly Sprite pill, panel, sheen;
        readonly Text money, stars, energy, lookTitle, progress;
        readonly Image[] looks=new Image[3];
        readonly Color ink=new Color(.19f,.12f,.14f), ivory=new Color(1f,.97f,.92f), gold=new Color(.82f,.59f,.31f), wine=new Color(.42f,.12f,.24f);
        public CoutureMenu(RectTransform parent,GameController controller,Font uiFont)
        {
            game=controller;font=uiFont;
            pill=Rounded(96,44);panel=Rounded(96,23);sheen=Gradient();
            root=Rect("COUTURE | main screen",parent,0,0,1,1);
            safe=Rect("Safe area",root,0,0,1,1);
            var topShade=ImageAt(root,"Soft top shade",0,.79f,1,1,new Color(.13f,.06f,.08f,.70f),sheen);
            topShade.raycastTarget=false;
            var brand=TextAt(safe,"S T A R L I G H T",.05f,.927f,.95f,.977f,42,ivory,TextAnchor.MiddleCenter,FontStyle.Bold);
            TextAt(safe,"A T E L I Ê   A U R O R A",.10f,.901f,.90f,.932f,23,new Color(1f,.82f,.53f),TextAnchor.MiddleCenter);
            money=Metric("COINS",.04f,.34f,"coin");stars=Metric("ESTRELAS",.35f,.65f,"star");energy=Metric("ENERGIA",.66f,.96f,"bolt");
            // Light editorial side labels keep the central silhouette completely unobstructed.
            var chapter=ImageAt(safe,"Collection label",.035f,.737f,.29f,.802f,new Color(.18f,.10f,.13f,.72f),panel);
            chapter.raycastTarget=false;
            TextAt(chapter.rectTransform,"COLEÇÃO 01",.06f,.48f,.94f,.94f,20,ivory,TextAnchor.MiddleCenter,FontStyle.Bold);
            TextAt(chapter.rectTransform,"Lia Moraes",.06f,.04f,.94f,.51f,23,new Color(1f,.81f,.62f),TextAnchor.MiddleCenter);
            Tool("hair","Cabelo",.61f,game.ChangeHair);
            Tool("camera","Foto",.48f,game.TakePhoto);
            var footer=ImageAt(safe,"Ivory wardrobe console",.025f,.09f,.975f,.305f,ivory,panel);
            Shadow(footer,new Color(.10f,.04f,.06f,.48f),new Vector2(0,-7));
            var f=footer.rectTransform;
            TextAt(f,"G U A R D A - R O U P A",.045f,.78f,.63f,.96f,23,wine,TextAnchor.MiddleLeft,FontStyle.Bold);
            lookTitle=TextAt(f,"",.04f,.61f,.96f,.80f,39,ink,TextAnchor.MiddleLeft,FontStyle.Bold);
            for(int i=0;i<3;i++)
            {
                int index=i;float left=.04f+i*.309f;
                var card=ImageAt(f,"Look "+i,left,.115f,left+.302f,.59f,new Color(.93f,.88f,.83f),panel);
                looks[i]=card;
                ButtonAt(card,()=>game.SelectOutfit(index));
                var icon=ImageAt(card.rectTransform,"Original fashion icon",.27f,.30f,.73f,.95f,Color.white,Icon(i==0?"shirt":i==1?"dress":"jacket"));
                icon.preserveAspect=true;icon.raycastTarget=false;
                TextAt(card.rectTransform,new[]{"Casual","Gala","Rebelde"}[i],.02f,.015f,.98f,.32f,25,ink,TextAnchor.MiddleCenter,FontStyle.Bold);
            }
            progress=TextAt(f,"",.045f,.01f,.955f,.11f,21,wine,TextAnchor.MiddleCenter);
            var bar=ImageAt(safe,"Main navigation",0,0,1,.085f,new Color(.22f,.09f,.16f,.98f),panel);
            Nav(bar.rectTransform,0,"book","História",Section.Story);
            Nav(bar.rectTransform,1,"bag","Pedidos",Section.Merge);
            Nav(bar.rectTransform,2,"dress","Moda",Section.Wardrobe);
            Nav(bar.rectTransform,3,"heart","Social",Section.Social);
            SetVisible(false);
        }
        public void SetVisible(bool show)
        {
            root.gameObject.SetActive(show);
            if(!show)return;
            var s=Screen.safeArea;
            if(Screen.width>0 && Screen.height>0){
                safe.anchorMin=new Vector2(s.xMin/Screen.width,s.yMin/Screen.height);
                safe.anchorMax=new Vector2(s.xMax/Screen.width,s.yMax/Screen.height);
                safe.offsetMin=safe.offsetMax=Vector2.zero;
            }
        }
        public void Refresh()
        {
            money.text=game.State.coins.ToString();stars.text=game.State.stars.ToString();energy.text=game.State.energy.ToString();
            lookTitle.text=GameController.Outfits[game.State.costume];
            progress.text="Look "+(game.State.costume+1)+" de 3   •   deslize sobre Lia para girar";
            for(int i=0;i<looks.Length;i++) looks[i].color=i==game.State.costume?new Color(.98f,.79f,.52f):new Color(.94f,.89f,.85f);
        }
        Text Metric(string label,float x0,float x1,string iconName)
        {
            var bg=ImageAt(safe,label,x0,.833f,x1,.895f,new Color(.18f,.095f,.13f,.88f),pill);
            var i=ImageAt(bg.rectTransform,"Icon",.055f,.16f,.28f,.84f,Color.white,Icon(iconName));
            i.preserveAspect=true;i.raycastTarget=false;
            TextAt(bg.rectTransform,label,.34f,.52f,.96f,.94f,17,new Color(1f,.81f,.57f),TextAnchor.MiddleLeft);
            return TextAt(bg.rectTransform,"",.34f,.03f,.96f,.58f,34,ivory,TextAnchor.MiddleLeft,FontStyle.Bold);
        }
        void Tool(string symbol,string label,float y,UnityAction action)
        {
            var b=ImageAt(safe,label,.815f,y,.97f,y+.106f,new Color(.98f,.94f,.87f,.94f),panel);
            Shadow(b,new Color(.12f,.06f,.09f,.25f),new Vector2(0,-4)); ButtonAt(b,action);
            var i=ImageAt(b.rectTransform,"Icon",.18f,.31f,.82f,.93f,Color.white,Icon(symbol));
            i.preserveAspect=true;i.raycastTarget=false;
            TextAt(b.rectTransform,label,.02f,.015f,.98f,.32f,23,ink,TextAnchor.MiddleCenter,FontStyle.Bold);
        }
        void Nav(RectTransform parent,int index,string icon,string label,Section page)
        {
            float x=index*.25f;
            var b=ImageAt(parent,label,x+.012f,.07f,x+.238f,.93f,page==Section.Wardrobe?new Color(.62f,.30f,.29f):new Color(.22f,.09f,.16f),panel);
            ButtonAt(b,()=>game.Navigate(page));
            var i=ImageAt(b.rectTransform,"Icon",.30f,.36f,.70f,.94f,Color.white,Icon(icon));i.preserveAspect=true;i.raycastTarget=false;
            TextAt(b.rectTransform,label,0,0,1,.38f,25,ivory,TextAnchor.MiddleCenter,FontStyle.Bold);
        }
        RectTransform Rect(string name,Transform p,float x,float y,float xx,float yy)
        {
            var r=new GameObject(name,typeof(RectTransform)).GetComponent<RectTransform>();
            r.SetParent(p,false);r.anchorMin=new Vector2(x,y);r.anchorMax=new Vector2(xx,yy);r.offsetMin=r.offsetMax=Vector2.zero;return r;
        }
        Image ImageAt(RectTransform p,string name,float x,float y,float xx,float yy,Color c,Sprite sprite)
        {
            var i=Rect(name,p,x,y,xx,yy).gameObject.AddComponent<Image>();i.sprite=sprite;i.color=c;
            if(sprite==panel||sprite==pill)i.type=Image.Type.Sliced;
            i.raycastTarget=false;return i;
        }
        Text TextAt(RectTransform p,string value,float x,float y,float xx,float yy,int size,Color c,TextAnchor align,FontStyle style=FontStyle.Normal)
        {
            var t=Rect("Label "+value,p,x,y,xx,yy).gameObject.AddComponent<Text>();t.font=font;t.text=value;t.color=c;t.fontSize=size;t.fontStyle=style;t.alignment=align;
            t.resizeTextForBestFit=true;t.resizeTextMinSize=Mathf.Max(13,size-9);t.resizeTextMaxSize=size;t.raycastTarget=false;return t;
        }
        void ButtonAt(Image i,UnityAction action) { i.raycastTarget=true;var b=i.gameObject.AddComponent<Button>();b.targetGraphic=i;b.onClick.AddListener(action); }
        void Shadow(Image i,Color c,Vector2 d){var s=i.gameObject.AddComponent<Shadow>();s.effectColor=c;s.effectDistance=d;}
        Sprite Rounded(int n,int radius)
        {
            var tex=new Texture2D(n,n,TextureFormat.RGBA32,false);tex.wrapMode=TextureWrapMode.Clamp;var px=new Color[n*n];
            for(int y=0;y<n;y++)for(int x=0;x<n;x++){
                float dx=Mathf.Max(Mathf.Abs(x-(n-1)*.5f)-(n*.5f-radius),0);
                float dy=Mathf.Max(Mathf.Abs(y-(n-1)*.5f)-(n*.5f-radius),0);
                px[y*n+x]=new Color(1,1,1,Mathf.Clamp01(radius-Mathf.Sqrt(dx*dx+dy*dy)));
            }tex.SetPixels(px);tex.Apply(false,true);
            return Sprite.Create(tex,new Rect(0,0,n,n),new Vector2(.5f,.5f),100,0,SpriteMeshType.FullRect,new Vector4(radius,radius,radius,radius));
        }
        Sprite Gradient()
        {
            var t=new Texture2D(2,64,TextureFormat.RGBA32,false);for(int y=0;y<64;y++)for(int x=0;x<2;x++)t.SetPixel(x,y,new Color(1,1,1,Mathf.SmoothStep(0,1,y/63f)));
            t.wrapMode=TextureWrapMode.Clamp;t.Apply(false,true);return Sprite.Create(t,new Rect(0,0,2,64),new Vector2(.5f,.5f));
        }
        readonly System.Collections.Generic.Dictionary<string,Sprite> icons=new System.Collections.Generic.Dictionary<string,Sprite>();
        Sprite Icon(string name)
        {
            if(icons.TryGetValue(name,out var cached))return cached;
            const int n=96;var px=new Color[n*n];
            Color edge=new Color(.32f,.15f,.15f), top=new Color(1f,.91f,.61f), bottom=new Color(.76f,.42f,.23f);
            Vector2[] shape=null;
            switch(name){
                case "bolt":shape=Poly(.56f,.92f,.20f,.44f,.47f,.44f,.39f,.08f,.80f,.59f,.54f,.59f);break;
                case "star":shape=new Vector2[10];for(int i=0;i<10;i++){float a=Mathf.PI*.5f+i*Mathf.PI/5;float r=i%2==0?.43f:.20f;shape[i]=new Vector2(.5f+Mathf.Cos(a)*r,.5f+Mathf.Sin(a)*r);}break;
                case "coin":shape=Circle(.5f,.5f,.38f,40);break;
                case "dress":shape=Poly(.32f,.91f,.42f,.84f,.58f,.84f,.68f,.91f,.61f,.61f,.63f,.53f,.87f,.12f,.13f,.12f,.37f,.53f,.39f,.61f);break;
                case "shirt":shape=Poly(.32f,.86f,.43f,.78f,.57f,.78f,.68f,.86f,.91f,.65f,.78f,.46f,.68f,.55f,.68f,.13f,.32f,.13f,.32f,.55f,.22f,.46f,.09f,.65f);break;
                case "jacket":shape=Poly(.30f,.88f,.43f,.85f,.50f,.69f,.57f,.85f,.70f,.88f,.86f,.68f,.79f,.13f,.62f,.13f,.62f,.32f,.38f,.32f,.38f,.13f,.21f,.13f,.14f,.68f);break;
                case "bag":shape=Poly(.20f,.65f,.30f,.65f,.30f,.79f,.38f,.89f,.62f,.89f,.70f,.79f,.70f,.65f,.80f,.65f,.88f,.14f,.12f,.14f);break;
                case "book":shape=Poly(.10f,.81f,.43f,.81f,.50f,.74f,.57f,.81f,.90f,.81f,.90f,.21f,.57f,.21f,.50f,.14f,.43f,.21f,.10f,.21f);break;
                case "heart":shape=Poly(.50f,.09f,.14f,.47f,.08f,.66f,.20f,.85f,.36f,.89f,.50f,.75f,.64f,.89f,.80f,.85f,.92f,.66f,.86f,.47f);break;
                case "camera":shape=Poly(.10f,.69f,.33f,.69f,.39f,.82f,.61f,.82f,.67f,.69f,.90f,.69f,.90f,.20f,.10f,.20f);break;
                case "hair":shape=Poly(.15f,.32f,.14f,.66f,.24f,.87f,.48f,.94f,.73f,.87f,.87f,.66f,.85f,.32f,.77f,.12f,.63f,.35f,.64f,.65f,.52f,.76f,.36f,.60f,.37f,.34f,.24f,.12f);break;
                default:shape=Circle(.5f,.5f,.4f,40);break;
            }
            for(int y=0;y<n;y++)for(int x=0;x<n;x++){
                var q=new Vector2((x+.5f)/n,(y+.5f)/n);float dist=2;bool inside=false;
                for(int j=0,k=shape.Length-1;j<shape.Length;k=j++){
                    var a=shape[k];var b=shape[j];var d=b-a;float u=Mathf.Clamp01(Vector2.Dot(q-a,d)/Mathf.Max(.0001f,d.sqrMagnitude));dist=Mathf.Min(dist,(q-a-u*d).magnitude);
                    if((a.y>q.y)!=(b.y>q.y)&&q.x<(b.x-a.x)*(q.y-a.y)/(b.y-a.y)+a.x)inside=!inside;
                }
                float alpha=Mathf.Clamp01(.5f+(inside?dist:-dist)*n);
                var c=Color.Lerp(bottom,top,Mathf.Clamp01(q.y*.95f+.09f*Mathf.Sin(q.x*10)));
                if(dist<.024f)c=Color.Lerp(edge,c,dist/.024f);
                if(inside && name=="camera" && (q-new Vector2(.5f,.44f)).magnitude<.17f)c=Color.Lerp(edge,new Color(.57f,.76f,.79f),Mathf.Clamp01(q.y));
                if(inside && name=="coin" && Mathf.Abs((q-new Vector2(.5f,.5f)).magnitude-.27f)<.019f)c=edge;
                if(inside && (name=="book"||name=="jacket") && Mathf.Abs(q.x-.5f)<.013f)c=edge;
                c.a=alpha;px[y*n+x]=c;
            }
            var t=new Texture2D(n,n,TextureFormat.RGBA32,false);t.SetPixels(px);t.Apply(false,true);
            var sp=Sprite.Create(t,new Rect(0,0,n,n),new Vector2(.5f,.5f));icons.Add(name,sp);return sp;
        }
        Vector2[] Poly(params float[] a){var p=new Vector2[a.Length/2];for(int i=0;i<p.Length;i++)p[i]=new Vector2(a[2*i],a[2*i+1]);return p;}
        Vector2[] Circle(float x,float y,float r,int n){var p=new Vector2[n];for(int i=0;i<n;i++){float a=2*Mathf.PI*i/n;p[i]=new Vector2(x+Mathf.Cos(a)*r,y+Mathf.Sin(a)*r);}return p;}
    }
}
