using System;
using System.Collections.Generic;
using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// Decoder for the game's <c>.SHP</c> sprite containers (magic <c>TLHS</c>).
    ///
    /// Layout (recovered with REA/Ghidra from SANGO2.EXE):
    /// <code>
    ///   header
    ///     +0x00 char[4] "TLHS"
    ///     +0x14 u32 width in pixels
    ///     +0x18 u32 row count
    ///     +0x1c u32 y anchor
    ///     +0x20 u32 x anchor
    ///     +0x24 u32[row count] block offsets (relative to the start of the file)
    ///
    ///   block (one sprite row)
    ///     repeated segment: [u16 x][u16 count][count x u16 RGB565 colour]
    ///     terminated by 0xFFFF
    /// </code>
    ///
    /// The pixel words are RGB565; 0x7FFF is the transparent colour.
    ///
    /// The original turns them into the 15 bit surface layout when it loads
    /// a shape - <c>((v >> 1) & 0x7FE0) | (v & 0x1F)</c> in
    /// <c>FUN_0046B3D0</c> - because the game runs on an RGB555 display
    /// surface.  Red and green therefore lose their lowest bit while the blue
    /// channel is kept as it is:
    ///
    /// <code>
    ///   red   = (value >> 11) & 0x1F
    ///   green = (value >> 6)  & 0x1F
    ///   blue  =  value        & 0x1F
    /// </code>
    /// </summary>
    public static class Shp
    {
        public const ushort Transparent = 0x7FFF;

        /// <summary>Which point of a sprite the game positions it by.</summary>
        public enum SpriteAnchor
        {
            Center,
            TopLeft,
            TopRight,
            BottomLeft,
            BottomRight,
            /// <summary>The anchor stored in the shape header.</summary>
            Game,
        }

        public sealed class Decoded
        {
            public int Width;
            public int Height;
            public int XAnchor;
            public int YAnchor;
            public Color32[] Pixels;
        }

        public static Decoded Decode(byte[] buffer)
        {
            return Decode(buffer, 0);
        }

        /// <summary>
        /// Decodes a shape, optionally fading every pixel.
        /// </summary>
        /// <param name="buffer">The raw shape file.</param>
        /// <param name="fadeMode">
        /// The blend mode the original applies while drawing the shape:
        /// 0 draws it unchanged, 8 draws it at half brightness.  The faded
        /// pixels go through the same tables as the palette
        /// (<c>FUN_00457D12</c>).
        /// </param>
        public static Decoded Decode(byte[] buffer, int fadeMode)
        {
            if (buffer == null || buffer.Length < 0x28 ||
                buffer[0] != 0x54 || buffer[1] != 0x4C || buffer[2] != 0x48 || buffer[3] != 0x53)
            {
                return null;
            }

            int widthField = ReadU32(buffer, 0x14);
            int rows = ReadU32(buffer, 0x18);
            if (rows <= 0 || rows >= 4096)
            {
                return null;
            }

            int[] offsets = new int[rows];
            for (int i = 0; i < rows; i++)
            {
                offsets[i] = ReadU32(buffer, 0x24 + i * 4);
                if (offsets[i] <= 0 || offsets[i] >= buffer.Length)
                {
                    return null;
                }
            }

            // The header width is only a hint; the real width is the rightmost
            // pixel any block touches.
            int maxX = widthField;
            List<Segment>[] blocks = new List<Segment>[rows];
            for (int row = 0; row < rows; row++)
            {
                blocks[row] = new List<Segment>();
                int pos = offsets[row];
                while (pos + 4 <= buffer.Length)
                {
                    int x = ReadU16(buffer, pos);
                    int count = ReadU16(buffer, pos + 2);
                    if (x == 0xFFFF)
                    {
                        break;
                    }
                    if (count == 0)
                    {
                        pos += 4;
                        continue;
                    }
                    if (pos + 4 + count * 2 > buffer.Length)
                    {
                        break;
                    }
                    blocks[row].Add(new Segment { X = x, Count = count, Base = pos + 4 });
                    if (x + count > maxX)
                    {
                        maxX = x + count;
                    }
                    pos += 4 + count * 2;
                }
            }

            int width = Mathf.Max(maxX, 1);
            int height = Mathf.Max(rows, 1);
            var pixels = new Color32[width * height];

            for (int row = 0; row < rows; row++)
            {
                List<Segment> segments = blocks[row];
                for (int s = 0; s < segments.Count; s++)
                {
                    Segment segment = segments[s];
                    for (int i = 0; i < segment.Count; i++)
                    {
                        ushort value = (ushort)ReadU16(buffer, segment.Base + i * 2);
                        if (value == Transparent)
                        {
                            continue;
                        }
                        int px = segment.X + i;
                        if (px < 0 || px >= width)
                        {
                            continue;
                        }
                        // The game runs on a 15 bit surface, so the stored
                        // 16 bit colour loses the lowest bit of its red and
                        // green channel (FUN_0046B3D0).
                        ushort surface = Palette.ToSurface(value);
                        if (fadeMode > 0)
                        {
                            surface = Palette.FadeSurface(surface, fadeMode);
                        }
                        Color32 colour = Palette.FromSurface555(surface);
                        pixels[row * width + px] = colour;
                    }
                }
            }

            return new Decoded
            {
                Width = width,
                Height = height,
                XAnchor = ReadU32(buffer, 0x20),
                YAnchor = ReadU32(buffer, 0x1C),
                Pixels = pixels,
            };
        }

        private struct Segment
        {
            public int X;
            public int Count;
            public int Base;
        }

        public static Texture2D ToTexture(Decoded decoded, string name)
        {
            var texture = new Texture2D(decoded.Width, decoded.Height, TextureFormat.RGBA32, false);
            // Unity's textures start at the bottom left, the game's rows run
            // from the top down, so the rows are copied the other way round.
            var flipped = new Color32[decoded.Pixels.Length];
            int rowLength = decoded.Width;
            for (int y = 0; y < decoded.Height; y++)
            {
                System.Array.Copy(
                    decoded.Pixels, (decoded.Height - 1 - y) * rowLength,
                    flipped, y * rowLength, rowLength);
            }
            texture.SetPixels32(flipped);
            texture.Apply(false, false);
            texture.filterMode = FilterMode.Point;
            texture.wrapMode = TextureWrapMode.Clamp;
            texture.name = name;
            return texture;
        }

        public static Sprite ToSprite(Decoded decoded, string name)
        {
            return ToSprite(decoded, name, SpriteAnchor.Center);
        }

        /// <summary>
        /// Builds a sprite from a decoded shape.  One texture pixel is one
        /// world unit, so a 640 x 480 shape covers the whole screen.
        /// </summary>
        public static Sprite ToSprite(Decoded decoded, string name, SpriteAnchor anchor)
        {
            Texture2D texture = ToTexture(decoded, name);
            Vector2 pivot = AnchorPivot(decoded, anchor);
            Sprite sprite = Sprite.Create(
                texture, new Rect(0, 0, decoded.Width, decoded.Height), pivot,
                1f, 0, SpriteMeshType.FullRect);
            sprite.name = name;
            return sprite;
        }

        /// <summary>
        /// The pivot of a sprite in Unity's 0..1 texture space.
        ///
        /// The game's own anchor is stored in the shape header: +0x1c is the
        /// y anchor and +0x20 the x anchor, counted from the top left of the
        /// shape.  It is the point the original drew the shape at.
        /// </summary>
        public static Vector2 AnchorPivot(Decoded decoded, SpriteAnchor anchor)
        {
            switch (anchor)
            {
                case SpriteAnchor.TopLeft:
                    return new Vector2(0f, 1f);
                case SpriteAnchor.TopRight:
                    return new Vector2(1f, 1f);
                case SpriteAnchor.BottomLeft:
                    return new Vector2(0f, 0f);
                case SpriteAnchor.BottomRight:
                    return new Vector2(1f, 0f);
                case SpriteAnchor.Game:
                    return new Vector2(
                        decoded.XAnchor / (float)Mathf.Max(decoded.Width, 1),
                        1f - decoded.YAnchor / (float)Mathf.Max(decoded.Height, 1));
                default:
                    return new Vector2(0.5f, 0.5f);
            }
        }

        private static int ReadU16(byte[] buffer, int offset)
        {
            return buffer[offset] | (buffer[offset + 1] << 8);
        }

        private static int ReadU32(byte[] buffer, int offset)
        {
            return buffer[offset]
                   | (buffer[offset + 1] << 8)
                   | (buffer[offset + 2] << 16)
                   | (buffer[offset + 3] << 24);
        }
    }
}
