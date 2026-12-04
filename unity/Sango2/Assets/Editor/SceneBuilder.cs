using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Sango2.EditorTools
{
    /// <summary>
    /// Creates the bootstrap scene.
    ///
    /// The scene is deliberately almost empty: the camera and the
    /// <see cref="Bootstrap"/> object are all the game needs, because every
    /// screen is built from code out of the original art.
    /// </summary>
    public static class SceneBuilder
    {
        public const string ScenePath = "Assets/Scenes/Bootstrap.unity";

        [MenuItem("Sango2/Rebuild Bootstrap Scene")]
        public static void Rebuild()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,
                                                     NewSceneMode.Single);

            var cameraGo = new GameObject("Main Camera");
            cameraGo.tag = "MainCamera";
            var camera = cameraGo.AddComponent<Camera>();
            camera.orthographic = true;
            camera.orthographicSize = GameResolution.Height * 0.5f;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = Color.black;
            camera.nearClipPlane = -1000f;
            camera.farClipPlane = 1000f;
            camera.allowHDR = false;
            camera.allowMSAA = false;
            cameraGo.AddComponent<GameCamera>();
            cameraGo.AddComponent<AudioListener>();

            var root = new GameObject("Sango2");
            root.AddComponent<Bootstrap>();
            root.AddComponent<ScreenRouter>();

            System.IO.Directory.CreateDirectory("Assets/Scenes");
            EditorSceneManager.SaveScene(scene, ScenePath);
            ProjectSetup.ApplyAll();
            ArtIndexBuilder.Rebuild();
            IosBuilder.PrepareBuildSettings();
            AssetDatabase.SaveAssets();
            Debug.Log($"Sango2: wrote {ScenePath}");
        }
    }
}
