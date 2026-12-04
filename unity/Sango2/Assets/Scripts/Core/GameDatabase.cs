using System;
using System.Collections.Generic;
using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// The game's data, transcribed from the original INI files that live
    /// inside <c>Sango2.PAK</c> (<c>TIMES1.INI</c> ... <c>TIMES5.INI</c>,
    /// <c>SANGO.INI</c>, <c>THINGS.INI</c>) plus the mechanics tables of the
    /// release's own strategy-guide workbook.
    ///
    /// The JSON is produced by <c>tools/export_gamedata_v2.py</c>; every field
    /// name mirrors the original INI key so the two can be compared side by
    /// side.
    /// </summary>
    [Serializable]
    public sealed class GameDatabase
    {
        [Serializable]
        public sealed class CounterTable
        {
            public string[] names;
            /// <c>matrix[a][b]</c> is the counter bonus of a against b, in percent.
            public int[][] matrix;
        }

        [Serializable]
        public sealed class TroopType
        {
            public int index;
            /// The one-character abbreviation the scenario INI uses, e.g. 刀.
            public string shortName;
            public string name;
            public int mask;
        }

        [Serializable]
        public sealed class FormationType
        {
            public int index;
            public string shortName;
            public string name;
        }

        [Serializable]
        public sealed class Counters
        {
            public CounterTable troops;
            public CounterTable formations;
            public TroopType[] troopTypes;
            public FormationType[] formationTypes;
        }

        [Serializable]
        public sealed class Scenario
        {
            public int index;
            public string name;
            /// <summary>The era this scenario unlocks when it is cleared.</summary>
            public string time;
            public int year;
            /// <summary>The era this scenario unlocks when it is cleared.</summary>
            public string unlockTime;
            public int unlockYear;
            public int unlockTotalKings;
            public int unlockTotalGenerals;
            public int totalKings;
            public int totalGenerals;
            public int totalCities;
            public King[] kings;
            public City[] cities;
            public Path[] paths;
            public General[] generals;
        }

        [Serializable]
        public sealed class King
        {
            public string id;
            public string name;
            /// Index of the banner the game draws on the map.
            public string flag;
            /// Number of cities the ruler may pick when the player chooses him.
            public int select;
            public int type;
        }

        [Serializable]
        public sealed class City
        {
            public string id;
            public string name;
            public string king;
            public string major;
            public string wise;
            public int population;
            public int defense;
            public int money;
            /// Position on the 1280 x 960 China map.
            public int[] pos;
            public int[] flagPos;
            public int rate;
            public int flags;

            public int X => pos != null && pos.Length > 0 ? pos[0] : 0;
            public int Y => pos != null && pos.Length > 1 ? pos[1] : 0;
        }

        [Serializable]
        public sealed class Path
        {
            public string id;
            public string start;
            public string end;
            public int length;
            public int[][] points;
        }

        [Serializable]
        public sealed class General
        {
            public string seq;
            public string name;
            /// e.g. FACE/FACE001
            public string face;
            public int str;
            /// 智力 - the INI key is literally "INT", which is a C# keyword, so
            /// the exporter writes it as "intelligence".
            public int intelligence;
            public int baseHp;
            public int baseMp;
            public int loyal;
            public int spirit;
            public int exp;
            public string city;
            public string status;
            public string weapon;
            public string horse;
            public string thing;
            /// Formations the officer can lead, e.g. 方 圓 錐.
            public string[] battleArray;
            public string useBattleArray;
            /// Troop types the officer can command, e.g. 刀 弓.
            public string[] forces;
            public string useForce;
            public string loyalKing;
            public string blood;
            public int constancy;
            public int type;
            public string flags;
            /// <c>[learnLevel, skillId]</c> pairs.
            public int[][] skills;
            /// <c>[learnLevel, strategistSkillId]</c> pairs.
            public int[][] wiseSkills;
            /// Skills the officer knows from the start, without a level.
            public int[] skillsAtStart;
            /// One city per scenario, in the order the game uses.  "未" means
            /// the officer is not in that era.
            public string[] posts;

            public string SpritePath => $"SHAPE\\{face.Replace('/', '\\')}.SHP";
        }

        [Serializable]
        public sealed class GeneralSkill
        {
            public int id;
            public string name;
            /// 技力 cost.
            public int mp;
            /// 氣 needed before the skill may be used.
            public int qi;
            public int attack;
            public int code;
            public string effect;
            public string rank;
            public string note;
            public string target;
        }

        [Serializable]
        public sealed class StrategistSkill
        {
            public int id;
            public string name;
            public int code;
            /// 0 = 初, 1 = 中, 2 = 高.
            public int level;
            public string effect;
            public int require;
            public string target;
        }

        [Serializable]
        public sealed class Item
        {
            public int id;
            public string name;
            public string attr;
            public string type;
            public int weaponType;
            public int weaponObject;
            public int category;
            public int useLevel;
            public string image;
            public int searchRate;
            public int str;
            public int intelligence;
            public int maxHp;
            public int maxMp;
            public int troop;
            public string formation;
            public int speed;
            public int hp;
            public int mp;
            public int courage;
            public int loyalty;
            public int fatigue;
            public string desc;
        }

        public int version;
        public Scenario[] scenarios;
        public Counters counters;
        public GeneralSkill[] generalSkills;
        public StrategistSkill[] strategistSkills;
        public Item[] items;

        private static GameDatabase _instance;

        public static GameDatabase Instance => _instance;

        public static GameDatabase Load()
        {
            if (_instance != null)
            {
                return _instance;
            }
            TextAsset asset = Resources.Load<TextAsset>("gamedata");
            if (asset == null)
            {
                Debug.LogError("Sango2: gamedata.json is missing from Resources");
                return null;
            }
            try
            {
                _instance = JsonUtility.FromJson<GameDatabase>(asset.text);
            }
            catch (Exception e)
            {
                Debug.LogError($"Sango2: gamedata.json could not be parsed: {e.Message}");
                return null;
            }
            Debug.Log($"Sango2: loaded {_instance.scenarios.Length} scenarios, " +
                      $"{_instance.generalSkills.Length} general skills, " +
                      $"{_instance.strategistSkills.Length} strategist skills");
            return _instance;
        }

        public Scenario FindScenario(int index)
        {
            if (scenarios == null)
            {
                return null;
            }
            foreach (Scenario scenario in scenarios)
            {
                if (scenario.index == index)
                {
                    return scenario;
                }
            }
            return null;
        }

        public GeneralSkill FindGeneralSkill(int id)
        {
            if (generalSkills == null)
            {
                return null;
            }
            foreach (GeneralSkill skill in generalSkills)
            {
                if (skill.id == id)
                {
                    return skill;
                }
            }
            return null;
        }

        public StrategistSkill FindStrategistSkill(int id)
        {
            if (strategistSkills == null)
            {
                return null;
            }
            foreach (StrategistSkill skill in strategistSkills)
            {
                if (skill.id == id)
                {
                    return skill;
                }
            }
            return null;
        }

        /// <summary>Index of a troop type by its one-character abbreviation.</summary>
        public int TroopIndex(string shortName)
        {
            if (counters?.troopTypes == null || string.IsNullOrEmpty(shortName))
            {
                return -1;
            }
            foreach (TroopType type in counters.troopTypes)
            {
                if (type.shortName == shortName)
                {
                    return type.index - 1;
                }
            }
            return -1;
        }

        /// <summary>Index of a formation by its one-character abbreviation.</summary>
        public int FormationIndex(string shortName)
        {
            if (counters?.formationTypes == null || string.IsNullOrEmpty(shortName))
            {
                return -1;
            }
            foreach (FormationType type in counters.formationTypes)
            {
                if (type.shortName == shortName)
                {
                    return type.index - 1;
                }
            }
            return -1;
        }
    }
}
