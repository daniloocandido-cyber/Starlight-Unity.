using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using System.Collections.Generic;
using UnityEngine.Rendering;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class StarlightSetup
{
    private const string ScenePath = "Assets/Scenes/Starlight.unity";

    [MenuItem("Starlight/1. Preparar cena nativa")]
    public static void PrepareScene()
    {
        Directory.CreateDirectory("Assets/Scenes");
        if (!File.Exists(ScenePath))
        {
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            EditorSceneManager.SaveScene(scene, ScenePath);
        }
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
        EditorSceneManager.OpenScene(ScenePath);
        StarlightShaderRetention.IncludeRuntimeShaders();
        PlayerSettings.productName = "Starlight";
        PlayerSettings.companyName = "Starlight Studio";
        PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "br.com.starlight.unityprototype");
        PlayerSettings.defaultInterfaceOrientation = UIOrientation.Portrait;
        PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel26;
        PlayerSettings.Android.bundleVersionCode = 4;
        PlayerSettings.bundleVersion = "0.4.0";
        EditorUserBuildSettings.buildAppBundle = false;
        Debug.Log("STARLIGHT UNITY: native scene ready. Press Play; the game is created at runtime.");
    }

    [MenuItem("Starlight/2. Compilar APK Android")]
    public static void BuildAndroid()
    {
        PrepareScene();
        if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
        {
            EditorUtility.DisplayDialog("Módulo Android", "Instale Android Build Support no Unity Hub e mude a plataforma de build para Android antes de compilar.", "OK");
            return;
        }
        Directory.CreateDirectory("Builds");
        var result = BuildPipeline.BuildPlayer(new BuildPlayerOptions
        {
            scenes = new[] { ScenePath },
            locationPathName = "Builds/Starlight_Unity_Prototype.apk",
            target = BuildTarget.Android,
            options = BuildOptions.None
        });
        Debug.Log("Starlight Android build: " + result.summary.result);
    }
}

public sealed class StarlightPortraitImport : AssetPostprocessor
{
    private void OnPreprocessTexture()
    {
        if (!assetPath.Contains("/Resources/Portraits/")) return;
        var importer = (TextureImporter)assetImporter;
        importer.textureType = TextureImporterType.Sprite;
        importer.spriteImportMode = SpriteImportMode.Single;
        importer.mipmapEnabled = false;
        importer.maxTextureSize = 1024;
        importer.textureCompression = TextureImporterCompression.Compressed;
    }
}

// glTFast imports materials at runtime; the build cannot infer their shader variants from scene references.
public sealed class StarlightShaderRetention : IPreprocessBuildWithReport
{
    public int callbackOrder => -100;
    public void OnPreprocessBuild(BuildReport report) { IncludeRuntimeShaders(); }
    public static void IncludeRuntimeShaders()
    {
        var assets=AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset");
        if(assets==null || assets.Length==0) { Debug.LogWarning("Starlight: GraphicsSettings not found."); return; }
        var settings=new SerializedObject(assets[0]);
        var array=settings.FindProperty("m_AlwaysIncludedShaders");
        if(array==null) { Debug.LogWarning("Starlight: always included shader list unavailable."); return; }
        var shaders=new HashSet<Shader>();
        for(int i=0;i<array.arraySize;i++) {
            var shader=array.GetArrayElementAtIndex(i).objectReferenceValue as Shader;
            if(shader!=null)shaders.Add(shader);
        }
        foreach(var name in new[]{"Standard","Standard (Specular setup)","UI/Default","Sprites/Default","Unlit/Texture","glTF/PbrMetallicRoughness","glTF/Unlit","ShaderGraphs/glTF-pbrMetallicRoughness","ShaderGraphs/glTF-unlit"}) {
            var shader=Shader.Find(name); if(shader!=null)shaders.Add(shader);
        }
        foreach(var guid in AssetDatabase.FindAssets("t:Shader",new[]{"Packages/com.unity.cloud.gltfast"})) {
            var path=AssetDatabase.GUIDToAssetPath(guid);
            if(path.Contains("/URP/") || path.Contains("/HDRP/"))continue;
            var shader=AssetDatabase.LoadAssetAtPath<Shader>(path);
            if(shader!=null && shader.isSupported)shaders.Add(shader);
        }
        array.arraySize=shaders.Count;int index=0;
        foreach(var shader in shaders) array.GetArrayElementAtIndex(index++).objectReferenceValue=shader;
        settings.ApplyModifiedPropertiesWithoutUndo();AssetDatabase.SaveAssets();
        Debug.Log("Starlight: preserved "+shaders.Count+" runtime shaders.");
    }
}
