using UnityEngine;

/// <summary>
/// Dumps what the faction select screen currently shows, so that the
/// numbers can be compared with the original's formulas without looking at
/// a picture.
/// </summary>
public static class FactionDiag
{
    public static string Run()
    {
        Sango2.FactionSelectScreen screen =
            Object.FindFirstObjectByType<Sango2.FactionSelectScreen>();
        if (screen == null)
        {
            return "no faction screen";
        }

        string text = screen.Describe();
        Debug.Log(text);
        return text;
    }
}
