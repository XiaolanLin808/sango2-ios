using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// A solid rectangle in the 640 x 480 screen space.
    ///
    /// The original fills rectangles with <c>FUN_0041D1E0(x, y, w, h,
    /// colour, flags)</c>; the colour is one of the 16 bit palette values.
    /// </summary>
    [ExecuteAlways]
    public sealed class PixelFill : MonoBehaviour
    {
        public Rect area = new Rect(0f, 0f, 0f, 0f);
        public Color colour = Color.white;
        public int sortingOrder;

        private SpriteRenderer _renderer;
        private static Sprite _white;

        private void OnEnable()
        {
            EnsureRenderer();
            Apply();
        }

        private void OnValidate()
        {
            EnsureRenderer();
            Apply();
        }

        private void EnsureRenderer()
        {
            if (_renderer == null)
            {
                _renderer = GetComponent<SpriteRenderer>();
            }
            if (_renderer == null)
            {
                _renderer = gameObject.AddComponent<SpriteRenderer>();
            }
            _renderer.drawMode = SpriteDrawMode.Simple;
        }

        private static Sprite WhiteSprite()
        {
            if (_white != null)
            {
                return _white;
            }
            var texture = new Texture2D(1, 1, TextureFormat.RGBA32, false)
            {
                filterMode = FilterMode.Point,
                wrapMode = TextureWrapMode.Clamp,
            };
            texture.SetPixel(0, 0, Color.white);
            texture.Apply(false, false);
            _white = Sprite.Create(texture, new Rect(0, 0, 1, 1), new Vector2(0.5f, 0.5f),
                                   1f, 0, SpriteMeshType.FullRect);
            _white.name = "PixelFill.White";
            return _white;
        }

        /// <summary>Places the rectangle in the 640 x 480 screen space.</summary>
        public void Apply()
        {
            EnsureRenderer();
            _renderer.sprite = WhiteSprite();
            _renderer.color = colour;
            _renderer.sortingOrder = sortingOrder;
            transform.localPosition = GameResolution.RectCenter(area);
            float sx = area.width;
            float sy = area.height;
            transform.localScale = new Vector3(sx, sy, 1f);
        }

        public void SetArea(Rect value)
        {
            area = value;
            Apply();
        }

        public void SetColour(Color value)
        {
            colour = value;
            Apply();
        }

        /// <summary>Creates a filled rectangle inside the given parent.</summary>
        public static PixelFill Create(GameObject parent, Rect area, Color colour,
                                       int sortingOrder = 0, string name = null)
        {
            var go = new GameObject(name ?? "Fill");
            go.transform.SetParent(parent.transform, false);
            var fill = go.AddComponent<PixelFill>();
            fill.area = area;
            fill.colour = colour;
            fill.sortingOrder = sortingOrder;
            fill.Apply();
            return fill;
        }
    }
}
