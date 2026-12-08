using System;
using System.Threading.Tasks;
using GLTFast;
using UnityEngine;
using UnityEngine.Networking;

namespace StarlightUnity
{
    // Quaternius Ultimate Modular Women, CC0: a genuine skinned humanoid,
    // with 24 animation clips per outfit, imported at runtime from local glTF.
    // Not a primitive mannequin or a flattened billboard.
    public sealed class LiaAvatar : MonoBehaviour
    {
        private static readonly string[] Models = {"Casual","Formal","Punk"};
        private GltfImport imported;
        private GameObject model;
        private Animation legacyAnimation;
        private int generation;
        private bool rotating;
        private float angle=180f;
        private float animationClock;
        private bool loaded;
        private int selected;
        private int hairStyle;
        private static readonly Color[] HairColors = {
            new Color(.10f,.060f,.042f), new Color(.36f,.16f,.085f),
            new Color(.67f,.48f,.23f), new Color(.49f,.075f,.16f)
        };
        public string Status { get; private set; } = "Preparando modelo 3D...";
        public bool Ready { get { return loaded; } }

        public void SelectLook(int index)
        {
            selected=Mathf.Abs(index)%Models.Length;
            int ticket=++generation;
            LoadLook(ticket,selected);
        }

        private async void LoadLook(int ticket,int style)
        {
            Status="Vestindo look "+Models[style]+"...";
            loaded=false;
            try
            {
                string path=Application.streamingAssetsPath+"/Characters/Lia/"+Models[style]+".gltf";
                byte[] data;
                using(var request=UnityWebRequest.Get(path))
                {
                    var operation=request.SendWebRequest();
                    while(!operation.isDone) await Task.Yield();
                    if(ticket!=generation) return;
                    if(request.result!=UnityWebRequest.Result.Success)
                    {
                        Status="Não foi possível carregar look 3D: "+request.error;
                        return;
                    }
                    data=request.downloadHandler.data;
                }
                var importer=new GltfImport();
                if(!await importer.Load(data,new Uri("file:///"+Models[style]+".gltf")))
                {
                    importer.Dispose();
                    Status="Falha ao interpretar o modelo "+Models[style];
                    return;
                }
                if(ticket!=generation) {importer.Dispose();return;}
                var next=new GameObject("Lia "+Models[style]+" - malha e esqueleto reais");
                next.transform.SetParent(transform,false);
                next.transform.localPosition=Vector3.zero;
                next.transform.localRotation=Quaternion.Euler(0,angle,0);
                // The character pack uses a human-scale, skinned character.
                next.transform.localScale=Vector3.one;
                var instantiator=new GameObjectInstantiator(importer,next.transform);
                if(!await importer.InstantiateMainSceneAsync(instantiator))
                {
                    Destroy(next);importer.Dispose();
                    Status="Falha ao instanciar personagem 3D";
                    return;
                }
                if(ticket!=generation)
                {
                    Destroy(next);importer.Dispose();return;
                }

                // Normalize the actual imported model bounds instead of assuming source units.
                var renderers=next.GetComponentsInChildren<Renderer>(true);
                if(renderers.Length>0) {
                    Bounds bounds=renderers[0].bounds;
                    foreach(var r in renderers) { bounds.Encapsulate(r.bounds); r.receiveShadows=true; }
                    if(bounds.size.y>.05f) {
                        next.transform.localScale *= 1.86f/bounds.size.y;
                        Bounds fitted=renderers[0].bounds;
                        foreach(var r in renderers) fitted.Encapsulate(r.bounds);
                        next.transform.position += new Vector3(transform.position.x-fitted.center.x,transform.position.y-fitted.min.y,transform.position.z-fitted.center.z);
                    }
                }
                var old=model;
                var oldImporter=imported;
                model=next;imported=importer;
                if(old!=null)Destroy(old);
                if(oldImporter!=null)oldImporter.Dispose();

                legacyAnimation=instantiator.SceneInstance.LegacyAnimation;
                ApplyHairColor();
                if(legacyAnimation!=null)
                {
                    AnimationClip idle=null;
                    foreach(AnimationState clip in legacyAnimation)
                        if(clip.name=="Idle") {idle=clip.clip;break;}
                    if(idle==null)
                        foreach(AnimationState clip in legacyAnimation)
                            if(clip.name=="Idle_Neutral") {idle=clip.clip;break;}
                    if(idle!=null)
                    {
                        idle.wrapMode=WrapMode.Loop;
                        legacyAnimation.clip=idle;
                        legacyAnimation.Play(idle.name);
                    }
                }
                loaded=true;
                Status="Lia 3D: "+Models[style]+" | "+(legacyAnimation!=null?"animação ativa":"modelo carregado");
            }
            catch(Exception err)
            {
                Status="Erro do provador: "+err.Message;
                Debug.LogException(err);
            }
        }

        public void SetHairColor(int style)
        {
            hairStyle=Mathf.Abs(style)%HairColors.Length;
            ApplyHairColor();
        }

        private void ApplyHairColor()
        {
            if(model==null) return;
            foreach(var renderer in model.GetComponentsInChildren<Renderer>(true))
            {
                Material[] materials=renderer.materials;
                bool dirty=false;
                for(int i=0;i<materials.Length;i++)
                {
                    Material mat=materials[i];
                    if(mat==null || !mat.name.ToLowerInvariant().Contains("hair")) continue;
                    if(mat.HasProperty("_BaseColor")) mat.SetColor("_BaseColor",HairColors[hairStyle]);
                    if(mat.HasProperty("_Color")) mat.SetColor("_Color",HairColors[hairStyle]);
                    dirty=true;
                }
                if(dirty) renderer.materials=materials;
            }
        }

        public void HandleRotation()
        {
            if(model==null)return;
            // Rotate only from the upper half of the screen, never while tapping menus.
            if(Input.touchCount==1)
            {
                var touch=Input.GetTouch(0);
                if(touch.position.y>Screen.height*.53f)
                {
                    if(touch.phase==TouchPhase.Moved) angle+=touch.deltaPosition.x*.24f;
                    rotating=true;
                }
                else rotating=false;
            }
            else if(Input.touchCount==0)rotating=false;
            // Leave the model facing the player unless the player intentionally rotates it.
            if(!rotating) angle=Mathf.LerpAngle(angle,180f,Time.deltaTime*.5f);
            model.transform.localRotation=Quaternion.Euler(0,angle,0);
            animationClock+=Time.deltaTime;
        }
        private void OnDestroy()
        {
            generation++;
            if(imported!=null)imported.Dispose();
        }
    }
}
