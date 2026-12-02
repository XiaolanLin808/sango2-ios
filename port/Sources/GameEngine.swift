import Foundation
import UIKit

/// The rules engine of the port.
///
/// It owns the mutable `GameState`, resolves movement along the road network,
/// resolves battles and drives the AI factions when the player ends a turn.
/// The map controller only renders whatever this engine reports.
final class GameEngine {

    static let shared = GameEngine()

    /// Movement points a general gets per turn (one road segment each).
    static let movementPerTurn = 2

    static let saveKey = "sango2.scenario1.save.v1"

    private(set) var state: GameState?
    private var graph: RoadGraph?
    private let data = GameData.shared
    private var selectedSeq: String?

    /// The general the player has selected on the map.  Shared so that the
    /// city sheet can offer "派這名將領前往此城" as well.
    var selectedGeneral: GeneralState? {
        get {
            guard let seq = selectedSeq else { return nil }
            return general(seq: seq)
        }
        set {
            selectedSeq = newValue?.seq
        }
    }

    /// Called whenever the state changed so the UI can redraw.
    var onChange: (() -> Void)?

    private init() {}

    // MARK: - Lifecycle

    /// Start a fresh game for the given faction.
    @discardableResult
    func newGame(playerFaction: String) -> Bool {
        guard let data = data else { return false }
        var fresh = GameState()
        fresh.turn = 1
        fresh.playerFaction = playerFaction

        for city in data.cities {
            // The eleven battlefield towns carry a numeric KING in the INI.
            let numericKing = !city.king.isEmpty && Int(city.king) != nil
            fresh.cities[city.name] = CityState(
                king: numericKing ? "" : city.king,
                population: city.population,
                defense: city.defense,
                money: city.money,
                major: city.major,
                wise: city.wise,
                isBattlefield: numericKing)
        }

        for general in data.generals {
            // The dummy "盜賊" entry and generals without a post are skipped.
            if general.seq.isEmpty || general.city.isEmpty { continue }
            if fresh.cities[general.city] == nil { continue }
            let owner = fresh.cities[general.city]?.king ?? ""
            fresh.generals.append(GeneralState(
                seq: general.seq,
                name: general.name,
                face: general.face,
                city: general.city,
                faction: owner,
                str: general.str,
                intelligence: general.int,
                hp: general.hp,
                maxHP: general.hp,
                moves: GameEngine.movementPerTurn,
                alive: true))
        }

        graph = RoadGraph(roads: data.roads)
        state = fresh
        state?.addLog("第 1 回合開始，你率領 \(playerFaction)。")
        save()
        notify()
        return true
    }

    /// Restore the saved game, if any.  Returns false when there is none.
    @discardableResult
    func loadSavedGame() -> Bool {
        guard let data = data else { return false }
        guard let raw = UserDefaults.standard.data(forKey: GameEngine.saveKey) else { return false }
        guard let decoded = try? JSONDecoder().decode(GameState.self, from: raw) else { return false }
        graph = RoadGraph(roads: data.roads)
        state = decoded
        notify()
        return true
    }

    func save() {
        guard let state = state else { return }
        if let raw = try? JSONEncoder().encode(state) {
            UserDefaults.standard.set(raw, forKey: GameEngine.saveKey)
        }
    }

    func deleteSave() {
        UserDefaults.standard.removeObject(forKey: GameEngine.saveKey)
    }

    var hasGame: Bool { return state != nil }

    // MARK: - Queries

    func cityState(_ name: String) -> CityState? {
        return state?.cities[name]
    }

    func general(seq: String) -> GeneralState? {
        return state?.generals.first { $0.seq == seq }
    }

    func generals(at city: String) -> [GeneralState] {
        return (state?.generals ?? []).filter { $0.alive && $0.city == city }
    }

    /// Generals the player controls.
    func playerGenerals() -> [GeneralState] {
        guard let state = state else { return [] }
        return state.generals.filter { $0.alive && $0.faction == state.playerFaction }
    }

    /// Every living general, for the map markers.
    func allGenerals() -> [GeneralState] {
        return (state?.generals ?? []).filter { $0.alive }
    }

    /// Cities the given general can walk to with the movement left this turn.
    func reachableCities(for general: GeneralState) -> Set<String> {
        guard let graph = graph else { return [] }
        return graph.reachable(from: general.city, hops: general.moves)
    }

    /// Route between two cities, if one exists.
    func route(from: String, to: String) -> [String]? {
        return graph?.route(from: from, to: to)
    }

    /// Factions that own at least one city, with their city/general counts.
    func playableFactions() -> [(faction: Faction, cities: Int, generals: Int)] {
        guard let data = data else { return [] }
        var result: [(Faction, Int, Int)] = []
        for faction in data.factions {
            if faction.name.isEmpty { continue }
            let owned = data.cities.filter { $0.king == faction.name }.count
            let soldiers = (state?.generals ?? []).filter { $0.faction == faction.name }.count
            if owned == 0 && soldiers == 0 { continue }
            result.append((faction, owned, soldiers))
        }
        return result
    }

    func color(for factionName: String) -> UIColor? {
        guard let data = data else { return nil }
        guard let faction = data.factionByName[factionName] else { return nil }
        return UIColor(hex: faction.color)
    }

    // MARK: - Orders

    /// Move a general to a city.  Roads only, no teleport.
    @discardableResult
    func move(generalSeq: String, to cityName: String) -> MoveOutcome {
        guard var state = state else {
            return .rejected(reason: "尚未開始遊戲")
        }
        guard let index = state.generals.firstIndex(where: { $0.seq == generalSeq }) else {
            return .rejected(reason: "找不到這名將領")
        }
        let general = state.generals[index]
        guard general.alive else { return .rejected(reason: "將領已陣亡") }
        guard general.faction == state.playerFaction else {
            return .rejected(reason: "不能移動敵方將領")
        }
        guard let target = state.cities[cityName] else {
            return .rejected(reason: "找不到這座城市")
        }
        guard cityName != general.city else {
            return .rejected(reason: "將領已經在此城")
        }
        guard let route = graph?.route(from: general.city, to: cityName) else {
            return .rejected(reason: "兩城之間沒有道路")
        }
        let hops = route.count - 1
        guard hops <= general.moves else {
            return .rejected(reason: "本回合移動力不足（需要 \(hops) 段道路）")
        }

        // Attacking somebody else's city?
        if target.isOwned && target.king != general.faction {
            let outcome = resolveBattle(general: general, target: target, route: route,
                                        state: &state, index: index)
            self.state = state
            save()
            notify()
            return outcome
        }

        // Friendly or empty city: just walk there.
        state.generals[index].city = cityName
        state.generals[index].moves -= hops
        if !target.king.isEmpty { state.generals[index].faction = target.king }
        state.generals[index].hp = min(state.generals[index].maxHP, state.generals[index].hp + 2)
        state.addLog("\(general.name) 從 \(route.first ?? "") 前往 \(cityName)。")
        self.state = state
        save()
        notify()
        return .moved(path: route)
    }

    /// End the player's turn: the AI factions move, then the turn counter
    /// advances and the player's generals get their movement back.
    func endTurn() {
        guard var state = state else { return }
        state.addLog("—— 第 \(state.turn) 回合結束 ——")

        let factions = aiFactions(in: state)
        for faction in factions {
            runAI(faction: faction, state: &state)
        }

        state.turn += 1
        for index in state.generals.indices {
            if state.generals[index].alive && state.generals[index].faction == state.playerFaction {
                state.generals[index].moves = GameEngine.movementPerTurn
            }
        }
        state.addLog("第 \(state.turn) 回合開始。")
        checkVictory(&state)
        self.state = state
        save()
        notify()
    }

    /// Restore the movement points of one general (used after a retreat).
    func restoreMoves(for seq: String) {
        guard var state = state,
              let index = state.generals.firstIndex(where: { $0.seq == seq }) else { return }
        state.generals[index].moves = GameEngine.movementPerTurn
        self.state = state
        save()
        notify()
    }

    // MARK: - Battles

    private func resolveBattle(general: GeneralState, target: CityState, route: [String],
                               state: inout GameState, index: Int) -> MoveOutcome {
        let destination = route.last ?? general.city
        let defenderStrength = state.generals
            .filter { $0.alive && $0.city == destination && $0.faction != general.faction }
            .reduce(0) { $0 + $1.str }
        let attackerPower = general.str * 2 + 10 + Int.random(in: -8...8)
        let defenderPower = target.defense + defenderStrength * 2 + 5 + Int.random(in: -8...8)

        if attackerPower > defenderPower {
            // The city falls.
            let previousOwner = target.king
            if var city = state.cities[destination] {
                city.king = general.faction
                state.cities[destination] = city
            }
            state.generals[index].city = destination
            state.generals[index].moves = max(0, state.generals[index].moves - max(1, route.count - 1))
            state.generals[index].hp = max(1, state.generals[index].hp - Int(state.generals[index].maxHP / 4))
            state.generals[index].faction = general.faction
            state.battlesWon += 1
            state.citiesTaken += 1

            // The defeated garrison scatters.
            for defenderIndex in state.generals.indices {
                let defender = state.generals[defenderIndex]
                guard defender.alive, defender.city == destination else { continue }
                guard defender.faction != general.faction else { continue }
                if let refuge = nearestCity(ownedBy: defender.faction, from: defender.city, state: state) {
                    state.generals[defenderIndex].city = refuge
                    state.generals[defenderIndex].hp = max(1, defender.hp - Int(defender.maxHP / 3))
                } else {
                    state.generals[defenderIndex].alive = false
                    state.generals[defenderIndex].hp = 0
                }
            }
            state.addLog("\(general.name) 攻下 \(destination)（原屬 \(previousOwner)）。")
            checkVictory(&state)
            return .captured(city: destination, defender: previousOwner)
        }

        // The attack failed.
        state.generals[index].hp = max(1, state.generals[index].hp - Int(state.generals[index].maxHP / 3))
        state.generals[index].moves = 0
        state.battlesLost += 1
        state.addLog("\(general.name) 攻打 \(destination) 失利，退回 \(general.city)。")
        return .repelled(city: destination, defender: target.king)
    }

    private func nearestCity(ownedBy faction: String, from city: String, state: GameState) -> String? {
        guard !faction.isEmpty else { return nil }
        var best: String?
        var bestDistance = Int.max
        for (name, cityState) in state.cities {
            if cityState.king != faction { continue }
            guard let route = graph?.route(from: city, to: name) else { continue }
            if route.count < bestDistance {
                bestDistance = route.count
                best = name
            }
        }
        return best
    }

    // MARK: - AI

    private func aiFactions(in state: GameState) -> [String] {
        var names: [String] = []
        for general in state.generals where general.alive && general.faction != state.playerFaction {
            if !names.contains(general.faction) { names.append(general.faction) }
        }
        return names
    }

    /// A deliberately simple AI: every faction sends at most two generals
    /// towards the closest foreign city and attacks when it can.
    private func runAI(faction: String, state: inout GameState) {
        let actors = state.generals.filter { $0.alive && $0.faction == faction }
        var moved = 0
        for general in actors {
            if moved >= 2 { break }
            guard let target = aiTarget(for: general, state: state) else { continue }
            guard let route = graph?.route(from: general.city, to: target) else { continue }
            guard route.count > 1 else { continue }

            // Walk as far as the movement allows; fight if the next step is hostile.
            var current = general
            var steps = 0
            while steps < current.moves {
                let nextHop = route[min(steps + 1, route.count - 1)]
                if nextHop == target && route.count - 1 <= current.moves { break }
                if let cityState = state.cities[nextHop],
                   cityState.isOwned, cityState.king != faction {
                    // Attack if we can reach it this turn.
                    if route.count - 1 <= current.moves {
                        if let index = state.generals.firstIndex(where: { $0.seq == current.seq }) {
                            var localState = state
                            let outcome = resolveBattle(general: current, target: cityState, route: route,
                                                        state: &localState, index: index)
                            state = localState
                            if case .captured = outcome { moved += 1 }
                        }
                    }
                    break
                }
                current.city = nextHop
                steps += 1
            }
            if steps > 0 {
                if let index = state.generals.firstIndex(where: { $0.seq == current.seq }) {
                    state.generals[index].city = current.city
                    state.generals[index].moves = 0
                    state.addLog("\(current.name)（\(faction)）向 \(current.city) 進軍。")
                    moved += 1
                }
            }
        }
    }

    private func aiTarget(for general: GeneralState, state: GameState) -> String? {
        var best: String?
        var bestScore = Int.max
        for (name, cityState) in state.cities {
            if cityState.king == general.faction { continue }
            if cityState.population == 0 && !cityState.isBattlefield { continue }
            guard let route = graph?.route(from: general.city, to: name) else { continue }
            // Prefer the player, then the closest city.
            let preference = cityState.king == state.playerFaction ? -10 : 0
            let score = route.count + preference
            if score < bestScore {
                bestScore = score
                best = name
            }
        }
        return best
    }

    // MARK: - Victory

    private func checkVictory(_ state: inout GameState) {
        guard !state.finished else { return }
        let owned = state.cities.values.filter { $0.king == state.playerFaction }.count
        let contested = state.cities.values.filter { $0.isOwned }.count
        if contested > 0 && owned >= contested {
            state.finished = true
            state.victory = true
            state.addLog("恭喜！\(state.playerFaction) 統一了天下。")
        }
    }

    private func notify() {
        onChange?()
    }
}

extension Notification.Name {
    /// Posted when the player asks to change faction and start over.
    static let gameRestartRequested = Notification.Name("sango2.gameRestartRequested")
}
