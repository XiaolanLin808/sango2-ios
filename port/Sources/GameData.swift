import Foundation
import UIKit

/// Models for `gamedata.json`, produced by `tools/export_game_data.py` from the
/// INI files recovered out of `SANGO2.PAK` (Times1.ini / Things.ini /
/// Magic.ini / Sango.ini).  Every field name mirrors the original INI keys.
struct Faction: Codable, Hashable {
    let id: String
    let name: String
    let flag: String
    let select: Int
    let type: Int
    let color: String
}

struct City: Codable, Hashable {
    let id: String
    let name: String
    let king: String
    let major: String
    let wise: String
    let population: Int
    let defense: Int
    let money: Int
    let rate: Int
    let flags: Int
    let x: Int
    let y: Int
}

struct Road: Codable, Hashable {
    let from: String
    let to: String
    let length: Int
    let points: [[Int]]
}

struct General: Codable, Hashable {
    let seq: String
    let name: String
    let face: String
    let str: Int
    let int: Int
    let hp: Int
    let mp: Int
    let exp: Int
    let loyal: Int
    let spirit: Int
    let constancy: Int
    let type: Int
    let city: String
    let status: String
    let weapon: String
    let horse: String
    let thing: String
    let loyalKing: String
    let blood: String
    let battleArray: [String]
    let force: [String]
    let timeline: [String]
    let skill: [Int]
    let wiseSkill: [Int]

    /// Portrait sprite decoded from `Shape/FACE/<face>.SHP`.
    var portraitPath: String { "assets/Shape/FACE/\(face).png" }
}

struct GameData: Codable {
    struct MapInfo: Codable {
        let width: Int
        let height: Int
        let background: String
    }

    let game: String
    let scenario: Int
    let encoding: String
    let map: MapInfo
    let factions: [Faction]
    let cities: [City]
    let roads: [Road]
    let generals: [General]

    static let shared: GameData? = {
        guard let data = Resource.data("gamedata.json") else { return nil }
        return try? JSONDecoder().decode(GameData.self, from: data)
    }()

    // MARK: - Derived lookups
    //
    // These are *computed* on purpose: a stored `lazy var` would be picked up
    // by the compiler's automatic Codable synthesis and break decoding.

    var citiesByName: [String: City] {
        var map: [String: City] = [:]
        for city in cities { map[city.name] = city }
        return map
    }

    var factionByName: [String: Faction] {
        var map: [String: Faction] = [:]
        for faction in factions { map[faction.name] = faction }
        return map
    }
    /// Cities whose `KING` field names this faction.
    func cities(ownedBy faction: Faction) -> [City] {
        cities.filter { $0.king == faction.name }
    }

    /// Generals whose current `CITY` is the given city.
    func generals(in city: City) -> [General] {
        generals.filter { $0.city == city.name }
    }

    /// Generals present in the city at the start of the scenario (timeline slot 0).
    func generalsArrivingIn(city: City) -> [General] {
        generals.filter { $0.timeline.first == city.name }
    }

    /// The cities that actually take part in the game.
    ///
    /// `Times1.ini` starts with a dummy entry called 盜賊 ("bandits"): no
    /// population, no owner and — unlike the twelve battlefield towns — not
    /// a single road leading to it.  It is skipped everywhere.
    var playableCities: [City] {
        cities.filter { !($0.population == 0 && $0.king.isEmpty) }
    }

    func color(for city: City) -> UIColor? {
        guard let faction = factionByName[city.king] else { return nil }
        return UIColor(hex: faction.color)
    }
}
