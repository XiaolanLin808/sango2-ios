using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// A line of text drawn with the original's bitmap font.
    ///
    /// The component owns a small texture that holds the rendered string and
    /// places it in the 640 x 480 screen space, so the text lines up with the
    /// original pixel for pixel.  The glyphs are the ones from
    /// <c>SANGO.20</c> / <c>SANGO.15</c> inside the archive, not a system
    /// font.
    /// </summary>
    [ExecuteAlways]
    public sealed class PixelText : MonoBehaviour
    {
        [TextArea]
        public string text = string.Empty;
        /// <summary>Left edge of the text in the 640 x 480 screen space.</summary>
        public int x;
        /// <summary>Top edge of the text in the 640 x 480 screen space.</summary>
        public int y;
        public Color32 colour = new Color32(255, 255, 255, 255);
        public Color32 shadow = new Color32(131, 129, 131, 255);
        public bool drawShadow = true;
        public SangoFont.Size fontSize = SangoFont.Size.Large;
        public int sortingOrder = 20;

        private SpriteRenderer _renderer;
        private Texture2D _texture;
        private Sprite _sprite;
        private string _drawn = null;
        private int _drawnX = int.MinValue;
        private int _drawnY = int.MinValue;
        private Color32 _drawnColour;
        private Color32 _drawnShadow;
        private bool _drawnShadowOn;
        private SangoFont.Size _drawnSize;

        private void OnEnable()
        {
            EnsureRenderer();
            Refresh();
        }

        private void OnValidate()
        {
            EnsureRenderer();
            Refresh();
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

        /// <summary>Replaces the text and redraws it.</summary>
        public void SetText(string value)
        {
            text = value ?? string.Empty;
            Refresh();
        }

        /// <summary>Replaces the text, its colours and its position.</summary>
        public void SetText(string value, Color32 normal, Color32 dropShadow,
                            int left, int top)
        {
            text = value ?? string.Empty;
            colour = normal;
            shadow = dropShadow;
            x = left;
            y = top;
            Refresh();
        }

        /// <summary>Draws the string again when something changed.</summary>
        public void Refresh()
        {
            EnsureRenderer();
            if (_drawn == text && _drawnX == x && _drawnY == y && _sprite != null &&
                _drawnColour.Equals(colour) && _drawnShadow.Equals(shadow) &&
                _drawnShadowOn == drawShadow && _drawnSize == fontSize)
            {
                return;
            }

            SangoFont font = SangoFont.Instance != null ? SangoFont.Instance : SangoFont.Load();
            if (font == null)
            {
                return;
            }

            int width = font.Measure(text, fontSize);
            int height = font.LineHeight(fontSize);
            // One extra pixel so the shadow is not clipped.
            int textureWidth = Mathf.Max(width + 1, 1);
            int textureHeight = Mathf.Max(height + 1, 1);

            var pixels = new Color32[textureWidth * textureHeight];
            font.Draw(pixels, textureWidth, textureHeight, text, 0, 0,
                      colour, shadow, fontSize, drawShadow);

            if (_texture == null || _texture.width != textureWidth ||
                _texture.height != textureHeight)
            {
                if (_texture != null)
                {
                    DestroyImmediate(_texture);
                }
                _texture = new Texture2D(textureWidth, textureHeight,
                                         TextureFormat.RGBA32, false)
                {
                    filterMode = FilterMode.Point,
                    wrapMode = TextureWrapMode.Clamp,
                };
            }

            // Unity's textures run bottom-up, the game's rows run top-down.
            var flipped = new Color32[pixels.Length];
            for (int row = 0; row < textureHeight; row++)
            {
                System.Array.Copy(pixels, (textureHeight - 1 - row) * textureWidth,
                                   flipped, row * textureWidth, textureWidth);
            }
            _texture.SetPixels32(flipped);
            _texture.Apply(false, false);

            if (_sprite == null)
            {
                _sprite = Sprite.Create(_texture,
                                        new Rect(0, 0, textureWidth, textureHeight),
                                        new Vector2(0f, 1f), 1f, 0,
                                        SpriteMeshType.FullRect);
            }
            else
            {
                _sprite = Sprite.Create(_texture,
                                        new Rect(0, 0, textureWidth, textureHeight),
                                        new Vector2(0f, 1f), 1f, 0,
                                        SpriteMeshType.FullRect);
            }

            _renderer.sprite = _sprite;
            _renderer.sortingOrder = sortingOrder;
            // The sprite's pivot is its top left corner, so the object sits
            // exactly where the original would have drawn the string.
            transform.localPosition = GameResolution.ToWorld(x, y);

            _drawn = text;
            _drawnX = x;
            _drawnY = y;
            _drawnColour = colour;
            _drawnShadow = shadow;
            _drawnShadowOn = drawShadow;
            _drawnSize = fontSize;
        }

        /// <summary>Creates a text object inside the given parent.</summary>
        public static PixelText Create(GameObject parent, string value, int left, int top,
                                       Color32 normal, Color32 dropShadow,
                                       int sortingOrder = 20, string name = null)
        {
            var go = new GameObject(name ?? "Text");
            go.transform.SetParent(parent.transform, false);
            var label = go.AddComponent<PixelText>();
            label.text = value;
            label.x = left;
            label.y = top;
            label.colour = normal;
            label.shadow = dropShadow;
            label.sortingOrder = sortingOrder;
            label.Refresh();
            return label;
        }
    }
}
