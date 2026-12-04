using System.Text;
using UnityEngine;

/// <summary>
/// Lists every sprite in the scene, so that leftovers from another screen
/// become visible.
/// </summary>
public static class SceneSprites
{
    public static string Run()
    {
        var sb = new StringBuilder();
        foreach (Sango2.PixelSprite sprite in
                 Object.FindObjectsByType<Sango2.PixelSprite>(FindObjectsSortMode.None))
        {
            sb.Append(sprite.gameObject.scene.name).Append(" | ")
              .Append(sprite.transform.parent != null ? sprite.transform.parent.name : "-")
              .Append(" | ").Append(sprite.gameObject.name)
              .Append(" | sprite=").Append(sprite.sprite != null ? sprite.sprite.name : "null")
              .Append(" | area=").Append(sprite.area.ToString())
              .Append(" | order=").Append(sprite.sortingOrder)
              .AppendLine();
        }
        foreach (Sango2.PixelText text in
                 Object.FindObjectsByType<Sango2.PixelText>(FindObjectsSortMode.None))
        {
            sb.Append("TEXT | ")
              .Append(text.transform.parent != null ? text.transform.parent.name : "-")
              .Append(" | ").Append(text.gameObject.name)
              .Append(" | '").Append(text.text).Append("'")
              .Append(" | order=").Append(text.sortingOrder)
              .AppendLine();
        }
        Debug.Log(sb.ToString());
        return sb.ToString();
    }
}
