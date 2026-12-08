using System.Collections.Generic;
using UnityEngine;

namespace StarlightUnity
{
    // Real Unity 3D geometry and lights. Characters are never substituted with procedural mannequins.
    public sealed class StageWorld : MonoBehaviour
    {
        private readonly List<Renderer> glowPieces = new List<Renderer>();
        private readonly List<Transform> cityProps = new List<Transform>();
        private Material windowMat;
        private Material skylineMat;
        private Camera stageCamera;
        private Light leftSpot;
        private Light rightSpot;
        private Transform cameraAnchor;
        private float clock;
        private int room;
        private Section section;
        private Material floorMat;
        private Material accentMat;
        private Material darkMat;
        private readonly Color[] themes = {
            new Color(.68f,.23f,.42f), new Color(.35f,.66f,.62f), new Color(.60f,.21f,.87f),
            new Color(.86f,.48f,.32f), new Color(.86f,.61f,.22f)
        };
        public Transform PerformerAnchor { get; private set; }

        private void Awake()
        {
            var camGo = new GameObject("Starlight Camera");
            camGo.transform.SetParent(transform);
            cameraAnchor = camGo.transform;
            cameraAnchor.position = new Vector3(0f, 3.75f, -12.8f);
            cameraAnchor.LookAt(new Vector3(0f,2.2f,2.5f));
            stageCamera = camGo.AddComponent<Camera>();
            stageCamera.tag = "MainCamera";
            stageCamera.clearFlags = CameraClearFlags.SolidColor;
            stageCamera.backgroundColor = new Color(.065f,.045f,.105f);
            stageCamera.fieldOfView = 47f;
            stageCamera.nearClipPlane = .08f;
            stageCamera.farClipPlane = 100f;
            var sun = new GameObject("Ambient Key").AddComponent<Light>();
            sun.transform.SetParent(transform);
            sun.type = LightType.Directional; sun.intensity = 1.25f; sun.color = new Color(1f,.91f,.84f);
            sun.transform.rotation = Quaternion.Euler(45, 12, 0);
            RenderSettings.ambientLight = new Color(.37f,.29f,.47f);

            darkMat = MakeMaterial(new Color(.055f,.055f,.10f), 0f);
            skylineMat = MakeMaterial(new Color(.085f,.11f,.21f), .20f);
            windowMat = MakeMaterial(new Color(1f,.79f,.52f), .14f);
            floorMat = MakeMaterial(new Color(.18f,.12f,.25f), 0f);
            accentMat = MakeMaterial(themes[0], .25f);
            Primitive("Floor", PrimitiveType.Cube, new Vector3(0,-.17f,0), new Vector3(24,.35f,24), darkMat);
            Primitive("Fashion boulevard", PrimitiveType.Cube, new Vector3(0,.035f,-1.0f), new Vector3(4.1f,.07f,12f), floorMat);
            Primitive("Runway gold edge - left", PrimitiveType.Cube, new Vector3(-2.06f,.20f,-1f), new Vector3(.07f,.06f,12f), MakeMaterial(new Color(.94f,.63f,.28f),.7f));
            Primitive("Runway gold edge - right", PrimitiveType.Cube, new Vector3(2.06f,.20f,-1f), new Vector3(.07f,.06f,12f), MakeMaterial(new Color(.94f,.63f,.28f),.7f));
            Primitive("Stage", PrimitiveType.Cylinder, new Vector3(0,.20f,4f), new Vector3(3.5f,.15f,3.5f), accentMat);
            // Boutique storefronts, varied building volumes, lit windows, awnings and a skyline
            // replace the prototype's repeating neon bars. All geometry is native Unity.
            var facade = MakeMaterial(new Color(.19f,.14f,.25f),.15f);
            var facadeAlt = MakeMaterial(new Color(.24f,.17f,.27f),.14f);
            var glass = MakeMaterial(new Color(.12f,.22f,.30f),.56f);
            var canopy = MakeMaterial(new Color(.55f,.18f,.37f),.11f);
            var trim = MakeMaterial(new Color(.82f,.58f,.34f),.62f);
            for(int side=-1;side<=1;side+=2)
            {
                for(int i=0;i<4;i++)
                {
                    float z = -3.5f+i*3.2f;
                    float x = side*(5.25f+(i%2)*.5f);
                    float height = 5.5f+(i%3)*1.8f;
                    Primitive("Fashion house "+side+"-"+i,PrimitiveType.Cube,new Vector3(x,height*.5f-.1f,z),
                        new Vector3(3.4f,height,2.85f),i%2==0?facade:facadeAlt);
                    for(int floor=1;floor<4;floor++)
                    for(int col=0;col<2;col++)
                    {
                        float wx=x+side*1.73f;
                        float wy=.9f+floor*1.20f;
                        float wz=z-.70f+col*1.40f;
                        Primitive("Lit boutique window",PrimitiveType.Cube,new Vector3(wx,wy,wz),
                            new Vector3(.035f,.63f,.85f),floor%2==0?windowMat:glass);
                    }
                    Primitive("Marquee canopy",PrimitiveType.Cube,new Vector3(x-side*.85f,2.4f,z),
                        new Vector3(1.8f,.14f,2.65f),canopy);
                    Primitive("Storefront gold trim",PrimitiveType.Cube,new Vector3(x-side*1.73f,3.08f,z),
                        new Vector3(.09f,.08f,2.75f),trim);
                    Primitive("Boutique glass",PrimitiveType.Cube,new Vector3(x-side*1.73f,1.08f,z),
                        new Vector3(.045f,1.65f,1.90f),glass);
                }
            }
            for(int i=0;i<9;i++)
            {
                float x=-14f+i*3.4f;
                float high=7.5f+(i%4)*1.75f;
                Primitive("Distant skyline "+i,PrimitiveType.Cube,new Vector3(x,high*.5f,15f),
                    new Vector3(3.0f,high,2.3f),skylineMat);
            }
            // Hanging street lamps emphasize depth and distinguish the districts.
            for(int i=0;i<4;i++)
            {
                float z=-4f+i*3.0f;
                for(int side=-1;side<=1;side+=2)
                {
                    Primitive("Street lamp pole",PrimitiveType.Cylinder,new Vector3(side*2.72f,1.8f,z),
                        new Vector3(.055f,1.8f,.055f),darkMat);
                    Primitive("Street lamp head",PrimitiveType.Sphere,new Vector3(side*2.72f,3.75f,z),
                        new Vector3(.38f,.25f,.38f),windowMat);
                }
            }
            PerformerAnchor = new GameObject("PerformerAnchor (Maya)").transform;
            PerformerAnchor.SetParent(transform);
            PerformerAnchor.position = new Vector3(0,.22f,1.1f);
            leftSpot = Spot("Left follow spot", new Vector3(-4.5f,6,-2), new Color(1,.22f,.55f));
            rightSpot = Spot("Right follow spot", new Vector3(4.5f,6,-2), new Color(.19f,.8f,.98f));
            SetRoom(0);
        }
        private Material MakeMaterial(Color color, float metallic)
        {
            var shader = Shader.Find("Standard");
            if(shader == null) shader = Shader.Find("Universal Render Pipeline/Lit");
            if(shader == null) shader = Shader.Find("Sprites/Default");
            Material m = new Material(shader);
            m.color = color;
            if (m.HasProperty("_Metallic")) m.SetFloat("_Metallic", metallic);
            if (m.HasProperty("_Glossiness")) m.SetFloat("_Glossiness", .66f);
            return m;
        }
        private GameObject Primitive(string name, PrimitiveType type, Vector3 position, Vector3 scale, Material mat)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = name;
            go.transform.SetParent(transform);
            go.transform.position = position;
            go.transform.localScale = scale;
            Renderer r = go.GetComponent<Renderer>();
            r.sharedMaterial = mat;
            if(mat == accentMat) glowPieces.Add(r);
            Collider c = go.GetComponent<Collider>();
            if(c != null) Destroy(c);
            return go;
        }
        private Light Spot(string name,Vector3 location, Color color)
        {
            var light = new GameObject(name).AddComponent<Light>();
            light.transform.SetParent(transform);
            light.type = LightType.Spot;
            light.transform.position = location;
            light.transform.LookAt(new Vector3(0,1,0));
            light.range = 22; light.spotAngle = 42f; light.intensity = 5.3f; light.color = color;
            return light;
        }
        public void SetRoom(int index)
        {
            room = Mathf.Clamp(index,0,themes.Length-1);
            accentMat.color = themes[room];
            floorMat.color = Color.Lerp(new Color(.16f,.075f,.27f), themes[room], .24f);
            stageCamera.backgroundColor = Color.Lerp(new Color(.055f,.045f,.09f),themes[room],.17f);
        }
        public void SetMode(Section next, int location)
        {
            section = next;
            SetRoom(location);
            if(next == Section.Maya) SetRoom(2);
            if(next == Section.Wardrobe) {
                stageCamera.backgroundColor = new Color(.72f,.54f,.43f);
                RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;
                RenderSettings.ambientLight=new Color(.55f,.48f,.43f);
            } else RenderSettings.ambientLight=new Color(.37f,.29f,.47f);
        }
        public void Animate(float delta)
        {
            clock += delta;
            if(leftSpot != null) leftSpot.transform.rotation = Quaternion.LookRotation(new Vector3(Mathf.Sin(clock*.52f)*1.8f,1f,-1f).normalized);
            if(rightSpot != null) rightSpot.transform.rotation = Quaternion.LookRotation(new Vector3(Mathf.Cos(clock*.42f)*1.8f,1f,-1f).normalized);
            if(cameraAnchor != null)
            {
                if(section == Section.Wardrobe)
                {
                    // Dedicated portrait composition: the dressing room and full-body avatar,
                    // not the city, fill the upper two thirds of the phone screen.
                    cameraAnchor.position = new Vector3(100f,1.68f,-4.5f);
                    cameraAnchor.LookAt(new Vector3(100f,.91f,.28f));
                    stageCamera.fieldOfView = 35f;
                }
                else
                {
                    float orbit = section == Section.Maya ? .9f : .30f;
                    cameraAnchor.position = new Vector3(Mathf.Sin(clock*.12f)*orbit,3.75f,-12.8f);
                    cameraAnchor.LookAt(new Vector3(0,2.2f,2.5f));
                    stageCamera.fieldOfView = 47f;
                }
            }
        }
    }
}
