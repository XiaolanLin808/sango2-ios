using System;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Sango2.EditorTools
{
    /// <summary>
    /// Runs the game in the editor and writes a screenshot, so the rendering
    /// can be checked without a device.
    ///
    /// The original game runs at 640 x 480; the capture uses the same size so
    /// it can be compared with the original directly.
    /// </summary>
    [InitializeOnLoad]
    public static class Screenshot
    {
        public const string DefaultPath = "Builds/screenshot.png";

        private static string _pendingPath;

        static Screenshot()
        {
            EditorApplication.playModeStateChanged += OnPlayModeStateChanged;
        }

        [MenuItem("Sango2/Take Screenshot")]
        public static void Take()
        {
            Take(GetArgument("-screenshotPath") ?? DefaultPath);
        }

        public static void Take(string path)
        {
            // The scene has to be open for the editor to render it.
            if (UnityEngine.SceneManagement.SceneManager.GetActiveScene().path
                != SceneBuilder.ScenePath)
            {
                UnityEditor.SceneManagement.EditorSceneManager.OpenScene(
                    SceneBuilder.ScenePath);
            }

            _pendingPath = path;
            EditorApplication.EnterPlaymode();
        }

        private static void OnPlayModeStateChanged(PlayModeStateChange state)
        {
            if (state == PlayModeStateChange.EnteredPlayMode && !string.IsNullOrEmpty(_pendingPath))
            {
                string path = _pendingPath;
                _pendingPath = null;
                Capture(path);
                // Leave the editor in edit mode again.
                EditorApplication.ExitPlaymode();
            }
        }

        private static void Capture(string path)
        {
            string directory = Path.GetDirectoryName(path);
            if (!string.IsNullOrEmpty(directory))
            {
                Directory.CreateDirectory(directory);
            }
            ScreenCapture.CaptureScreenshot(path);
            Debug.Log($"Sango2: screenshot written to {path}");
        }

        private static string GetArgument(string name)
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length - 1; i++)
            {
                if (string.Equals(args[i], name, StringComparison.OrdinalIgnoreCase))
                {
                    return args[i + 1];
                }
            }
            return null;
        }
    }
}
