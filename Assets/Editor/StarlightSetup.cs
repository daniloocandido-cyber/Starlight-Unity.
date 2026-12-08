using System.IO;
using UnityEngine;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;

// Retains only the Unity Cloud pre-export method name, not the old game.
public static class StarlightSetup
{
    const string ScenePath = "Assets/Scenes/Studio.unity";

    [MenuItem("Starlight/Prepare Android")]
    public static void PrepareScene()
    {
        Directory.CreateDirectory("Assets/Scenes");
        AssetDatabase.Refresh();
        if (!File.Exists(ScenePath))
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            EditorSceneManager.SaveScene(scene, ScenePath);
        }
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
        EditorSceneManager.OpenScene(ScenePath);
        PlayerSettings.companyName = "Starlight Studio";
        PlayerSettings.productName = "Starlight";
        // Keep the existing Android identity so a signed update can replace the old app.
        PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "br.com.starlight.unityprototype");
        PlayerSettings.bundleVersion = "1.0.0-alpha.1";
        PlayerSettings.Android.bundleVersionCode = 10;
        PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel26;
        PlayerSettings.defaultInterfaceOrientation = UIOrientation.Portrait;
        PlayerSettings.allowedAutorotateToPortrait = true;
        PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
        PlayerSettings.allowedAutorotateToLandscapeLeft = false;
        PlayerSettings.allowedAutorotateToLandscapeRight = false;
        EditorUserBuildSettings.buildAppBundle = false;
        AssetDatabase.SaveAssets();
        Debug.Log("STARLIGHT REBOOT: scene and Android portrait settings ready.");
    }
}
public sealed class StudioArtworkImport : AssetPostprocessor
{
    void OnPreprocessTexture()
    {
        if (!assetPath.StartsWith("Assets/Resources/Art/")) return;
        var importer = (TextureImporter)assetImporter;
        importer.textureType = TextureImporterType.Default;
        importer.maxTextureSize = 2048;
        importer.mipmapEnabled = false;
        importer.wrapMode = TextureWrapMode.Clamp;
        importer.filterMode = FilterMode.Bilinear;
        importer.textureCompression = TextureImporterCompression.CompressedHQ;
    }
}
