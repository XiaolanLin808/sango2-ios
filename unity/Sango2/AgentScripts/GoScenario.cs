var router = UnityEngine.Object.FindFirstObjectByType<Sango2.ScreenRouter>();
if (router == null)
{
    return "no router";
}
router.Go("scenario");
return "ok";
