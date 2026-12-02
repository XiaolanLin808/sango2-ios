"""Generate the iOS app icon from the game's own art.

Uses the decoded strategic map and a battle sprite so the icon is made of the
original assets rather than a placeholder.
"""

from __future__ import annotations

import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = r"C:\port\sanguo"
ASSETS = os.path.join(ROOT, "port", "Resources", "assets")
OUT_DIR = os.path.join(ROOT, "port", "Resources", "Assets.xcassets", "AppIcon.appiconset")
SIZE = 1024

CJK_FONTS = [
    "C:/Windows/Fonts/msjh.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simsun.ttc",
    "C:/Windows/Fonts/malgun.ttf",
]


def load_horse():
    """The decoded battle sprite used on the icon."""
    png_path = os.path.join(ROOT, "analysis", "shp_horse.png")
    if os.path.isfile(png_path):
        return Image.open(png_path).convert("RGBA")
    shp_path = os.path.join(ASSETS, "Shape", "force", "SHOR0009.SHP")
    if os.path.isfile(shp_path):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from shp_decode import Shp, to_image
        return to_image(Shp(shp_path))
    return None


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)

    bg = Image.new("RGB", (SIZE, SIZE), (24, 22, 34))

    # The strategic map, cropped square, as the backdrop.
    map_path = os.path.join(ASSETS, "Shape", "Map", "ChinaMap.png")
    if os.path.isfile(map_path):
        map_img = Image.open(map_path).convert("RGB")
        side = min(map_img.size)
        left = (map_img.width - side) // 2
        top = int((map_img.height - side) * 0.22)
        map_img = map_img.crop((left, top, left + side, top + side)).resize((SIZE, SIZE), Image.LANCZOS)
        bg = Image.blend(bg, map_img, 0.5)

    # Darken the lower third so the title stays readable over the map.
    shade = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    shade_pixels = shade.load()
    for y in range(SIZE):
        t = max(0.0, (y / SIZE - 0.60) / 0.40)
        alpha = int(210 * min(1.0, t))
        for x in range(SIZE):
            shade_pixels[x, y] = (10, 8, 18, alpha)
    bg = Image.alpha_composite(bg.convert("RGBA"), shade).convert("RGB")

    # A horse sprite on top (the sprite's last rows are its ground shadow).
    horse = load_horse()
    if horse is not None:
        horse = horse.crop((0, 0, horse.width, horse.height - 3))
        scale = int(SIZE * 0.56 / horse.height)
        horse = horse.resize((horse.width * scale, horse.height * scale), Image.LANCZOS)
        bg.paste(horse, ((SIZE - horse.width) // 2, int(SIZE * 0.08)), horse)

    # The title, drawn with a system CJK font.
    title = "三國群英傳 2"
    font = None
    for path in CJK_FONTS:
        try:
            font = ImageFont.truetype(path, 116)
            break
        except Exception:
            continue

    draw = ImageDraw.Draw(bg)
    if font is not None:
        box = draw.textbbox((0, 0), title, font=font)
        tw, th = box[2] - box[0], box[3] - box[1]
        tx = (SIZE - tw) // 2 - box[0]
        ty = int(SIZE * 0.76) - box[1]
        draw.rectangle([tx - 34, ty - 20, tx + tw + 34, ty + th + 20], fill=(14, 12, 22))
        draw.rectangle([tx - 34, ty - 20, tx + tw + 34, ty + th + 20],
                       outline=(190, 150, 60), width=3)
        draw.text((tx, ty), title, fill=(255, 226, 120), font=font)

    out = os.path.join(OUT_DIR, "AppIcon-1024.png")
    bg.save(out)
    print(f"wrote {out} {bg.size}")

    with open(os.path.join(OUT_DIR, "Contents.json"), "w", encoding="utf-8") as fh:
        fh.write("""{
  "images" : [
    {
      "filename" : "AppIcon-1024.png",
      "idiom" : "universal",
      "platform" : "ios",
      "size" : "1024x1024"
    }
  ],
  "info" : {
    "author" : "xcode",
    "version" : 1
  }
}
""")
    catalog = os.path.join(ROOT, "port", "Resources", "Assets.xcassets", "Contents.json")
    with open(catalog, "w", encoding="utf-8") as fh:
        fh.write('{\n  "info" : {\n    "author" : "xcode",\n    "version" : 1\n  }\n}\n')
    print("wrote asset catalog Contents.json")


if __name__ == "__main__":
    main()
