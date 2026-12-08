using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEditor.Build;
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
        PlayerSettings.productName = "Starlight Unity Prototype";
        PlayerSettings.companyName = "Starlight Studio";
        PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "br.com.starlight.unityprototype");
        PlayerSettings.defaultInterfaceOrientation = UIOrientation.Portrait;
        PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel26;
        PlayerSettings.Android.bundleVersionCode = 1;
        PlayerSettings.bundleVersion = "0.1.0";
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
