import UIKit

/// Short report of what was reverse engineered and how the port is assembled.
final class InfoViewController: UIViewController {
    override func viewDidLoad() {
        super.viewDidLoad()
        title = "移植說明"
        view.backgroundColor = UIColor(red: 0.05, green: 0.05, blue: 0.08, alpha: 1)

        let manifest = AssetManifest.shared
        let text = """
        三國群英傳 2 — iOS 移植 (垂直切片)

        來源
        • Internet Archive item `sango2chs` (SANGO2.mdf, 596,801,184 bytes)
        • 主程式 SANGO2.EXE (PE32/x86) 與資料包 SANGO2.PAK (117,393,713 bytes)

        逆向工程 (REA + Ghidra 12.2)
        • SANGO2.PAK: 檔頭 "PAKSZ+"，結尾為 64-byte 索引 (size, offset, path)
          共 11,083 個成員，全部未壓縮。
        • .SHP: 檔頭 "TLHS"，每列 = [x, count, RGB555 pixels]，0xFFFF 結尾；
          寬度在 +0x14，列數在 +0x18。
        • .SO: "Smart Script" 規則腳本 (System.SO / Magic.SO)。
        • 圖片以 15-bit RGB555 儲存，0x7FFF 為透明色。

        本 App
        • 資產由 tools/convert_assets.py 轉為 PNG / WAV，並附 assets.json。
        • 已打包資產：\(manifest.asset_count) 個 (精靈 \(manifest.sprites.count)、貼圖 \(manifest.textures.count)、音效 \(manifest.audio.count))。
        • 地圖與武將貼圖皆由原 PAK 直接解碼，非重製素材。

        著作權
        原遊戲 © 1999 宇峻奧汀 (Odin Soft) / 宇峻奧汀科技。
        本移植僅供個人研究，發行前需取得權利方授權。
        """

        let label = UILabel()
        label.numberOfLines = 0
        label.font = .systemFont(ofSize: 13)
        label.textColor = .white
        label.text = text
        label.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(label)
        NSLayoutConstraint.activate([
            label.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor, constant: 12),
            label.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 14),
            label.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -14),
        ])
    }
}
