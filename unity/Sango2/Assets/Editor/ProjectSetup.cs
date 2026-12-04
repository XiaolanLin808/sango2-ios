using UnityEditor;
using UnityEditor.Build;
using UnityEngine;

namespace Sango2.EditorTools
{
    /// <summary>
    /// Applies the project settings the original game needs: landscape
    /// orientation, a 640 x 480 reference resolution and the player settings
    /// for an iPhone build.
    ///
    /// The settings are applied from a build script so that CI and a local
    /// build produce the same project.
    /// </summary>
    public static class ProjectSetup
    {
        private static readonly NamedBuildTarget IOS = NamedBuildTarget.iOS;

        [MenuItem("Sango2/Apply Project Settings")]
        public static void ApplyAll()
        {
            ApplyPlayerSettings();
            ApplyQuality();
            ApplyGraphics();
        }

        public static void ApplyPlayerSettings()
        {
            UnityEditor.PlayerSettings.companyName = "sanguo";
            UnityEditor.PlayerSettings.productName = "Sango2";
            UnityEditor.PlayerSettings.bundleVersion = "0.3.0";
            // The bundle identifier has to stay the same, otherwise the game
            // is a second app on the phone instead of an update.
            UnityEditor.PlayerSettings.SetApplicationIdentifier(IOS, "com.apps.epid");
            UnityEditor.PlayerSettings.iOS.buildNumber = "4";
            UnityEditor.PlayerSettings.defaultInterfaceOrientation = UIOrientation.LandscapeLeft;
            UnityEditor.PlayerSettings.allowedAutorotateToPortrait = false;
            UnityEditor.PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
            UnityEditor.PlayerSettings.allowedAutorotateToLandscapeRight = true;
            UnityEditor.PlayerSettings.allowedAutorotateToLandscapeLeft = true;
            UnityEditor.PlayerSettings.useAnimatedAutorotation = true;
            UnityEditor.PlayerSettings.runInBackground = true;
            UnityEditor.PlayerSettings.defaultScreenWidth = 640;
            UnityEditor.PlayerSettings.defaultScreenHeight = 480;
            UnityEditor.PlayerSettings.fullScreenMode = FullScreenMode.Windowed;
            UnityEditor.PlayerSettings.defaultIsNativeResolution = false;
            UnityEditor.PlayerSettings.resizableWindow = false;

            UnityEditor.PlayerSettings.SetApiCompatibilityLevel(
                IOS, ApiCompatibilityLevel.NET_Standard_2_0);
            UnityEditor.PlayerSettings.iOS.targetOSVersionString = "15.0";
            // The name under which the game shows up on the phone: the
            // Chinese title of the original game.
            UnityEditor.PlayerSettings.iOS.applicationDisplayName =
                "群英传2";
            UnityEditor.PlayerSettings.iOS.appleEnableAutomaticSigning = false;
            UnityEditor.PlayerSettings.iOS.appleDeveloperTeamID = "";
            UnityEditor.PlayerSettings.iOS.targetDevice = iOSTargetDevice.iPhoneOnly;

            UnityEditor.PlayerSettings.SetScriptingBackend(
                IOS, ScriptingImplementation.IL2CPP);
            UnityEditor.PlayerSettings.SetIl2CppCompilerConfiguration(
                IOS, Il2CppCompilerConfiguration.Release);
            // Architecture values: 0 = ARMv7 (deprecated), 1 = ARM64, 2 = Universal.
            UnityEditor.PlayerSettings.SetArchitecture(IOS, 1);
            UnityEditor.PlayerSettings.SetManagedStrippingLevel(
                IOS, ManagedStrippingLevel.Minimal);
            UnityEditor.PlayerSettings.stripEngineCode = true;

            // The game is a 2D pixel title; there is no need for a 3D camera.
            UnityEditor.PlayerSettings.graphicsJobs = false;
        }

        public static void ApplyQuality()
        {
            // One quality level: the game is 2D and the original had no
            // graphics options beyond the music / sound volume sliders.
            QualitySettings.vSyncCount = 1;
            QualitySettings.antiAliasing = 0;
            QualitySettings.pixelLightCount = 0;
        }

        public static void ApplyGraphics()
        {
#pragma warning disable 618
            UnityEditor.PlayerSettings.colorSpace = ColorSpace.Gamma;
#pragma warning restore 618
            // iOS only supports Metal, so there is nothing to choose.
            UnityEditor.PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.iOS, true);
        }
    }
}
