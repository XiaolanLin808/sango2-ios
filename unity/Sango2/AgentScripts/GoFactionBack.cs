using System;
using System.Reflection;
using UnityEngine;
using Object = UnityEngine.Object;

/// <summary>
/// Raises the faction screen's "back" request, which the original sends
/// with the message 0x80000, and reports what is on the display afterwards.
/// </summary>
public static class GoFactionBack
{
    public static string Run()
    {
        Sango2.FactionSelectScreen faction =
            Object.FindFirstObjectByType<Sango2.FactionSelectScreen>();
        if (faction == null)
        {
            return "no faction screen";
        }

        FieldInfo field = typeof(Sango2.FactionSelectScreen).GetField(
            "BackRequested", BindingFlags.NonPublic | BindingFlags.Instance);
        if (field == null)
        {
            return "no BackRequested";
        }
        var request = field.GetValue(faction) as Action;
        if (request == null)
        {
            return "nothing is listening";
        }
        request.Invoke();

        var sb = new System.Text.StringBuilder();
        sb.Append("era=")
          .Append(Object.FindFirstObjectByType<Sango2.EraSelectScreen>() != null)
          .Append(" faction=")
          .Append(Object.FindFirstObjectByType<Sango2.FactionSelectScreen>() != null)
          .AppendLine();
        foreach (Transform child in Object.FindFirstObjectByType<Sango2.ScreenRouter>()
                 .transform)
        {
            sb.Append("child ").Append(child.name)
              .Append(" active=").Append(child.gameObject.activeSelf)
              .AppendLine();
        }
        return sb.ToString();
    }
}
