using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// A sprite drawn in the game's 640 x 480 screen space.
    ///
    /// The original game blits shapes with <c>FUN_0046b890(x, y, shape,
    /// flags)</c>, where x and y are pixels on the 640 x 480 screen with the
    /// origin in the top left corner.  This component mirrors that: it takes
    /// a rectangle in that space and places the sprite so it lines up with
    /// the original.
    /// </summary>
    [ExecuteAlways]
    public sealed class PixelSprite : MonoBehaviour
    {
        public Sprite sprite;
        public Color tint = Color.white;
        /// <summary>Where the rectangle sits in the 640 x 480 screen space.</summary>
        public Rect area = new Rect(0f, 0f, 0f, 0f);
        public int sortingOrder;

        private SpriteRenderer _renderer;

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

        /// <summary>Places the sprite in the 640 x 480 screen space.</summary>
        public void Apply()
        {
            EnsureRenderer();
            _renderer.sprite = sprite;
            _renderer.color = tint;
            _renderer.sortingOrder = sortingOrder;
            transform.localPosition = GameResolution.RectCenter(area);
            if (sprite != null)
            {
                // One world unit per screen pixel keeps the art pixel exact.
                float sx = area.width / Mathf.Max(sprite.bounds.size.x, 0.0001f);
                float sy = area.height / Mathf.Max(sprite.bounds.size.y, 0.0001f);
                transform.localScale = new Vector3(sx, sy, 1f);
            }
        }

        public void SetSprite(Sprite value)
        {
            sprite = value;
            Apply();
        }

        public void SetTint(Color value)
        {
            tint = value;
            Apply();
        }

        /// <summary>Creates a sprite object for the given rectangle.</summary>
        public static PixelSprite Create(
            GameObject parent, Sprite sprite, Rect area, int sortingOrder = 0, string name = null)
        {
            var go = new GameObject(name ?? (sprite != null ? sprite.name : "Sprite"));
            go.transform.SetParent(parent.transform, false);
            var pixel = go.AddComponent<PixelSprite>();
            pixel.sprite = sprite;
            pixel.area = area;
            pixel.sortingOrder = sortingOrder;
            pixel.Apply();
            return pixel;
        }
    }
}
