import Foundation

/// The road network of the strategic map.
///
/// `Times1.ini` stores 115 `[PATHnnn]` sections, each with `Start`, `End`,
/// `Length` and a `Point` polyline in map pixels.  The graph is undirected:
/// a road can be travelled both ways.
final class RoadGraph {

    struct Edge {
        let other: String
        let points: [[Int]]
        let length: Int
    }

    private var adjacency: [String: [Edge]] = [:]

    init(roads: [Road]) {
        for road in roads {
            let points = road.points
            adjacency[road.from, default: []].append(
                Edge(other: road.to, points: points, length: road.length))
            adjacency[road.to, default: []].append(
                Edge(other: road.from, points: Array(points.reversed()), length: road.length))
        }
    }

    func edges(from city: String) -> [Edge] {
        return adjacency[city] ?? []
    }

    /// Shortest route between two cities: fewest road hops first, then the
    /// shortest total distance.  Returns the city names including both ends.
    func route(from start: String, to end: String) -> [String]? {
        if start == end { return [start] }
        guard adjacency[start] != nil else { return nil }

        var queue: [[String]] = [[start]]
        var seen: Set<String> = [start]

        while !queue.isEmpty {
            let path = queue.removeFirst()
            guard let tail = path.last else { continue }
            for edge in edges(from: tail) {
                if seen.contains(edge.other) { continue }
                let next = path + [edge.other]
                if edge.other == end { return next }
                seen.insert(edge.other)
                queue.append(next)
            }
        }
        return nil
    }

    /// Cities reachable within `hops` road segments.
    func reachable(from start: String, hops: Int) -> Set<String> {
        var result: Set<String> = []
        var frontier: Set<String> = [start]
        for _ in 0..<hops {
            var next: Set<String> = []
            for city in frontier {
                for edge in edges(from: city) where !result.contains(edge.other) {
                    next.insert(edge.other)
                }
            }
            result.formUnion(next)
            frontier = next
        }
        result.remove(start)
        return result
    }

    /// Total pixel length of a route.
    func length(of path: [String]) -> Int {
        var total = 0
        guard path.count > 1 else { return 0 }
        for index in 0..<(path.count - 1) {
            let a = path[index]
            let b = path[index + 1]
            for edge in edges(from: a) where edge.other == b {
                total += edge.length
                break
            }
        }
        return total
    }
}
