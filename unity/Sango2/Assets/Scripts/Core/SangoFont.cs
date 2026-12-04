using System;
using System.Collections.Generic;
using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// The two bitmap fonts the original game ships with.
    ///
    /// <c>SANGO.INI</c> defines seven font slots; only the two that carry a
    /// Chinese bitmap are used by the port:
    /// <list type="bullet">
    /// <item><c>FONTS01</c> - <c>SANGO.20</c> (20x20, 3 bytes per row) with
    ///   <c>MINGASC.20</c> (10x20, 2 bytes per row).  This is the default.</item>
    /// <item><c>FONTS04</c> - <c>SANGO.15</c> (16x15, 2 bytes per row) with
    ///   <c>OLDASC.15</c> (8x15, 1 byte per row).</item>
    /// </list>
    ///
    /// The lookup recovered from <c>Sango2.exe</c> (<c>FUN_0046CB50</c>) is
    /// <code>
    ///   slot = (lead - 0x81) * 157 + (trail < 0x7F ? trail - 0x40 : trail - 0x62)
    /// </code>
    /// and <c>SANGO.IDX</c> turns that slot into a glyph number.  The port
    /// keeps its text as UTF-8, so the runtime uses a pre-built Unicode to
    /// glyph table (<c>Resources/sango_font.bytes</c>, produced by
    /// <c>tools/make_font_table.py</c>).
    ///
    /// Drawing follows <c>FUN_0046CCC0</c> / <c>FUN_0046CB80</c>:
    /// a character is drawn at (x, y), the shadow one pixel down and to the
    /// right, and the pen advances by the font's character width - 20 pixels
    /// for a Chinese glyph and 10 for an ASCII one in <c>FONTS01</c>.
    /// </summary>
    public sealed class SangoFont
    {
        /// <summary>Which of the game's font slots to use.</summary>
        public enum Size
        {
            /// <summary>SANGO.INI [FONTS01] - SANGO.20 + MINGASC.20.</summary>
            Large,
            /// <summary>SANGO.INI [FONTS04] - SANGO.15 + OLDASC.15.</summary>
            Small,
        }

        private sealed class Variant
        {
            public byte[] Chinese;
            public int ChineseWidth;
            public int ChineseHeight;
            public int ChineseBytes;
            public int ChineseBytesPerLine;

            public byte[] Ascii;
            public int AsciiWidth;
            public int AsciiHeight;
            public int AsciiBytes;
            public int AsciiBytesPerLine;
        }

        private static SangoFont _instance;

        public static SangoFont Instance => _instance;

        private readonly Variant _large = new Variant();
        private readonly Variant _small = new Variant();
        private readonly Dictionary<char, int> _glyphs = new Dictionary<char, int>(16384);

        /// <summary>Number of glyphs the font holds.</summary>
        public int GlyphCount { get; private set; }

        private SangoFont()
        {
        }

        /// <summary>Loads the fonts from the archive and the glyph table.</summary>
        public static SangoFont Load()
        {
            if (_instance != null)
            {
                return _instance;
            }

            // Pak.Open returns the archive that is already open, so this also
            // works after a domain reload in the editor.
            Pak pak = Pak.Open();
            if (pak == null)
            {
                Debug.LogError("Sango2: cannot open Sango2.pak - no fonts");
                return null;
            }

            byte[] index = pak.ReadData("SANGO.IDX");
            byte[] cjk20 = pak.ReadData("SANGO.20");
            byte[] cjk15 = pak.ReadData("SANGO.15");
            byte[] ascii20 = pak.ReadData("MINGASC.20");
            byte[] ascii15 = pak.ReadData("OLDASC.15");
            if (index == null || cjk20 == null || cjk15 == null ||
                ascii20 == null || ascii15 == null)
            {
                Debug.LogError("Sango2: the font files are missing from the archive");
                return null;
            }

            var font = new SangoFont();
            font._large.Chinese = cjk20;
            font._large.ChineseWidth = 20;
            font._large.ChineseHeight = 20;
            font._large.ChineseBytes = 60;
            font._large.ChineseBytesPerLine = 3;
            font._large.Ascii = ascii20;
            font._large.AsciiWidth = 10;
            font._large.AsciiHeight = 20;
            font._large.AsciiBytes = 40;
            font._large.AsciiBytesPerLine = 2;

            font._small.Chinese = cjk15;
            font._small.ChineseWidth = 16;
            font._small.ChineseHeight = 15;
            font._small.ChineseBytes = 30;
            font._small.ChineseBytesPerLine = 2;
            font._small.Ascii = ascii15;
            font._small.AsciiWidth = 8;
            font._small.AsciiHeight = 15;
            font._small.AsciiBytes = 15;
            font._small.AsciiBytesPerLine = 1;

            font.LoadGlyphTable();
            _instance = font;
            Debug.Log($"Sango2: fonts loaded - {font._glyphs.Count} glyphs");
            return font;
        }

        private void LoadGlyphTable()
        {
            TextAsset asset = Resources.Load<TextAsset>("sango_font");
            if (asset == null)
            {
                Debug.LogError("Sango2: Resources/sango_font.bytes is missing");
                return;
            }
            byte[] raw = asset.bytes;
            int count = raw.Length / 4;
            GlyphCount = count;
            for (int i = 0; i < count; i++)
            {
                int point = raw[i * 4] | (raw[i * 4 + 1] << 8);
                int glyph = raw[i * 4 + 2] | (raw[i * 4 + 3] << 8);
                if (point <= 0 || point > 0xFFFF)
                {
                    continue;
                }
                char c = (char)point;
                if (!_glyphs.ContainsKey(c))
                {
                    _glyphs.Add(c, glyph);
                }
            }
        }

        private Variant Get(Size size)
        {
            return size == Size.Small ? _small : _large;
        }

        /// <summary>The glyph number of a character, or -1 when it has none.</summary>
        public int GlyphOf(char c)
        {
            int glyph;
            return _glyphs.TryGetValue(c, out glyph) ? glyph : -1;
        }

        /// <summary>Height of one line of text, in pixels.</summary>
        public int LineHeight(Size size)
        {
            Variant v = Get(size);
            return Mathf.Max(v.ChineseHeight, v.AsciiHeight);
        }

        /// <summary>The width of a string in pixels.</summary>
        public int Measure(string text, Size size)
        {
            if (string.IsNullOrEmpty(text))
            {
                return 0;
            }
            Variant v = Get(size);
            int width = 0;
            for (int i = 0; i < text.Length; i++)
            {
                char c = text[i];
                width += c < 0x80 ? v.AsciiWidth : v.ChineseWidth;
            }
            return width;
        }

        /// <summary>
        /// Draws a string into a pixel buffer.
        ///
        /// The buffer is top-down, in the game's own screen space.  The shadow
        /// is drawn one pixel down and to the right of the glyph, exactly as
        /// the original's blitter does.
        /// </summary>
        public void Draw(Color32[] pixels, int bufferWidth, int bufferHeight,
                         string text, int x, int y, Color32 colour, Color32 shadow,
                         Size size, bool drawShadow)
        {
            if (string.IsNullOrEmpty(text))
            {
                return;
            }
            Variant v = Get(size);
            int pen = x;
            for (int i = 0; i < text.Length; i++)
            {
                char c = text[i];
                if (c < 0x80)
                {
                    // ASCII - the font holds the 256 code points in order.
                    if (c != ' ')
                    {
                        if (drawShadow)
                        {
                            BlitGlyph(pixels, bufferWidth, bufferHeight, v.Ascii, c,
                                      v.AsciiWidth, v.AsciiHeight, v.AsciiBytes,
                                      v.AsciiBytesPerLine, pen + 1, y + 1, shadow);
                        }
                        BlitGlyph(pixels, bufferWidth, bufferHeight, v.Ascii, c,
                                  v.AsciiWidth, v.AsciiHeight, v.AsciiBytes,
                                  v.AsciiBytesPerLine, pen, y, colour);
                    }
                    pen += v.AsciiWidth;
                }
                else
                {
                    int glyph = GlyphOf(c);
                    if (glyph >= 0)
                    {
                        if (drawShadow)
                        {
                            BlitGlyph(pixels, bufferWidth, bufferHeight, v.Chinese, glyph,
                                      v.ChineseWidth, v.ChineseHeight, v.ChineseBytes,
                                      v.ChineseBytesPerLine, pen + 1, y + 1, shadow);
                        }
                        BlitGlyph(pixels, bufferWidth, bufferHeight, v.Chinese, glyph,
                                  v.ChineseWidth, v.ChineseHeight, v.ChineseBytes,
                                  v.ChineseBytesPerLine, pen, y, colour);
                    }
                    pen += v.ChineseWidth;
                }
            }
        }

        private static void BlitGlyph(Color32[] pixels, int bufferWidth, int bufferHeight,
                                      byte[] font, int glyph, int width, int height,
                                      int stride, int bytesPerLine, int x, int y,
                                      Color32 colour)
        {
            int baseOffset = glyph * stride;
            if (baseOffset < 0 || baseOffset + stride > font.Length)
            {
                return;
            }
            for (int row = 0; row < height; row++)
            {
                int py = y + row;
                if (py < 0 || py >= bufferHeight)
                {
                    continue;
                }
                int lineOffset = baseOffset + row * bytesPerLine;
                for (int col = 0; col < width; col++)
                {
                    int byteIndex = lineOffset + (col >> 3);
                    if (byteIndex < 0 || byteIndex >= font.Length)
                    {
                        continue;
                    }
                    int bit = (font[byteIndex] >> (7 - (col & 7))) & 1;
                    if (bit == 0)
                    {
                        continue;
                    }
                    int px = x + col;
                    if (px < 0 || px >= bufferWidth)
                    {
                        continue;
                    }
                    pixels[py * bufferWidth + px] = colour;
                }
            }
        }
    }
}
