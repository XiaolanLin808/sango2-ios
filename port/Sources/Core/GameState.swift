import Foundation

/// Mutable state of one playthrough.
///
/// Everything starts from `gamedata.json` (the original `TIMES*.INI` data)
/// and is then mutated by `GameEngine` while the player plays.
struct CityState: Codable, Hashable {
    /// Faction that owns the city.  Empty string = unowned.
    var king: String
    var population: Int
    var defense: Int
    var money: Int
    /// The city's field commander.
    var major: String
    /// The city's strategist.
    var wise: String
    /// The twelve battlefield towns (易京, 界橋, 赤壁 …) carry their battle
    /// index in the original INI; they never belong to a faction.
    var isBattlefield: Bool
    /// Soldiers stationed in the city.
    var soldiers: Int
    /// Food produced by the city.
    var food: Int

    var isOwned: Bool { !king.isEmpty && !isBattlefield }
}

/// One officer on the board.
struct GeneralState: Codable, Hashable {
    var seq: String
    var name: String
    /// `FACE/FACE001`
    var face: String
    /// City the officer stands in right now.
    var city: String
    /// Faction the officer serves.  Empty = free agent.
    var faction: String
    var str: Int
    var intelligence: Int
    var hp: Int
    var maxHP: Int
    var mp: Int
    var maxMP: Int
    /// Movement points left in the current turn.
    var moves: Int
    var alive: Bool
    var level: Int
    var exp: Int
    var loyal: Int
    var spirit: Int
    var fatigue: Int
    var weapon: String
    var horse: String
    var thing: String
    /// Formations the officer can lead.
    var battleArray: [String]
    var useBattleArray: String
    /// Troop types the officer can command.
    var forces: [String]
    var useForce: String
    /// `[learnLevel, skillId]`
    var skills: [[Int]]
    /// `[learnLevel, strategistSkillId]`
    var wiseSkills: [[Int]]

    var portraitPath: String { "Shape\\FACE\\\(face).SHP" }
}

/// The whole scenario state.
struct GameState: Codable {
    var scenarioIndex: Int = 1
    var turn: Int = 1
    var playerFaction: String = ""
    /// The ruler the player picked.
    var playerKing: String = ""
    /// Keyed by city name.
    var cities: [String: CityState] = [:]
    var generals: [GeneralState] = []
    /// Newest first.
    var log: [String] = []
    var citiesTaken: Int = 0
    var battlesWon: Int = 0
    var battlesLost: Int = 0
    var finished: Bool = false
    var victory: Bool = false

    mutating func addLog(_ text: String) {
        log.insert(text, at: 0)
        if log.count > 200 { log.removeLast(log.count - 200) }
    }
}

/// Result of a player order.
enum MoveOutcome {
    /// The officer walked the road network to the target city.
    case moved(path: [String])
    /// The target city was taken after a battle.
    case captured(city: String, defender: String)
    /// The attack failed, the officer stayed put.
    case repelled(city: String, defender: String)
    /// The order was not legal.
    case rejected(reason: String)
}
