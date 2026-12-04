import CoreGraphics
import Foundation
import UIKit

/// Decoder for the game's `.SHP` sprite containers (magic `TLHS`).
///
/// Layout (recovered with REA/Ghidra from SANGO2.EXE):
///
///   header
///     +0x00 char[4] "TLHS"
///     +0x04 u32 0
///     +0x08 u32 2                (kind)
///     +0x0c u32 0
///     +0x10 u32 build/unknown
///     +0x14 u32 width in pixels
///     +0x18 u32 row count
///     +0x1c u32 y anchor
///     +0x20 u32 x anchor
///     +0x24 u32[row count] block offsets (relative to the start of the file)
///
///   block (one sprite row)
///     repeated segment: [u16 x][u16 count][count x u16 RGB565 colour]
///     terminated by 0xFFFF
///
/// The pixel words are RGB565; 0x7FFF is the transparent colour.
enum Shp {

    static let transparent: UInt16 = 0x7FFF

    /// A decoded sprite.
    struct Sprite {
        let width: Int
        let height: Int
        /// RGBA8 pixels, row major.
        let pixels: [UInt8]
        let xAnchor: Int
        let yAnchor: Int
    }

    /// Decode a TLHS container.
    static func decode(_ data: Data) -> Sprite? {
        let bytes = [UInt8](data)
        guard bytes.count > 0x28 else { return nil }
        guard bytes[0] == 0x54, bytes[1] == 0x4C, bytes[2] == 0x48, bytes[3] == 0x53 else {
            return nil  // not a TLHS file
        }

        func u32(_ offset: Int) -> Int {
            guard offset + 4 <= bytes.count else { return 0 }
            return Int(bytes[offset]) | (Int(bytes[offset + 1]) << 8)
                | (Int(bytes[offset + 2]) << 16) | (Int(bytes[offset + 3]) << 24)
        }
        func u16(_ offset: Int) -> Int {
            guard offset + 2 <= bytes.count else { return 0 }
            return Int(bytes[offset]) | (Int(bytes[offset + 1]) << 8)
        }

        let widthField = u32(0x14)
        let rowCount = u32(0x18)
        let yAnchor = u32(0x1C)
        let xAnchor = u32(0x20)
        guard rowCount > 0, rowCount < 4096 else { return nil }

        var offsets: [Int] = []
        offsets.reserveCapacity(rowCount)
        for row in 0..<rowCount {
            let value = u32(0x24 + row * 4)
            guard value > 0, value < bytes.count else { return nil }
            offsets.append(value)
        }

        // First pass: find the real width (the header field is a hint).
        var maxX = widthField
        var segments: [(x: Int, count: Int, start: Int)] = []
        for rowOffset in offsets {
            var pos = rowOffset
            while pos + 4 <= bytes.count {
                let x = u16(pos)
                let count = u16(pos + 2)
                if x == 0xFFFF { break }
                if count == 0 {
                    pos += 4
                    continue
                }
                guard pos + 4 + count * 2 <= bytes.count else { break }
                segments.append((x: x, count: count, start: pos + 4))
                if x + count > maxX { maxX = x + count }
                pos += 4 + count * 2
            }
        }

        let width = max(maxX, 1)
        let height = max(rowCount, 1)
        var pixels = [UInt8](repeating: 0, count: width * height * 4)

        for rowOffset in offsets {
            var pos = rowOffset
            var row = 0
            while pos + 4 <= bytes.count {
                let x = u16(pos)
                let count = u16(pos + 2)
                if x == 0xFFFF { break }
                if count == 0 {
                    pos += 4
                    continue
                }
                guard pos + 4 + count * 2 <= bytes.count else { break }
                let base = pos + 4
                for i in 0..<count {
                    let value = UInt16(u16(base + i * 2))
                    if value == Shp.transparent { continue }
                    let px = x + i
                    guard px >= 0, px < width, row < height else { continue }
                    let index = (row * width + px) * 4
                    let r = UInt8((value >> 11) & 0x1F)
                    let g = UInt8((value >> 6) & 0x1F)
                    let b = UInt8((value >> 1) & 0x1F)
                    pixels[index] = r * 255 / 31
                    pixels[index + 1] = g * 255 / 31
                    pixels[index + 2] = b * 255 / 31
                    pixels[index + 3] = 255
                }
                pos += 4 + count * 2
                row += 1
            }
        }

        return Sprite(width: width, height: height, pixels: pixels,
                      xAnchor: xAnchor, yAnchor: yAnchor)
    }

    /// Decode straight into a `CGImage`.
    static func image(_ data: Data) -> CGImage? {
        guard let sprite = decode(data) else { return nil }
        let colorSpace = CGColorSpaceCreateDeviceRGB()
        guard let provider = CGDataProvider(data: Data(sprite.pixels) as CFData) else { return nil }
        guard let image = CGImage(width: sprite.width, height: sprite.height,
                                 bitsPerComponent: 8, bitsPerPixel: 32,
                                 bytesPerRow: sprite.width * 4,
                                 space: colorSpace,
                                 bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.premultipliedLast.rawValue),
                                 provider: provider, decode: nil,
                                 shouldInterpolate: false, intent: .defaultIntent) else {
            return nil
        }
        return image
    }
}

/// Cache for decoded sprites.
///
/// The map screen asks for dozens of portraits on every state change and the
/// battle screen asks for several hundred animation frames; decoding the
/// TLHS containers again and again would stutter badly.
final class SpriteCache {

    static let shared = SpriteCache()

    private var images: [String: UIImage] = [:]
    private let lock = NSLock()

    private init() {}

    /// Load a sprite out of the PAK, e.g. `Shape\Map\ChinaMap.SHP`.
    func image(_ path: String) -> UIImage? {
        let key = Pak.normalise(path)
        lock.lock()
        let cached = images[key]
        lock.unlock()
        if let cached = cached { return cached }

        guard let pak = Pak.shared, let data = pak.data(for: path),
              let image = Shp.image(data) else { return nil }
        let result = UIImage(cgImage: image)
        lock.lock()
        images[key] = result
        lock.unlock()
        return result
    }

    /// Load a sprite out of the PAK and scale it to `size` (used for the map).
    func image(_ path: String, scaledTo size: CGSize) -> UIImage? {
        guard let image = image(path) else { return nil }
        let format = UIGraphicsImageRendererFormat.default()
        format.scale = 1
        let renderer = UIGraphicsImageRenderer(size: size, format: format)
        return renderer.image { _ in
            image.draw(in: CGRect(origin: .zero, size: size))
        }
    }

    func clear() {
        lock.lock()
        images.removeAll()
        lock.unlock()
    }
}
