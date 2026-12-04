using UnityEditor;
using UnityEngine;

public static class ReimportArt
{
    public static void Run()
    {
        string[] guids = AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets/Resources/Art" });
        int count = 0;
        foreach (string guid in guids)
        {
            string path = AssetDatabase.GUIDToAssetPath(guid);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate |
                                        ImportAssetOptions.ForceSynchronousImport);
            count++;
        }
        AssetDatabase.Refresh();
        Debug.Log($"REIMPORTED {count} textures");
    }
}
