using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Sango2.EditorTools
{
    /// <summary>
    /// Builds the index that maps the game's own paths to the baked art.
    ///
    /// The art was exported from the archive by <c>tools/bake_unity_assets.py</c>
    /// and lives in <c>Assets/Resources/Art/<GROUP>/<NAME>.png</c>.
    /// The game path of such a file is
    /// <c>SHAPE\<GROUP>\<NAME>.SHP</c>.
    /// </summary>
    public static class ArtIndexBuilder
    {
        public const string ArtRoot = "Assets/Resources/Art";
        public const string IndexPath = "Assets/Resources/ArtIndex.asset";

        [MenuItem("Sango2/Rebuild Art Index")]
        public static void Rebuild()
        {
            var index = AssetDatabase.LoadAssetAtPath<ArtIndex>(IndexPath);
            if (index == null)
            {
                index = ScriptableObject.CreateInstance<ArtIndex>();
            }
            index.entries = new List<ArtIndex.Entry>();

            if (Directory.Exists(ArtRoot))
            {
                string[] files = Directory.GetFiles(ArtRoot, "*.png", SearchOption.AllDirectories);
                System.Array.Sort(files, System.StringComparer.Ordinal);
                foreach (string file in files)
                {
                    string relative = file.Replace('\\', '/');
                    int start = relative.IndexOf(ArtRoot, System.StringComparison.Ordinal) + ArtRoot.Length;
                    string withoutFolder = relative.Substring(start).TrimStart('/');
                    if (withoutFolder.EndsWith(".png", System.StringComparison.OrdinalIgnoreCase))
                    {
                        withoutFolder = withoutFolder.Substring(0, withoutFolder.Length - 4);
                    }
                    string[] parts = withoutFolder.Split('/');
                    if (parts.Length < 2)
                    {
                        continue;
                    }
                    string group = parts[0].ToUpperInvariant();
                    string name = parts[parts.Length - 1];

                    index.entries.Add(new ArtIndex.Entry
                    {
                        GamePath = $"SHAPE\\{group}\\{name}.SHP",
                        ResourcePath = $"Art/{group}/{name}",
                    });
                }
            }

            AssetDatabase.CreateAsset(index, IndexPath);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log($"Sango2: art index rebuilt with {index.entries.Count} entries");
        }
    }
}
