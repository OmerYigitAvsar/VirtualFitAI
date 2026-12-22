using System;
using System.IO;
using System.Linq;
using System.Xml.Linq;
using UnityEditor;
using UnityEditor.Android;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace VirtualFit.Editor
{
    public static class VirtualFitBuild
    {
        const string ScenePath = "Assets/Scenes/VirtualFit.unity";
        const string PrefabPath = "Assets/VirtualFit/VirtualFitAI.prefab";

        [MenuItem("VirtualFit AI/Sahne ve Android ayarlarını hazırla")]
        public static void Prepare()
        {
            if (!File.Exists(ScenePath))
            {
                bool additive = !string.IsNullOrEmpty(SceneManager.GetActiveScene().path);
                if (!additive && !Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
                Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, additive ? NewSceneMode.Additive : NewSceneMode.Single);
                var app = new GameObject("VirtualFitAI", typeof(VirtualFitApp));
                SceneManager.MoveGameObjectToScene(app, scene);
                PrefabUtility.SaveAsPrefabAssetAndConnect(app, PrefabPath, InteractionMode.AutomatedAction);
                EditorSceneManager.SaveScene(scene, ScenePath);
                if (additive) EditorSceneManager.CloseScene(scene, true);
            }
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            PlayerSettings.companyName = "VirtualFit";
            PlayerSettings.productName = "VirtualFit AI";
            PlayerSettings.bundleVersion = "1.3.0";
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.Portrait;
            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel29;
            PlayerSettings.Android.targetSdkVersion = (AndroidSdkVersions)36;
            PlayerSettings.Android.bundleVersionCode = 4;
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            PlayerSettings.Android.forceInternetPermission = true;
            PlayerSettings.Android.applicationEntry = AndroidApplicationEntry.Activity;
            PlayerSettings.insecureHttpOption = InsecureHttpOption.AlwaysAllowed;
            var logo = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Resources/VirtualFitMark.png");
            if (logo != null) PlayerSettings.SetIcons(UnityEditor.Build.NamedBuildTarget.Unknown, new[] { logo }, IconKind.Application);
            PlayerSettings.SetApplicationIdentifier(UnityEditor.Build.NamedBuildTarget.Android, "com.virtualfitai.app");
            PlayerSettings.SetScriptingBackend(UnityEditor.Build.NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
            PlayerSettings.SetManagedStrippingLevel(UnityEditor.Build.NamedBuildTarget.Android, ManagedStrippingLevel.Low);
            EditorUserBuildSettings.buildAppBundle = false;
            AssetDatabase.SaveAssets();
        }

        [MenuItem("VirtualFit AI/Android APK oluştur")]
        public static void BuildAndroid()
        {
            Prepare();
            string output = Environment.GetEnvironmentVariable("VIRTUALFIT_ANDROID_OUTPUT") ??
                Path.GetFullPath(Path.Combine(Application.dataPath, "../../Builds/VirtualFitAI.apk"));
            Directory.CreateDirectory(Path.GetDirectoryName(output));
            BuildReport report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = new[] { ScenePath },
                locationPathName = output,
                target = BuildTarget.Android,
                options = BuildOptions.None
            });
            if (report.summary.result != BuildResult.Succeeded)
                throw new InvalidOperationException($"Android derlemesi {report.summary.result} ({report.summary.totalErrors} hata)");
            Debug.Log($"Android APK hazır: {output} ({report.summary.totalSize} bayt)");
        }
    }

    public sealed class AndroidManifestSetup : IPostGenerateGradleAndroidProject
    {
        public int callbackOrder => 0;

        public void OnPostGenerateGradleAndroidProject(string path)
        {
            string manifestPath = Path.Combine(path, "src/main/AndroidManifest.xml");
            var manifest = XDocument.Load(manifestPath);
            var additions = XDocument.Load("Assets/VirtualFit/Editor/ManifestAdditions.xml");
            XNamespace android = "http://schemas.android.com/apk/res/android";
            foreach (var element in additions.Root.Elements().Where(element => element.Name != "application"))
            {
                string name = (string)element.Attribute(android + "name");
                if (!manifest.Root.Elements(element.Name).Any(candidate => (string)candidate.Attribute(android + "name") == name))
                    manifest.Root.AddFirst(new XElement(element));
            }
            var app = manifest.Root.Element("application");
            var extra = additions.Root.Element("application");
            foreach (var attribute in extra.Attributes()) app.SetAttributeValue(attribute.Name, attribute.Value);
            foreach (var element in extra.Elements())
            {
                string name = (string)element.Attribute(android + "name");
                app.Elements(element.Name).FirstOrDefault(candidate => (string)candidate.Attribute(android + "name") == name)?.Remove();
                app.Add(new XElement(element));
            }
            manifest.Save(manifestPath);
            string gradlePath = Path.Combine(path, "build.gradle");
            if (!File.ReadAllText(gradlePath).Contains("com.google.mediapipe:tasks-vision"))
                File.AppendAllText(gradlePath, @"
dependencies {
    implementation 'androidx.activity:activity:1.12.2'
    implementation 'androidx.camera:camera-camera2:1.5.3'
    implementation 'androidx.camera:camera-lifecycle:1.5.3'
    implementation 'androidx.camera:camera-view:1.5.3'
    implementation 'com.google.mediapipe:tasks-vision:1.3.0'
}
");
            string propertiesPath = Path.Combine(Directory.GetParent(path).FullName, "gradle.properties");
            if (File.Exists(propertiesPath))
            {
                var lines = File.ReadAllLines(propertiesPath).Where(line => !line.TrimStart().StartsWith("android.useAndroidX=")).ToList();
                lines.Add("android.useAndroidX=true");
                File.WriteAllLines(propertiesPath, lines);
            }
        }
    }

    public sealed class CatalogImporter : AssetPostprocessor
    {
        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith("Assets/Resources/Catalog/", StringComparison.Ordinal)) return;
            var importer = (TextureImporter)assetImporter;
            importer.isReadable = true;
            importer.mipmapEnabled = false;
            importer.npotScale = TextureImporterNPOTScale.None;
            importer.textureCompression = TextureImporterCompression.Uncompressed;
        }
    }
}
