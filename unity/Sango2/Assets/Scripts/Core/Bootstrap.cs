using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// The game's root object.  It opens the archive, loads the data and
    /// creates the first screen.
    ///
    /// The original game shows the title screen first; from there the player
    /// picks a scenario, a ruler and starts playing.
    /// </summary>
    public sealed class Bootstrap : MonoBehaviour
    {
        [Tooltip("The screen to show first.  The original always starts at the title.")]
        public string firstScreen = "title";

        private void Awake()
        {
            Application.targetFrameRate = 60;
            QualitySettings.vSyncCount = 1;

            Pak pak = Pak.Open();
            if (pak == null)
            {
                Debug.LogError("Sango2: cannot open Sango2.pak - the game cannot start");
                return;
            }

            GameDatabase database = GameDatabase.Load();
            if (database == null)
            {
                Debug.LogError("Sango2: cannot load gamedata.json - the game cannot start");
                return;
            }

            GameSession session = GameSession.Create(database);
            ScreenRouter router = GetComponent<ScreenRouter>();
            if (router == null)
            {
                router = gameObject.AddComponent<ScreenRouter>();
            }
            router.Session = session;
            router.Go(firstScreen);
        }
    }
}
