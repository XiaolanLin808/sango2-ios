import UIKit

/// Bundle resource lookup.
///
/// The decoded assets live in a *folder reference* (`assets/`) inside the app
/// bundle, so the original directory layout survives the copy.  `Bundle`'s
/// convenience lookup can be picky about sub-paths, so fall back to a plain
/// path walk under `Bundle.main.resourceURL`.
enum Resource {
    static func url(_ path: String) -> URL? {
        if let direct = Bundle.main.url(forResource: path, withExtension: nil) {
            return direct
        }
        guard let base = Bundle.main.resourceURL else { return nil }
        var current = base
        for component in path.split(separator: "/") {
            current = current.appendingPathComponent(String(component))
        }
        return FileManager.default.fileExists(atPath: current.path) ? current : nil
    }

    static func data(_ path: String) -> Data? {
        guard let url = url(path) else { return nil }
        return try? Data(contentsOf: url)
    }

    /// Decoded image cache.
    ///
    /// The map screen asks for ~150 portraits on every state change; without
    /// a cache that is 150 disk reads and PNG decodes per tap.  Only ever
    /// touched from the main thread.
    private static var imageCache: [String: UIImage] = [:]

    static func image(_ path: String) -> UIImage? {
        if let cached = imageCache[path] { return cached }
        guard let data = data(path) else { return nil }
        guard let image = UIImage(data: data) else { return nil }
        imageCache[path] = image
        return image
    }
}

extension UIColor {
    /// `#rrggbb` / `#rrggbbaa` → UIColor.
    convenience init?(hex: String) {
        var text = hex.trimmingCharacters(in: .whitespacesAndNewlines)
        if text.hasPrefix("#") { text.removeFirst() }
        guard text.count == 6 || text.count == 8, let value = UInt64(text, radix: 16) else {
            return nil
        }
        let hasAlpha = text.count == 8
        let r = CGFloat((value >> (hasAlpha ? 24 : 16)) & 0xFF) / 255
        let g = CGFloat((value >> (hasAlpha ? 16 : 8)) & 0xFF) / 255
        let b = CGFloat((value >> (hasAlpha ? 8 : 0)) & 0xFF) / 255
        let a = hasAlpha ? CGFloat(value & 0xFF) / 255 : 1
        self.init(red: r, green: g, blue: b, alpha: a)
    }
}
