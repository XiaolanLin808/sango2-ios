using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Sango2.EditorTools
{
    /// <summary>
    /// Builds the iOS Xcode project and packages an unsigned .ipa.
    ///
    /// The signing is done by the separate <c>ipa-web-signer</c> repository,
    /// so this script only has to produce an unsigned IPA that the signer can
    /// take.  Unity cannot sign without a certificate, therefore the build
    /// runs with <c>CODE_SIGNING_ALLOWED=NO</c>.
    /// </summary>
    public static class IosBuilder
    {
        public const string DefaultBuildPath = "Builds/iOS";
        public const string BuildScript = "Sango2.EditorTools.IosBuilder.BuildIOS";

        /// <summary>Entry point for CI: <c>Unity -executeMethod ...BuildIOS</c>.</summary>
        public static void BuildIOS()
        {
            BuildIOS(GetArgument("-buildOutput") ?? DefaultBuildPath);
        }

        public static void BuildIOS(string output)
        {
            ProjectSetup.ApplyAll();

            string[] scenes = EditorBuildSettings.scenes
                .Where(s => s.enabled)
                .Select(s => s.path)
                .ToArray();
            if (scenes.Length == 0)
            {
                throw new InvalidOperationException(
                    "no enabled scenes in the build settings - the game needs at " +
                    "least the bootstrap scene");
            }

            Directory.CreateDirectory(output);

            var options = new BuildPlayerOptions
            {
                scenes = scenes,
                locationPathName = Path.Combine(output, "iOS"),
                target = BuildTarget.iOS,
                targetGroup = BuildTargetGroup.iOS,
                options = BuildOptions.None,
            };

            BuildReport report = BuildPipeline.BuildPlayer(options);
            BuildSummary summary = report.summary;
            Debug.Log($"Sango2: build {summary.result}, " +
                      $"{summary.totalSize / (1024 * 1024)} MB, " +
                      $"{summary.totalErrors} errors, {summary.totalWarnings} warnings");
            if (summary.result != BuildResult.Succeeded)
            {
                throw new Exception($"iOS build failed: {summary.result}");
            }
        }

        /// <summary>Adds the bootstrap scene if it is not in the build settings.</summary>
        [MenuItem("Sango2/Prepare Build Settings")]
        public static void PrepareBuildSettings()
        {
            string[] wanted =
            {
                "Assets/Scenes/Bootstrap.unity",
            };
            var list = new System.Collections.Generic.List<EditorBuildSettingsScene>();
            foreach (EditorBuildSettingsScene existing in EditorBuildSettings.scenes)
            {
                if (!wanted.Contains(existing.path))
                {
                    list.Add(existing);
                }
            }
            foreach (string path in wanted)
            {
                if (File.Exists(path))
                {
                    list.Add(new EditorBuildSettingsScene(path, true));
                }
            }
            EditorBuildSettings.scenes = list.ToArray();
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
