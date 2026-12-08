using System;
using UnityEngine;

namespace StarlightUnity
{
    // A dedicated native 3D set: no WebView, 2D cardboard backdrop or city blocks.
    // Designed for mobile portrait, with soft boutique lighting and layered depth.
    public sealed class AtelierWorld : MonoBehaviour
    {
        public LiaAvatar Avatar { get; private set; }
        private bool visible;
        public void SetVisible(bool show)
        {
            visible=show;
            foreach(Transform child in transform) child.gameObject.SetActive(show);
        }
        private Material cream, blush, velvet, gold, wood, glass, ivory, charcoal, warmLight;
        private float t;

        private void Awake()
        {
            cream = Mat(new Color(.80f,.71f,.65f), .0f, .75f);
            blush = Mat(new Color(.58f,.32f,.39f), .0f, .75f);
            velvet = Mat(new Color(.22f,.085f,.17f), .0f, .38f);
            gold = Mat(new Color(.77f,.55f,.31f), .78f, .89f);
            wood = Mat(new Color(.28f,.19f,.17f), .15f, .57f);
            glass = Mat(new Color(.15f,.20f,.27f), .56f, .93f);
            ivory = Mat(new Color(.95f,.84f,.73f), .02f, .75f);
            charcoal = Mat(new Color(.11f,.085f,.12f), .12f, .43f);
            warmLight = Mat(new Color(1f,.78f,.52f), .0f, .4f);
            if(warmLight.HasProperty("_EmissionColor"))
            {
                warmLight.EnableKeyword("_EMISSION");
                warmLight.SetColor("_EmissionColor",new Color(1f,.50f,.22f)*1.3f);
            }
            BuildRoom();
            CoutureRoom.Decorate(transform);
            var person = new GameObject("Lia - modelo 3D e looks");
            person.transform.SetParent(transform,false);
            person.transform.localPosition = new Vector3(0,.23f,.32f);
            Avatar = person.AddComponent<LiaAvatar>();

            var key = new GameObject("Atelier warm key").AddComponent<Light>();
            key.transform.SetParent(transform,false);
            key.type=LightType.Spot;
            key.transform.localPosition=new Vector3(-2f,4.4f,-2.3f);
            key.transform.LookAt(new Vector3(0,1.1f,0));
            key.spotAngle=85;key.range=11;key.intensity=1.65f;key.color=new Color(1f,.89f,.79f);
            key.shadows=LightShadows.Soft; key.shadowStrength=.62f;

            var rim = new GameObject("Atelier rim fill").AddComponent<Light>();
            rim.transform.SetParent(transform,false);
            rim.type=LightType.Spot;
            rim.transform.localPosition=new Vector3(2.2f,3.2f,2.7f);
            rim.transform.LookAt(new Vector3(0,1.0f,0));
            rim.spotAngle=75;rim.range=9;rim.intensity=1.5f;rim.color=new Color(1f,.88f,.75f);
            var fill=new GameObject("Editorial fill").AddComponent<Light>();
            fill.transform.SetParent(transform,false);fill.type=LightType.Point;
            fill.transform.localPosition=new Vector3(1.9f,2.2f,-2.4f);fill.range=8;fill.intensity=.9f;fill.color=new Color(.86f,.91f,1f);
        }

        private Material Mat(Color c,float metal,float smooth)
        {
            Shader shader=Shader.Find("Standard");
            if(shader==null) shader=Shader.Find("Universal Render Pipeline/Lit");
            if(shader==null) shader=Shader.Find("Sprites/Default");
            var m=new Material(shader);
            if(m.HasProperty("_BaseColor"))m.SetColor("_BaseColor",c);
            if(m.HasProperty("_Color"))m.SetColor("_Color",c);
            if(m.HasProperty("_Metallic"))m.SetFloat("_Metallic",metal);
            if(m.HasProperty("_Smoothness"))m.SetFloat("_Smoothness",smooth);
            if(m.HasProperty("_Glossiness"))m.SetFloat("_Glossiness",smooth);
            return m;
        }

        private GameObject Box(string label,PrimitiveType shape,Vector3 p,Vector3 size,Material m)
        {
            var o=GameObject.CreatePrimitive(shape);o.name=label;
            o.transform.SetParent(transform,false);
            o.transform.localPosition=p;o.transform.localScale=size;
            o.GetComponent<Renderer>().sharedMaterial=m;
            var collider=o.GetComponent<Collider>();if(collider!=null)Destroy(collider);
            return o;
        }

        private void Beam(string name,Vector3 a,Vector3 b,float thickness,Material material)
        {
            var d=b-a;
            var obj=Box(name,PrimitiveType.Cylinder,(a+b)*.5f,new Vector3(thickness,d.magnitude*.5f,thickness),material);
            obj.transform.localRotation=Quaternion.FromToRotation(Vector3.up,d.normalized);
        }

        private void Arch(string name,Vector3 origin,float radius,float rise,Material m)
        {
            var previous=new Vector3(origin.x-radius,origin.y,origin.z);
            for(int i=1;i<=28;i++)
            {
                float phi=Mathf.PI-i*Mathf.PI/28;
                var point=new Vector3(origin.x+Mathf.Cos(phi)*radius,origin.y+Mathf.Sin(phi)*rise,origin.z);
                Beam(name+" "+i,previous,point,.038f,m);
                previous=point;
            }
            Beam(name+" side left",new Vector3(origin.x-radius,.32f,origin.z),
                new Vector3(origin.x-radius,origin.y,origin.z),.038f,m);
            Beam(name+" side right",new Vector3(origin.x+radius,.32f,origin.z),
                new Vector3(origin.x+radius,origin.y,origin.z),.038f,m);
        }

        private void Curtain(string name,float x,float z,float length)
        {
            var mesh=new Mesh();
            int steps=60;
            var vertices=new Vector3[(steps+1)*2];
            var normals=new Vector3[vertices.Length];
            var uv=new Vector2[vertices.Length];
            var triangles=new int[steps*6];
            for(int i=0;i<=steps;i++)
            {
                float u=i/(float)steps;
                float wave=Mathf.Sin(u*Mathf.PI*13)*.13f;
                float edge=1f-Mathf.Pow(Mathf.Abs(2f*u-1f),8f)*.10f;
                vertices[2*i]=new Vector3(x+u*length,3.9f,z+wave);
                vertices[2*i+1]=new Vector3(x+u*length,.34f,z+wave*edge);
                normals[2*i]=normals[2*i+1]=Vector3.back;
                uv[2*i]=new Vector2(u,1);uv[2*i+1]=new Vector2(u,0);
                if(i<steps)
                {
                    int j=i*6,k=i*2;
                    triangles[j]=k;triangles[j+1]=k+2;triangles[j+2]=k+1;
                    triangles[j+3]=k+1;triangles[j+4]=k+2;triangles[j+5]=k+3;
                }
            }
            mesh.vertices=vertices;mesh.normals=normals;mesh.uv=uv;mesh.triangles=triangles;
            mesh.RecalculateNormals();
            var go=new GameObject(name,typeof(MeshFilter),typeof(MeshRenderer));
            go.transform.SetParent(transform,false);
            go.GetComponent<MeshFilter>().sharedMesh=mesh;
            go.GetComponent<MeshRenderer>().sharedMaterial=velvet;
        }

        private void BuildRoom()
        {
            // Architectural envelope, not a grid of tower-shaped placeholder boxes.
            Box("Walnut parquet",PrimitiveType.Cube,new Vector3(0,-.17f,.5f),new Vector3(8,.32f,9.4f),wood);
            Box("Ivory back wall",PrimitiveType.Cube,new Vector3(0,3.15f,4.6f),new Vector3(8,6.3f,.30f),cream);
            Box("Left wall",PrimitiveType.Cube,new Vector3(-4,3f,.5f),new Vector3(.25f,6,9),blush);
            Box("Right wall",PrimitiveType.Cube,new Vector3(4,3f,.5f),new Vector3(.25f,6,9),blush);
            Box("Back wainscot",PrimitiveType.Cube,new Vector3(0,.65f,4.38f),new Vector3(8,1.3f,.13f),ivory);
            Box("Golden moulding",PrimitiveType.Cube,new Vector3(0,1.30f,4.27f),new Vector3(8,.035f,.11f),gold);
            Box("Ceiling coving",PrimitiveType.Cube,new Vector3(0,5.5f,4.28f),new Vector3(7.9f,.07f,.12f),gold);
            for(int i=0;i<9;i++)
                Box("Fine parquet strip "+i,PrimitiveType.Cube,
                    new Vector3(-3.6f+i*.89f,-.006f,0),new Vector3(.035f,.007f,8.6f),cream);
            Box("Soft circular rug",PrimitiveType.Cylinder,new Vector3(0,.025f,.42f),
                new Vector3(2.35f,.022f,1.95f),ivory);
            Box("Rug border",PrimitiveType.Cylinder,new Vector3(0,.014f,.42f),
                new Vector3(2.54f,.015f,2.08f),gold);
            Box("Display platform",PrimitiveType.Cylinder,new Vector3(0,.12f,.45f),
                new Vector3(1.20f,.11f,1.20f),charcoal);
            Box("Display platform gold rim",PrimitiveType.Cylinder,new Vector3(0,.035f,.45f),
                new Vector3(1.24f,.065f,1.24f),gold);

            // Framed editorial mirror behind the avatar, with architectural golden arch.
            Box("Mirror backing",PrimitiveType.Cube,new Vector3(0,2.36f,4.18f),new Vector3(2.65f,3.85f,.10f),charcoal);
            Box("Warm metallic mirror",PrimitiveType.Cube,new Vector3(0,2.35f,4.115f),new Vector3(2.40f,3.55f,.08f),glass);
            Arch("Gold mirror arch",new Vector3(0,3.86f,3.985f),1.26f,1.0f,gold);
            for(int i=-3;i<=3;i++)
                Box("Light glint",PrimitiveType.Sphere,new Vector3(i*.33f,5.0f,4.01f),
                    new Vector3(.08f,.08f,.08f),warmLight);

            // Two pleated velvet side curtains reveal the mirror.
            Curtain("Left velvet drape",-3.6f,3.93f,1.3f);
            Curtain("Right velvet drape",2.30f,3.93f,1.3f);
            Beam("Curtain brass rod",new Vector3(-3.76f,4.10f,3.87f),
                new Vector3(3.76f,4.10f,3.87f),.045f,gold);

            // Boutique rails with actual hangers, subtly recessed from the performer.
            for(int side=-1;side<=1;side+=2)
            {
                float x=side*2.92f;
                Beam("Brass clothes rail",new Vector3(x-.65f,2.45f,1.78f),
                    new Vector3(x+.65f,2.45f,1.78f),.038f,gold);
                Beam("Rail leg L",new Vector3(x-.65f,.25f,1.78f),
                    new Vector3(x-.65f,2.45f,1.78f),.033f,gold);
                Beam("Rail leg R",new Vector3(x+.65f,.25f,1.78f),
                    new Vector3(x+.65f,2.45f,1.78f),.033f,gold);
                for(int i=0;i<5;i++)
                {
                    float hang=x-.51f+i*.24f;
                    Beam("Hanger neck",new Vector3(hang,2.43f,1.79f),
                        new Vector3(hang,2.24f,1.79f),.014f,gold);
                    Beam("Hanger left",new Vector3(hang,2.25f,1.79f),
                        new Vector3(hang-.10f,2.12f,1.79f),.015f,gold);
                    Beam("Hanger right",new Vector3(hang,2.25f,1.79f),
                        new Vector3(hang+.10f,2.12f,1.79f),.015f,gold);
                }
            }

            // Vanity counters and illuminated cosmetic bottles along both walls.
            for(int side=-1;side<=1;side+=2)
            {
                float x=side*3.25f;
                Box("Vanity floating walnut shelf",PrimitiveType.Cube,new Vector3(x,1.20f,-.10f),
                    new Vector3(1.20f,.12f,1.1f),wood);
                Box("Vanity brass edge",PrimitiveType.Cube,new Vector3(x,1.30f,-.10f),
                    new Vector3(1.23f,.045f,1.12f),gold);
                for(int i=0;i<4;i++)
                {
                    float z=-.47f+i*.28f;
                    Box("Perfume glass bottle",PrimitiveType.Cylinder,new Vector3(x,1.48f,z),
                        new Vector3(.14f,.16f,.14f),i%2==0?glass:blush);
                    Box("Perfume gold cap",PrimitiveType.Cylinder,new Vector3(x,1.68f,z),
                        new Vector3(.073f,.046f,.073f),gold);
                }
            }

            // Brand mark, deliberately outside the center performer silhouette.
            var sign=new GameObject("AURORA - showroom sign",typeof(TextMesh));
            sign.transform.SetParent(transform,false);
            sign.transform.localPosition=new Vector3(-2.95f,4.6f,4.02f);
            sign.transform.localScale=Vector3.one*.18f;
            var tx=sign.GetComponent<TextMesh>();
            tx.text="A U R O R A";tx.fontSize=72;tx.characterSize=.28f;
            tx.anchor=TextAnchor.MiddleCenter;tx.alignment=TextAlignment.Center;tx.color=new Color(.95f,.75f,.46f);
        }

        private void Update()
        {
            t+=Time.deltaTime;
            if(Avatar!=null)Avatar.HandleRotation();
        }

        public void SelectLook(int index) { if(Avatar!=null)Avatar.SelectLook(index); }
        public void SetHairColor(int style) { if(Avatar!=null)Avatar.SetHairColor(style); }
        public string LookStatus { get { return Avatar!=null?Avatar.Status:"Preparando provador"; } }
    }
}
