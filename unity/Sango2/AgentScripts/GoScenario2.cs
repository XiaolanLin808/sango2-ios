using UnityEngine;

/// <summary>
/// Opens the era select screen through the router, so that the screen's
/// creation can be traced.
/// </summary>
public static class GoScenario2
{
    public static string Run()
    {
        Sango2.ScreenRouter router =
            Object.FindFirstObjectByType<Sango2.ScreenRouter>();
        if (router == null)
        {
            return "no router";
        }
        router.Go("scenario");
        return "ok";
    }
}
