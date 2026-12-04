using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// The faction (ruler) select screen.
    ///
    /// The original builds it from four cooperating windows:
    ///
    /// <list type="table">
    /// <item><c>0x48E220</c> - the left panel at (0, 0), init
    ///   <c>FUN_0043821E</c>.  It holds the ruler list (item 0 at 17, 56,
    ///   80 x 280) and the scroll bar (item 1 at 118, 42, 18 x 287); both
    ///   come from the shared item table <c>0x48AD70</c>.</item>
    /// <item><c>0x48AD10</c> - the map panel at (139, 0), init
    ///   <c>FUN_00428231</c>.  It blits <c>MENU\D1_1B</c> and then the city
    ///   markers (<c>FUN_0042810F</c>).</item>
    /// <item><c>0x48AE40</c> - the info bar at (0, 333) 640 x 147, init
    ///   <c>FUN_004285B2</c>.</item>
    /// <item><c>0x489D80</c> - the little pop-up with the confirm and the
    ///   cancel button, opened at (150, 50 + row * 30).</item>
    /// </list>
    ///
    /// The draw recipes, recovered from the original:
    ///
    /// <code>
    ///   // FUN_0043821E - the left panel
    ///   Background = LoadShape("MENU\\TITLEBG2");   // the screen background
    ///   FillRect(4, 4, 0x84, 0x145, bg);
    ///   Blit(0, 0, LoadShape("MENU\\C3_B1"));      // 140 x 333
    ///
    ///   // FUN_004258BB - the ruler list, nine rows of 30 pixels
    ///   Text(17, 56 + row * 30, name, white / selected / greyed);
    ///
    ///   // FUN_0041D446 - the scroll bar
    ///   Blit(118, 42,          "MENU\\SB_V6");     // up arrow, 19 x 25
    ///   Blit(118, 305,         "MENU\\SB_V7");     // down arrow, 19 x 25
    ///   Clip(122, 66 + off, 18, thumb);
    ///   Blit(122, 66 + off,    "MENU\\SB_V0");     // the thumb, 11 wide
    ///   Clip(118, 65, 24, 241);
    ///   Blit(118, 65,          "MENU\\SB_V1");     // the track, 19 x 417
    ///   Blit(122, 66 + off + thumb, "MENU\\SB_V5");// the cap, 11 x 5
    ///
    ///   // FUN_00428231 - the map panel
    ///   Blit(139, 0, LoadShape("MENU\\D1_1B"));      // 500 x 410
    ///   // FUN_0042810F - one marker per city
    ///   x = 139 + 4 + posX * 0x1EC / 0x500;
    ///   y = 0   + 5 + posY * 0x192 / 0x3C0;
    ///   Blit(x, y, city.flags == 2 ? "MENU\\S02B" : "MENU\\S01B");
    ///
    ///   // FUN_004285B2 - the info bar
    ///   FillRect(4, 337, 0x84, 0x8B,  bg);
    ///   FillRect(140, 414, 0x1F0, 0x3E, bg);
    ///   Blit(0, 333, LoadShape("MENU\\C3_B2"));      // 640 x 147
    ///   Blit(19, 347, rulerPortrait);                // 100 x 120
    ///   DrawText(146, 389, "城數   %d",   cities);
    ///   DrawText(146, 407, "關卡數 %d",   passes);
    ///   DrawText(314, 389, "武將數 %d",   generals);
    ///   DrawText(314, 407, "總兵數 %d",   troops);
    ///   DrawText(476, 389, "人口 %d人",   population);
    ///   DrawText(476, 407, "金錢 %d",     money);
    /// </code>
    ///
    /// The ruler list is drawn by <c>FUN_004258BB</c>: nine rows of 30
    /// pixels, the selected one in <c>0xF904</c> with the shadow
    /// <c>0x8082</c> and the others in <c>0xFFFF</c> with the shadow
    /// <c>0x8410</c>.  The names are laid out by <c>FUN_0040821D</c>, which
    /// pads a two character name to " X  Y" and a three character name to
    /// " XYZ" so that every entry is 70 pixels wide.
    ///
    /// The cities that do not belong to the ruler the player is looking at
    /// are drawn with the blend mode 8 - half brightness -
    /// (<c>FUN_00455E4A(8)</c>).
    ///
    /// Clicking a ruler opens the small pop-up window <c>0x489D80</c> with
    /// the <c>MENU\BUTTON09A</c> and <c>MENU\BUTTON10A</c> buttons at
    /// (150, row * 30 + 50); the first one starts the game as that ruler.
    /// </summary>
    public sealed class FactionSelectScreen : MonoBehaviour
    {
        // The left panel (window 0x48E220).
        private const int PanelX = 0;
        private const int PanelY = 0;

        // The ruler list item.
        private const int ListX = 17;
        private const int ListY = 56;
        private const int ListWidth = 80;
        private const int ListHeight = 280;
        private const int RowPitch = 30;
        private const int VisibleRows = 9;

        // The scroll bar item.
        private const int ScrollX = 118;
        private const int ScrollY = 42;
        private const int ScrollWidth = 18;
        private const int ScrollHeight = 287;
        /// <summary>
        /// The length of the scroll bar's track: its height without the two
        /// arrows (<c>FUN_0041D37B</c> uses <c>height - 0x30</c>).
        /// </summary>
        private const int ScrollTrack = ScrollHeight - 48;
        /// <summary>
        /// The height of the scroll bar's body strip: the track without the
        /// two rows the arrows cover.
        /// </summary>
        private const int ScrollBodyHeight = ScrollHeight - 46;

        // The map panel (window 0x48AD10).
        private const int MapX = 139;
        private const int MapY = 0;

        // The info bar (window 0x48AE40).
        private const int InfoX = 0;
        private const int InfoY = 333;

        // The pop-up menu (window 0x489D80).
        private const int PopupX = 150;
        private const int PopupWidth = 68;
        /// <summary>The height of the confirm button.</summary>
        private const int PopupOkHeight = 30;
        /// <summary>
        /// The height of the cancel button.  The original's item is 29
        /// pixels high, so the last row of the 30 pixel art is cut off.
        /// </summary>
        private const int PopupCancelHeight = 29;

        // The statistic lines, in the order the original draws them.
        private static readonly string[] FormatNames =
        {
            "城數   %d", "關卡數 %d", "武將數 %d", "總兵數 %d", "人口 %d人", "金錢 %d",
        };
        private static readonly int[] StatX = { 0x92, 0x92, 0x13A, 0x13A, 0x1DC, 0x1DC };
        private static readonly int[] StatY = { 0x56, 0x74, 0x56, 0x74, 0x56, 0x74 };

        // The paths of the art the original draws.
        private const string ShapeTitleBg2 = "SHAPE\\MENU\\TITLEBG2.SHP";
        private const string ShapePanel = "SHAPE\\MENU\\C3_B1.SHP";
        private const string ShapeMap = "SHAPE\\MENU\\D1_1B.SHP";
        private const string ShapeInfo = "SHAPE\\MENU\\C3_B2.SHP";
        private const string ShapeCity = "SHAPE\\MENU\\S01B.SHP";
        private const string ShapePass = "SHAPE\\MENU\\S02B.SHP";
        private const string ShapeScrollStrip = "SHAPE\\MENU\\SB_V0.SHP";
        private const string ShapeScrollBody = "SHAPE\\MENU\\SB_V1.SHP";
        private const string ShapeScrollUp = "SHAPE\\MENU\\SB_V6.SHP";
        private const string ShapeScrollDown = "SHAPE\\MENU\\SB_V7.SHP";
        private const string ShapeScrollCap = "SHAPE\\MENU\\SB_V5.SHP";
        private const string ShapePopupOk = "SHAPE\\MENU\\BUTTON09A.SHP";
        private const string ShapePopupOkPressed = "SHAPE\\MENU\\BUTTON09B.SHP";
        private const string ShapePopupCancel = "SHAPE\\MENU\\BUTTON10A.SHP";
        private const string ShapePopupCancelPressed = "SHAPE\\MENU\\BUTTON10B.SHP";

        /// <summary>
        /// The blend mode the original uses for the cities that do not
        /// belong to the ruler the player is looking at
        /// (<c>FUN_00455E4A(8)</c> - half brightness).
        /// </summary>
        private const int DimMode = 8;

        /// <summary>One city marker on the faction map.</summary>
        private sealed class Marker
        {
            /// <summary>The marker as it is drawn for the selected ruler.</summary>
            public Sprite Normal;
            /// <summary>The marker at half brightness.</summary>
            public Sprite Faded;
            /// <summary>The ruler that owns the city, empty when nobody does.</summary>
            public string Owner;
            public PixelSprite Sprite;
        }

        public GameSession Session;

        private readonly List<PixelText> _listLabels = new List<PixelText>();
        private readonly List<Marker> _markers = new List<Marker>();
        private readonly PixelText[] _stats = new PixelText[6];

        private PixelSprite _portrait;
        private PixelSprite _scrollThumb;
        private PixelSprite _scrollCap;
        private Sprite _scrollStrip;
        private PixelSprite _popupOk;
        private PixelSprite _popupCancel;

        private GameDatabase.King[] _kings;
        private int _selected;
        private int _scroll;
        private bool _popupOpen;
        private bool _ready;
        private bool _draggingThumb;
        private int _dragStartY;
        private int _dragStartOffset;

        /// <summary>Raised with the name of the ruler the player picked.</summary>
        public event System.Action<string> FactionChosen;
        /// <summary>
        /// Raised when the player leaves the screen without picking a ruler.
        /// The original sends the message 0x80000, which closes the three
        /// windows and opens the era select screen again.
        /// </summary>
        public event System.Action BackRequested;

        private void Start()
        {
            Build();
        }

        private void Build()
        {
            if (Session == null || Session.Database == null)
            {
                Debug.LogError("Sango2: the faction select screen needs a game session");
                return;
            }

            GameDatabase.Scenario scenario = Session.Database.FindScenario(Session.ScenarioIndex);
            if (scenario == null)
            {
                Debug.LogError($"Sango2: scenario {Session.ScenarioIndex} is missing");
                return;
            }

            _kings = BuildRulerList(scenario);

            ShapeDatabase shapes = ShapeDatabase.Load();

            // ---- the left panel (window 0x48E220, message 2) ----
            // FUN_00437CD9(TITLEBG2) sets the screen background.
            Sprite background = shapes.Load(ShapeTitleBg2);
            if (background != null)
            {
                PixelSprite.Create(
                    gameObject, background,
                    new Rect(0, 0, GameResolution.Width, GameResolution.Height),
                    0, "FactionBackground");
            }

            // FUN_0041D1E0(win.x + 4, win.y + 4, 0x84, 0x145, bg, 0x400)
            PixelFill.Create(gameObject, new Rect(PanelX + 4, PanelY + 4, 0x84, 0x145),
                             Palette.BackgroundColor, 2, "PanelBody");

            Sprite frame = shapes.Load(ShapePanel);
            if (frame != null)
            {
                PixelSprite.Create(gameObject, frame, new Rect(PanelX, PanelY, 140, 333),
                                   4, "PanelFrame");
            }

            // The ruler list.  FUN_004258BB draws the rows after the panel
            // itself, so they sit on top of the frame.
            for (int i = 0; i < VisibleRows; i++)
            {
                _listLabels.Add(PixelText.Create(
                    gameObject, string.Empty, ListX, ListY + i * RowPitch,
                    Palette.WhiteColor, Palette.ShadowColor, 5, "Ruler" + i));
            }

            BuildScrollBar(shapes);
            BuildCityMarkers(shapes);

            // ---- the map panel (window 0x48AD10, message 2) ----
            Sprite map = shapes.Load(ShapeMap);
            if (map != null)
            {
                // The original does not clip this to the window, so the
                // 500 x 410 picture reaches past the 350 pixel wide window.
                PixelSprite.Create(gameObject, map, new Rect(MapX, MapY, 500, 410),
                                   10, "FactionMap");
            }

            // ---- the info bar (window 0x48AE40, message 2) ----
            PixelFill.Create(gameObject, new Rect(InfoX + 4, InfoY + 4, 0x84, 0x8B),
                             Palette.BackgroundColor, 12, "InfoBody");
            PixelFill.Create(gameObject, new Rect(InfoX + 0x8C, InfoY + 0x51, 0x1F0, 0x3E),
                             Palette.BackgroundColor, 12, "InfoStats");
            Sprite info = shapes.Load(ShapeInfo);
            if (info != null)
            {
                PixelSprite.Create(gameObject, info, new Rect(InfoX, InfoY, 640, 147),
                                   13, "InfoFrame");
            }

            // The six statistics.
            for (int i = 0; i < _stats.Length; i++)
            {
                _stats[i] = PixelText.Create(gameObject, FormatNames[i], StatX[i],
                                             InfoY + StatY[i], Palette.WhiteColor,
                                             Palette.ShadowColor, 15, "Stat" + i);
            }

            BuildPopup(shapes);

            _ready = true;
            Refresh();
        }

        /// <summary>
        /// The rulers the player may pick.
        ///
        /// <c>FUN_00438179</c> walks the list of factions and keeps the ones
        /// whose king really is their own king (<c>FUN_0040975e</c>: the
        /// king's own officer has to serve him) and whose SELECT count is not
        /// zero.  The counts this produces are 14, 18, 8, 8 and 5 for the
        /// five scenarios.
        /// </summary>
        private GameDatabase.King[] BuildRulerList(GameDatabase.Scenario scenario)
        {
            var kings = new List<GameDatabase.King>();
            foreach (GameDatabase.King king in scenario.kings)
            {
                if (king.select == 0)
                {
                    continue;
                }
                if (!IsKing(scenario, king.name))
                {
                    continue;
                }
                kings.Add(king);
            }
            return kings.ToArray();
        }

        /// <summary>
        /// True when the named ruler really rules his own faction: his
        /// officer has to be in service and has to sit in a city that the
        /// ruler owns (<c>FUN_0040975E</c> and <c>FUN_0042C21E</c>).
        /// </summary>
        private static bool IsKing(GameDatabase.Scenario scenario, string name)
        {
            if (string.IsNullOrEmpty(name))
            {
                return false;
            }
            foreach (GameDatabase.General general in scenario.generals)
            {
                if (general.name != name)
                {
                    continue;
                }
                if (general.status != "登" && general.status != "登用")
                {
                    continue;
                }
                foreach (GameDatabase.City city in scenario.cities)
                {
                    if (city.name == general.city)
                    {
                        return city.king == name;
                    }
                }
            }
            return false;
        }

        /// <summary>
        /// The city markers of the faction map.
        ///
        /// <c>FUN_0042810F</c> draws one marker per city.  Cities with the
        /// flag 1 are left out, the flag 2 marks a pass and gets the smaller
        /// marker, and the cities that do not belong to the selected ruler
        /// are drawn with the blend mode 8 - half brightness.
        /// </summary>
        private void BuildCityMarkers(ShapeDatabase shapes)
        {
            Sprite normal = shapes.Load(ShapeCity);
            Sprite pass = shapes.Load(ShapePass);
            Sprite fadedNormal = shapes.LoadFaded(ShapeCity, DimMode);
            Sprite fadedPass = shapes.LoadFaded(ShapePass, DimMode);

            GameDatabase.Scenario scenario = Session.Database.FindScenario(Session.ScenarioIndex);
            if (scenario == null)
            {
                return;
            }

            foreach (GameDatabase.City city in scenario.cities)
            {
                if (city.flags == 1)
                {
                    // FUN_00405479 - these are never shown on the map.
                    continue;
                }
                bool isPass = city.flags == 2;
                Sprite shape = isPass ? pass : normal;
                Sprite faded = isPass ? fadedPass : fadedNormal;
                if (shape == null)
                {
                    continue;
                }
                // FUN_0042810F.
                int x = MapX + 4 + (city.X * 0x1EC) / 0x500;
                int y = MapY + 5 + (city.Y * 0x192) / 0x3C0;
                var marker = new Marker
                {
                    Normal = shape,
                    Faded = faded != null ? faded : shape,
                    Owner = city.king,
                };
                marker.Sprite = PixelSprite.Create(
                    gameObject, shape,
                    new Rect(x, y, shape.bounds.size.x, shape.bounds.size.y),
                    11, "City" + city.name);
                _markers.Add(marker);
            }
        }

        /// <summary>
        /// The scroll bar, drawn the way <c>FUN_0041D446</c> does it: the up
        /// and down arrows, the thumb strip clipped to the thumb's height,
        /// the long body strip clipped to the track and the little cap that
        /// closes the bottom of the thumb.  The body is drawn after the
        /// thumb, so the two middle columns of the body, which are
        /// transparent, let the thumb show through.
        /// </summary>
        private void BuildScrollBar(ShapeDatabase shapes)
        {
            Sprite up = shapes.Load(ShapeScrollUp);
            Sprite down = shapes.Load(ShapeScrollDown);
            Sprite body = shapes.Load(ShapeScrollBody);
            _scrollStrip = shapes.Load(ShapeScrollStrip);
            Sprite cap = shapes.Load(ShapeScrollCap);

            if (up != null)
            {
                PixelSprite.Create(gameObject, up,
                                   new Rect(ScrollX, ScrollY, 19, 25),
                                   6, "ScrollUp");
            }
            if (down != null)
            {
                PixelSprite.Create(gameObject, down,
                                   new Rect(ScrollX, ScrollY + ScrollHeight - 24, 19, 25),
                                   6, "ScrollDown");
            }
            if (_scrollStrip != null)
            {
                _scrollThumb = PixelSprite.Create(gameObject, _scrollStrip,
                                                  new Rect(ScrollX + 4, ScrollY + 24, 11, 1),
                                                  7, "ScrollThumb");
            }
            if (body != null)
            {
                // The track is the top 241 rows of the 417 pixel strip.
                Sprite clipped = ShapeDatabase.SubSprite(body, 0, 0, 19, ScrollBodyHeight);
                PixelSprite.Create(gameObject, clipped,
                                   new Rect(ScrollX, ScrollY + 23, 19, ScrollBodyHeight),
                                   8, "ScrollBody");
            }
            if (cap != null)
            {
                _scrollCap = PixelSprite.Create(gameObject, cap,
                                                new Rect(ScrollX + 4, ScrollY + 24, 11, 5),
                                                9, "ScrollCap");
            }
            RefreshScrollBar();
        }

        private void BuildPopup(ShapeDatabase shapes)
        {
            Sprite ok = shapes.Load(ShapePopupOk);
            Sprite cancel = shapes.Load(ShapePopupCancel);
            if (ok != null)
            {
                _popupOk = PixelSprite.Create(gameObject, ok,
                                              new Rect(PopupX, 50, PopupWidth, PopupOkHeight),
                                              30, "PopupOk");
                _popupOk.gameObject.SetActive(false);
            }
            if (cancel != null)
            {
                // The original clips the button art to its item rectangle,
                // and the cancel item is one pixel shorter than the art.
                Sprite clipped = ShapeDatabase.SubSprite(cancel, 0, 0, PopupWidth,
                                                         PopupCancelHeight);
                _popupCancel = PixelSprite.Create(gameObject, clipped,
                                                   new Rect(PopupX, 80, PopupWidth,
                                                            PopupCancelHeight),
                                                   30, "PopupCancel");
                _popupCancel.gameObject.SetActive(false);
            }
        }

        private void Update()
        {
            if (!_ready)
            {
                return;
            }

            Vector2 mouse = UiHit.Mouse();

            if (_popupOpen)
            {
                UpdatePopup(mouse);
                return;
            }

            int row = HitTestList(mouse);
            if (row >= 0)
            {
                // FUN_004258BB follows the mouse with the selection.
                SetSelected(_scroll + row);
            }

            if (Input.GetMouseButtonDown(0))
            {
                if (row >= 0)
                {
                    // FUN_004258BB calls the window with the message 4,
                    // which opens the pop-up (FUN_0043821E).
                    SetSelected(_scroll + row);
                    OpenPopup();
                    return;
                }
                if (HitScrollArrow(mouse) == 1)
                {
                    ScrollTo(_scroll - 1);
                    return;
                }
                if (HitScrollArrow(mouse) == 2)
                {
                    ScrollTo(_scroll + 1);
                    return;
                }
                if (HitThumb(mouse))
                {
                    _draggingThumb = true;
                    _dragStartY = Mathf.RoundToInt(mouse.y);
                    _dragStartOffset = ThumbOffset();
                    return;
                }
                if (HitTrack(mouse))
                {
                    ScrollByPage(mouse.y < ScrollY + 24 + ThumbOffset() ? -1 : 1);
                    return;
                }
            }

            if (_draggingThumb)
            {
                if (Input.GetMouseButton(0))
                {
                    DragThumb(mouse);
                }
                else
                {
                    _draggingThumb = false;
                }
            }

            if (Input.GetKeyDown(KeyCode.DownArrow))
            {
                SetSelected(Mathf.Min(_selected + 1, _kings.Length - 1));
            }
            if (Input.GetKeyDown(KeyCode.UpArrow))
            {
                SetSelected(Mathf.Max(_selected - 1, 0));
            }
            if (Input.GetKeyDown(KeyCode.Return) || Input.GetKeyDown(KeyCode.KeypadEnter))
            {
                OpenPopup();
            }
            if (Input.GetKeyDown(KeyCode.Escape))
            {
                // The original sends the message 0x80000, which goes back to
                // the era select screen.
                BackRequested?.Invoke();
            }

            float wheel = Input.mouseScrollDelta.y;
            if (Mathf.Abs(wheel) > 0.01f)
            {
                ScrollTo(_scroll - (int)Mathf.Sign(wheel));
            }
        }

        private void UpdatePopup(Vector2 mouse)
        {
            int top = PopupY();
            var okArea = new Rect(PopupX, top, PopupWidth, PopupOkHeight);
            var cancelArea = new Rect(PopupX, top + PopupOkHeight, PopupWidth, PopupCancelHeight);

            bool overOk = UiHit.Hit(okArea, mouse.x, mouse.y);
            bool overCancel = UiHit.Hit(cancelArea, mouse.x, mouse.y);
            SetPressed(_popupOk, overOk, ShapePopupOk, ShapePopupOkPressed);
            SetPressed(_popupCancel, overCancel, ShapePopupCancel,
                       ShapePopupCancelPressed);

            if (!Input.GetMouseButtonDown(0))
            {
                return;
            }
            if (overOk)
            {
                // FUN_0041F62D: the confirm button closes the pop-up and
                // starts the game as the selected ruler.
                ClosePopup();
                Choose(_selected);
            }
            else if (overCancel)
            {
                // FUN_0041F6AA: the cancel button only closes the pop-up.
                ClosePopup();
            }
        }

        /// <summary>
        /// Swaps the button art between the normal and the pressed picture.
        /// </summary>
        private static void SetPressed(PixelSprite button, bool pressed,
                                       string normalPath, string pressedPath)
        {
            if (button == null)
            {
                return;
            }
            ShapeDatabase shapes = ShapeDatabase.Load();
            Sprite wanted = pressed ? shapes.Load(pressedPath) : shapes.Load(normalPath);
            if (wanted == null)
            {
                return;
            }
            // The cancel button's art is clipped to its item rectangle.
            if (wanted == button.sprite)
            {
                return;
            }
            if (normalPath == ShapePopupCancel)
            {
                wanted = ShapeDatabase.SubSprite(wanted, 0, 0, PopupWidth,
                                                 PopupCancelHeight);
            }
            if (wanted != null)
            {
                button.SetSprite(wanted);
            }
        }

        /// <summary>Where the pop-up menu sits, below the selected row.</summary>
        private int PopupY()
        {
            return (_selected - _scroll) * RowPitch + 50;
        }

        private void OpenPopup()
        {
            if (_kings.Length == 0)
            {
                return;
            }
            _popupOpen = true;
            int top = PopupY();
            if (_popupOk != null)
            {
                _popupOk.gameObject.SetActive(true);
                _popupOk.area = new Rect(PopupX, top, PopupWidth, PopupOkHeight);
                _popupOk.Apply();
            }
            if (_popupCancel != null)
            {
                _popupCancel.gameObject.SetActive(true);
                _popupCancel.area = new Rect(PopupX, top + PopupOkHeight,
                                             PopupWidth, PopupCancelHeight);
                _popupCancel.Apply();
            }
        }

        private void ClosePopup()
        {
            _popupOpen = false;
            if (_popupOk != null)
            {
                _popupOk.gameObject.SetActive(false);
            }
            if (_popupCancel != null)
            {
                _popupCancel.gameObject.SetActive(false);
            }
        }

        /// <summary>
        /// Which ruler row covers the given screen position, or -1.
        ///
        /// The original's list item covers 17, 56 with a size of 80 x 280 and
        /// picks the row by dividing the distance from the top of the item by
        /// the row pitch of 30.
        /// </summary>
        private int HitTestList(Vector2 mouse)
        {
            var area = new Rect(ListX, ListY, ListWidth, ListHeight);
            if (!UiHit.Hit(area, mouse.x, mouse.y))
            {
                return -1;
            }
            int row = Mathf.FloorToInt((mouse.y - ListY) / RowPitch);
            if (row < 0 || row >= VisibleRows)
            {
                return -1;
            }
            if (_scroll + row >= _kings.Length)
            {
                return -1;
            }
            return row;
        }

        /// <summary>1 for the up arrow, 2 for the down arrow, 0 otherwise.</summary>
        private static int HitScrollArrow(Vector2 mouse)
        {
            var up = new Rect(ScrollX, ScrollY, ScrollWidth, 24);
            var down = new Rect(ScrollX, ScrollY + ScrollHeight - 24, ScrollWidth, 24);
            if (UiHit.Hit(up, mouse.x, mouse.y))
            {
                return 1;
            }
            if (UiHit.Hit(down, mouse.x, mouse.y))
            {
                return 2;
            }
            return 0;
        }

        /// <summary>True when the mouse is on the scroll bar's thumb.</summary>
        private bool HitThumb(Vector2 mouse)
        {
            int height = ThumbHeight();
            var area = new Rect(ScrollX + 4, ScrollY + 24 + ThumbOffset(), ScrollWidth, height);
            return UiHit.Hit(area, mouse.x, mouse.y);
        }

        /// <summary>True when the mouse is on the scroll bar's track.</summary>
        private bool HitTrack(Vector2 mouse)
        {
            var area = new Rect(ScrollX, ScrollY + 24, ScrollWidth, ScrollTrack);
            return UiHit.Hit(area, mouse.x, mouse.y);
        }

        /// <summary>
        /// The height of the scroll bar's thumb: the track times the number
        /// of visible rows divided by the number of rulers
        /// (<c>FUN_0041D37B</c>).
        /// </summary>
        private int ThumbHeight()
        {
            int total = Mathf.Max(1, _kings.Length);
            int visible = Mathf.Min(total, VisibleRows);
            return Mathf.Max(1, ScrollTrack * visible / total);
        }

        /// <summary>
        /// The position of the thumb on the track: the first visible ruler
        /// times the track divided by the number of rulers.
        /// </summary>
        private int ThumbOffset()
        {
            int total = Mathf.Max(1, _kings.Length);
            return _scroll * ScrollTrack / total;
        }

        private void DragThumb(Vector2 mouse)
        {
            int total = Mathf.Max(1, _kings.Length);
            int offset = _dragStartOffset + Mathf.RoundToInt(mouse.y) - _dragStartY;
            if (offset < 0)
            {
                offset = 0;
                ScrollTo(0);
                return;
            }
            if (offset + ThumbHeight() > ScrollTrack)
            {
                offset = ScrollTrack - ThumbHeight();
                ScrollTo(total - VisibleRows);
                return;
            }
            // FUN_0041D446: the row is picked from the middle of the thumb.
            int row = ((offset + ScrollTrack / (total * 2)) * total) / ScrollTrack;
            ScrollTo(row);
        }

        private void ScrollByPage(int direction)
        {
            ScrollTo(_scroll + direction * VisibleRows);
        }

        private void ScrollTo(int value)
        {
            int max = Mathf.Max(0, _kings.Length - VisibleRows);
            int clamped = Mathf.Clamp(value, 0, max);
            if (clamped == _scroll)
            {
                return;
            }
            _scroll = clamped;
            // FUN_004261DE keeps the selected ruler inside the list.
            if (_selected < _scroll)
            {
                _selected = _scroll;
            }
            else if (_selected >= _scroll + VisibleRows)
            {
                _selected = _scroll + VisibleRows - 1;
            }
            Refresh();
        }

        private void SetSelected(int index)
        {
            if (index < 0 || index >= _kings.Length || index == _selected)
            {
                return;
            }
            _selected = index;
            Refresh();
        }

        private void Refresh()
        {
            for (int i = 0; i < _listLabels.Count; i++)
            {
                int index = _scroll + i;
                if (index >= _kings.Length)
                {
                    _listLabels[i].SetText(string.Empty, Palette.WhiteColor,
                                           Palette.ShadowColor, ListX, ListY + i * RowPitch);
                    continue;
                }
                bool focused = index == _selected;
                _listLabels[i].SetText(
                    DisplayName(_kings[index].name),
                    focused ? Palette.SelectedColor : Palette.WhiteColor,
                    focused ? Palette.SelectedShadowColor : Palette.ShadowColor,
                    ListX, ListY + i * RowPitch);
            }

            RefreshScrollBar();
            RefreshStats();
            RefreshMarkers();
        }

        /// <summary>
        /// Lays a ruler's name out the way <c>FUN_0040821D</c> does: a two
        /// character name becomes " X  Y" and a three character name becomes
        /// " XYZ", so every entry is 70 pixels wide.
        ///
        /// The original measures the Big5 name in bytes - four bytes are two
        /// characters, six bytes are three and eight bytes are four - and
        /// leaves every other length alone.
        /// </summary>
        public static string DisplayName(string name)
        {
            if (string.IsNullOrEmpty(name))
            {
                return string.Empty;
            }
            int characters = CharacterCount(name);
            switch (characters)
            {
                case 2:
                    return " " + name[0] + "  " + name[1];
                case 3:
                    return " " + name;
                default:
                    return name;
            }
        }

        /// <summary>The number of characters in a string.</summary>
        private static int CharacterCount(string text)
        {
            int count = 0;
            for (int i = 0; i < text.Length; i++)
            {
                if (!char.IsHighSurrogate(text[i]))
                {
                    count++;
                }
            }
            return count;
        }

        private void RefreshScrollBar()
        {
            if (_scrollThumb == null)
            {
                return;
            }
            int height = ThumbHeight();
            int offset = ThumbOffset();

            // The thumb is the top of the long strip, cut to the height the
            // original's clip rectangle allows.
            Sprite strip = ShapeDatabase.SubSprite(_scrollStrip, 0, 0, 11, height);
            if (strip != null)
            {
                _scrollThumb.SetSprite(strip);
            }
            _scrollThumb.area = new Rect(ScrollX + 4, ScrollY + 24 + offset, 11, height);
            _scrollThumb.Apply();

            if (_scrollCap != null)
            {
                _scrollCap.area = new Rect(ScrollX + 4, ScrollY + 24 + offset + height,
                                           11, 5);
                _scrollCap.Apply();
            }
        }

        private void RefreshMarkers()
        {
            if (_kings.Length == 0)
            {
                return;
            }
            string ruler = _kings[_selected].name;
            for (int i = 0; i < _markers.Count; i++)
            {
                Marker marker = _markers[i];
                Sprite wanted = marker.Owner == ruler ? marker.Normal : marker.Faded;
                if (wanted != null && wanted != marker.Sprite.sprite)
                {
                    marker.Sprite.SetSprite(wanted);
                }
            }
        }

        private void RefreshStats()
        {
            if (_kings.Length == 0)
            {
                return;
            }

            string ruler = _kings[_selected].name;
            int cities = 0;
            int passes = 0;
            int population = 0;
            int money = 0;
            foreach (CityState city in Session.State.Cities.Values)
            {
                if (city.King != ruler)
                {
                    continue;
                }
                // FUN_00409C1D counts the cities by their flag.
                if (city.IsDeveloped)
                {
                    cities++;
                }
                if (city.IsPass)
                {
                    passes++;
                }
                // FUN_00409C6A and FUN_00409CAD add up every city of the
                // faction, not only the developed ones.
                population += city.Population;
                money += city.Money;
            }

            int generals = 0;
            int troops = 0;
            foreach (GeneralState general in Session.State.Generals)
            {
                if (general.Faction != ruler || !general.IsEmployed)
                {
                    continue;
                }
                generals++;
                troops += general.Infantry + general.Cavalry;
            }

            int[] values = { cities, passes, generals, troops, population, money };
            for (int i = 0; i < _stats.Length; i++)
            {
                _stats[i].SetText(Format(i, values[i]), Palette.WhiteColor,
                                  Palette.ShadowColor, StatX[i], InfoY + StatY[i]);
            }

            RefreshPortrait();
        }

        /// <summary>
        /// The original's statistic lines are <c>printf</c> formats; the port
        /// formats them itself because Unity's text rendering does not use
        /// the system's printf.
        /// </summary>
        private static string Format(int index, int value)
        {
            switch (index)
            {
                case 0: return "城數   " + value;
                case 1: return "關卡數 " + value;
                case 2: return "武將數 " + value;
                case 3: return "總兵數 " + value;
                case 4: return "人口 " + value + "人";
                default: return "金錢 " + value;
            }
        }

        private void RefreshPortrait()
        {
            string ruler = _kings[_selected].name;
            GeneralState king = null;
            foreach (GeneralState general in Session.State.Generals)
            {
                if (general.Name == ruler && general.IsEmployed)
                {
                    king = general;
                    break;
                }
            }
            if (king == null || string.IsNullOrEmpty(king.Face))
            {
                if (_portrait != null)
                {
                    _portrait.gameObject.SetActive(false);
                }
                return;
            }
            string path = "SHAPE\\" + king.Face.Replace('/', '\\') + ".SHP";
            Sprite face = ShapeDatabase.Load().Load(path);
            if (face == null)
            {
                return;
            }
            if (_portrait == null)
            {
                _portrait = PixelSprite.Create(gameObject, face,
                                               new Rect(19, InfoY + 0x0E,
                                                        face.bounds.size.x, face.bounds.size.y),
                                               14, "RulerPortrait");
            }
            else
            {
                _portrait.gameObject.SetActive(true);
                _portrait.SetSprite(face);
            }
        }

        private void Choose(int index)
        {
            if (index < 0 || index >= _kings.Length)
            {
                return;
            }
            GameDatabase.King king = _kings[index];
            Debug.Log($"Sango2: ruler '{king.name}' chosen");
            Session.State.PlayerFaction = king.name;
            Session.State.PlayerKing = king.name;
            FactionChosen?.Invoke(king.name);
        }

        /// <summary>
        /// A text dump of what the screen shows, so that the numbers can be
        /// checked against the original's formulas without looking at a
        /// picture.
        /// </summary>
        public string Describe()
        {
            var sb = new StringBuilder();
            sb.Append("scenario ").Append(Session != null ? Session.ScenarioIndex : -1);
            sb.Append(" rulers ").Append(_kings != null ? _kings.Length : 0);
            sb.Append(" selected ").Append(_selected);
            sb.Append(" scroll ").Append(_scroll);
            sb.Append(" markers ").Append(_markers.Count);
            sb.AppendLine();
            if (_kings != null)
            {
                for (int i = 0; i < _kings.Length; i++)
                {
                    sb.Append(i == _selected ? "> " : "  ");
                    sb.Append(_kings[i].name);
                    sb.Append(" select=").Append(_kings[i].select);
                    sb.AppendLine();
                }
            }
            for (int i = 0; i < _stats.Length; i++)
            {
                sb.Append(_stats[i] != null ? _stats[i].text : "?");
                sb.AppendLine();
            }
            return sb.ToString();
        }
    }
}
