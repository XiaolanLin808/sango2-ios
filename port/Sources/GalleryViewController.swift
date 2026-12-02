import UIKit

/// Grid of the decoded sprite sheets (troops, portraits, effects).
final class GalleryViewController: UIViewController, UICollectionViewDataSource, UICollectionViewDelegate {
    private var entries: [AssetEntry] = []
    private lazy var collectionView: UICollectionView = {
        let layout = UICollectionViewFlowLayout()
        layout.itemSize = CGSize(width: 96, height: 96)
        layout.minimumInteritemSpacing = 4
        layout.minimumLineSpacing = 4
        let view = UICollectionView(frame: .zero, collectionViewLayout: layout)
        view.backgroundColor = UIColor(red: 0.05, green: 0.05, blue: 0.08, alpha: 1)
        view.dataSource = self
        view.delegate = self
        view.register(UICollectionViewCell.self, forCellWithReuseIdentifier: "cell")
        view.translatesAutoresizingMaskIntoConstraints = false
        return view
    }()

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "武將 / 特效"
        view.addSubview(collectionView)
        NSLayoutConstraint.activate([
            collectionView.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            collectionView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            collectionView.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            collectionView.bottomAnchor.constraint(equalTo: view.bottomAnchor),
        ])

        // Prefer the battle-sprite folders, then fill up with the rest.
        let all = AssetManifest.shared.sprites
        let preferred = all.filter { $0.name.contains("Shape/force") || $0.name.contains("Shape/Major") }
        entries = Array((preferred.isEmpty ? all : preferred).prefix(600))
    }

    func collectionView(_ collectionView: UICollectionView, numberOfItemsInSection section: Int) -> Int {
        entries.count
    }

    func collectionView(
        _ collectionView: UICollectionView,
        cellForItemAt indexPath: IndexPath
    ) -> UICollectionViewCell {
        let cell = collectionView.dequeueReusableCell(withReuseIdentifier: "cell", for: indexPath)
        cell.backgroundColor = UIColor(white: 0.12, alpha: 1)
        let imageView = cell.contentView.subviews.compactMap { $0 as? UIImageView }.first
            ?? {
                let iv = UIImageView()
                iv.contentMode = .scaleAspectFit
                cell.contentView.addSubview(iv)
                return iv
            }()
        imageView.frame = cell.contentView.bounds
        imageView.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        imageView.image = AssetManifest.shared.image(named: entries[indexPath.item])
        return cell
    }

    func collectionView(_ collectionView: UICollectionView, didSelectItemAt indexPath: IndexPath) {
        let entry = entries[indexPath.item]
        let detail = SpriteDetailViewController(entry: entry)
        navigationController?.pushViewController(detail, animated: true)
    }
}

/// Full-screen preview of one decoded sprite.
final class SpriteDetailViewController: UIViewController {
    private let entry: AssetEntry
    private let imageView = UIImageView()

    init(entry: AssetEntry) {
        self.entry = entry
        super.init(nibName: nil, bundle: nil)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    override func viewDidLoad() {
        super.viewDidLoad()
        title = entry.name
        view.backgroundColor = .black
        imageView.contentMode = .scaleAspectFit
        imageView.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(imageView)
        NSLayoutConstraint.activate([
            imageView.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor, constant: 8),
            imageView.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 8),
            imageView.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -8),
            imageView.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor, constant: -40),
        ])
        imageView.image = AssetManifest.shared.image(named: entry)

        let info = UILabel()
        info.numberOfLines = 0
        info.font = .systemFont(ofSize: 12)
        info.textColor = .lightGray
        info.textAlignment = .center
        info.text = "\(entry.width ?? 0)×\(entry.height ?? 0)  錨點 (\(entry.x_anchor ?? 0), \(entry.y_anchor ?? 0))"
        info.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(info)
        NSLayoutConstraint.activate([
            info.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 8),
            info.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -8),
            info.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor, constant: -8),
        ])
    }
}
