using System;
using System.Threading.Tasks;
using GLTFast;
using UnityEngine;
using UnityEngine.Networking;

namespace StarlightUnity
{
    // Loads the already-licensed Mixamo/Michelle GLB as the guest character Maya.
    // On Android, UnityWebRequest reads StreamingAssets from the APK's jar URI.
    public sealed class MayaGltfLoader : MonoBehaviour
    {
        private GltfImport imported;
        private GameObject modelRoot;
        private Animation animated;
        private bool loading;
        private bool ready;
        public string Status { get; private set; } = "Maya: ainda não carregada";
        public bool Ready { get { return ready; } }

        public async void ShowMaya(bool visible)
        {
            if(modelRoot != null) modelRoot.SetActive(visible);
            if(!visible || ready || loading) return;
            loading = true;
            Status = "Carregando Maya 3D...";
            await LoadAsync();
            loading = false;
        }
        private async Task LoadAsync()
        {
            try
            {
                string path = Application.streamingAssetsPath + "/Characters/maya.glb";
                byte[] bytes;
                using(var request = UnityWebRequest.Get(path))
                {
                    var operation = request.SendWebRequest();
                    while (!operation.isDone) await Task.Yield();
                    if (request.result != UnityWebRequest.Result.Success)
                    {
                        Status = "Maya indisponível: " + request.error;
                        return;
                    }
                    bytes = request.downloadHandler.data;
                }
                imported = new GltfImport();
                if(!await imported.Load(bytes, new Uri("file:///maya.glb")))
                {
                    Status = "Falha ao interpretar o modelo GLB.";
                    return;
                }
                modelRoot = new GameObject("Maya - Skinned Model");
                modelRoot.transform.SetParent(transform, false);
                var instantiator = new GameObjectInstantiator(imported, modelRoot.transform);
                if(!await imported.InstantiateMainSceneAsync(instantiator))
                {
                    Status = "Não foi possível colocar Maya na cena.";
                    return;
                }
                animated = instantiator.SceneInstance.LegacyAnimation;
                if(animated != null)
                {
                    foreach (AnimationState clip in animated)
                    {
                        if (clip.name == "SambaDance") { animated.clip = clip.clip; break; }
                    }
                    if(animated.clip != null) { animated.clip.wrapMode = WrapMode.Loop; animated.Play(); }
                }
                ready = true;
                Status = animated != null ? "Maya 3D com animação importada" : "Maya 3D carregada (clipe não localizado)";
            }
            catch(Exception error)
            {
                Status = "Erro ao importar Maya: " + error.Message;
                Debug.LogException(error);
            }
        }
        public void ToggleDance()
        {
            if(animated == null) return;
            if(animated.isPlaying) animated.Stop(); else animated.Play();
        }
        private void OnDestroy() { if(imported != null) imported.Dispose(); }
    }
}
