using System;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using UnityEngine.Events;
using Random = UnityEngine.Random;

namespace Starlight.Reboot
{
    public sealed class StudioGame : MonoBehaviour
    {
        [Serializable] sealed class StudioSave
        {
            public int coins=250, energy=60, stars=8, delivered=0, chapter=0, line=0;
            public bool favorite=false, storyReward=false;
            public int[] board=new int[56];
            public int[] orders=new int[3];
            public long energyClock=0;
        }
        enum Page { Home, Orders, Looks, Story }
        const string SaveKey="Starlight.Reboot.1";
        const int MaxEnergy=100;
        const int RegenSeconds=90;
        static readonly int[] OrderCoins={0,0,15,30,55,90,140};
        static readonly string[] ItemNames={"","Carretel","Tecido","Laço","Kit de costura","Bolsa","Vestido"};
        static readonly string[] ItemArt={"","spool","fabric","bow","kit","bag","dress"};
        static readonly string[] StoryLines={
            "Uma nova manhã no Ateliê Aurora. Depois de meses de trabalho, Lia recebe seu primeiro convite para apresentar uma coleção.",
            "Helena: Temos uma cliente esperando um figurino para a estreia. Se acertarmos esse pedido, as portas da cidade se abrem.",
            "Lia: Então vamos fazer com que cada detalhe conte. A primeira coleção começa hoje."
        };
        StudioSave save;
        StudioSkin skin;
        Font font;
        Texture2D artwork;
        RectTransform root, safe, screen;
        Page page;
        int selected=-1;
        string message="";
        Rect lastSafe;
        int lastW,lastH;
        // Fase 1: arrastar, animações e energia
        Image[] cellImages=new Image[56];
        Image[] cellIcons=new Image[56];
        int popCell=-1;
        int dragFrom=-1;
        RectTransform ghost;
        Text energyAmount, energyLabel;
        float clockTimer;
        static Color Cream=>StudioSkin.Cream;
        static Color Ink=>StudioSkin.Ink;
        static Color Gold=>StudioSkin.Gold;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Bootstrap()
        {
            if(FindFirstObjectByType<StudioGame>()==null)
                new GameObject("Starlight - Reboot").AddComponent<StudioGame>();
        }
        void Awake()
        {
            Application.targetFrameRate=60;
            Screen.orientation=ScreenOrientation.Portrait;
            QualitySettings.vSyncCount=0;
            font=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            artwork=Resources.Load<Texture2D>("Art/LiaAurora");
            skin=new StudioSkin();
            Load();
            var cameraObject=new GameObject("Studio clear camera",typeof(Camera));
            cameraObject.transform.SetParent(transform,false);
            var cam=cameraObject.GetComponent<Camera>();
            cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=StudioSkin.Plum;cam.cullingMask=0;
            if(FindFirstObjectByType<EventSystem>()==null)
            {
                var es=new GameObject("Studio touch",typeof(EventSystem),typeof(StandaloneInputModule));
                es.transform.SetParent(transform,false);
            }
            // Evita que um toque rápido seja entendido como arrastar em telas de alta densidade.
            var esys=FindFirstObjectByType<EventSystem>();
            if(esys!=null)esys.pixelDragThreshold=Mathf.Max(18,(int)(Screen.dpi/12f));
            var obj=new GameObject("Studio native UI",typeof(RectTransform),typeof(Canvas),typeof(CanvasScaler),typeof(GraphicRaycaster));
            obj.transform.SetParent(transform,false);
            var canvas=obj.GetComponent<Canvas>();canvas.renderMode=RenderMode.ScreenSpaceOverlay;
            var scaler=obj.GetComponent<CanvasScaler>();
            scaler.uiScaleMode=CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution=new Vector2(1080,1920);
            scaler.screenMatchMode=CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight=.5f;
            root=obj.GetComponent<RectTransform>();
            var background=ImageAt(root,"Base",0,0,1,1,StudioSkin.Plum);
            safe=RectAt(root,"Safe area",0,0,1,1);
            ApplySafeArea();
            page=Page.Home;Draw();
        }
        void Update()
        {
            if(lastW!=Screen.width || lastH!=Screen.height || lastSafe!=Screen.safeArea)ApplySafeArea();
            if(Input.GetKeyDown(KeyCode.Escape) && page!=Page.Home && dragFrom<0)Navigate(Page.Home);
            clockTimer+=Time.unscaledDeltaTime;
            if(clockTimer>=1f){clockTimer=0;TickEnergy();}
        }
        static long Now(){return DateTimeOffset.UtcNow.ToUnixTimeSeconds();}
        void TickEnergy()
        {
            long now=Now();
            if(save.energyClock<=0 || save.energyClock>now)save.energyClock=now;
            if(save.energy>=MaxEnergy){save.energyClock=now;UpdateEnergyText(now);return;}
            long gained=(now-save.energyClock)/RegenSeconds;
            if(gained>0)
            {
                save.energy=(int)Mathf.Min(MaxEnergy,save.energy+gained);
                save.energyClock+=gained*RegenSeconds;
                Persist();
            }
            UpdateEnergyText(now);
        }
        void UpdateEnergyText(long now)
        {
            if(energyAmount!=null)energyAmount.text=save.energy.ToString();
            if(energyLabel==null)return;
            if(save.energy>=MaxEnergy){energyLabel.text="Energia cheia";return;}
            long left=RegenSeconds-(now-save.energyClock);
            if(left<0)left=0;
            energyLabel.text="+1 em "+(left/60)+":"+(left%60).ToString("00");
        }
        void ApplySafeArea()
        {
            lastSafe=Screen.safeArea;lastW=Screen.width;lastH=Screen.height;
            if(lastW<=0 || lastH<=0)return;
            safe.anchorMin=new Vector2(lastSafe.xMin/lastW,lastSafe.yMin/lastH);
            safe.anchorMax=new Vector2(lastSafe.xMax/lastW,lastSafe.yMax/lastH);
            safe.offsetMin=safe.offsetMax=Vector2.zero;
        }
        void Load()
        {
            try {save=JsonUtility.FromJson<StudioSave>(PlayerPrefs.GetString(SaveKey,""));}catch{save=null;}
            if(save==null || save.board==null || save.board.Length!=56)
            {
                save=new StudioSave();
                int[] starter={1,1,2,2,1,0,3,2,1,0,1,2,0,0,1,1,3,0,1,0,2};
                Array.Copy(starter,save.board,starter.Length);
            }
            if(save.orders==null || save.orders.Length!=3)save.orders=new int[3];
            for(int k=0;k<3;k++)if(save.orders[k]<2 || save.orders[k]>6)save.orders[k]=NewOrder();
            // Pedidos iniciais mais fáceis para quem está começando.
            if(save.delivered==0 && save.orders[0]>3)save.orders[0]=2;
            if(save.energyClock<=0)save.energyClock=Now();
            save.coins=Mathf.Max(0,save.coins);save.energy=Mathf.Clamp(save.energy,0,MaxEnergy+50);
            save.stars=Mathf.Max(0,save.stars);save.line=Mathf.Clamp(save.line,0,StoryLines.Length-1);
        }
        void Persist(){PlayerPrefs.SetString(SaveKey,JsonUtility.ToJson(save));PlayerPrefs.Save();}
        void OnApplicationPause(bool pause){if(pause)Persist();}
        void OnApplicationQuit(){Persist();}
        void Navigate(Page p){page=p;selected=-1;message="";Draw();}
        void Changed(string text){message=text;Persist();Draw();}
        static int NewOrder()
        {
            float r=Random.value;
            if(r<.25f)return 2; if(r<.55f)return 3; if(r<.80f)return 4; if(r<.93f)return 5; return 6;
        }
        static int OrderStars(int level){return level>=5?3:level>=3?2:1;}

        // Absolute design positions are converted into anchors; the safe-area layout scales on tall phones.
        RectTransform RectAt(Transform parent,string name,float x,float y,float w,float h)
        {
            var r=new GameObject(name,typeof(RectTransform)).GetComponent<RectTransform>();
            r.SetParent(parent,false);
            r.anchorMin=new Vector2(x,1-y-h);r.anchorMax=new Vector2(x+w,1-y);
            r.offsetMin=r.offsetMax=Vector2.zero;return r;
        }
        RectTransform Place(Transform parent,string name,float x,float y,float w,float h)
        {return RectAt(parent,name,x/1080f,y/1920f,w/1080f,h/1920f);}
        Image ImageAt(Transform parent,string name,float x,float y,float w,float h,Color color,Sprite sprite=null)
        {
            var i=RectAt(parent,name,x,y,w,h).gameObject.AddComponent<Image>();
            i.sprite=sprite;i.color=color;i.raycastTarget=false;return i;
        }
        Image Panel(Transform parent,string name,float x,float y,float w,float h,string style,bool shadow=true)
        {
            var r=Place(parent,name,x,y,w,h);var i=r.gameObject.AddComponent<Image>();
            i.sprite=skin.Panel(style);i.type=Image.Type.Sliced;i.raycastTarget=false;
            if(shadow){var sh=i.gameObject.AddComponent<Shadow>();sh.effectColor=new Color(.13f,.04f,.09f,.35f);sh.effectDistance=new Vector2(0,-7);}
            return i;
        }
        Text Label(Transform parent,string name,string value,float x,float y,float w,float h,int size,Color color,TextAnchor alignment=TextAnchor.MiddleLeft,bool bold=false)
        {return LabelRelative(parent,name,value,x/1080f,y/1920f,w/1080f,h/1920f,size,color,alignment,bold);}
        Text LabelRelative(Transform parent,string name,string value,float x,float y,float w,float h,int size,Color color,TextAnchor alignment,bool bold=false)
        {
            var t=RectAt(parent,name,x,y,w,h).gameObject.AddComponent<Text>();
            t.font=font;t.fontSize=size;t.fontStyle=bold?FontStyle.Bold:FontStyle.Normal;t.color=color;t.text=value;t.alignment=alignment;
            t.resizeTextForBestFit=true;t.resizeTextMinSize=Mathf.Max(15,size-12);t.resizeTextMaxSize=size;
            t.horizontalOverflow=HorizontalWrapMode.Wrap;t.verticalOverflow=VerticalWrapMode.Truncate;t.raycastTarget=false;return t;
        }
        Image Icon(Transform parent,string art,float x,float y,float w,float h)
        {var i=ImageAt(parent,"Original "+art,x,y,w,h,Color.white,skin.Icon(art));i.preserveAspect=true;return i;}
        void MakeButton(Image image,UnityAction act)
        {
            image.raycastTarget=true;var button=image.gameObject.AddComponent<Button>();button.targetGraphic=image;
            var colors=button.colors;colors.highlightedColor=new Color(1f,.95f,.91f);colors.pressedColor=new Color(.83f,.76f,.75f);
            colors.fadeDuration=.09f;button.colors=colors;button.onClick.AddListener(act);
        }
        void Art(Transform parent,float x,float y,float w,float h,bool fit)
        {
            var r=Place(parent,"Lia - original illustrated art",x,y,w,h);
            if(artwork==null){LabelRelative(r,"missing","Ateliê Aurora",0,0,1,1,45,Cream,TextAnchor.MiddleCenter);return;}
            var back=r.gameObject.AddComponent<RawImage>();back.texture=artwork;back.color=fit?new Color(.48f,.37f,.36f):Color.white;back.raycastTarget=false;
            if(fit)
            {
                var a=RectAt(r,"Art full composition",0,0,1,1);
                var raw=a.gameObject.AddComponent<RawImage>();raw.texture=artwork;raw.raycastTarget=false;
                var fitter=a.gameObject.AddComponent<AspectRatioFitter>();
                fitter.aspectMode=AspectRatioFitter.AspectMode.FitInParent;fitter.aspectRatio=artwork.width/(float)artwork.height;
            }
        }
        void Draw()
        {
            if(screen!=null){screen.gameObject.SetActive(false);Destroy(screen.gameObject);}
            screen=RectAt(safe,page.ToString(),0,0,1,1);
            energyAmount=null;energyLabel=null;
            Array.Clear(cellImages,0,cellImages.Length);Array.Clear(cellIcons,0,cellIcons.Length);
            if(page==Page.Home)Home();
            else if(page==Page.Orders)Orders();
            else if(page==Page.Looks)Looks();
            else Story();
            Top();
            Navigation();
            if(popCell>=0 && popCell<cellIcons.Length && cellIcons[popCell]!=null)cellIcons[popCell].gameObject.AddComponent<Pop>();
            popCell=-1;
            UpdateEnergyText(Now());
        }
        void Top()
        {
            ImageAt(screen,"Top scrim",0,0,1,.20f,Color.white,skin.Fade(true));
            var brand=Label(screen,"Brand","S T A R L I G H T",60,25,960,80,59,Cream,TextAnchor.MiddleCenter,true);
            var outline=brand.gameObject.AddComponent<Outline>();outline.effectColor=new Color(.19f,.07f,.09f,.75f);outline.effectDistance=new Vector2(1,-2);
            Label(screen,"Sub brand","A T E L I Ê   A U R O R A",80,100,920,43,25,Gold,TextAnchor.MiddleCenter,true);
            var energyTexts=Counter("energy",save.energy,"Energia",36);
            energyLabel=energyTexts[0];energyAmount=energyTexts[1];
            Counter("coin",save.coins,"Moedas",377);
            Counter("star",save.stars,"Estrelas",718);
        }
        Text[] Counter(string icon,int value,string label,float x)
        {
            var p=Panel(screen,label,x,155,326,91,"dark");
            Icon(p.transform,icon,.025f,.06f,.29f,.88f);
            var a=LabelRelative(p.transform,label,label,.34f,.08f,.63f,.31f,22,Gold,TextAnchor.MiddleLeft);
            var b=LabelRelative(p.transform,"Amount",value.ToString("N0",System.Globalization.CultureInfo.GetCultureInfo("pt-BR")),.34f,.36f,.63f,.59f,39,Cream,TextAnchor.MiddleLeft,true);
            return new[]{a,b};
        }
        void Navigation()
        {
            var dock=Panel(screen,"Navigation bar",18,1748,1044,151,"dark");
            Nav(dock.transform,Page.Home,"home","Início",0);
            Nav(dock.transform,Page.Orders,"orders","Pedidos",1);
            Nav(dock.transform,Page.Looks,"dress","Moda",2);
            Nav(dock.transform,Page.Story,"book","História",3);
        }
        void Nav(Transform dock,Page p,string icon,string caption,int index)
        {
            var im=ImageAt(dock,"Nav "+caption,.018f+index*.246f,.055f,.23f,.89f,Color.white,skin.Panel(p==page?"gold":"wine"));
            im.type=Image.Type.Sliced;MakeButton(im,()=>Navigate(p));
            Icon(im.transform,icon,.29f,.035f,.42f,.65f);
            LabelRelative(im.transform,"Label",caption,.01f,.67f,.98f,.30f,29,p==page?Ink:Cream,TextAnchor.MiddleCenter,true);
        }
        void Home()
        {
            // The hero art is an actual embedded game asset, not a mockup of the UI.
            Art(screen,0,230,1080,1440,true);
            ImageAt(screen,"Bottom vignette",0,.69f,1,.25f,Color.white,skin.Fade(false));
            Label(screen,"Collection","COLEÇÃO 01",45,285,360,51,26,Gold,TextAnchor.MiddleLeft,true);
            Label(screen,"Name","Lia Moraes",43,1378,920,87,62,Cream,TextAnchor.MiddleLeft,true);
            Label(screen,"Role","Estilista em ascensão",48,1451,900,63,34,Gold,TextAnchor.MiddleLeft);
            FloatButton("book","História",44,610,()=>Navigate(Page.Story));
            FloatButton("dress","Moda",894,813,()=>Navigate(Page.Looks));
            var start=Panel(screen,"Primary action",54,1530,972,175,"gold");
            MakeButton(start,()=>Navigate(Page.Orders));
            Icon(start.transform,"orders",.035f,.12f,.19f,.75f);
            LabelRelative(start.transform,"Title","JOGAR PEDIDOS",.24f,.13f,.71f,.43f,48,Ink,TextAnchor.MiddleLeft,true);
            LabelRelative(start.transform,"Hint","Combine peças e crie sua coleção",.24f,.55f,.71f,.31f,27,Ink,TextAnchor.MiddleLeft);
        }
        void FloatButton(string icon,string caption,float x,float y,UnityAction act)
        {
            var p=Panel(screen,caption,x,y,140,160,"wine");
            MakeButton(p,act);Icon(p.transform,icon,.13f,.05f,.74f,.69f);
            LabelRelative(p.transform,"Caption",caption,.025f,.72f,.95f,.25f,25,Cream,TextAnchor.MiddleCenter,true);
        }
        void Orders()
        {
            ImageAt(screen,"Board backdrop",0,0,1,1,StudioSkin.Hex(0x562D43));
            Label(screen,"Page heading","PEDIDOS DO ATELIÊ",55,268,970,77,48,Cream,TextAnchor.MiddleLeft,true);
            for(int k=0;k<3;k++)OrderCard(k);
            Panel(screen,"Board gold frame",24,537,1032,1034,"gold");
            int selectedValue=selected>=0?save.board[selected]:0;
            for(int i=0;i<save.board.Length;i++)
            {
                int idx=i;int v=Mathf.Clamp(save.board[i],0,6);int col=i%7,row=i/7;
                string style=selected==i?"selected":(selectedValue>0 && selectedValue<6 && v==selectedValue?"match":"cell");
                var cell=Panel(screen,"Cell "+i,38+col*144,551+row*126,138,120,style,false);
                MakeButton(cell,()=>TapCell(idx));
                var drag=cell.gameObject.AddComponent<CellDrag>();drag.game=this;drag.index=idx;
                cellImages[i]=cell;
                if(v>0){cellIcons[i]=Icon(cell.transform,ItemArt[v],.08f,.01f,.84f,.82f);
                    LabelRelative(cell.transform,"Level",v.ToString(),.69f,.69f,.27f,.28f,22,Ink,TextAnchor.MiddleCenter,true);}
            }
            string current=selected>=0 && save.board[selected]>0?ItemNames[Mathf.Clamp(save.board[selected],1,6)]:"Toque em duas peças iguais para combinar.";
            Label(screen,"Feedback",string.IsNullOrEmpty(message)?current:message,40,1584,1000,65,29,Cream,TextAnchor.MiddleCenter);
            var gen=Panel(screen,"Generate item",55,1651,970,80,"wine");
            MakeButton(gen,Generate);
            Icon(gen.transform,"spool",.04f,.04f,.13f,.92f);
            LabelRelative(gen.transform,"Generator text","CRIAR PEÇA   ·   1 ENERGIA",.19f,.04f,.78f,.92f,33,Cream,TextAnchor.MiddleCenter,true);
        }
        void Generate()
        {
            if(save.energy==0){Changed("Sem energia.");return;}
            int empty=Array.FindIndex(save.board,x=>x==0);
            if(empty<0){Changed("Tabuleiro cheio. Combine peças.");return;}
            if(save.energy>=MaxEnergy)save.energyClock=Now();
            int lvl=Random.value<.12f?2:1;
            save.board[empty]=lvl;save.energy--;selected=-1;popCell=empty;
            Changed(lvl==2?"Sorte! Saiu um tecido.":"Novo carretel no tabuleiro.");
        }
        void TapCell(int i)
        {
            if(i<0||i>=save.board.Length)return;
            if(selected==i){selected=-1;message="";Draw();return;}
            if(selected<0){if(save.board[i]>0){selected=i;message="";Draw();}return;}
            int a=save.board[selected],b=save.board[i];
            if(a>0&&(b==0||(a==b&&b<6))){MovePiece(selected,i);return;}
            if(save.board[i]>0){selected=i;message="";Draw();return;}
            selected=-1;message="";Draw();
        }
        // Move, combina ou troca duas casas (usado por toque e por arrastar).
        void MovePiece(int from,int to)
        {
            int a=save.board[from],b=save.board[to];
            if(a<=0 || from==to){selected=-1;Draw();return;}
            if(b==0){save.board[to]=a;save.board[from]=0;selected=-1;Changed("");return;}
            if(a==b && b<6)
            {
                save.board[to]=b+1;save.board[from]=0;selected=-1;popCell=to;
                Changed(b+1==6?"Peça máxima! "+ItemNames[6]+" pronto.":"Combinação! "+ItemNames[b+1]);
                return;
            }
            save.board[to]=a;save.board[from]=b;selected=-1;Changed("");
        }
        // ---- Arrastar e soltar ----
        internal void BeginDrag(int index,PointerEventData e)
        {
            if(index<0 || index>=save.board.Length || save.board[index]<=0 || cellImages[index]==null)return;
            dragFrom=index;selected=-1;
            int v=save.board[index];
            var src=cellImages[index].rectTransform;
            ghost=new GameObject("Drag ghost",typeof(RectTransform)).GetComponent<RectTransform>();
            ghost.SetParent(root,false);
            ghost.anchorMin=ghost.anchorMax=new Vector2(.5f,.5f);
            ghost.sizeDelta=src.rect.size*1.15f;
            var gi=ghost.gameObject.AddComponent<Image>();gi.sprite=skin.Icon(ItemArt[v]);gi.preserveAspect=true;gi.raycastTarget=false;
            ghost.SetAsLastSibling();
            if(cellIcons[index]!=null)cellIcons[index].color=new Color(1,1,1,.3f);
            for(int i=0;i<save.board.Length;i++)
                if(i!=index && v<6 && save.board[i]==v && cellImages[i]!=null)cellImages[i].sprite=skin.Panel("match");
            MoveGhost(e);
        }
        internal void Dragging(PointerEventData e){if(dragFrom>=0)MoveGhost(e);}
        void MoveGhost(PointerEventData e)
        {
            if(ghost==null)return;
            Vector2 local;
            if(RectTransformUtility.ScreenPointToLocalPointInRectangle(root,e.position,null,out local))ghost.anchoredPosition=local+new Vector2(0,40);
        }
        internal void EndDrag(PointerEventData e)
        {
            if(dragFrom<0)return;
            int from=dragFrom;dragFrom=-1;
            if(ghost!=null){Destroy(ghost.gameObject);ghost=null;}
            int target=-1;
            var hit=e.pointerCurrentRaycast.gameObject;
            if(hit!=null){var cd=hit.GetComponentInParent<CellDrag>();if(cd!=null)target=cd.index;}
            if(target>=0 && target!=from)MovePiece(from,target);
            else Draw();
        }
        void OrderCard(int k)
        {
            int level=save.orders[k];
            bool ready=Array.IndexOf(save.board,level)>=0;
            var card=Panel(screen,"Client order "+k,34+k*341,350,330,172,ready?"selected":"cream");
            Icon(card.transform,ItemArt[level],.05f,.06f,.36f,.58f);
            LabelRelative(card.transform,"Order name",ItemNames[level],.42f,.07f,.55f,.30f,27,Ink,TextAnchor.MiddleLeft,true);
            LabelRelative(card.transform,"Order reward","+"+OrderCoins[level]+" moedas\n+"+OrderStars(level)+" estrelas",.42f,.36f,.55f,.30f,19,Ink,TextAnchor.UpperLeft);
            var btn=ImageAt(card.transform,"Deliver "+k,.05f,.68f,.90f,.26f,Color.white,skin.Panel(ready?"gold":"wine"));
            btn.type=Image.Type.Sliced;int slot=k;MakeButton(btn,()=>Deliver(slot));
            LabelRelative(btn.transform,"Deliver text",ready?"ENTREGAR":"Nível "+level,.02f,0,.96f,1,24,ready?Ink:Cream,TextAnchor.MiddleCenter,true);
        }
        void Deliver(int slot)
        {
            int level=save.orders[slot];
            int i=Array.IndexOf(save.board,level);
            if(i<0){Changed("Combine peças até criar: "+ItemNames[level]+" (nível "+level+").");return;}
            int coins=OrderCoins[level],stars=OrderStars(level);
            save.board[i]=0;save.coins+=coins;save.stars+=stars;save.delivered++;
            save.energy=Mathf.Min(MaxEnergy+50,save.energy+2);selected=-1;
            save.orders[slot]=NewOrder();
            Changed("Pedido entregue! +"+coins+" moedas e +"+stars+" estrelas.");
        }
        void Looks()
        {
            Art(screen,0,242,1080,1370,true);
            ImageAt(screen,"Wardrobe shade",0,.67f,1,.25f,Color.white,skin.Fade(false));
            Label(screen,"Heading","COLEÇÃO AURORA",45,270,990,64,34,Cream,TextAnchor.MiddleCenter,true);
            var p=Panel(screen,"Look card",35,1430,1010,285,"cream");
            Icon(p.transform,"dress",.04f,.09f,.22f,.78f);
            LabelRelative(p.transform,"Look title","Vinho de estreia",.28f,.08f,.66f,.28f,42,Ink,TextAnchor.MiddleLeft,true);
            LabelRelative(p.transform,"Description","Vestido de gala · Coleção 01",.28f,.34f,.66f,.20f,28,Ink,TextAnchor.MiddleLeft);
            var fav=ImageAt(p.transform,"Favorite",.28f,.61f,.66f,.30f,Color.white,skin.Panel(save.favorite?"gold":"wine"));fav.type=Image.Type.Sliced;
            MakeButton(fav,()=>{save.favorite=!save.favorite;Changed("");});
            Icon(fav.transform,"heart",.04f,.10f,.15f,.80f);
            LabelRelative(fav.transform,"Favorite label",save.favorite?"Favoritado":"Salvar favorito",.21f,.02f,.76f,.96f,29,save.favorite?Ink:Cream,TextAnchor.MiddleCenter,true);
        }
        void Story()
        {
            Art(screen,0,246,1080,1320,true);
            ImageAt(screen,"Story shade",0,.57f,1,.34f,Color.white,skin.Fade(false));
            Label(screen,"Chapter","CAPÍTULO 01  ·  A ESTREIA",48,287,984,60,33,Cream,TextAnchor.MiddleCenter,true);
            var p=Panel(screen,"Dialogue",35,1242,1010,466,"cream");
            LabelRelative(p.transform,"Speaker","ATELIÊ AURORA",.07f,.05f,.86f,.14f,27,StudioSkin.Wine,TextAnchor.MiddleLeft,true);
            string text=save.storyReward?"A primeira coleção foi iniciada. Volte aos pedidos para preparar a estreia.":StoryLines[save.line];
            LabelRelative(p.transform,"Dialogue text",text,.07f,.23f,.86f,.43f,40,Ink,TextAnchor.MiddleLeft);
            var next=ImageAt(p.transform,"Continue",.07f,.72f,.86f,.22f,Color.white,skin.Panel("wine"));next.type=Image.Type.Sliced;
            MakeButton(next,()=>{
                if(save.storyReward){Navigate(Page.Orders);return;}
                if(save.line<StoryLines.Length-1){save.line++;Changed("");return;}
                save.storyReward=true;save.chapter=1;save.coins+=25;Persist();Navigate(Page.Orders);
            });
            LabelRelative(next.transform,"Continue label",save.storyReward?"VOLTAR AOS PEDIDOS":save.line==StoryLines.Length-1?"COMEÇAR A COLEÇÃO":"CONTINUAR",.03f,.02f,.94f,.96f,33,Cream,TextAnchor.MiddleCenter,true);
        }
    }

    // Liga cada casa do tabuleiro ao arrastar e soltar.
    internal sealed class CellDrag : MonoBehaviour, IBeginDragHandler, IDragHandler, IEndDragHandler
    {
        internal StudioGame game;
        internal int index;
        public void OnBeginDrag(PointerEventData e){if(game!=null)game.BeginDrag(index,e);}
        public void OnDrag(PointerEventData e){if(game!=null)game.Dragging(e);}
        public void OnEndDrag(PointerEventData e){if(game!=null)game.EndDrag(e);}
    }
    // Pequena animação de "pulo" quando uma peça nasce ou é combinada.
    internal sealed class Pop : MonoBehaviour
    {
        float t;
        void Awake(){transform.localScale=Vector3.one*1.4f;}
        void Update()
        {
            t+=Time.unscaledDeltaTime;
            float k=Mathf.Clamp01(t/.3f);
            float ease=1f-(1f-k)*(1f-k);
            transform.localScale=Vector3.one*Mathf.LerpUnclamped(1.4f,1f,ease);
            if(k>=1f){transform.localScale=Vector3.one;Destroy(this);}
        }
    }
}
