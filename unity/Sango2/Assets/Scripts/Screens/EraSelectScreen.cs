using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// The era (scenario) selection screen.
    ///
    /// The original opens window <c>0x48E1C0</c> at (233, 92) with the size
    /// 174 x 226 and five rows of 120 x 30:
    ///
    /// <code>
    ///   item 0   266, 148   黃 巾 之 亂   Times1.INI
    ///   item 1   266, 184   討 伐 董 卓   Times2.INI
    ///   item 2   266, 220   群 雄 割 據   Times3.INI
    ///   item 3   266, 256   赤 壁 之 戰   Times4.INI
    ///   item 4   266, 292   三 國 鼎 立   Times5.INI
    /// </code>
    ///
    /// The labels live in the pointer table <c>0x48E068</c> and the scenario
    /// file names in <c>0x48E080</c>; both hold Big5 strings with a space
    /// between every Chinese character.
    ///
    /// The draw recipe is <c>FUN_00437FC0</c> (message 2):
    /// <code>
    ///   BlitFullScreen(LoadShape("MENU\\TITLEBG2"));
    ///   FillRect(win.x + 0x1C, win.y + 4,    0x78, 0x20, bg);
    ///   FillRect(win.x + 4,    win.y + 0x30, 0xA6, 0xAE, bg);
    ///   Blit(win.x, win.y, LoadShape("MENU\\C3_A"));
    /// </code>
    ///
    /// and the row labels are drawn by <c>FUN_0041DEF3</c>, which paints the
    /// focused row in <c>0xF904</c> with the shadow <c>0x8082</c> and every
    /// other row in <c>0xFFFF</c> with the shadow <c>0x8410</c>.
    /// </summary>
    public sealed class EraSelectScreen : MonoBehaviour
    {
        private struct Era
        {
            /// <summary>The Big5 label, exactly as the original stores it.</summary>
            public string Label;
            /// <summary>The scenario file the original loads.</summary>
            public string File;
            /// <summary>The scenario number in the port's data.</summary>
            public int Index;
        }

        private static readonly Era[] Eras =
        {
            new Era { Label = "黃 巾 之 亂", File = "Times1.INI", Index = 1 },
            new Era { Label = "討 伐 董 卓", File = "Times2.INI", Index = 2 },
            new Era { Label = "群 雄 割 據", File = "Times3.INI", Index = 3 },
            new Era { Label = "赤 壁 之 戰", File = "Times4.INI", Index = 4 },
            new Era { Label = "三 國 鼎 立", File = "Times5.INI", Index = 5 },
        };

        private const int WindowX = 233;
        private const int WindowY = 92;
        private const int ItemX = 266;
        private const int ItemY = 148;
        private const int ItemWidth = 120;
        private const int ItemHeight = 30;
        private const int ItemPitch = 36;

        private readonly PixelText[] _labels = new PixelText[Eras.Length];
        private int _selected;
        private bool _ready;

        /// <summary>Raised with the scenario number the player picked.</summary>
        public event System.Action<int> EraChosen;

        private void Start()
        {
            Build();
        }

        private void Build()
        {
            ShapeDatabase shapes = ShapeDatabase.Load();

            Sprite background = shapes.Load("SHAPE\\MENU\\TITLEBG2.SHP");
            if (background == null)
            {
                Debug.LogError("Sango2: MENU\\TITLEBG2 is missing");
                return;
            }
            PixelSprite.Create(
                gameObject, background,
                new Rect(0, 0, GameResolution.Width, GameResolution.Height),
                0, "EraBackground");

            // The two panels behind the frame, filled with the screen
            // background colour (DAT_0048CD2C = 0x8F).
            Color backgroundColour = Palette.BackgroundColor;
            PixelFill.Create(gameObject,
                new Rect(WindowX + 0x1C, WindowY + 4, 0x78, 0x20),
                backgroundColour, 5, "TitleStrip");
            PixelFill.Create(gameObject,
                new Rect(WindowX + 4, WindowY + 0x30, 0xA6, 0xAE),
                backgroundColour, 5, "ListBody");

            Sprite frame = shapes.Load("SHAPE\\MENU\\C3_A.SHP");
            if (frame == null)
            {
                Debug.LogError("Sango2: MENU\\C3_A is missing");
                return;
            }
            PixelSprite.Create(gameObject, frame,
                new Rect(WindowX, WindowY, 174, 226), 10, "EraFrame");

            for (int i = 0; i < Eras.Length; i++)
            {
                _labels[i] = PixelText.Create(
                    gameObject, Eras[i].Label, ItemX, ItemY + i * ItemPitch,
                    Palette.WhiteColor, Palette.ShadowColor, 20, "Era" + i);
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

            Vector2 mouse = UiHit.Mouse();
            int hovered = HitTest(mouse);
            if (hovered >= 0)
            {
                SetSelected(hovered);
                if (UiHit.Clicked())
                {
                    Choose(hovered);
                    return;
                }
            }

            if (Input.GetKeyDown(KeyCode.DownArrow))
            {
                SetSelected((_selected + 1) % Eras.Length);
            }
            if (Input.GetKeyDown(KeyCode.UpArrow))
            {
                SetSelected((_selected + Eras.Length - 1) % Eras.Length);
            }
            if (Input.GetKeyDown(KeyCode.Return) || Input.GetKeyDown(KeyCode.KeypadEnter))
            {
                Choose(_selected);
            }
        }

        /// <summary>Which row covers the given screen position, or -1.</summary>
        private static int HitTest(Vector2 mouse)
        {
            for (int i = 0; i < Eras.Length; i++)
            {
                var area = new Rect(ItemX, ItemY + i * ItemPitch, ItemWidth, ItemHeight);
                if (UiHit.Hit(area, mouse.x, mouse.y))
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
            for (int i = 0; i < _labels.Length; i++)
            {
                if (_labels[i] == null)
                {
                    continue;
                }
                bool focused = i == _selected;
                _labels[i].SetText(
                    Eras[i].Label,
                    focused ? Palette.SelectedColor : Palette.WhiteColor,
                    focused ? Palette.SelectedShadowColor : Palette.ShadowColor,
                    ItemX, ItemY + i * ItemPitch);
            }
        }

        private void Choose(int index)
        {
            Era era = Eras[index];
            Debug.Log($"Sango2: era '{era.File}' chosen");
            EraChosen?.Invoke(era.Index);
        }
    }
}
