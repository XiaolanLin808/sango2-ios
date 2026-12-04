using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// The game's main menu.
    ///
    /// The original draws the title screen as one 640 x 480 image
    /// (<c>SHAPE\MENU\TITLEBG.SHP</c>) that already contains the logo and the
    /// four menu labels, and then overlays a patch on the selected entry to
    /// change its appearance.  REA recovered the exact patch positions from
    /// the original binary, and a template match of the art against the
    /// background confirms them to the pixel:
    ///
    ///   开始游戏  MAIN01A/B  125x28  at (179, 180)
    ///   继续游戏  MAIN02A/B  125x28  at (348, 182)
    ///   设定选项  MAIN03A/B  128x29  at (178, 211)
    ///   游戏结束  MAIN04A/B  128x30  at (345, 210)
    ///
    /// The A variant is what the background already contains - a template
    /// match of MAIN01A against TITLEBG is pixel exact (error 0.00).  The B
    /// variant is the highlighted look; it is drawn on top of the selected
    /// entry.  Comparing the running game against both variants confirms it:
    /// with nothing selected every entry matches A, and the entry under the
    /// cursor switches to B.
    /// </summary>
    public sealed class TitleScreen : MonoBehaviour
    {
        private struct MenuEntry
        {
            public string Label;
            public string Patch;
            public Rect Area;
        }

        private static readonly MenuEntry[] Entries =
        {
            new MenuEntry { Label = "开始游戏", Patch = "SHAPE\\MENU\\MAIN01A.SHP", Area = new Rect(179, 180, 125, 28) },
            new MenuEntry { Label = "继续游戏", Patch = "SHAPE\\MENU\\MAIN02A.SHP", Area = new Rect(348, 182, 125, 28) },
            new MenuEntry { Label = "设定选项", Patch = "SHAPE\\MENU\\MAIN03A.SHP", Area = new Rect(178, 211, 128, 29) },
            new MenuEntry { Label = "游戏结束", Patch = "SHAPE\\MENU\\MAIN04A.SHP", Area = new Rect(345, 210, 128, 30) },
        };

        private PixelSprite _background;
        private readonly PixelSprite[] _patches = new PixelSprite[Entries.Length];
        private Sprite[] _normal;
        private Sprite[] _highlighted;

        private int _selected;
        private bool _ready;

        public event System.Action<string> MenuChosen;

        private void Start()
        {
            Build();
        }

        private void Build()
        {
            ShapeDatabase shapes = ShapeDatabase.Load();

            // The background is the full 640 x 480 title art.
            Sprite title = shapes.Load("SHAPE\\MENU\\TITLEBG.SHP");
            if (title == null)
            {
                Debug.LogError("Sango2: the title background is missing");
                return;
            }
            _background = PixelSprite.Create(
                gameObject, title, new Rect(0, 0, GameResolution.Width, GameResolution.Height),
                0, "TitleBackground");

            _normal = new Sprite[Entries.Length];
            _highlighted = new Sprite[Entries.Length];
            for (int i = 0; i < Entries.Length; i++)
            {
                string patch = Entries[i].Patch;
                string bPatch = patch.Substring(0, patch.Length - 5) + "B.SHP";
                // A is the normal look (already in the background art),
                // B is the highlighted look the game draws on top.
                _normal[i] = shapes.Load(patch);
                _highlighted[i] = shapes.Load(bPatch);

                _patches[i] = PixelSprite.Create(
                    gameObject, _normal[i], Entries[i].Area, 10, "Menu" + i);
            }

            _ready = true;
            Refresh();
        }

        private void Update()
        {
            if (!_ready)
            {
                return;
            }

            // Mouse.
            Vector3 mouse = Camera.main.ScreenToWorldPoint(Input.mousePosition);
            int hovered = HitTest(mouse);
            if (hovered >= 0)
            {
                SetSelected(hovered);
                if (Input.GetMouseButtonDown(0))
                {
                    Choose(hovered);
                }
            }

            // Keyboard - the original supports the arrow keys and Enter.
            if (Input.GetKeyDown(KeyCode.DownArrow) || Input.GetKeyDown(KeyCode.RightArrow))
            {
                SetSelected((_selected + 1) % Entries.Length);
            }
            if (Input.GetKeyDown(KeyCode.UpArrow) || Input.GetKeyDown(KeyCode.LeftArrow))
            {
                SetSelected((_selected + Entries.Length - 1) % Entries.Length);
            }
            if (Input.GetKeyDown(KeyCode.Return) || Input.GetKeyDown(KeyCode.KeypadEnter))
            {
                Choose(_selected);
            }
        }

        /// <summary>Which menu entry covers the given world position, or -1.</summary>
        private int HitTest(Vector3 world)
        {
            // The world is 640 x 480 with the origin at the bottom left.
            float x = world.x + GameResolution.Width * 0.5f;
            float y = GameResolution.Height * 0.5f - world.y;
            for (int i = 0; i < Entries.Length; i++)
            {
                Rect area = Entries[i].Area;
                if (x >= area.xMin && x <= area.xMax && y >= area.yMin && y <= area.yMax)
                {
                    return i;
                }
            }
            return -1;
        }

        private void SetSelected(int index)
        {
            if (index == _selected)
            {
                return;
            }
            _selected = index;
            Refresh();
        }

        private void Refresh()
        {
            for (int i = 0; i < _patches.Length; i++)
            {
                if (_patches[i] == null)
                {
                    continue;
                }
                // The background already carries the normal (A) art, so only
                // the selected entry needs the highlight (B) patch on top.
                _patches[i].SetSprite(i == _selected ? _highlighted[i] : _normal[i]);
            }
        }

        private void Choose(int index)
        {
            MenuChosen?.Invoke(Entries[index].Label);
        }
    }
}
