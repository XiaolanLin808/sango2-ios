using System.Reflection;
using UnityEngine;

/// <summary>
/// Opens the little confirm pop-up of the faction select screen, so that it
/// can be compared with the original.
///
/// The screen has to be open already - its contents are built in Start(),
/// which runs on the next frame.
/// </summary>
public static class GoFactionPopup
{
    public static string Run()
    {
        Sango2.FactionSelectScreen faction =
            Object.FindFirstObjectByType<Sango2.FactionSelectScreen>();
        if (faction == null)
        {
            return "no faction screen";
        }

        MethodInfo open = typeof(Sango2.FactionSelectScreen).GetMethod(
            "OpenPopup", BindingFlags.NonPublic | BindingFlags.Instance);
        if (open == null)
        {
            return "no OpenPopup";
        }
        try
        {
            open.Invoke(faction, null);
        }
        catch (TargetInvocationException error)
        {
            return "failed: " + error.InnerException;
        }
        return "ok";
    }
}
