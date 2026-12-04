import UIKit

/// One faction in the start screen.
final class FactionCell: UITableViewCell {
    private let subtitle = UILabel()

    override init(style: UITableViewCell.CellStyle, reuseIdentifier: String?) {
        super.init(style: .default, reuseIdentifier: reuseIdentifier)
        backgroundColor = UIColor.white.withAlphaComponent(0.05)
        textLabel?.font = .systemFont(ofSize: 19, weight: .semibold)
        accessoryType = .disclosureIndicator

        subtitle.font = .systemFont(ofSize: 12)
        subtitle.textColor = .lightGray
        subtitle.translatesAutoresizingMaskIntoConstraints = false
        contentView.addSubview(subtitle)
        NSLayoutConstraint.activate([
            subtitle.leadingAnchor.constraint(equalTo: contentView.leadingAnchor, constant: 16),
            subtitle.bottomAnchor.constraint(equalTo: contentView.bottomAnchor, constant: -6),
        ])
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    func configure(faction: Faction, cities: Int, generals: Int) {
        textLabel?.text = faction.name
        textLabel?.textColor = UIColor(hex: faction.color) ?? .white
        subtitle.text = "城市 \(cities)　將領 \(generals)"
    }
}

/// Start screen: pick the faction you want to play and the scenario starts.
///
/// The factions, their cities and their generals all come from `Times1.ini`;
/// picking one hands control to `GameEngine` and the map screen takes over.
final class SetupViewController: UIViewController, UITableViewDataSource, UITableViewDelegate {

    /// Called after a game has been started.
    var onStart: (() -> Void)?

    private let tableView = UITableView(frame: .zero, style: .grouped)
    private let header = UILabel()
    private let footer = UILabel()
    private var rows: [(faction: Faction, cities: Int, generals: Int)] = []

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "開始遊戲"
        view.backgroundColor = UIColor(red: 0.05, green: 0.05, blue: 0.08, alpha: 1)

        header.numberOfLines = 0
        header.textAlignment = .center
        header.font = .systemFont(ofSize: 15, weight: .semibold)
        header.textColor = .white
        header.text = "三國群英傳 2 — 第一關\n選擇你要率領的勢力"
        header.translatesAutoresizingMaskIntoConstraints = false

        footer.numberOfLines = 0
        footer.textAlignment = .center
        footer.font = .systemFont(ofSize: 12)
        footer.textColor = .lightGray
        footer.text = "資料來源：Times1.ini（城市、將領、勢力）\n點擊勢力即可開局"
        footer.translatesAutoresizingMaskIntoConstraints = false

        tableView.dataSource = self
        tableView.delegate = self
        tableView.backgroundColor = UIColor(red: 0.05, green: 0.05, blue: 0.08, alpha: 1)
        tableView.rowHeight = 60
        tableView.register(FactionCell.self, forCellReuseIdentifier: "faction")
        tableView.translatesAutoresizingMaskIntoConstraints = false

        view.addSubview(header)
        view.addSubview(tableView)
        view.addSubview(footer)

        NSLayoutConstraint.activate([
            header.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor, constant: 16),
            header.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 16),
            header.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -16),

            tableView.topAnchor.constraint(equalTo: header.bottomAnchor, constant: 8),
            tableView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            tableView.trailingAnchor.constraint(equalTo: view.trailingAnchor),

            footer.topAnchor.constraint(equalTo: tableView.bottomAnchor, constant: 6),
            footer.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 16),
            footer.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -16),
            footer.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor, constant: -10),
        ])

        reload()
    }

    override func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        reload()
    }

    override func viewDidLayoutSubviews() {
        super.viewDidLayoutSubviews()
        // The phone is played in landscape: there is much less height, so the
        // header and the rows get smaller.
        let landscape = view.bounds.width > view.bounds.height
        header.font = .systemFont(ofSize: landscape ? 13 : 15, weight: .semibold)
        footer.font = .systemFont(ofSize: landscape ? 10 : 12)
        tableView.rowHeight = landscape ? 48 : 60
    }

    private func reload() {
        rows = GameEngine.shared.playableFactions()
        tableView.reloadData()
    }

    // MARK: - Table

    func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        return rows.count
    }

    func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let cell = tableView.dequeueReusableCell(withIdentifier: "faction", for: indexPath)
        guard let factionCell = cell as? FactionCell else { return cell }
        let row = rows[indexPath.row]
        factionCell.configure(faction: row.faction, cities: row.cities, generals: row.generals)
        return factionCell
    }

    func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        let row = rows[indexPath.row]
        GameEngine.shared.newGame(playerFaction: row.faction.name)
        onStart?()
    }
}
