using System.Collections.Generic;
using UnityEngine;

namespace StarlightUnity
{
    // Real Unity 3D geometry and lights. Characters are never substituted with procedural mannequins.
    public sealed class StageWorld : MonoBehaviour
    {
        private readonly List<Renderer> glowPieces = new List<Renderer>();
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
            cameraAnchor.position = new Vector3(0f, 4.25f, -10.9f);
            cameraAnchor.LookAt(new Vector3(0f,1.6f,0f));
            stageCamera = camGo.AddComponent<Camera>();
            stageCamera.tag = "MainCamera";
            stageCamera.clearFlags = CameraClearFlags.SolidColor;
            stageCamera.backgroundColor = new Color(.065f,.045f,.105f);
            stageCamera.fieldOfView = 39f;
            stageCamera.nearClipPlane = .08f;
            stageCamera.farClipPlane = 100f;
            var sun = new GameObject("Ambient Key").AddComponent<Light>();
            sun.transform.SetParent(transform);
            sun.type = LightType.Directional; sun.intensity = 1.25f; sun.color = new Color(1f,.91f,.84f);
            sun.transform.rotation = Quaternion.Euler(45, 12, 0);
            RenderSettings.ambientLight = new Color(.37f,.29f,.47f);

            darkMat = MakeMaterial(new Color(.08f,.065f,.125f), 0f);
            floorMat = MakeMaterial(new Color(.18f,.12f,.25f), 0f);
            accentMat = MakeMaterial(themes[0], .25f);
            Primitive("Floor", PrimitiveType.Cube, new Vector3(0,-.17f,0), new Vector3(24,.35f,24), darkMat);
            Primitive("Catwalk", PrimitiveType.Cube, new Vector3(0,.06f,-1.0f), new Vector3(4.1f,.20f,12f), floorMat);
            Primitive("Runway gold edge - left", PrimitiveType.Cube, new Vector3(-2.06f,.20f,-1f), new Vector3(.07f,.06f,12f), MakeMaterial(new Color(.94f,.63f,.28f),.7f));
            Primitive("Runway gold edge - right", PrimitiveType.Cube, new Vector3(2.06f,.20f,-1f), new Vector3(.07f,.06f,12f), MakeMaterial(new Color(.94f,.63f,.28f),.7f));
            Primitive("Stage", PrimitiveType.Cylinder, new Vector3(0,.20f,4f), new Vector3(3.5f,.15f,3.5f), accentMat);
            for(int i = 0; i < 4; i++)
            {
                float z = -3.9f + i*2.2f;
                Primitive("Show post L " + i, PrimitiveType.Cube,new Vector3(-3.1f,1.55f,z),new Vector3(.14f,3.1f,.14f),accentMat);
                Primitive("Show post R " + i, PrimitiveType.Cube,new Vector3(3.1f,1.55f,z),new Vector3(.14f,3.1f,.14f),accentMat);
                Primitive("Show arch " + i, PrimitiveType.Cube,new Vector3(0,3.1f,z),new Vector3(6.3f,.14f,.14f),accentMat);
            }
            for(int i=0;i<9;i++)
            {
                float x = -4.8f + i*1.2f;
                Primitive("Light wall " + i, PrimitiveType.Cube,new Vector3(x,2.9f,7.5f),new Vector3(.20f,4.7f,.20f),accentMat);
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
        }
        public void Animate(float delta)
        {
            clock += delta;
            if(leftSpot != null) leftSpot.transform.rotation = Quaternion.LookRotation(new Vector3(Mathf.Sin(clock*.52f)*1.8f,1f,-1f).normalized);
            if(rightSpot != null) rightSpot.transform.rotation = Quaternion.LookRotation(new Vector3(Mathf.Cos(clock*.42f)*1.8f,1f,-1f).normalized);
            if(cameraAnchor != null)
            {
                float orbit = section == Section.Maya ? .9f : .30f;
                cameraAnchor.position = new Vector3(Mathf.Sin(clock*.19f)*orbit,4.25f,-10.9f);
                cameraAnchor.LookAt(new Vector3(0,1.6f,0));
            }
        }
    }
}
