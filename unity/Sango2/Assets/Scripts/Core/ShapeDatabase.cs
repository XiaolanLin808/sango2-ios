using System.Collections.Generic;
using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// Loads and caches the original game's sprites.
    ///
    /// The menu and map art is baked into the Unity project as PNGs; the
    /// thousands of battle animation frames stay inside <c>Sango2.pak</c> and
    /// are decoded on demand here.
    /// </summary>
    public sealed class ShapeDatabase
    {
        private static ShapeDatabase _instance;

        public static ShapeDatabase Instance => _instance;

        private readonly Dictionary<string, Sprite> _cache = new Dictionary<string, Sprite>();
        private readonly ArtIndex _baked;

        private ShapeDatabase()
        {
            _baked = Resources.Load<ArtIndex>("ArtIndex");
        }

        public static ShapeDatabase Load()
        {
            if (_instance == null)
            {
                _instance = new ShapeDatabase();
            }
            return _instance;
        }

        /// <summary>
        /// Loads a sprite by its game path, e.g. <c>SHAPE\FACE\FACE001.SHP</c>.
        /// Returns null when neither the archive nor the baked art has it.
        /// </summary>
        public Sprite Load(string gamePath)
        {
            if (string.IsNullOrEmpty(gamePath))
            {
                return null;
            }

            string key = Pak.Normalise(gamePath);
            if (_cache.TryGetValue(key, out Sprite cached))
            {
                return cached;
            }

            // A baked PNG with the same name wins - it is already imported.
            Sprite baked = _baked != null ? _baked.Find(key) : null;
            if (baked != null)
            {
                _cache[key] = baked;
                return baked;
            }

            Pak pak = Pak.Instance;
            if (pak == null)
            {
                return null;
            }
            byte[] bytes = pak.Read(gamePath);
            if (bytes == null)
            {
                return null;
            }
            Shp.Decoded decoded = Shp.Decode(bytes);
            if (decoded == null)
            {
                return null;
            }
            Sprite sprite = Shp.ToSprite(decoded, key);
            _cache[key] = sprite;
            return sprite;
        }

        /// <summary>
        /// Loads a sprite that the original draws with a blend mode.
        ///
        /// The faction map dims the cities that do not belong to the ruler
        /// the player is looking at: the original switches the blend mode to
        /// 8 - half brightness - while it draws them
        /// (<c>FUN_00455E4A(8)</c>).  The faded copy always comes from the
        /// archive, because the baked texture cannot be recoloured without
        /// reading it back.
        /// </summary>
        /// <param name="gamePath">The game's own path, e.g. <c>SHAPE\MENU\S01B.SHP</c>.</param>
        /// <param name="mode">The blend mode, 0 to 16.</param>
        public Sprite LoadFaded(string gamePath, int mode)
        {
            if (mode <= 0)
            {
                return Load(gamePath);
            }

            string key = Pak.Normalise(gamePath) + ".fade" + mode;
            if (_cache.TryGetValue(key, out Sprite cached))
            {
                return cached;
            }

            Pak pak = Pak.Instance;
            if (pak == null)
            {
                return null;
            }
            byte[] bytes = pak.Read(gamePath);
            if (bytes == null)
            {
                return null;
            }
            Shp.Decoded decoded = Shp.Decode(bytes, mode);
            if (decoded == null)
            {
                return null;
            }
            Sprite sprite = Shp.ToSprite(decoded, key);
            _cache[key] = sprite;
            return sprite;
        }

        /// <summary>True when the archive holds the member.</summary>
        public bool Exists(string gamePath)
        {
            Pak pak = Pak.Instance;
            return pak != null && pak.Contains(gamePath);
        }

        /// <summary>
        /// Cuts a rectangle out of a sprite.
        ///
        /// The original draws some shapes partially: the scroll bar, for
        /// example, is a long strip that is clipped to the height of the
        /// thumb (<c>FUN_0046C9F0</c> sets the clip rectangle and
        /// <c>FUN_0046B890</c> blits the whole shape).  The coordinates are
        /// the game's own, with the origin in the top left corner.
        /// </summary>
        public static Sprite SubSprite(Sprite source, int x, int y, int width, int height)
        {
            if (source == null || width <= 0 || height <= 0)
            {
                return null;
            }
            Rect area = source.textureRect;
            // Unity's textures run bottom-up, the game's rows run top-down.
            float left = area.x + x;
            float bottom = area.y + (area.height - y - height);
            var sprite = Sprite.Create(source.texture,
                                       new Rect(left, bottom, width, height),
                                       new Vector2(0.5f, 0.5f),
                                       source.pixelsPerUnit, 0,
                                       SpriteMeshType.FullRect);
            sprite.name = source.name + ".sub";
            return sprite;
        }
    }
}
