using UnityEngine;

public static class GoFaction
{
    public static string Run()
    {
        Sango2.ScreenRouter router = Object.FindFirstObjectByType<Sango2.ScreenRouter>();
        if (router == null)
        {
            return "no router";
        }
        router.Go("faction");
        return "ok";
    }
}
