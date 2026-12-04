using System;
using System.Collections.Generic;
using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// Maps the game's own paths to the sprites that were baked into the
    /// Unity project.
    ///
    /// The menu and map art is imported as PNG so Unity can put it into an
    /// atlas; the thousands of battle frames stay inside <c>Sango2.pak</c> and
    /// are decoded on demand.  This index is built by the editor from the
    /// files in <c>Assets/Resources/Art</c>.
    /// </summary>
    [CreateAssetMenu(fileName = "ArtIndex", menuName = "Sango2/Art Index")]
    public sealed class ArtIndex : ScriptableObject
    {
        [Serializable]
        public struct Entry
        {
            /// <summary>The path the original game uses, e.g. <c>SHAPE\MENU\TITLEBG.SHP</c>.</summary>
            public string GamePath;
            /// <summary>The path inside Resources, e.g. <c>Art/Menu/TITLEBG</c>.</summary>
            public string ResourcePath;
        }

        public List<Entry> entries = new List<Entry>();

        private Dictionary<string, Sprite> _cache;

        public Sprite Find(string gamePath)
        {
            if (_cache == null)
            {
                _cache = new Dictionary<string, Sprite>();
                foreach (Entry entry in entries)
                {
                    if (!string.IsNullOrEmpty(entry.GamePath) &&
                        !string.IsNullOrEmpty(entry.ResourcePath))
                    {
                        _cache[entry.GamePath] = null;
                    }
                }
            }

            string key = Pak.Normalise(gamePath);
            if (!_cache.ContainsKey(key))
            {
                return null;
            }
            if (_cache[key] != null)
            {
                return _cache[key];
            }

            string resourcePath = null;
            foreach (Entry entry in entries)
            {
                if (Pak.Normalise(entry.GamePath) == key)
                {
                    resourcePath = entry.ResourcePath;
                    break;
                }
            }
            if (resourcePath == null)
            {
                return null;
            }

            Sprite sprite = Resources.Load<Sprite>(resourcePath);
            _cache[key] = sprite;
            return sprite;
        }
    }
}
