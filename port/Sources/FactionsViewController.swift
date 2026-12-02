import UIKit

/// The scenario's factions (the `[KINGnn]` blocks of Times1.ini) with the
/// cities each of them holds.
final class FactionsViewController: UIViewController, UITableViewDataSource, UITableViewDelegate {

    private let tableView = UITableView(frame: .zero, style: .insetGrouped)
    private let statusLabel = UILabel()
    private var data = GameData.shared
    private var factions: [Faction] = []

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "勢力"
        view.backgroundColor = UIColor(red: 0.05, green: 0.05, blue: 0.08, alpha: 1)

        statusLabel.font = .systemFont(ofSize: 12)
        statusLabel.textColor = .lightGray
        statusLabel.textAlignment = .center
        statusLabel.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(statusLabel)

        tableView.dataSource = self
        tableView.delegate = self
        tableView.backgroundColor = UIColor(red: 0.05, green: 0.05, blue: 0.08, alpha: 1)
        tableView.register(SubtitleCell.self, forCellReuseIdentifier: "faction")
        tableView.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(tableView)

        NSLayoutConstraint.activate([
            statusLabel.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor, constant: 4),
            statusLabel.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            statusLabel.trailingAnchor.constraint(equalTo: view.trailingAnchor),

            tableView.topAnchor.constraint(equalTo: statusLabel.bottomAnchor, constant: 4),
            tableView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            tableView.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            tableView.bottomAnchor.constraint(equalTo: view.bottomAnchor),
        ])

        factions = (data?.factions ?? []).filter { !$0.name.isEmpty }
        statusLabel.text = "共 \(factions.count) 個勢力（資料來源：Times1.ini [KINGnn]）"
    }

    func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        factions.count
    }

    func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let cell = tableView.dequeueReusableCell(withIdentifier: "faction", for: indexPath)
        let faction = factions[indexPath.row]
        let cities = data?.cities(ownedBy: faction) ?? []

        cell.backgroundColor = UIColor.white.withAlphaComponent(0.05)
        cell.textLabel?.text = faction.name
        cell.textLabel?.textColor = UIColor(hex: faction.color) ?? .white
        cell.textLabel?.font = .systemFont(ofSize: 16, weight: .medium)
        cell.detailTextLabel?.text = cities.isEmpty
            ? "無城池　（編號 \(faction.id)，旗號 \(faction.flag)）"
            : "\(cities.count) 座城：\(cities.map { $0.name }.joined(separator: "、"))"
        cell.detailTextLabel?.textColor = .lightGray
        cell.detailTextLabel?.font = .systemFont(ofSize: 11)
        cell.detailTextLabel?.numberOfLines = 2
        cell.accessoryType = .none
        return cell
    }

    func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
    }
}
