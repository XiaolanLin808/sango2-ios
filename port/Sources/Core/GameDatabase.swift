import Foundation
import UIKit

/// Models for `gamedata.json`, produced by `tools/export_gamedata_v2.py`.
///
/// The JSON is a faithful transcription of the original INI files that live
/// inside `SANGO2.PAK` (`TIMES1.INI` … `TIMES5.INI`, `SANGO.INI`,
/// `THINGS.INI`) plus the mechanics tables of the release's own strategy
/// guide workbook (troop / formation counter matrices, skill tables, items).
///
/// Every field name mirrors the original INI key so that the two can be
/// compared side by side.

// MARK: - Database

struct GameDatabase: Decodable {

    struct CounterTable: Decodable {
        let names: [String]
        /// `matrix[a][b]` is the counter bonus of *a* against *b* in percent.
        let matrix: [[Int]]
    }

    struct Counters: Decodable {
        /// One troop type, e.g. 朴刀 / 刀 / bit mask 1.
        struct TroopType: Decodable, Hashable {
            let index: Int
            /// The one character abbreviation the scenario INI uses.
            let short: String
            let name: String
            let mask: Int
        }
        /// One formation, e.g. 方形 / 方.
        struct FormationType: Decodable, Hashable {
            let index: Int
            let short: String
            let name: String
        }
        let troops: CounterTable
        let formations: CounterTable
        let troopTypes: [TroopType]
        let formationTypes: [FormationType]
    }

    let version: Int
    let scenarios: [ScenarioData]
    let counters: Counters
    let generalSkills: [GeneralSkillData]
    let strategistSkills: [StrategistSkillData]
    let items: [ItemData]
    let battleObjects: BattleObjectTables
    let config: [String: [[String: String]]]

    static let shared: GameDatabase? = {
        guard let url = Bundle.main.url(forResource: "gamedata", withExtension: "json"),
              let data = try? Data(contentsOf: url) else {
            NSLog("Sango2: gamedata.json is missing from the bundle")
            return nil
        }
        do {
            return try JSONDecoder().decode(GameDatabase.self, from: data)
        } catch {
            NSLog("Sango2: gamedata.json could not be decoded: \(error)")
            return nil
        }
    }()

    // MARK: Lookups

    func generalSkill(id: Int) -> GeneralSkillData? {
        return generalSkills.first { $0.id == id }
    }

    func strategistSkill(id: Int) -> StrategistSkillData? {
        return strategistSkills.first { $0.id == id }
    }

    func scenario(index: Int) -> ScenarioData? {
        return scenarios.first { $0.index == index }
    }
}

// MARK: - Scenario

struct ScenarioData: Decodable, Hashable {
    let index: Int
    let name: String
    let time: String
    let year: Int
    let totalKings: Int
    let totalGenerals: Int
    let kings: [KingData]
    let cities: [CityData]
    let paths: [PathData]
    let generals: [GeneralData]
}

/// A ruler ("君主").  `flag` is the index of the banner the game draws on the
/// map, `select` the number of cities the ruler may pick when the player
/// chooses him and `type` the ruler's behaviour class.
struct KingData: Decodable, Hashable {
    let id: String
    let name: String
    let flag: String
    let select: Int
    let type: Int
}

struct CityData: Decodable, Hashable {
    let id: String
    let name: String
    let king: String
    let major: String
    let wise: String
    let population: Int
    let defense: Int
    let money: Int
    /// Position on the 1280 x 960 China map.
    let pos: [Int]
    let flagPos: [Int]
    let rate: Int
    let flags: Int

    var x: Int { pos.count > 0 ? pos[0] : 0 }
    var y: Int { pos.count > 1 ? pos[1] : 0 }
}

struct PathData: Decodable, Hashable {
    let id: String
    let start: String
    let end: String
    let length: Int
    let points: [[Int]]
}

struct GeneralData: Decodable, Hashable {
    let seq: String
    let name: String
    /// `FACE/FACE001`
    let face: String
    let str: Int
    let int: Int
    let baseHp: Int
    let baseMp: Int
    let loyal: Int
    let spirit: Int
    let exp: Int
    let city: String
    let status: String
    let weapon: String
    let horse: String
    let thing: String
    /// Formations the officer can lead, e.g. 方 圓 錐.
    let battleArray: [String]
    let useBattleArray: String
    /// Troop types the officer can command, e.g. 刀 弓.
    let forces: [String]
    let useForce: String
    let loyalKing: String
    let blood: String
    let constancy: Int
    let type: Int
    let flags: String
    /// `[learnLevel, skillId]` pairs.
    let skills: [[Int]]
    /// `[learnLevel, strategistSkillId]` pairs.
    let wiseSkills: [[Int]]
    /// `[city, post]` pairs - where the officer starts in each scenario.
    let posts: [[String]]

    var spritePath: String { "Shape\\FACE\\\(face).SHP" }
}

// MARK: - Battle reference

struct GeneralSkillData: Decodable, Hashable {
    let id: Int
    let name: String
    /// 技力 cost.
    let mp: Int
    /// 氣 needed before the skill may be used.
    let qi: Int
    let attack: Int
    let code: Int
    let effect: String
    let rank: String
    let note: String
    let target: String
}

struct StrategistSkillData: Decodable, Hashable {
    let id: Int
    let name: String
    let code: Int
    /// 0 = 初, 1 = 中, 2 = 高.
    let level: Int
    let effect: String
    let require: Int
    let target: String
}

struct ItemData: Decodable, Hashable {
    let id: Int
    let name: String
    let attr: String
    let type: String
    let weaponType: Int
    let weaponObject: Int
    let category: Int
    let useLevel: Int
    let image: String
    let searchRate: Int
    let str: Int
    let int: Int
    let maxHp: Int
    let maxMp: Int
    let troop: Int
    let formation: String
    let speed: Int
    let hp: Int
    let mp: Int
    let courage: Int
    let loyalty: Int
    let fatigue: Int
    let desc: String
}

struct BattleObjectTables: Decodable {
    struct BattleObject: Decodable {
        let sequence: Int
        let name: String
        let directory: String
        let flags: String
        let process: String
        let space: String
    }
    let forces: [BattleObject]
    let majors: [BattleObject]
    let bases: [BattleObject]
}
