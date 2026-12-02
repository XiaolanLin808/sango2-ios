import UIKit

/// One entry of `assets.json`, produced by `tools/convert_assets.py` from the
/// original `SANGO2.PAK` container.
struct AssetEntry: Codable {
    let name: String
    let file: String
    let kind: String
    let width: Int?
    let height: Int?
    let x_anchor: Int?
    let y_anchor: Int?
    let rows: Int?
    let sample_rate: Int?
}

struct AssetManifest: Codable {
    let game: String
    let source: String
    let asset_count: Int
    let assets: [AssetEntry]

    static let shared: AssetManifest = {
        guard let url = Bundle.main.url(forResource: "assets", withExtension: "json"),
              let data = try? Data(contentsOf: url),
              let manifest = try? JSONDecoder().decode(AssetManifest.self, from: data)
        else {
            return AssetManifest(game: "三國群英傳 2", source: "missing manifest", asset_count: 0, assets: [])
        }
        return manifest
    }()

    var sprites: [AssetEntry] { assets.filter { $0.kind == "sprite" } }
    var textures: [AssetEntry] { assets.filter { $0.kind == "texture" } }
    var audio: [AssetEntry] { assets.filter { $0.kind == "audio" } }

    func image(named entry: AssetEntry) -> UIImage? {
        guard let url = Bundle.main.url(forResource: entry.file, withExtension: nil),
              let data = try? Data(contentsOf: url)
        else { return nil }
        return UIImage(data: data)
    }
}
