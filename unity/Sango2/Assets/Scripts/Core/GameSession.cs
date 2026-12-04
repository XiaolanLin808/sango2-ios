using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// The state of one playthrough: which scenario is being played, who the
    /// player picked and the mutable state of every city and general.
    ///
    /// The original keeps this in <c>TIMES%02d.INI</c> and writes it back to
    /// <c>SAVES\SANGO%02d.SAV</c>; here it lives in memory and is saved as
    /// JSON in the persistent data path.
    /// </summary>
    public sealed class GameSession
    {
        public GameDatabase Database { get; private set; }
        public int ScenarioIndex { get; set; } = 1;
        /// <summary>The ruler the player picked.</summary>
        public string PlayerKing { get; set; } = string.Empty;
        public GameState State { get; private set; }

        private GameSession(GameDatabase database)
        {
            Database = database;
            State = new GameState();
        }

        public static GameSession Create(GameDatabase database)
        {
            var session = new GameSession(database);
            session.BeginScenario(1);
            return session;
        }

        /// <summary>Loads a scenario's initial state from the recovered data.</summary>
        public void BeginScenario(int index)
        {
            GameDatabase.Scenario scenario = Database.FindScenario(index);
            if (scenario == null)
            {
                Debug.LogError($"Sango2: scenario {index} is missing");
                return;
            }
            ScenarioIndex = index;
            State = new GameState
            {
                ScenarioIndex = index,
                Turn = 1,
                PlayerFaction = string.Empty,
                PlayerKing = string.Empty,
            };

            foreach (GameDatabase.City city in scenario.cities)
            {
                State.Cities[city.name] = new CityState
                {
                    Name = city.name,
                    King = city.king,
                    Population = city.population,
                    Defense = city.defense,
                    Money = city.money,
                    Major = city.major,
                    Wise = city.wise,
                    Flags = city.flags,
                    IsBattlefield = city.flags != 0 && string.IsNullOrEmpty(city.king),
                };
            }

            foreach (GameDatabase.General general in scenario.generals)
            {
                // Each scenario file holds its own copy of the officer list,
                // so the CITY and STATUS keys already say where the officer
                // starts in this era.  The POS key is the same information
                // for all five eras at once.
                string city = general.city;
                State.Generals.Add(new GeneralState
                {
                    Sequence = general.seq,
                    Name = general.name,
                    Face = general.face,
                    City = city,
                    Faction = FactionOf(scenario, city),
                    Strength = general.str,
                    Intelligence = general.intelligence,
                    Hp = general.baseHp,
                    MaxHp = general.baseHp,
                    Mp = general.baseMp,
                    MaxMp = general.baseMp,
                    Loyal = general.loyal,
                    Spirit = general.spirit,
                    Exp = general.exp,
                    Alive = true,
                    Level = 1,
                    Status = general.status,
                    Weapon = general.weapon,
                    Horse = general.horse,
                    Thing = general.thing,
                    BattleArray = general.battleArray ?? new string[0],
                    UseBattleArray = general.useBattleArray,
                    Forces = general.forces ?? new string[0],
                    UseForce = general.useForce,
                    Skills = general.skills ?? new int[0][],
                    WiseSkills = general.wiseSkills ?? new int[0][],
                    Posts = general.posts ?? new string[0],
                });
            }

            Debug.Log($"Sango2: scenario {index} '{scenario.name}' loaded - " +
                      $"{scenario.kings.Length} rulers, {scenario.cities.Length} cities, " +
                      $"{scenario.generals.Length} generals");
        }

        private static string FactionOf(GameDatabase.Scenario scenario, string cityName)
        {
            foreach (GameDatabase.City city in scenario.cities)
            {
                if (city.name == cityName)
                {
                    return city.king;
                }
            }
            return string.Empty;
        }
    }

    /// <summary>One city in play.</summary>
    [System.Serializable]
    public sealed class CityState
    {
        public string Name;
        public string King;
        public int Population;
        public int Defense;
        public int Money;
        public string Major;
        public string Wise;
        public bool IsBattlefield;
        /// <summary>
        /// The original's city FLAGS word: bit 2 marks a developed city and
        /// bit 1 a pass (<c>關卡</c>).  The port keeps it because the faction
        /// select screen counts both kinds separately.
        /// </summary>
        public int Flags;
        public int Soldiers;
        public int Food;

        public bool IsOwned => !string.IsNullOrEmpty(King) && !IsBattlefield;
        /// <summary>True for a city that has been developed and settled.</summary>
        public bool IsDeveloped => (Flags & 4) != 0;
        /// <summary>True for one of the twelve pass slots.</summary>
        public bool IsPass => (Flags & 2) != 0;
    }

    /// <summary>One general in play.</summary>
    [System.Serializable]
    public sealed class GeneralState
    {
        public string Sequence;
        public string Name;
        public string Face;
        public string City;
        public string Faction;
        public int Strength;
        public int Intelligence;
        public int Hp;
        public int MaxHp;
        public int Mp;
        public int MaxMp;
        public int Loyal;
        public int Spirit;
        public int Exp;
        public bool Alive;
        public int Level;
        public int Moves;
        public int Fatigue;
        public string Status;
        public string Weapon;
        public string Horse;
        public string Thing;
        public string[] BattleArray;
        public string UseBattleArray;
        public string[] Forces;
        public string UseForce;
        /// <summary>Skills the officer learns, as (level, skill id) pairs.</summary>
        public int[][] Skills;
        /// <summary>Strategist skills, as (level, skill id) pairs.</summary>
        public int[][] WiseSkills;
        /// <summary>Where the officer starts in each of the five eras.</summary>
        public string[] Posts;
        /// <summary>
        /// The soldiers the officer commands right now.  The original keeps
        /// them at <c>+0x44</c> (infantry) and <c>+0x48</c> (cavalry); the
        /// caps are <c>+0x42</c> and <c>+0x46</c>.  Officers start without
        /// soldiers - only the recruitment in the internal affairs screen
        /// and a promotion give them any - so the faction screen shows a
        /// total of zero at the start of a scenario.
        /// </summary>
        public int Infantry;
        public int Cavalry;

        /// <summary>
        /// True when the officer is employed by a ruler.  The original's
        /// STATUS word is mapped to a class by <c>FUN_0042C376</c>:
        /// <c>登</c> and <c>登用</c> mean "in service" (class 1),
        /// <c>野</c> and <c>在野</c> mean "free" (class 8),
        /// <c>俘</c> and <c>俘虜</c> mean "captured" (class 2) and
        /// <c>未</c> means "not in this era" (class 0x2000).
        /// </summary>
        public bool IsEmployed => Status == "登" || Status == "登用";
    }

    /// <summary>The mutable state of a playthrough.</summary>
    [System.Serializable]
    public sealed class GameState
    {
        public int ScenarioIndex = 1;
        public int Turn = 1;
        public string PlayerFaction = string.Empty;
        public string PlayerKing = string.Empty;
        public System.Collections.Generic.Dictionary<string, CityState> Cities =
            new System.Collections.Generic.Dictionary<string, CityState>();
        public System.Collections.Generic.List<GeneralState> Generals =
            new System.Collections.Generic.List<GeneralState>();
    }
}
