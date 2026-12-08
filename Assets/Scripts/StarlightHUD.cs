using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace StarlightUnity
{
    // A single native Unity UGUI surface; no HTML, WebView, embedded browser or JavaScript.
    public sealed class StarlightHUD : MonoBehaviour
    {
        private GameController game;
        private Font font;
        private RectTransform content;
        private RectTransform actionPanel;
        private RectTransform noticePanel;
        private RectTransform headerPanel, navPanel;
        private CoutureMenu coutureMenu;
        private Text titleText;
        private Text statsText;
        private Text noticeText;
        private Text runwayMeter;
        private Text atelierStatusText;
        private readonly Dictionary<string, Sprite> sprites = new Dictionary<string, Sprite>();
        private Sprite roundedSprite;
        private readonly Dictionary<Section, Image> navHighlights = new Dictionary<Section, Image>();
        private static readonly Color Rose = new Color(.94f,.25f,.55f,.98f);
        private static readonly Color Purple = new Color(.25f,.13f,.39f,.98f);
        private static readonly Color Gold = new Color(1f,.72f,.31f,.98f);
        private static readonly Color Mint = new Color(.20f,.79f,.74f,.98f);
        private static readonly Color White = new Color(1f,.95f,.98f,1f);
        private static readonly Color Muted = new Color(.78f,.73f,.86f,1f);

        public void Initialize(GameController controller)
        {
            game = controller;
            font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if(font == null) font = Font.CreateDynamicFontFromOSFont("Arial",32);
            roundedSprite = MakeRoundedSprite();
            BuildRoot();
        }
        private RectTransform Rect(string name, Transform parent)
        {
            GameObject go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent,false);
            return (RectTransform)go.transform;
        }
        private void Stretch(RectTransform rt,Vector2 min,Vector2 max,Vector2 offsetMin,Vector2 offsetMax)
        {
            rt.anchorMin = min; rt.anchorMax = max; rt.offsetMin = offsetMin; rt.offsetMax = offsetMax;
        }
        private Sprite MakeRoundedSprite()
        {
            const int size = 64;
            var tex = new Texture2D(size,size,TextureFormat.RGBA32,false);
            tex.wrapMode = TextureWrapMode.Clamp;
            for(int y=0;y<size;y++)
            for(int x=0;x<size;x++)
            {
                float dx = Mathf.Max(Mathf.Abs(x-31.5f)-17.5f,0f);
                float dy = Mathf.Max(Mathf.Abs(y-31.5f)-17.5f,0f);
                float alpha = Mathf.Clamp01(11f-Mathf.Sqrt(dx*dx+dy*dy));
                tex.SetPixel(x,y,new Color(1f,1f,1f,alpha));
            }
            tex.Apply();
            return Sprite.Create(tex,new Rect(0,0,size,size),new Vector2(.5f,.5f),100f,0,SpriteMeshType.FullRect,new Vector4(22,22,22,22));
        }
        private Image Back(RectTransform rt,Color color)
        {
            var img = rt.gameObject.AddComponent<Image>();
            img.color = color;
            if(roundedSprite!=null) { img.sprite=roundedSprite; img.type=Image.Type.Sliced; }
            return img;
        }
        private Text TextAt(string value,RectTransform rt,int size,Color color,TextAnchor alignment = TextAnchor.MiddleLeft)
        {
            Text t = rt.gameObject.AddComponent<Text>();
            t.font=font; t.fontSize=size; t.color=color; t.alignment=alignment;
            t.horizontalOverflow=HorizontalWrapMode.Wrap; t.verticalOverflow=VerticalWrapMode.Truncate; t.text=value;
            t.raycastTarget=false;
            return t;
        }
        private void BuildRoot()
        {
            if(FindFirstObjectByType<EventSystem>()==null)
            {
                var es = new GameObject("Starlight Touch Input",typeof(EventSystem),typeof(StandaloneInputModule));
                es.transform.SetParent(transform);
            }
            var canvasObj = new GameObject("UI Canvas",typeof(RectTransform),typeof(Canvas),typeof(CanvasScaler),typeof(GraphicRaycaster));
            canvasObj.transform.SetParent(transform,false);
            Canvas canvas = canvasObj.GetComponent<Canvas>();
            canvas.renderMode=RenderMode.ScreenSpaceOverlay;
            var scaler=canvasObj.GetComponent<CanvasScaler>();
            scaler.uiScaleMode=CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution=new Vector2(1080,1920);
            scaler.screenMatchMode=CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight=.5f;
            RectTransform root=canvasObj.GetComponent<RectTransform>();
            Stretch(root,Vector2.zero,Vector2.one,Vector2.zero,Vector2.zero);

            var header=Rect("Header",root);
            headerPanel=header;
            Stretch(header,new Vector2(0,1),Vector2.one,new Vector2(0,-160),Vector2.zero);
            Back(header,new Color(.065f,.035f,.11f,.91f));
            titleText=TextAt("STARLIGHT",Rect("Title",header),47,White);
            Stretch((RectTransform)titleText.transform,Vector2.zero,Vector2.one,new Vector2(38,72),new Vector2(-25,0));
            statsText=TextAt("",Rect("Stats",header),27,Gold);
            Stretch((RectTransform)statsText.transform,Vector2.zero,Vector2.one,new Vector2(40,8),new Vector2(-20,-96));

            var box=Rect("Action Panel",root);
            actionPanel=box;
            Stretch(box,new Vector2(.035f,.125f),new Vector2(.965f,.57f),Vector2.zero,Vector2.zero);
            Back(box,new Color(.065f,.035f,.11f,.90f));
            var viewport=Rect("Scroll Viewport",box);
            Stretch(viewport,Vector2.zero,Vector2.one,new Vector2(14,14),new Vector2(-14,-14));
            Back(viewport,new Color(.06f,.04f,.12f,.18f));
            viewport.gameObject.AddComponent<Mask>().showMaskGraphic=false;
            var scroll=box.gameObject.AddComponent<ScrollRect>();
            scroll.viewport=viewport;
            scroll.horizontal=false; scroll.vertical=true; scroll.movementType=ScrollRect.MovementType.Clamped;
            content=Rect("Scroll Content",viewport);
            content.anchorMin=new Vector2(0,1);content.anchorMax=Vector2.one;
            content.pivot=new Vector2(.5f,1f);
            content.offsetMin=Vector2.zero;content.offsetMax=Vector2.zero;
            var layout=content.gameObject.AddComponent<VerticalLayoutGroup>();
            layout.padding=new RectOffset(17,17,16,26); layout.spacing=12;
            layout.childAlignment=TextAnchor.UpperCenter;
            layout.childControlWidth=true;layout.childForceExpandWidth=true;
            layout.childControlHeight=false;layout.childForceExpandHeight=false;
            var fit=content.gameObject.AddComponent<ContentSizeFitter>();
            fit.verticalFit=ContentSizeFitter.FitMode.PreferredSize;
            scroll.content=content;

            var notice=Rect("Notice",root);
            noticePanel=notice;
            Stretch(notice,new Vector2(.07f,.605f),new Vector2(.93f,.65f),Vector2.zero,Vector2.zero);
            Back(notice,new Color(.09f,.045f,.16f,.88f));
            noticeText=TextAt("",Rect("Notice Text",notice),24,White,TextAnchor.MiddleCenter);
            Stretch((RectTransform)noticeText.transform,Vector2.zero,Vector2.one,new Vector2(20,0),new Vector2(-20,0));

            var bar=Rect("Bottom Navigation",root);
            navPanel=bar;
            Stretch(bar,Vector2.zero,new Vector2(1,.105f),Vector2.zero,Vector2.zero);
            Back(bar,new Color(.06f,.032f,.105f,.98f));
            var row=bar.gameObject.AddComponent<HorizontalLayoutGroup>();
            row.padding=new RectOffset(18,18,20,20);row.spacing=10;
            row.childForceExpandWidth=true;row.childControlWidth=true;
            row.childForceExpandHeight=true;row.childControlHeight=true;
            NavButton("Cidade",Section.City,bar);
            NavButton("Merge",Section.Merge,bar);
            NavButton("Moda",Section.Wardrobe,bar);
            NavButton("Social",Section.Social,bar);
            coutureMenu = new CoutureMenu(root, game, font);
        }
        private void NavButton(string text, Section page, Transform parent)
        {
            var rt=Rect("Nav " + text,parent);
            var img=Back(rt,new Color(.19f,.11f,.28f,.98f));
            navHighlights[page]=img;
            var b=img.gameObject.AddComponent<Button>();
            b.onClick.AddListener(()=>game.Navigate(page));
            var tx=Rect("Label",rt);
            Stretch(tx,Vector2.zero,Vector2.one,Vector2.zero,Vector2.zero);
            TextAt(text,tx,27,White,TextAnchor.MiddleCenter);
        }
        private RectTransform RowItem(string name,float height,Color color)
        {
            var rt=Rect(name,content);
            Back(rt,color);
            var element=rt.gameObject.AddComponent<LayoutElement>();
            element.preferredHeight=height;
            return rt;
        }
        private void Label(string text,int size=30,Color? color=null,float height=76)
        {
            var rt=RowItem("Paragraph",height,new Color(.16f,.105f,.23f,.67f));
            var label=Rect("Text",rt);
            Stretch(label,Vector2.zero,Vector2.one,new Vector2(24,8),new Vector2(-24,-8));
            TextAt(text,label,size,color??White,TextAnchor.MiddleLeft);
        }
        private void Action(string text,UnityEngine.Events.UnityAction action,Color? color=null,float height=96)
        {
            var rt=RowItem("Button " + text,height,color??Purple);
            var b=rt.gameObject.AddComponent<Button>();
            b.onClick.AddListener(action);
            ColorBlock cb=b.colors;cb.highlightedColor=Color.Lerp(color??Purple,Color.white,.2f);b.colors=cb;
            var textRt=Rect("Button Label",rt);
            Stretch(textRt,Vector2.zero,Vector2.one,new Vector2(15,5),new Vector2(-15,-5));
            TextAt(text,textRt,29,White,TextAnchor.MiddleCenter);
        }
        private void Portrait(string key, int height=300)
        {
            if(!sprites.TryGetValue(key,out Sprite image))
            {
                image=Resources.Load<Sprite>("Portraits/"+key);
                if(image==null) return;
                sprites[key]=image;
            }
            var rt=RowItem("Portrait " + key,height,new Color(.08f,.07f,.12f,.72f));
            var pic=Rect("Portrait image",rt);
            Stretch(pic,new Vector2(.10f,0),new Vector2(.90f,1),Vector2.zero,Vector2.zero);
            var component=pic.gameObject.AddComponent<Image>();
            component.sprite=image;component.preserveAspect=true;
        }
        public void UpdateAtelierStatus(string status)
        {
            if(atelierStatusText!=null) atelierStatusText.text=status;
        }
        private void AtelierStatus()
        {
            var rt=RowItem("Avatar load status",63,new Color(.12f,.09f,.17f,.80f));
            var textRt=Rect("Status",rt);
            Stretch(textRt,Vector2.zero,Vector2.one,new Vector2(18,0),new Vector2(-18,0));
            atelierStatusText=TextAt(game.Atelier.LookStatus,textRt,22,Muted,TextAnchor.MiddleCenter);
        }

        public void UpdateRunwayMeter(float phase)
        {
            if(runwayMeter != null) runwayMeter.text="PRECISÃO  [" + new string('─',Mathf.Clamp(Mathf.FloorToInt(phase*16),0,16)) + "◆" + new string('─',Mathf.Clamp(16-Mathf.FloorToInt(phase*16),0,16)) + "]";
        }
        public void Refresh()
        {
            if(game==null || content==null)return;
            bool couture = game.Current == Section.Wardrobe;
            headerPanel.gameObject.SetActive(!couture);
            navPanel.gameObject.SetActive(!couture);
            actionPanel.gameObject.SetActive(!couture);
            noticePanel.gameObject.SetActive(!couture);
            coutureMenu.SetVisible(couture);
            if(couture) { atelierStatusText=null; coutureMenu.Refresh(); return; }
            runwayMeter=null;
            atelierStatusText=null;
            for(int i=content.childCount-1;i>=0;i--) Destroy(content.GetChild(i).gameObject);
            var data=game.State;
            statsText.text="✦ " + data.stars + "   ● " + data.coins + "   ⚡ " + data.energy + "   ♥ " + data.fans;
            noticeText.text=game.Notice;
            if(game.Current==Section.Wardrobe)
            {
                Stretch(actionPanel,new Vector2(.035f,.115f),new Vector2(.965f,.405f),Vector2.zero,Vector2.zero);
                Stretch(noticePanel,new Vector2(.06f,.475f),new Vector2(.94f,.515f),Vector2.zero,Vector2.zero);
                actionPanel.gameObject.GetComponent<Image>().color=new Color(.07f,.038f,.12f,.86f);
            }
            else
            {
                Stretch(actionPanel,new Vector2(.035f,.125f),new Vector2(.965f,.57f),Vector2.zero,Vector2.zero);
                Stretch(noticePanel,new Vector2(.07f,.605f),new Vector2(.93f,.65f),Vector2.zero,Vector2.zero);
                actionPanel.gameObject.GetComponent<Image>().color=new Color(.065f,.035f,.11f,.90f);
            }
            foreach(var nav in navHighlights) nav.Value.color = nav.Key == game.Current ? Rose : new Color(.19f,.11f,.28f,.98f);
            switch(game.Current)
            {
                case Section.City: CityPage();break;
                case Section.Merge: MergePage();break;
                case Section.Wardrobe: WardrobePage();break;
                case Section.Runway: RunwayPage();break;
                case Section.Social: SocialPage();break;
                case Section.Chat: ChatPage();break;
                case Section.Story: StoryPage();break;
                case Section.Maya: MayaPage();break;
            }
            // reset scrolling when moving between views
            var scroll=content.parent.parent.GetComponent<ScrollRect>();
            if(scroll!=null)scroll.verticalNormalizedPosition=1f;
        }
        private void CityPage()
        {
            titleText.text="STARLIGHT  /  CIDADE";
            Label("✦  SEU PRÓXIMO CAPÍTULO",29,Gold,74);
            Label("Lia chega à cidade onde cada look pode mudar seu destino.",27,White,108);
            Action("▶   CONTINUAR HISTÓRIA",()=>game.Navigate(Section.Story),Rose,115);
            Action("✧   CRIAR MEU LOOK",()=>game.Navigate(Section.Wardrobe),Purple,96);
            Label("EXPLORAR A CIDADE",27,Gold,70);
            for(int i=0;i<GameController.Places.Length;i++)
            {
                int id=i;
                Action((i==game.State.location?"●   ":"○   ")+GameController.Places[i],
                    ()=>game.Travel(id),i==game.State.location?Rose:new Color(.20f,.13f,.30f,.96f),80);
            }
            Action("✦   ENTRAR NA PASSARELA",()=>game.Navigate(Section.Runway),Gold,96);
            Action("♡   CONVERSAR COM O ELENCO",()=>game.Navigate(Section.Chat),Mint,96);
            Action("♫   ENSAIO 3D COM MAYA",()=>game.Navigate(Section.Maya),Purple,96);
        }
        private void MergePage()
        {
            titleText.text="STARLIGHT • MERGE";
            Label("MERGE DE ATELIÊ  |  Toque duas peças iguais",31,Gold);
            int goal=3+Mathf.Min(game.State.mergeDeliveries/2,2);
            Label("Pedido: peça nível " + goal + "  ·  Entregas: " + game.State.mergeDeliveries,29);
            var grid=RowItem("Board",775,new Color(.12f,.08f,.20f,.93f));
            var gridLayout=grid.gameObject.AddComponent<GridLayoutGroup>();
            gridLayout.cellSize=new Vector2(124,92);gridLayout.spacing=new Vector2(13,9);
            gridLayout.padding=new RectOffset(15,15,16,10);
            gridLayout.constraint=GridLayoutGroup.Constraint.FixedColumnCount;
            gridLayout.constraintCount=6;
            var glyphs=new[]{"·","✦","✿","♛","💎","★","♔"};
            for(int i=0;i<game.State.board.Length;i++)
            {
                int idx=i;int level=game.State.board[i];
                RectTransform cell=Rect("Cell "+i,grid);
                Back(cell,i==game.SelectedCell?Gold:level>0?new Color(.43f,.16f,.52f):new Color(.17f,.12f,.25f));
                var button=cell.gameObject.AddComponent<Button>();
                button.onClick.AddListener(()=>game.TapCell(idx));
                var label=Rect("Glyph",cell);
                Stretch(label,Vector2.zero,Vector2.one,Vector2.zero,Vector2.zero);
                TextAt(level>=0&&level<glyphs.Length?glyphs[level]:"✦",label,45,White,TextAnchor.MiddleCenter);
            }
            Action("+ Gerar item (1 energia)",game.GeneratePiece,Rose);
            Action("✓ Entregar pedido",game.DeliverPiece,Mint);
            Action("⚡ +20 energia por 35 moedas",game.RewardEnergy,Purple);
        }
        private void WardrobePage()
        {
            titleText.text="STARLIGHT  /  ATELIÊ";
            Label("ATELIÊ AURORA   ✦   PROVADOR 3D",29,Gold,74);
            Label("LIA MORAES   ·   "+GameController.Outfits[game.State.costume],26,White,72);
            AtelierStatus();
            Action("01   CASUAL URBANO",()=>game.SelectOutfit(0),
                game.State.costume==0?Rose:new Color(.21f,.14f,.31f,.97f),74);
            Action("02   NOITE DE GALA",()=>game.SelectOutfit(1),
                game.State.costume==1?Rose:new Color(.21f,.14f,.31f,.97f),74);
            Action("03   ESTILO REBELDE",()=>game.SelectOutfit(2),
                game.State.costume==2?Rose:new Color(.21f,.14f,.31f,.97f),74);
            Action("✦   MUDAR COR DO CABELO",game.ChangeHair,Mint,82);
            Action("📷   FOTOGRAFAR LOOK",game.TakePhoto,Gold,82);
            Label("Arraste o dedo sobre Lia para girar. Personagem 3D animada; novos penteados, maquiagem e acessórios ainda estão em desenvolvimento.",23,Muted,115);
        }
        private void RunwayPage()
        {
            titleText.text="STARLIGHT • PASSARELA";
            Label("PASSARELA LIVE · 5 POSES",35,Gold);
            Label("Recorde: " + game.State.runwayBest + "/100 · Look: " + GameController.Outfits[game.State.costume],28);
            if(!game.RunwayActive)
            {
                Label("Dispute o tempo de cinco poses. A precisão e o look definem o resultado.",28,White,145);
                Action("▶  Começar desfile",game.StartRunway,Rose,130);
                if(game.State.lastRunwayScore>0)Label("Última apresentação: " + game.State.lastRunwayScore + "/100",32,Gold);
            }
            else
            {
                Label("POSE " + (game.RunwayMarks + 1) + "/5",42,Gold,120);
                var rt=RowItem("Timing Meter",160,new Color(.19f,.08f,.29f,.98f));
                var tx=Rect("Meter text",rt);
                Stretch(tx,Vector2.zero,Vector2.one,new Vector2(10,5),new Vector2(-10,-5));
                runwayMeter=TextAt("",tx,27,Mint,TextAnchor.MiddleCenter);
                UpdateRunwayMeter(game.RunwayPhase);
                Action("◆  MARCAR POSE",game.TapRunway,Rose,175);
                Label("Acerto ideal: o ◆ no centro.",30,Muted);
            }
        }
        private void SocialPage()
        {
            titleText.text="STARLIGHT • SOCIAL";
            Label("GLAMGRAM | BASTIDORES DO ESTÚDIO",31,Gold);
            Label("♥ " + game.State.fans + " fãs    ·    " + game.State.posts + " publicações",32);
            Portrait("lia",280);
            Label("Seu look atual: " + GameController.Outfits[game.State.costume],28,White);
            Action("📸  Fazer ensaio",game.TakePhoto,Rose);
            Action("✦  Publicar no Glamgram",game.Publish,Mint);
            Label("Publicações: uma foto nova para cada postagem. Recompensa não é repetida sem um novo ensaio.",26,Muted,120);
            Action("💬  Abrir ZapLuz",()=>game.Navigate(Section.Chat),Purple);
        }
        private void ChatPage()
        {
            titleText.text="STARLIGHT • ZAPLUZ";
            Label("ZAPLUZ | MENSAGENS FICTÍCIAS",34,Gold);
            for(int i=0;i<GameController.Names.Length;i++)
            {
                int id=i;
                Action(GameController.Names[i] + "  ♥ " + game.State.bonds[i],()=>game.ChatWith(id),i==game.ChatCharacter?Rose:Purple,89);
            }
            Portrait(GameController.PortraitKeys[game.ChatCharacter],270);
            string name=GameController.Names[game.ChatCharacter];
            string incoming = game.ChatCharacter==0 ? "Lia, o figurino está pronto. Quer passar no ateliê?" :
                              game.ChatCharacter==1 ? "Queria conversar com você depois do ensaio." :
                              game.ChatCharacter==2 ? "O festival pode ser nossa chance. Vamos juntas?" :
                                                      "Tenho uma proposta de produção. Podemos conversar?";
            Label(name + ": " + incoming,29,White,160);
            Action("♥  Responder com carinho",()=>game.AnswerChat(true),Mint);
            Action("✦  Responder profissionalmente",()=>game.AnswerChat(false),Purple);
            if(!string.IsNullOrEmpty(game.State.lastChat))Label(game.State.lastChat,27,Muted,135);
            Label("Mensagens locais com respostas roteirizadas. Não é WhatsApp real.",24,Muted,90);
        }
        private void StoryPage()
        {
            titleText.text="STARLIGHT • HISTÓRIA";
            var all=game.Story.episodes;
            if(game.State.chapter>=all.Length){Label("TEMPORADA COMPLETA · 12 CAPÍTULOS",36,Gold,180);return;}
            var ep=all[game.State.chapter];
            Label("CAPÍTULO " + (game.State.chapter+1) + "/" + all.Length + ": " + ep.title,35,Gold,135);
            Label(ep.place+"  ·  "+ep.tag,27,Muted,92);
            if(game.StoryLine<ep.lines.Length)
            {
                var line=ep.lines[game.StoryLine];
                string person=line.who=="lia"?"lia":line.who;
                Portrait(person,290);
                Label(line.who.ToUpperInvariant()+": " + line.text,31,White,200);
                Action("Próxima fala →",game.NextStoryLine,Rose);
            }
            else
            {
                Label("Como Lia deve responder?",33,Gold,115);
                for(int i=0;i<ep.choices.Length;i++)
                {
                    int id=i;
                    Action(ep.choices[i].text,()=>game.ChooseStory(id),i==0?Rose:Purple,130);
                }
            }
        }
        private void MayaPage()
        {
            titleText.text="STARLIGHT • ENSAIO 3D";
            Label("MAYA | COREÓGRAFA CONVIDADA",35,Gold);
            Label(game.Maya.Status,27,White,125);
            Action("▶  Pausar / continuar dança",game.Maya.ToggleDance,Rose);
            Label("Única personagem com animação esquelética nesta etapa. Os demais aparecem nas cenas e conversas ilustradas.",26,Muted,170);
            Action("Voltar à cidade",()=>game.Navigate(Section.City),Purple);
        }
    }
}
