using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// The original game runs at 640 x 480.  Everything in this port is
    /// authored in that virtual resolution and scaled to the device, so the
    /// layout matches the original pixel for pixel.
    ///
    /// The coordinate system used by the game is the screen's own: the origin
    /// is the top left corner, x grows to the right and y grows downwards.
    /// These helpers convert that into Unity's world space, where the origin
    /// is in the middle of the screen and y grows upwards.
    /// </summary>
    public static class GameResolution
    {
        public const int Width = 640;
        public const int Height = 480;

        /// <summary>The aspect ratio of the original screen (4:3).</summary>
        public static float Aspect => Width / (float)Height;

        /// <summary>
        /// Converts a point in the game's screen space (top left origin) into
        /// Unity world space (centre origin, y up).
        /// </summary>
        public static Vector3 ToWorld(float x, float y)
        {
            return new Vector3(x - Width * 0.5f, Height * 0.5f - y, 0f);
        }

        public static Vector3 ToWorld(Vector2 point)
        {
            return ToWorld(point.x, point.y);
        }

        /// <summary>Converts Unity world space back into the game's screen space.</summary>
        public static Vector2 ToScreen(Vector3 world)
        {
            return new Vector2(world.x + Width * 0.5f, Height * 0.5f - world.y);
        }

        /// <summary>The world position of the centre of a screen-space rectangle.</summary>
        public static Vector3 RectCenter(Rect rect)
        {
            return ToWorld(rect.x + rect.width * 0.5f, rect.y + rect.height * 0.5f);
        }

        /// <summary>
        /// The camera viewport that shows the whole 640 x 480 area, centred
        /// on the device screen.  Everything outside it is black, which is
        /// what the original did on a screen that was not 4:3.
        /// </summary>
        public static Rect Viewport()
        {
            float screenAspect = Screen.width / (float)Mathf.Max(Screen.height, 1);
            if (screenAspect > Aspect)
            {
                // The device is wider than 4:3 - pillarbox it.
                float width = Aspect / screenAspect;
                return new Rect((1f - width) * 0.5f, 0f, width, 1f);
            }
            // The device is taller than 4:3 - letterbox it.
            float height = screenAspect / Aspect;
            return new Rect(0f, (1f - height) * 0.5f, 1f, height);
        }
    }
}
