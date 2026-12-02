import UIKit

/// Table cell that shows the decoded portrait of a general.
final class GeneralCell: UITableViewCell {
    private let portrait = UIImageView()

    override init(style: UITableViewCell.CellStyle, reuseIdentifier: String?) {
        super.init(style: .subtitle, reuseIdentifier: reuseIdentifier)
        portrait.contentMode = .scaleAspectFit
        portrait.translatesAutoresizingMaskIntoConstraints = false
        contentView.addSubview(portrait)
        NSLayoutConstraint.activate([
            portrait.leadingAnchor.constraint(equalTo: contentView.leadingAnchor, constant: 10),
            portrait.centerYAnchor.constraint(equalTo: contentView.centerYAnchor),
            portrait.widthAnchor.constraint(equalToConstant: 48),
            portrait.heightAnchor.constraint(equalToConstant: 48),
        ])
        textLabel?.font = .systemFont(ofSize: 16, weight: .medium)
        textLabel?.textColor = .white
        detailTextLabel?.font = .systemFont(ofSize: 12)
        detailTextLabel?.textColor = .lightGray
        accessoryType = .disclosureIndicator
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    func configure(with general: General) {
        backgroundColor = UIColor.white.withAlphaComponent(0.04)
        textLabel?.text = general.name
        let live = GameEngine.shared.general(seq: general.seq)
        let place = live?.city ?? general.city
        let empty = place.isEmpty ? "未仕" : place
        let detail = "武 \(general.str)　智 \(general.int)　\(empty)"
        detailTextLabel?.text = detail
        portrait.image = Resource.image(general.portraitPath)
    }
}

/// Roster of the scenario's generals, with the original portraits decoded
/// from `Shape/FACE/FACE###.SHP`.
final class GeneralsViewController: UIViewController, UITableViewDataSource, UITableViewDelegate, UISearchResultsUpdating {

    private let searchController = UISearchController(searchResultsController: nil)
    private let tableView = UITableView(frame: .zero, style: .plain)
    private let statusLabel = UILabel()

    private var data = GameData.shared
    private var all: [General] = []
    private var shown: [General] = []

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "武將"
        view.backgroundColor = UIColor(red: 0.05, green: 0.05, blue: 0.08, alpha: 1)

        searchController.searchResultsUpdater = self
        searchController.obscuresBackgroundDuringPresentation = false
        searchController.searchBar.placeholder = "搜尋將領 / 城市"
        navigationItem.searchController = searchController
        navigationItem.hidesSearchBarWhenScrolling = false
        definesPresentationContext = true

        tableView.dataSource = self
        tableView.delegate = self
        tableView.backgroundColor = UIColor(red: 0.05, green: 0.05, blue: 0.08, alpha: 1)
        tableView.rowHeight = 64
        tableView.register(GeneralCell.self, forCellReuseIdentifier: "general")
        tableView.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(tableView)

        statusLabel.font = .systemFont(ofSize: 12)
        statusLabel.textColor = .lightGray
        statusLabel.textAlignment = .center
        statusLabel.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(statusLabel)

        NSLayoutConstraint.activate([
            statusLabel.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor, constant: 4),
            statusLabel.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            statusLabel.trailingAnchor.constraint(equalTo: view.trailingAnchor),

            tableView.topAnchor.constraint(equalTo: statusLabel.bottomAnchor, constant: 4),
            tableView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            tableView.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            tableView.bottomAnchor.constraint(equalTo: view.bottomAnchor),
        ])

        all = data?.generals ?? []
        shown = all
        statusLabel.text = "共 \(all.count) 名將領（資料來源：Times1.ini）"
    }

    func updateSearchResults(for searchController: UISearchController) {
        let query = (searchController.searchBar.text ?? "").trimmingCharacters(in: .whitespaces)
        guard !query.isEmpty else {
            shown = all
            tableView.reloadData()
            return
        }
        shown = all.filter {
            $0.name.localizedCaseInsensitiveContains(query)
                || $0.city.localizedCaseInsensitiveContains(query)
                || $0.status.localizedCaseInsensitiveContains(query)
                || $0.weapon.localizedCaseInsensitiveContains(query)
                || $0.horse.localizedCaseInsensitiveContains(query)
        }
        tableView.reloadData()
    }

    func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        shown.count
    }

    func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let cell = tableView.dequeueReusableCell(withIdentifier: "general", for: indexPath)
        guard let generalCell = cell as? GeneralCell else { return cell }
        generalCell.configure(with: shown[indexPath.row])
        return generalCell
    }

    func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        let general = shown[indexPath.row]
        let detail = GeneralDetailViewController(general: general, data: data)
        navigationController?.pushViewController(detail, animated: true)
    }
}

/// Full profile of one general.
final class GeneralDetailViewController: UIViewController {

    private let general: General
    private let data: GameData?
    private let scrollView = UIScrollView()
    private let stack = UIStackView()

    init(general: General, data: GameData?) {
        self.general = general
        self.data = data
        super.init(nibName: nil, bundle: nil)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    override func viewDidLoad() {
        super.viewDidLoad()
        title = general.name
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
        let portrait = UIImageView(image: Resource.image(general.portraitPath))
        portrait.contentMode = .scaleAspectFit
        portrait.translatesAutoresizingMaskIntoConstraints = false
        portrait.heightAnchor.constraint(equalToConstant: 180).isActive = true
        stack.addArrangedSubview(portrait)

        let stats = UIStackView()
        stats.axis = .horizontal
        stats.distribution = .fillEqually
        stats.spacing = 8
        stats.addArrangedSubview(box("武力", general.str))
        stats.addArrangedSubview(box("智力", general.int))
        stats.addArrangedSubview(box("體力", general.hp))
        stats.addArrangedSubview(box("精神", general.spirit))
        stack.addArrangedSubview(stats)

        let info = UILabel()
        info.numberOfLines = 0
        info.font = .systemFont(ofSize: 14)
        info.textColor = .white
        info.text = """
        序號 \(general.seq.isEmpty ? "—" : general.seq)　類型 \(general.type)　節操 \(general.constancy)
        忠誠 \(general.loyal)　經驗 \(general.exp)
        所在城市 \(general.city.isEmpty ? "—" : general.city)　狀態 \(general.status.isEmpty ? "—" : general.status)
        武器 \(general.weapon.isEmpty ? "—" : general.weapon)　坐騎 \(general.horse.isEmpty ? "—" : general.horse)
        兵種 \(general.force.isEmpty ? "—" : general.force.joined(separator: " "))
        陣型 \(general.battleArray.isEmpty ? "—" : general.battleArray.joined(separator: " "))
        君主 \(general.loyalKing.isEmpty ? "—" : general.loyalKing)　父親 \(general.blood.isEmpty ? "—" : general.blood)
        """
        stack.addArrangedSubview(info)

        let timelineTitle = UILabel()
        timelineTitle.text = "各時期所在"
        timelineTitle.font = .systemFont(ofSize: 16, weight: .bold)
        timelineTitle.textColor = .yellow
        stack.addArrangedSubview(timelineTitle)

        let labels = ["開局", "第二期", "第三期", "第四期", "第五期"]
        for (index, place) in general.timeline.enumerated() {
            let row = UILabel()
            let title = index < labels.count ? labels[index] : "第 \(index + 1) 期"
            row.text = "\(title)：\(place.isEmpty ? "—" : place)"
            row.font = .systemFont(ofSize: 13)
            row.textColor = .white
            stack.addArrangedSubview(row)
        }

        if !general.skill.isEmpty {
            let skillTitle = UILabel()
            skillTitle.text = "特殊技"
            skillTitle.font = .systemFont(ofSize: 16, weight: .bold)
            skillTitle.textColor = .yellow
            stack.addArrangedSubview(skillTitle)

            let skill = UILabel()
            skill.numberOfLines = 0
            skill.font = .systemFont(ofSize: 13)
            skill.textColor = .lightGray
            skill.text = general.skill.map(String.init).joined(separator: "　")
            stack.addArrangedSubview(skill)
        }
    }

    private func box(_ title: String, _ value: Int) -> UIView {
        let container = UIView()
        container.backgroundColor = UIColor.white.withAlphaComponent(0.07)
        container.layer.cornerRadius = 8

        let valueLabel = UILabel()
        valueLabel.text = "\(value)"
        valueLabel.font = .systemFont(ofSize: 18, weight: .semibold)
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
        ])
        return container
    }
}
