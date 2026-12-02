import Foundation

/// Mutable state of one playthrough of scenario 1.
///
/// Everything here starts from `gamedata.json` (produced by
/// `tools/export_game_data.py` out of `Times1.ini`) and is then mutated by
/// `GameEngine` while the player taps around the map.
struct CityState: Codable, Hashable {
    /// Faction that owns the city.  Empty string = unowned.
    /// The eleven battlefield towns (易京, 界橋, 赤壁 …) carry their battle
    /// index in the original INI; they are flagged with `isBattlefield` and
    /// never belong to a faction.
    var king: String
    var population: Int
    var defense: Int
    var money: Int
    var major: String
    var wise: String
    var isBattlefield: Bool

    var isOwned: Bool { !king.isEmpty && !isBattlefield }
}

/// One general on the board.
struct GeneralState: Codable, Hashable {
    var seq: String
    var name: String
    var face: String
    /// City the general is standing in right now.
    var city: String
    /// Faction the general serves.  Empty = free agent (no city to speak of).
    var faction: String
    var str: Int
    var intelligence: Int
    var hp: Int
    var maxHP: Int
    /// Movement points left in the current turn.
    var moves: Int
    var alive: Bool

    var portraitPath: String { "assets/Shape/FACE/\(face).png" }
}

/// The whole scenario state.
struct GameState: Codable {
    var turn: Int = 1
    var playerFaction: String = ""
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
        if log.count > 120 { log.removeLast(log.count - 120) }
    }
}

/// Result of a player order.
enum MoveOutcome {
    /// The general walked the road network to the target city.
    case moved(path: [String])
    /// The target city was taken after a battle.
    case captured(city: String, defender: String)
    /// The attack failed, the general stayed put.
    case repelled(city: String, defender: String)
    /// The order was not legal.
    case rejected(reason: String)
}
