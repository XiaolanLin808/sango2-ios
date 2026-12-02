"""Faithful Python port of GameEngine.swift, used to smoke-test the rules.

Windows cannot compile Swift, so the engine logic is mirrored here and run
against the real `gamedata.json`.  If this simulation plays a sensible game
(generals march along roads, battles resolve, the AI takes cities, the game
can be won), the Swift implementation has the same shape.

Usage:  python tools/simulate_game.py [faction] [turns]
"""

from __future__ import annotations

import json
import random
import sys
from collections import deque

DATA_PATH = r"C:\port\sanguo\port\Resources\gamedata.json"
MOVEMENT_PER_TURN = 2
AI_MOVEMENT = 1


def load():
    with open(DATA_PATH, encoding="utf-8") as handle:
        return json.load(handle)


class Graph:
    def __init__(self, roads):
        self.adj = {}
        for road in roads:
            self.adj.setdefault(road["from"], []).append(road["to"])
            self.adj.setdefault(road["to"], []).append(road["from"])

    def route(self, start, end):
        if start == end:
            return [start]
        if start not in self.adj:
            return None
        seen = {start}
        queue = deque([[start]])
        while queue:
            path = queue.popleft()
            for nxt in self.adj.get(path[-1], []):
                if nxt in seen:
                    continue
                new = path + [nxt]
                if nxt == end:
                    return new
                seen.add(nxt)
                queue.append(new)
        return None

    def reachable(self, start, hops):
        seen = set()
        frontier = {start}
        for _ in range(hops):
            nxt = set()
            for city in frontier:
                for other in self.adj.get(city, []):
                    if other not in seen:
                        nxt.add(other)
            seen |= nxt
            frontier = nxt
        seen.discard(start)
        return seen


class Engine:
    def __init__(self, data, player_faction):
        self.data = data
        self.player = player_faction
        self.graph = Graph(data["roads"])
        self.turn = 1
        self.cities = {}
        self.generals = []
        self.log = []
        self.finished = False
        self.victory = False
        self.cities_taken = 0
        self.battles_won = 0
        self.battles_lost = 0
        self._setup()

    def _setup(self):
        for city in self.data["cities"]:
            if city["population"] == 0 and not city["king"]:
                continue
            numeric = city["king"].isdigit()
            self.cities[city["name"]] = {
                "king": "" if numeric else city["king"],
                "defense": city["defense"],
                "population": city["population"],
                "battlefield": numeric,
            }
        for gen in self.data["generals"]:
            if not gen["seq"] or not gen["city"]:
                continue
            if gen["city"] not in self.cities:
                continue
            owner = self.cities[gen["city"]]["king"]
            self.generals.append({
                "seq": gen["seq"], "name": gen["name"], "city": gen["city"],
                "faction": owner, "str": gen["str"], "hp": gen["hp"],
                "maxhp": gen["hp"], "moves": MOVEMENT_PER_TURN, "alive": True,
            })

    # -- queries ----------------------------------------------------------
    def alive(self):
        return [g for g in self.generals if g["alive"]]

    def player_generals(self):
        return [g for g in self.generals if g["alive"] and g["faction"] == self.player]

    def nearest_owned(self, faction, origin):
        best, best_hops = None, 10**9
        for name, city in self.cities.items():
            if city["king"] != faction:
                continue
            route = self.graph.route(origin, name)
            if route and len(route) < best_hops:
                best, best_hops = name, len(route)
        return best

    # -- orders -----------------------------------------------------------
    def move(self, seq, destination):
        gen = next((g for g in self.generals if g["seq"] == seq), None)
        if gen is None or not gen["alive"]:
            return ("rejected", "no such general")
        if gen["faction"] != self.player:
            return ("rejected", "not yours")
        target = self.cities.get(destination)
        if target is None:
            return ("rejected", "no such city")
        if destination == gen["city"]:
            return ("rejected", "already there")
        route = self.graph.route(gen["city"], destination)
        if route is None:
            return ("rejected", "no road")
        hops = len(route) - 1
        if hops > gen["moves"]:
            return ("rejected", f"needs {hops} hops, has {gen['moves']}")

        hostile = target["battlefield"] or (target["king"] and target["king"] != gen["faction"])
        if hostile:
            return self._battle(gen, target, route)
        if not target["king"] and not target["battlefield"]:
            target["king"] = gen["faction"]
            gen["city"] = destination
            gen["moves"] -= hops
            self.cities_taken += 1
            return ("captured", destination, "")
        gen["city"] = destination
        gen["moves"] -= hops
        if target["king"]:
            gen["faction"] = target["king"]
        gen["hp"] = min(gen["maxhp"], gen["hp"] + 2)
        return ("moved", route)

    def _battle(self, gen, target, route):
        destination = route[-1]
        garrison = [g for g in self.generals
                    if g["alive"] and g["city"] == destination and g["faction"] != gen["faction"]]
        allies = sum(g["str"] for g in self.generals
                     if g["alive"] and g["city"] == destination
                     and g["faction"] == gen["faction"] and g["seq"] != gen["seq"])
        attacker = gen["str"] * 3 + 30 + random.randint(-10, 10) + min(allies, 120)
        defender = target["defense"] // 4 + min(len(garrison), 3) * 35 + 10 + random.randint(-10, 10)
        if attacker > defender:
            previous = target["king"]
            target["king"] = gen["faction"]
            gen["city"] = destination
            gen["moves"] = max(0, gen["moves"] - max(1, len(route) - 1))
            gen["hp"] = max(1, gen["hp"] - int(gen["maxhp"] / 4))
            self.battles_won += 1
            self.cities_taken += 1
            for other in self.generals:
                if not other["alive"] or other["city"] != destination:
                    continue
                if other["faction"] == gen["faction"]:
                    continue
                refuge = self.nearest_owned(other["faction"], destination)
                if refuge:
                    other["city"] = refuge
                    other["hp"] = max(1, other["hp"] - int(other["maxhp"] / 3))
                else:
                    other["alive"] = False
                    other["hp"] = 0
            self._check_victory()
            return ("captured", destination, previous)
        gen["hp"] = max(1, gen["hp"] - int(gen["maxhp"] / 3))
        gen["moves"] = 0
        self.battles_lost += 1
        return ("repelled", destination, target["king"])

    # -- AI ---------------------------------------------------------------
    def ai_factions(self):
        names = []
        for gen in self.generals:
            if gen["alive"] and gen["faction"] != self.player and gen["faction"]:
                if gen["faction"] not in names:
                    names.append(gen["faction"])
        return names

    def ai_target(self, gen):
        best, best_score = None, 10**9
        for name, city in self.cities.items():
            if city["king"] == gen["faction"]:
                continue
            if city["population"] == 0 and not city["battlefield"]:
                continue
            route = self.graph.route(gen["city"], name)
            if not route:
                continue
            # Slight preference for the player, but not an obsession.
            score = len(route) + (-4 if city["king"] == self.player else 0)
            if score < best_score:
                best, best_score = name, score
        return best

    def run_ai(self, faction):
        moved = 0
        for gen in [g for g in self.generals if g["alive"] and g["faction"] == faction]:
            if moved >= 2:
                break
            target = self.ai_target(gen)
            if not target:
                continue
            route = self.graph.route(gen["city"], target)
            if not route or len(route) == 1:
                continue
            hops = min(gen["moves"], len(route) - 1)
            city = gen["city"]
            steps = 0
            did_battle = False
            while steps < hops:
                nxt = route[steps + 1]
                state = self.cities[nxt]
                hostile = state["battlefield"] or (state["king"] and state["king"] != faction)
                if hostile:
                    if len(route) - 1 <= gen["moves"]:
                        self._battle(gen, state, route)
                        did_battle = True
                    break
                if not state["king"]:
                    state["king"] = faction
                    self.cities_taken += 1
                city = nxt
                steps += 1
            if did_battle:
                moved += 1
                continue
            if steps > 0:
                gen["city"] = city
                gen["moves"] = 0
                moved += 1

    def end_turn(self):
        for gen in self.generals:
            if gen["alive"]:
                # The player plans ahead and gets two road segments per turn,
                # the AI only one — otherwise the AI simply out-moves the
                # player and grinds the game down.
                gen["moves"] = MOVEMENT_PER_TURN if gen["faction"] == self.player else AI_MOVEMENT
        for faction in self.ai_factions():
            self.run_ai(faction)
        self.turn += 1
        self._check_victory()

    def _check_victory(self):
        if self.finished:
            return
        counts = {}
        for city in self.cities.values():
            if city["king"] and not city["battlefield"]:
                counts[city["king"]] = counts.get(city["king"], 0) + 1
        contested = sum(counts.values())
        owned = counts.get(self.player, 0)
        if contested <= 0:
            return
        leader = max(counts.values())
        if owned >= contested:
            # The realm is unified.
            self.finished = True
            self.victory = True
        elif self.turn >= 20 and owned >= 3 and owned >= contested * 0.8 and owned == leader:
            # Hegemony: nobody comes close any more.
            self.finished = True
            self.victory = True


def main():
    data = load()
    factions = [f for f in data["factions"] if f["name"]]
    player = sys.argv[1] if len(sys.argv) > 1 else factions[0]["name"]
    turns = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    random.seed(7)

    engine = Engine(data, player)
    print(f"player={player} cities={len(engine.cities)} generals={len(engine.generals)}")
    print("player generals:", [(g["name"], g["city"], g["str"]) for g in engine.player_generals()])

    for turn in range(turns):
        # Greedy player: every general walks towards the closest foreign city.
        for gen in engine.player_generals():
            if gen["moves"] <= 0:
                continue
            options = []
            for name, city in engine.cities.items():
                if city["king"] == player or name == gen["city"]:
                    continue
                route = engine.graph.route(gen["city"], name)
                if route and len(route) - 1 <= gen["moves"]:
                    options.append((len(route), name))
            if not options:
                continue
            options.sort()
            engine.move(gen["seq"], options[0][1])
        engine.end_turn()
        if turn % 10 == 0 or engine.finished:
            owned = sum(1 for c in engine.cities.values() if c["king"] == player)
            print(f"  turn {engine.turn - 1:3d}: owned={owned:3d} "
                  f"won={engine.battles_won:4d} lost={engine.battles_lost:4d} "
                  f"alive={len(engine.alive()):3d} victory={engine.victory}")
        if engine.finished:
            break

    owned = sum(1 for c in engine.cities.values() if c["king"] == player)
    alive = len(engine.alive())
    print(f"after {engine.turn - 1} turns: owned={owned} alive={alive} "
          f"taken={engine.cities_taken} won={engine.battles_won} lost={engine.battles_lost} "
          f"victory={engine.victory}")
    distribution = {}
    for city in engine.cities.values():
        distribution[city["king"] or "(none)"] = distribution.get(city["king"] or "(none)", 0) + 1
    print("ownership:", dict(sorted(distribution.items(), key=lambda kv: -kv[1])))


if __name__ == "__main__":
    main()
