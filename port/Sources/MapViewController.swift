import UIKit

/// Strategic map view.
///
/// `Shape/Map/ChinaMap.SHP` in the original `SANGO2.PAK` is a 1280x960 TLHS
/// sprite sheet (terrain, rivers, roads and province borders).  The converter
/// turns it into `assets/Shape/Map/ChinaMap.png`; this controller renders it
/// with pan/zoom exactly like the original top-down map screen.
final class MapViewController: UIViewController, UIScrollViewDelegate {
    private let scrollView = UIScrollView()
    private let imageView = UIImageView()
    private let caption = UILabel()
    private let manifest = AssetManifest.shared

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "三國群英傳 2 — 地圖"
        view.backgroundColor = UIColor(red: 0.05, green: 0.05, blue: 0.08, alpha: 1)

        scrollView.delegate = self
        scrollView.minimumZoomScale = 0.25
        scrollView.maximumZoomScale = 6
        scrollView.showsHorizontalScrollIndicator = true
        scrollView.showsVerticalScrollIndicator = true
        scrollView.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(scrollView)

        imageView.contentMode = .scaleAspectFit
        imageView.translatesAutoresizingMaskIntoConstraints = false
        scrollView.addSubview(imageView)

        caption.numberOfLines = 0
        caption.textAlignment = .center
        caption.font = .systemFont(ofSize: 12)
        caption.textColor = .lightGray
        caption.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(caption)

        NSLayoutConstraint.activate([
            caption.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 8),
            caption.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -8),
            caption.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor, constant: -4),

            scrollView.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            scrollView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            scrollView.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            scrollView.bottomAnchor.constraint(equalTo: caption.topAnchor, constant: -4),
        ])

        loadMap()
    }

    private func loadMap() {
        let candidates = manifest.assets.filter {
            $0.name.lowercased().contains("shape/map/chinamap")
        }
        guard let entry = candidates.first, let image = manifest.image(named: entry) else {
            caption.text = "地圖資源尚未打包 (assets/Shape/Map/ChinaMap.png)"
            return
        }
        imageView.image = image
        imageView.widthAnchor.constraint(equalToConstant: image.size.width).isActive = true
        imageView.heightAnchor.constraint(equalTo: Constant(image.size.height)).isActive = true

        let scale = min(view.bounds.width / image.size.width, 1.0)
        scrollView.minimumZoomScale = scale * 0.5
        scrollView.maximumZoomScale = 6
        scrollView.zoomScale = scale
        scrollView.contentOffset = .zero

        caption.text = "ChinaMap.SHP 1280×960 — 由 SANGO2.PAK 解碼 (TLHS sprite)\n"
            + "資產: \(manifest.asset_count) 個 (精靈 \(manifest.sprites.count) / 貼圖 \(manifest.textures.count) / 音效 \(manifest.audio.count))"
    }

    func viewForZooming(in scrollView: UIScrollView) -> UIView? {
        imageView
    }
}
