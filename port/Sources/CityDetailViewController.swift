import UIKit

/// Detail sheet for a single city: ownership, economy and the generals
/// stationed there (all read straight out of the recovered INI data).
final class CityDetailViewController: UIViewController {

    private let city: City
    private let data: GameData
    private let scrollView = UIScrollView()
    private let stack = UIStackView()

    init(city: City, data: GameData) {
        self.city = city
        self.data = data
        super.init(nibName: nil, bundle: nil)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = UIColor(red: 0.07, green: 0.07, blue: 0.10, alpha: 1)

        scrollView.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(scrollView)
        NSLayoutConstraint.activate([
            scrollView.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            scrollView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            scrollView.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            scrollView.bottomAnchor.constraint(equalTo: view.bottomAnchor),
        ])

        stack.axis = .vertical
        stack.spacing = 12
        stack.alignment = .fill
        stack.translatesAutoresizingMaskIntoConstraints = false
        scrollView.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.topAnchor.constraint(equalTo: scrollView.contentLayoutGuide.topAnchor, constant: 16),
            stack.bottomAnchor.constraint(equalTo: scrollView.contentLayoutGuide.bottomAnchor, constant: -24),
            stack.leadingAnchor.constraint(equalTo: scrollView.contentLayoutGuide.leadingAnchor, constant: 18),
            stack.trailingAnchor.constraint(equalTo: scrollView.contentLayoutGuide.trailingAnchor, constant: -18),
            stack.widthAnchor.constraint(equalTo: scrollView.frameLayoutGuide.widthAnchor, constant: -36),
        ])

        buildContent()
    }

    private func buildContent() {
        // Title -------------------------------------------------------------
        let title = UILabel()
        title.text = city.name
        title.font = .systemFont(ofSize: 30, weight: .bold)
        title.textColor = .white
        title.textAlignment = .center
        stack.addArrangedSubview(title)

        if let faction = data.factionByName[city.king] {
            let owner = UILabel()
            owner.text = "君主：\(faction.name)"
            owner.font = .systemFont(ofSize: 15, weight: .semibold)
            owner.textColor = UIColor(hex: faction.color) ?? .white
            owner.textAlignment = .center
            stack.addArrangedSubview(owner)
        } else {
            let owner = UILabel()
            owner.text = city.king.isEmpty ? "無主之地" : "君主：\(city.king)"
            owner.font = .systemFont(ofSize: 15)
            owner.textColor = .lightGray
            owner.textAlignment = .center
            stack.addArrangedSubview(owner)
        }

        // Current owner (live state) ---------------------------------------
        if let live = GameEngine.shared.cityState(city.name) {
            let owner = UILabel()
            if live.isBattlefield {
                owner.text = "戰場要地"
                owner.textColor = .systemOrange
            } else if live.king.isEmpty {
                owner.text = "無主之地"
                owner.textColor = .lightGray
            } else {
                owner.text = "現時君主：\(live.king)"
                owner.textColor = GameEngine.shared.color(for: live.king) ?? .white
            }
            owner.font = .systemFont(ofSize: 14, weight: .medium)
            owner.textAlignment = .center
            stack.addArrangedSubview(owner)
        }

        // Statistics --------------------------------------------------------
        let stats = UIStackView()
        stats.axis = .horizontal
        stats.distribution = .fillEqually
        stats.spacing = 8
        stats.addArrangedSubview(statBox(title: "人口", value: city.population.formatted()))
        stats.addArrangedSubview(statBox(title: "防禦", value: "\(city.defense)"))
        stats.addArrangedSubview(statBox(title: "金錢", value: "\(city.money)"))
        stack.addArrangedSubview(stats)

        let details = UILabel()
        details.numberOfLines = 0
        details.font = .systemFont(ofSize: 13)
        details.textColor = .lightGray
        details.text = """
        坐標 (\(city.x), \(city.y))　檔號 \(city.id)
        武将 \(city.major.isEmpty ? "—" : city.major)　軍師 \(city.wise.isEmpty ? "—" : city.wise)
        """
        stack.addArrangedSubview(details)

        // Generals ----------------------------------------------------------
        let stationed = data.generals(in: city)
        let arriving = data.generalsArrivingIn(city: city)
        stack.addArrangedSubview(sectionTitle("在此將領 (\(stationed.count))"))
        if stationed.isEmpty && arriving.isEmpty {
            stack.addArrangedSubview(hint("此城暫無將領駐紮。"))
        }
        for general in stationed {
            stack.addArrangedSubview(generalRow(general, subtitle: "駐紮於 \(city.name)"))
        }
        if !arriving.isEmpty {
            stack.addArrangedSubview(sectionTitle("開局前進駐 (\(arriving.count))"))
            for general in arriving {
                stack.addArrangedSubview(generalRow(general, subtitle: "開局進駐 \(city.name)"))
            }
        }

        // Roads -------------------------------------------------------------
        let links = data.roads.filter { $0.from == city.name || $0.to == city.name }
        stack.addArrangedSubview(sectionTitle("道路 (\(links.count))"))
        for link in links {
            let other = link.from == city.name ? link.to : link.from
            let row = UILabel()
            row.font = .systemFont(ofSize: 13)
            row.textColor = .white
            row.text = "→ \(other)　距離 \(link.length)"
            stack.addArrangedSubview(row)
        }

        // Orders ------------------------------------------------------------
        buildOrders()
    }

    /// Tap-to-move controls: the selected general can be sent here, and every
    /// general of the player can be ordered to march to this city.
    private func buildOrders() {
        let engine = GameEngine.shared
        guard engine.hasGame else { return }

        stack.addArrangedSubview(sectionTitle("指令"))

        if let selected = engine.selectedGeneral {
            let button = UIButton(type: .system)
            button.setTitle("派 \(selected.name) 前往 \(city.name)", for: .normal)
            button.titleLabel?.font = .systemFont(ofSize: 16, weight: .semibold)
            button.setTitleColor(.white, for: .normal)
            button.backgroundColor = UIColor(red: 0.16, green: 0.45, blue: 0.25, alpha: 1)
            button.layer.cornerRadius = 8
            button.addAction(UIAction { [weak self] _ in
                self?.send(selected, to: self?.city.name ?? "")
            }, for: .touchUpInside)
            stack.addArrangedSubview(button)
        }

        let mine = engine.playerGenerals()
        if mine.isEmpty {
            stack.addArrangedSubview(hint("你目前沒有可調度的將領。"))
            return
        }
        for general in mine {
            let row = UIView()
            row.backgroundColor = UIColor.white.withAlphaComponent(0.05)
            row.layer.cornerRadius = 8

            let name = UILabel()
            name.text = general.name
            name.font = .systemFont(ofSize: 15, weight: .semibold)
            name.textColor = .white

            let info = UILabel()
            info.text = "位於 \(general.city)　移動力 \(general.moves)"
            info.font = .systemFont(ofSize: 12)
            info.textColor = .lightGray

            let textStack = UIStackView(arrangedSubviews: [name, info])
            textStack.axis = .vertical
            textStack.spacing = 2
            textStack.translatesAutoresizingMaskIntoConstraints = false

            let button = UIButton(type: .system)
            button.setTitle("派往此城", for: .normal)
            button.titleLabel?.font = .systemFont(ofSize: 14, weight: .semibold)
            button.setTitleColor(.white, for: .normal)
            button.backgroundColor = UIColor(white: 0.28, alpha: 1)
            button.layer.cornerRadius = 6
            button.addAction(UIAction { [weak self] _ in
                self?.send(general, to: self?.city.name ?? "")
            }, for: .touchUpInside)
            button.translatesAutoresizingMaskIntoConstraints = false

            row.addSubview(textStack)
            row.addSubview(button)
            NSLayoutConstraint.activate([
                textStack.leadingAnchor.constraint(equalTo: row.leadingAnchor, constant: 10),
                textStack.topAnchor.constraint(equalTo: row.topAnchor, constant: 8),
                textStack.bottomAnchor.constraint(equalTo: row.bottomAnchor, constant: -8),
                textStack.trailingAnchor.constraint(equalTo: button.leadingAnchor, constant: -8),

                button.trailingAnchor.constraint(equalTo: row.trailingAnchor, constant: -8),
                button.centerYAnchor.constraint(equalTo: row.centerYAnchor),
                button.widthAnchor.constraint(equalToConstant: 88),
                button.heightAnchor.constraint(equalToConstant: 30),
            ])
            stack.addArrangedSubview(row)
        }
    }

    private func send(_ general: GeneralState, to destination: String) {
        let outcome = GameEngine.shared.move(generalSeq: general.seq, to: destination)
        switch outcome {
        case .moved:
            dismiss(animated: true)
        case .captured(let city, _):
            let alert = UIAlertController(title: "攻下 \(city)", message: "守軍潰散。",
                                          preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "好", style: .default) { [weak self] _ in
                self?.dismiss(animated: true)
            })
            present(alert, animated: true)
        case .repelled(let city, _):
            let alert = UIAlertController(title: "攻擊失敗", message: "\(city) 守軍太強。",
                                          preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "好", style: .default))
            present(alert, animated: true)
        case .rejected(let reason):
            let alert = UIAlertController(title: "無法移動", message: reason, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "好", style: .default))
            present(alert, animated: true)
        }
    }

    private func statBox(title: String, value: String) -> UIView {
        let container = UIView()
        container.backgroundColor = UIColor.white.withAlphaComponent(0.07)
        container.layer.cornerRadius = 8

        let valueLabel = UILabel()
        valueLabel.text = value
        valueLabel.font = .systemFont(ofSize: 17, weight: .semibold)
        valueLabel.textColor = .white
        valueLabel.textAlignment = .center

        let titleLabel = UILabel()
        titleLabel.text = title
        titleLabel.font = .systemFont(ofSize: 11)
        titleLabel.textColor = .lightGray
        titleLabel.textAlignment = .center

        let inner = UIStackView(arrangedSubviews: [valueLabel, titleLabel])
        inner.axis = .vertical
        inner.spacing = 2
        inner.translatesAutoresizingMaskIntoConstraints = false
        container.addSubview(inner)
        NSLayoutConstraint.activate([
            inner.centerXAnchor.constraint(equalTo: container.centerXAnchor),
            inner.centerYAnchor.constraint(equalTo: container.centerYAnchor),
            inner.topAnchor.constraint(greaterThanOrEqualTo: container.topAnchor, constant: 8),
            inner.bottomAnchor.constraint(lessThanOrEqualTo: container.bottomAnchor, constant: -8),
        ])
        return container
    }

    private func sectionTitle(_ text: String) -> UILabel {
        let label = UILabel()
        label.text = text
        label.font = .systemFont(ofSize: 16, weight: .bold)
        label.textColor = .yellow
        return label
    }

    private func hint(_ text: String) -> UILabel {
        let label = UILabel()
        label.text = text
        label.font = .systemFont(ofSize: 13)
        label.textColor = .lightGray
        return label
    }

    private func generalRow(_ general: General, subtitle: String) -> UIView {
        let row = UIView()
        row.backgroundColor = UIColor.white.withAlphaComponent(0.05)
        row.layer.cornerRadius = 8

        let portrait = UIImageView(image: Resource.image(general.portraitPath))
        portrait.contentMode = .scaleAspectFit
        portrait.translatesAutoresizingMaskIntoConstraints = false

        let name = UILabel()
        name.text = general.name
        name.font = .systemFont(ofSize: 15, weight: .semibold)
        name.textColor = .white

        let stats = UILabel()
        stats.text = "武 \(general.str)　智 \(general.int)　體 \(general.hp)　忠 \(general.loyal)　\(subtitle)"
        stats.font = .systemFont(ofSize: 12)
        stats.textColor = .lightGray

        let textStack = UIStackView(arrangedSubviews: [name, stats])
        textStack.axis = .vertical
        textStack.spacing = 2
        textStack.translatesAutoresizingMaskIntoConstraints = false

        row.addSubview(portrait)
        row.addSubview(textStack)
        NSLayoutConstraint.activate([
            portrait.leadingAnchor.constraint(equalTo: row.leadingAnchor, constant: 8),
            portrait.topAnchor.constraint(equalTo: row.topAnchor, constant: 6),
            portrait.bottomAnchor.constraint(equalTo: row.bottomAnchor, constant: -6),
            portrait.widthAnchor.constraint(equalToConstant: 44),
            portrait.heightAnchor.constraint(equalToConstant: 44),

            textStack.leadingAnchor.constraint(equalTo: portrait.trailingAnchor, constant: 10),
            textStack.trailingAnchor.constraint(equalTo: row.trailingAnchor, constant: -10),
            textStack.topAnchor.constraint(equalTo: row.topAnchor, constant: 8),
            textStack.bottomAnchor.constraint(equalTo: row.bottomAnchor, constant: -8),
        ])
        return row
    }
}
