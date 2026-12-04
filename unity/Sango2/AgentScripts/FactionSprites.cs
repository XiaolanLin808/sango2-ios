using System.Text;
using UnityEngine;

/// <summary>
/// Lists every sprite the faction select screen draws, with the rectangle it
/// covers in the game's 640 x 480 screen space.
/// </summary>
public static class FactionSprites
{
    public static string Run()
    {
        Sango2.FactionSelectScreen screen =
            Object.FindFirstObjectByType<Sango2.FactionSelectScreen>();
        if (screen == null)
        {
            return "no faction screen";
        }

        var sb = new StringBuilder();
        foreach (Transform child in screen.transform)
        {
            var sprite = child.GetComponent<Sango2.PixelSprite>();
            var text = child.GetComponent<Sango2.PixelText>();
            var fill = child.GetComponent<Sango2.PixelFill>();
            if (sprite != null)
            {
                sb.Append(child.name)
                  .Append(" sprite=").Append(sprite.sprite != null ? sprite.sprite.name : "null")
                  .Append(" tex=").Append(sprite.sprite != null ? sprite.sprite.texture.width + "x" + sprite.sprite.texture.height : "-")
                  .Append(" ppu=").Append(sprite.sprite != null ? sprite.sprite.pixelsPerUnit.ToString() : "-")
                  .Append(" bounds=").Append(sprite.sprite != null ? sprite.sprite.bounds.size.ToString() : "-")
                  .Append(" area=").Append(sprite.area.ToString())
                  .Append(" pos=").Append(child.localPosition.ToString())
                  .Append(" scale=").Append(child.localScale.ToString())
                  .Append(" order=").Append(sprite.sortingOrder)
                  .AppendLine();
            }
            else if (text != null)
            {
                sb.Append(child.name).Append(" text '").Append(text.text).AppendLine("'");
            }
            else if (fill != null)
            {
                sb.Append(child.name).Append(" fill ").Append(fill.area.ToString()).AppendLine();
            }
            else
            {
                sb.Append(child.name).Append(" ?").AppendLine();
            }
        }
        Debug.Log(sb.ToString());
        return sb.ToString();
    }
}
