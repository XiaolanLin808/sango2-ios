using System.Collections.Generic;
using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// Switches between the game's screens.
    ///
    /// The original game is a state machine: every screen has a number, and
    /// events move it to another one.  The screen names here mirror the
    /// original's states.
    /// </summary>
    public sealed class ScreenRouter : MonoBehaviour
    {
        public GameSession Session;

        // Every screen that is still alive.  The original only ever has one
        // screen on the display, so the router closes all of them before it
        // opens the next one.
        private readonly List<GameObject> _screens = new List<GameObject>();

        private void Start()
        {
            if (_screens.Count == 0)
            {
                Go("title");
            }
        }

        /// <summary>Shows the screen with the given name.</summary>
        public void Go(string screen)
        {
            CloseScreens();

            GameObject go;
            switch (screen)
            {
                case "title":
                    go = BuildTitle();
                    break;
                case "scenario":
                    go = BuildEraSelect();
                    break;
                case "faction":
                    go = BuildFactionSelect();
                    break;
                default:
                    Debug.LogWarning($"Sango2: unknown screen '{screen}'");
                    go = BuildTitle();
                    break;
            }
            _screens.Add(go);
        }

        /// <summary>
        /// Closes every open screen.
        ///
        /// The screens are switched off first, so that they stop drawing
        /// right away; <c>Destroy</c> only removes the object at the end of
        /// the frame, and a screen that is still on the display would draw
        /// itself over the new one.
        ///
        /// Every screen is a child of the router, so all of the children are
        /// closed - not only the ones this router built.  A screen that was
        /// left in the scene by an earlier run would otherwise stay on the
        /// display and draw itself over the new one.
        /// </summary>
        private void CloseScreens()
        {
            foreach (Transform child in transform)
            {
                GameObject screen = child.gameObject;
                screen.SetActive(false);
                Destroy(screen);
            }
            _screens.Clear();
        }

        private GameObject BuildTitle()
        {
            var go = new GameObject("TitleScreen");
            go.transform.SetParent(transform, false);
            var title = go.AddComponent<TitleScreen>();
            title.MenuChosen += OnMenuChosen;
            return go;
        }

        private GameObject BuildEraSelect()
        {
            var go = new GameObject("EraSelectScreen");
            go.transform.SetParent(transform, false);
            var era = go.AddComponent<EraSelectScreen>();
            era.EraChosen += OnEraChosen;
            return go;
        }

        private GameObject BuildFactionSelect()
        {
            var go = new GameObject("FactionSelectScreen");
            go.transform.SetParent(transform, false);
            var faction = go.AddComponent<FactionSelectScreen>();
            faction.Session = Session;
            faction.FactionChosen += OnFactionChosen;
            faction.BackRequested += OnFactionBack;
            return go;
        }

        private void OnFactionChosen(string king)
        {
            Debug.Log($"Sango2: starting the game as '{king}'");
        }

        /// <summary>
        /// The original sends the message 0x80000, which closes the faction
        /// windows and opens the era select screen again.
        /// </summary>
        private void OnFactionBack()
        {
            Go("scenario");
        }

        private void OnEraChosen(int scenarioIndex)
        {
            if (Session != null)
            {
                Session.BeginScenario(scenarioIndex);
            }
            Go("faction");
        }

        private void OnMenuChosen(string label)
        {
            switch (label)
            {
                case "开始游戏":
                    Go("scenario");
                    break;
                case "游戏结束":
                    Application.Quit();
                    break;
                default:
                    Debug.Log($"Sango2: menu '{label}' chosen");
                    break;
            }
        }
    }
}
