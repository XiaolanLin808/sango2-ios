using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// The mouse handling the original's UI framework does.
    ///
    /// <c>FUN_0041CF77</c> hit-tests an item rectangle with **exclusive**
    /// right and bottom edges, so a click exactly on the border misses:
    /// <code>
    ///   return r.x < mx && mx < r.x + r.w && r.y < my && my < r.y + r.h;
    /// </code>
    /// </summary>
    public static class UiHit
    {
        /// <summary>True when the screen position is inside the rectangle.</summary>
        public static bool Hit(Rect area, float x, float y)
        {
            return area.xMin < x && x < area.xMax &&
                   area.yMin < y && y < area.yMax;
        }

        /// <summary>The mouse position in the game's 640 x 480 screen space.</summary>
        public static Vector2 Mouse()
        {
            Camera camera = Camera.main;
            if (camera == null)
            {
                return Vector2.zero;
            }
            Vector3 world = camera.ScreenToWorldPoint(Input.mousePosition);
            return GameResolution.ToScreen(world);
        }

        /// <summary>True when the left mouse button was pressed this frame.</summary>
        public static bool Clicked()
        {
            return Input.GetMouseButtonDown(0);
        }
    }
}
