using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// The game's 16 bit palette.
    ///
    /// The original renders into a 16 bit DirectDraw surface.  Both the
    /// shape data and the colour constants the engine passes to the text and
    /// fill routines are stored as RGB565 (red in the high bits):
    ///
    /// <code>
    ///   red   = (value >> 11) & 0x1f
    ///   green = (value >>  5) & 0x3f
    ///   blue  =  value        & 0x1f
    /// </code>
    ///
    /// The running copy of the game, however, uses an RGB555 display
    /// surface - <c>DAT_004d25cc</c> is 2, <c>DAT_0049d7fc</c> is 1 and the
    /// surface mask <c>_DAT_0049dd48</c> is 0x7BDE - so every colour is
    /// narrowed down to five bits per channel before it reaches the screen:
    ///
    /// <code>
    ///   ((value >> 1) & 0x7FE0) | (value & 0x1F)
    /// </code>
    ///
    /// That is what <c>FUN_0046B3D0</c> does to the shape pixels and
    /// <c>FUN_00455F8B</c> does to the palette constants, so the port
    /// decodes the colours the same way:
    ///
    /// <code>
    ///   red   = (value >> 11) & 0x1F
    ///   green = (value >>  6) & 0x1F
    ///   blue  =  value        & 0x1F
    /// </code>
    ///
    /// A five bit channel is widened to eight bit with <c>c * 255 / 31</c>.
    /// </summary>
    public static class Palette
    {
        /// <summary>Normal text and highlights.</summary>
        public const ushort White = 0xFFFF;
        /// <summary>The shadow under normal text.</summary>
        public const ushort Shadow = 0x8410;
        /// <summary>The colour of the focused entry.</summary>
        public const ushort Selected = 0xF904;
        /// <summary>The shadow under the focused entry.</summary>
        public const ushort SelectedShadow = 0x8082;
        /// <summary>The second level shadow used by the triple text mode.</summary>
        public const ushort Shadow2 = 0x2104;
        /// <summary>The muted text of the triple text mode.</summary>
        public const ushort Muted = 0x84D2;
        /// <summary>The panel fill colour (<c>DAT_0048CD2C</c>).</summary>
        public const ushort Background = 0x008F;

        /// <summary>Converts a 16 bit surface colour into a Unity colour.</summary>
        public static Color32 FromSurface(ushort value)
        {
            int r = ((value >> 11) & 0x1F) * 255 / 31;
            int g = ((value >> 6) & 0x1F) * 255 / 31;
            int b = (value & 0x1F) * 255 / 31;
            return new Color32((byte)r, (byte)g, (byte)b, (byte)255);
        }

        public static Color WhiteColor => FromSurface(White);
        public static Color ShadowColor => FromSurface(Shadow);
        public static Color SelectedColor => FromSurface(Selected);
        public static Color SelectedShadowColor => FromSurface(SelectedShadow);
        public static Color Shadow2Color => FromSurface(Shadow2);
        public static Color BackgroundColor => FromSurface(Background);

        /// <summary>
        /// Narrows a 16 bit colour down to the layout of the game's 15 bit
        /// surface, the way <c>FUN_0046B3D0</c> and <c>FUN_00455F8B</c> do:
        /// <c>((value >> 1) & 0x7FE0) | (value & 0x1F)</c>.
        /// </summary>
        public static ushort ToSurface(ushort value)
        {
            return (ushort)(((value >> 1) & 0x7FE0) | (value & 0x1F));
        }

        /// <summary>
        /// Fades a colour that is already in the 15 bit surface layout.
        /// </summary>
        /// <param name="surface">The colour in the RGB555 surface layout.</param>
        /// <param name="mode">The blend mode, 0 to 16.</param>
        public static ushort FadeSurface(ushort surface, int mode)
        {
            if (mode <= 0)
            {
                return surface;
            }
            if (mode > 16)
            {
                mode = 16;
            }
            int scale = mode * 255 / 16;
            return (ushort)(FadeLow(surface & 0xFF, scale) +
                            FadeHigh((surface >> 8) & 0xFF, scale));
        }

        /// <summary>
        /// The colour remapping tables the original builds for its blend
        /// modes (<c>FUN_00457D12</c>).
        ///
        /// Mode <c>n</c> scales every channel of a colour down to
        /// <c>n / 16</c> of its brightness.  The original uses mode 8 - half
        /// brightness - for the cities on the faction map that do not belong
        /// to the ruler the player is looking at.
        /// </summary>
        /// <param name="value">The 16 bit colour, still in the RGB565 layout.</param>
        /// <param name="mode">The blend mode, 0 to 16.</param>
        public static ushort Fade(ushort value, int mode)
        {
            if (mode <= 0)
            {
                return value;
            }
            return FadeSurface(ToSurface(value), mode);
        }

        /// <summary>The low byte table of the blend mode.</summary>
        private static int FadeLow(int value, int scale)
        {
            int blue = (((value & 0x1F) * 8 * scale) / 0xFF & 0xF8) >> 3;
            int green = ((((value >> 2) & 0x38) * scale) / 0xFF & 0xF8) << 2;
            return blue | green;
        }

        /// <summary>The high byte table of the blend mode.</summary>
        private static int FadeHigh(int value, int scale)
        {
            int red = ((((value & 0x7C) * 2 * scale) / 0xFF & 0xF8) << 7);
            int green = ((((value & 3) * 0x40 * scale) / 0xFF & 0xF8) << 2);
            return red | green;
        }

        /// <summary>
        /// The 8 bit colour of a surface pixel, the way the original's
        /// fifteen bit surface reaches the screen.
        /// </summary>
        public static Color32 FromSurface555(ushort value)
        {
            int r = ((value >> 10) & 0x1F) * 255 / 31;
            int g = ((value >> 5) & 0x1F) * 255 / 31;
            int b = (value & 0x1F) * 255 / 31;
            return new Color32((byte)r, (byte)g, (byte)b, (byte)255);
        }
    }
}
