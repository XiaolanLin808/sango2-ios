import UIKit

/// A button on the zoomed map.
///
/// The strategic map is 1280×960 points, so on a phone it is displayed at
/// roughly 0.3× — a 22 point city marker would only be 7 screen points
/// across.  `MapButton` therefore enlarges its hit area to at least
/// `minimumTouchSize` *screen* points, whatever the current zoom is.
final class MapButton: UIButton {
    /// Minimum touch target in screen points.
    var minimumTouchSize: CGFloat = 44

    /// When true the hit area grows downwards only.
    ///
    /// The general portraits sit right below the city marker.  If their hit
    /// area also grew upwards, it would swallow every tap on the city icon
    /// and the city could not be picked any more.
    var growsDownwards = false

    /// Blocks a point (given in the superview's coordinates) from this
    /// button.
    ///
    /// The general portraits are small and their touch target is large, so
    /// without this the portrait of the general in the next town would
    /// swallow the tap on the city icon next to it.
    var isBlocked: ((CGPoint) -> Bool)?

    override func point(inside point: CGPoint, with event: UIEvent?) -> Bool {
        if let isBlocked, let superview, isBlocked(superview.convert(point, from: self)) {
            return false
        }
        let dx = min(0, (bounds.width - minimumTouchSize) / 2)
        if growsDownwards {
            let extra = max(0, minimumTouchSize - bounds.height)
            let rect = CGRect(x: bounds.minX + dx, y: bounds.minY,
                              width: bounds.width - 2 * dx, height: bounds.height + extra)
            return rect.contains(point)
        }
        let dy = min(0, (bounds.height - minimumTouchSize) / 2)
        return bounds.insetBy(dx: dx, dy: dy).contains(point)
    }
}

/// Strategic map — the playable screen.
///
/// Everything drawn here comes straight out of the original data pack:
///
/// * `Shape/Map/ChinaMap.SHP` — the 1280×960 terrain sprite sheet, decoded
///   from the TLHS container by `tools/shp_decode.py` (RGB565 pixels).
/// * `Shape/Map/City01..04.SHP` — the four city markers the original uses.
/// * `Times1.ini` — the scenario's cities (`POS` = x y on the map), roads
///   (`Start`/`End` + a `Point` polyline) and factions.
///
/// Tap mechanics:
/// * tap one of your generals (the little portraits on the map) to select it,
/// * the cities it can reach light up,
/// * tap one of those cities to walk there — or to attack and capture it,
/// * "結束回合" lets the other factions move.
final class MapViewController: UIViewController, UIScrollViewDelegate {

    private let scrollView = UIScrollView()
    private let canvas = UIView()
    private let mapImageView = UIImageView()
    private let caption = UILabel()
    private let statusLabel = UILabel()

    private var data = GameData.shared
    private let roadLayer = CAShapeLayer()
    private let markerLayer = CAShapeLayer()
    private let highlightLayer = CAShapeLayer()

    private var cityButtons: [String: MapButton] = [:]
    private var cityDots: [String: CAShapeLayer] = [:]
    private var cityIconRects: [CGRect] = []
    private var garrisonLabels: [String: UILabel] = [:]
    private var generalTokens: [String: MapButton] = [:]

    private var selectedGeneral: GeneralState? {
        get { return GameEngine.shared.selectedGeneral }
        set { GameEngine.shared.selectedGeneral = newValue }
    }
    private var reachable: Set<String> = []
    private var lastLayoutSize: CGSize = .zero

    // MARK: - Lifecycle

    override func viewDidLoad() {
        super.viewDidLoad()
        title = "三國群英傳 2 — 地圖"
        view.backgroundColor = UIColor(red: 0.05, green: 0.05, blue: 0.08, alpha: 1)

        scrollView.delegate = self
        scrollView.showsHorizontalScrollIndicator = true
        scrollView.showsVerticalScrollIndicator = true
        scrollView.bouncesZoom = true
        scrollView.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(scrollView)

        caption.numberOfLines = 0
        caption.textAlignment = .center
        caption.font = .systemFont(ofSize: 11)
        caption.textColor = .lightGray
        caption.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(caption)

        statusLabel.font = .systemFont(ofSize: 13, weight: .medium)
        statusLabel.textColor = .white
        statusLabel.backgroundColor = UIColor.black.withAlphaComponent(0.55)
        statusLabel.textAlignment = .center
        statusLabel.layer.cornerRadius = 8
        statusLabel.clipsToBounds = true
        statusLabel.translatesAutoresizingMaskIntoConstraints = false
        // The UI test reads the state of the game from this label.
        statusLabel.accessibilityIdentifier = "status"
        view.addSubview(statusLabel)

        let bar = UIStackView()
        bar.axis = .horizontal
        bar.spacing = 8
        bar.distribution = .fillProportionally
        bar.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(bar)

        bar.addArrangedSubview(makeBarButton(title: "結束回合", identifier: "end-turn",
                                             action: #selector(endTurnTapped)))
        bar.addArrangedSubview(makeBarButton(title: "戰報", identifier: "battle-log",
                                             action: #selector(logTapped)))
        bar.addArrangedSubview(makeBarButton(title: "換勢力", identifier: "change-faction",
                                             action: #selector(restartTapped)))

        NSLayoutConstraint.activate([
            caption.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 8),
            caption.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -8),
            caption.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor, constant: -4),

            bar.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 12),
            bar.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -12),
            bar.bottomAnchor.constraint(equalTo: caption.topAnchor, constant: -6),
            bar.heightAnchor.constraint(equalToConstant: 38),

            statusLabel.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor, constant: 8),
            statusLabel.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            statusLabel.heightAnchor.constraint(equalToConstant: 28),
            statusLabel.widthAnchor.constraint(greaterThanOrEqualToConstant: 180),

            scrollView.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            scrollView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            scrollView.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            scrollView.bottomAnchor.constraint(equalTo: bar.topAnchor, constant: -4),
        ])

        buildMap()

        GameEngine.shared.onChange = { [weak self] in
            self?.refresh()
        }
        refresh()
    }

    override func viewDidLayoutSubviews() {
        super.viewDidLayoutSubviews()
        // The first layout pass is the only one that can size the scroll
        // view, so the initial zoom has to wait for it.
        let size = view.bounds.size
        guard size != lastLayoutSize else { return }
        lastLayoutSize = size
        resetZoom()
    }

    private func makeBarButton(title: String, identifier: String, action: Selector) -> UIButton {
        let button = UIButton(type: .system)
        button.setTitle(title, for: .normal)
        button.titleLabel?.font = .systemFont(ofSize: 16, weight: .semibold)
        button.setTitleColor(.white, for: .normal)
        button.backgroundColor = UIColor(white: 0.22, alpha: 0.95)
        button.layer.cornerRadius = 8
        button.accessibilityIdentifier = identifier
        button.addTarget(self, action: action, for: .touchUpInside)
        return button
    }

    // MARK: - Map construction

    private func buildMap() {
        let width = data?.map.width ?? 1280
        let height = data?.map.height ?? 960
        let size = CGSize(width: width, height: height)

        canvas.frame = CGRect(origin: .zero, size: size)
        canvas.backgroundColor = .black
        scrollView.addSubview(canvas)
        scrollView.contentSize = size

        mapImageView.frame = canvas.bounds
        mapImageView.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        mapImageView.contentMode = .scaleToFill
        canvas.addSubview(mapImageView)

        let backgroundPath = data?.map.background ?? "assets/Shape/Map/ChinaMap.png"
        if let image = Resource.image(backgroundPath) {
            mapImageView.image = image
        } else {
            caption.text = "找不到地圖資源 \(backgroundPath)"
        }

        // Roads -------------------------------------------------------------
        roadLayer.fillColor = UIColor.clear.cgColor
        roadLayer.strokeColor = UIColor(white: 0.95, alpha: 0.45).cgColor
        roadLayer.lineWidth = 1.5
        roadLayer.lineJoin = .round
        roadLayer.lineCap = .round
        canvas.layer.addSublayer(roadLayer)

        if let roads = data?.roads {
            let path = CGMutablePath()
            for road in roads {
                guard road.points.count >= 2 else { continue }
                let first = road.points[0]
                path.move(to: CGPoint(x: first[0], y: first[1]))
                for point in road.points.dropFirst() {
                    path.addLine(to: CGPoint(x: point[0], y: point[1]))
                }
            }
            roadLayer.path = path
        }

        // Highlight ring for the reachable cities ---------------------------
        highlightLayer.fillColor = UIColor.clear.cgColor
        highlightLayer.strokeColor = UIColor(red: 0.35, green: 1.0, blue: 0.55, alpha: 0.95).cgColor
        highlightLayer.lineWidth = 2.5
        highlightLayer.shadowColor = UIColor(red: 0.35, green: 1.0, blue: 0.55, alpha: 0.8).cgColor
        highlightLayer.shadowOpacity = 0.9
        highlightLayer.shadowRadius = 5
        canvas.layer.addSublayer(highlightLayer)

        // City markers ------------------------------------------------------
        markerLayer.fillColor = UIColor.clear.cgColor
        markerLayer.strokeColor = UIColor.white.withAlphaComponent(0.85).cgColor
        markerLayer.lineWidth = 1.0
        canvas.layer.addSublayer(markerLayer)

        if let cities = data?.playableCities {
            for city in cities {
                addMarker(for: city)
            }
        }

        caption.text = "ChinaMap.SHP \(width)×\(height) · 城市 \(data?.cities.count ?? 0) · "
            + "道路 \(data?.roads.count ?? 0) · 將領 \(data?.generals.count ?? 0) · 勢力 \(data?.factions.count ?? 0)"
        resetZoom()
    }

    private func addMarker(for city: City) {
        let iconName = cityIconName(for: city)
        let icon = Resource.image("assets/Shape/Map/\(iconName).png")
        let iconSize = icon?.size ?? CGSize(width: 22, height: 18)

        let button = MapButton(type: .custom)
        button.frame = CGRect(
            x: CGFloat(city.x) - iconSize.width / 2,
            y: CGFloat(city.y) - iconSize.height / 2,
            width: iconSize.width,
            height: iconSize.height
        )
        button.setImage(icon, for: .normal)
        button.accessibilityLabel = city.name
        // The UI test finds the city markers by this identifier.
        button.accessibilityIdentifier = "city-\(city.name)"
        canvas.addSubview(button)
        cityIconRects.append(button.frame)

        // Faction colour pip.
        let dot = CAShapeLayer()
        dot.path = UIBezierPath(ovalIn: CGRect(x: 0, y: 0, width: 7, height: 7)).cgPath
        dot.fillColor = UIColor.gray.cgColor
        dot.strokeColor = UIColor.black.withAlphaComponent(0.8).cgColor
        dot.lineWidth = 1
        dot.frame = CGRect(
            x: CGFloat(city.x) + iconSize.width / 2 - 5,
            y: CGFloat(city.y) - iconSize.height / 2 - 3,
            width: 7,
            height: 7
        )
        canvas.layer.addSublayer(dot)
        cityDots[city.name] = dot

        // Garrison counter.
        let badge = UILabel()
        badge.font = .systemFont(ofSize: 9, weight: .bold)
        badge.textColor = .white
        badge.textAlignment = .center
        badge.backgroundColor = UIColor.black.withAlphaComponent(0.65)
        badge.frame = CGRect(x: CGFloat(city.x) + 8, y: CGFloat(city.y) + 6, width: 16, height: 12)
        badge.layer.cornerRadius = 3
        badge.clipsToBounds = true
        badge.isHidden = true
        canvas.addSubview(badge)
        garrisonLabels[city.name] = badge

        button.addAction(UIAction { [weak self] _ in
            self?.cityTapped(city.name)
        }, for: .touchUpInside)

        cityButtons[city.name] = button
    }

    /// The original picks one of four city icons by the size of the town.
    private func cityIconName(for city: City) -> String {
        switch city.population {
        case 250_000...: return "City04"
        case 150_000...: return "City03"
        case 80_000...: return "City02"
        default: return "City01"
        }
    }

    private func resetZoom() {
        guard scrollView.bounds.width > 0, scrollView.bounds.height > 0 else { return }
        let size = canvas.bounds.size
        guard size.width > 0, size.height > 0 else { return }
        let scale = min(scrollView.bounds.width / size.width, scrollView.bounds.height / size.height)
        scrollView.minimumZoomScale = scale
        scrollView.maximumZoomScale = max(scale * 8, 4)
        scrollView.zoomScale = scale
        // The zoomed map is smaller than the screen, so centre it.
        let scaled = CGSize(width: size.width * scale, height: size.height * scale)
        scrollView.contentOffset = CGPoint(
            x: max(0, (scrollView.bounds.width - scaled.width) / 2),
            y: max(0, (scrollView.bounds.height - scaled.height) / 2))
        updateTouchTargets()
    }

    /// Keep every map marker at least 44 screen points across.
    private func updateTouchTargets() {
        let zoom = max(scrollView.zoomScale, 0.01)
        // 44 screen points, but never more than 80 map points: at the default
        // zoom the whole map is shown, and a hit area of 147 map points would
        // cover a good part of it.
        let size = min(44 / zoom, 80)
        for button in cityButtons.values { button.minimumTouchSize = size }
        for token in generalTokens.values { token.minimumTouchSize = size }
    }

    // MARK: - Refresh

    /// Redraw everything that depends on the game state.
    private func refresh() {
        guard let state = GameEngine.shared.state else {
            statusLabel.text = "尚未開始遊戲"
            return
        }

        // City ownership colours.
        for city in data?.playableCities ?? [] {
            guard let dot = cityDots[city.name] else { continue }
            if let cityState = GameEngine.shared.cityState(city.name) {
                if cityState.isBattlefield {
                    dot.fillColor = UIColor(white: 0.35, alpha: 1).cgColor
                } else if cityState.king.isEmpty {
                    dot.fillColor = UIColor(white: 0.6, alpha: 1).cgColor
                } else {
                    dot.fillColor = (GameEngine.shared.color(for: cityState.king) ?? .gray).cgColor
                }
            }
        }

        // Garrison badges.
        for (name, badge) in garrisonLabels {
            let count = GameEngine.shared.generals(at: name).count
            if count > 0 {
                badge.text = "\(count)"
                badge.isHidden = false
                badge.textColor = .white
                badge.backgroundColor = UIColor.black.withAlphaComponent(0.65)
            } else {
                badge.isHidden = true
            }
        }

        // General tokens: yours are big and tappable, the enemy's are small
        // markers so that you can see where the enemy is massing.
        for token in generalTokens.values { token.removeFromSuperview() }
        generalTokens.removeAll()
        var slot: [String: Int] = [:]
        for general in GameEngine.shared.allGenerals() {
            guard let city = data?.cities.first(where: { $0.name == general.city }) else { continue }
            let isMine = general.faction == state.playerFaction
            let index = slot[general.city] ?? 0
            slot[general.city] = index + 1
            let column = index % 4
            let row = index / 4
            let size: CGFloat = isMine ? 24 : 16
            let token = MapButton(type: .custom)
            token.growsDownwards = true
            // A portrait must never swallow the tap on a city icon.
            token.isBlocked = { [weak self] point in
                guard let self else { return false }
                return self.cityIconRects.contains { $0.contains(point) }
            }
            token.frame = CGRect(
                x: CGFloat(city.x) - 12 + CGFloat(column) * (size + 2),
                y: CGFloat(city.y) + 10 + CGFloat(row) * (size + 2),
                width: size,
                height: size)
            token.setImage(Resource.image(general.portraitPath), for: .normal)
            token.backgroundColor = UIColor.black.withAlphaComponent(isMine ? 0.7 : 0.45)
            token.layer.cornerRadius = isMine ? 6 : 4
            token.clipsToBounds = true
            token.layer.borderWidth = isMine ? 2 : 1
            let isSelected = selectedGeneral?.seq == general.seq
            token.layer.borderColor = (isSelected
                ? UIColor(red: 0.35, green: 1.0, blue: 0.55, alpha: 1)
                : (GameEngine.shared.color(for: general.faction) ?? .white)).cgColor
            token.alpha = isMine ? 1.0 : 0.85
            token.accessibilityLabel = general.name
            // The UI test finds the general tokens by this identifier and
            // reads the city the general stands in from the value.
            token.accessibilityIdentifier = (isMine ? "general-player-" : "general-enemy-") + general.seq
            token.accessibilityValue = "city:\(general.city)"
            token.addAction(UIAction { [weak self] _ in
                self?.generalTapped(general.seq)
            }, for: .touchUpInside)
            canvas.addSubview(token)
            generalTokens[general.seq] = token
        }
        updateTouchTargets()

        // Selection highlight.
        if let selected = selectedGeneral,
           let current = GameEngine.shared.general(seq: selected.seq) {
            reachable = GameEngine.shared.reachableCities(for: current)
        } else {
            reachable = []
        }
        let highlight = CGMutablePath()
        for name in reachable {
            guard let city = data?.cities.first(where: { $0.name == name }) else { continue }
            let rect = CGRect(x: CGFloat(city.x) - 16, y: CGFloat(city.y) - 16, width: 32, height: 32)
            highlight.addEllipse(in: rect)
        }
        highlightLayer.path = highlight

        // Mark the cities the selected general can reach.  The UI test uses
        // this to find a target city without knowing the scenario data; a
        // hostile city is marked apart from a safe one, because the outcome
        // of a battle is a dice roll.
        let playerFaction = GameEngine.shared.state?.playerFaction
        for (name, button) in cityButtons {
            guard reachable.contains(name) else {
                button.accessibilityValue = nil
                continue
            }
            let cityState = GameEngine.shared.cityState(name)
            let hostile = (cityState?.isBattlefield ?? false)
                || ((cityState?.isOwned ?? false) && cityState?.king != playerFaction)
            button.accessibilityValue = hostile ? "reachable-hostile" : "reachable-safe"
        }

        // Status line.
        if let selected = selectedGeneral {
            let current = GameEngine.shared.general(seq: selected.seq)
            let moves = current?.moves ?? 0
            statusLabel.text = "第 \(state.turn) 回合 · \(state.playerFaction) · 已選 \(selected.name)（移動力 \(moves)）"
        } else {
            let cities = state.cities.values.filter { $0.king == state.playerFaction }.count
            statusLabel.text = "第 \(state.turn) 回合 · \(state.playerFaction) · 城池 \(cities) · 點擊將領以移動"
        }

        if state.finished {
            let message = state.victory ? "你統一了天下！" : "遊戲結束"
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) { [weak self] in
                self?.showAlert(title: message, message: state.log.first ?? "")
            }
        }
    }

    // MARK: - Interaction

    private func generalTapped(_ seq: String) {
        guard let general = GameEngine.shared.general(seq: seq) else { return }
        guard general.faction == GameEngine.shared.state?.playerFaction else {
            print("[sango2] generalTapped \(general.name): not ours (faction=\(general.faction))")
            showAlert(title: general.name, message: "敵方將領。\n武 \(general.str)　智 \(general.intelligence)　體 \(general.hp)")
            return
        }
        if selectedGeneral?.seq == seq {
            selectedGeneral = nil
            print("[sango2] generalTapped \(general.name): deselected")
        } else {
            selectedGeneral = general
            print("[sango2] generalTapped \(general.name): selected (city=\(general.city), moves=\(general.moves))")
        }
        refresh()
    }

    private func cityTapped(_ name: String) {
        let selected = selectedGeneral
        print("[sango2] cityTapped \(name): selected=\(selected?.name ?? "-") "
              + "reachable=\(reachable.contains(name)) reachableCities=\(reachable.sorted())")
        if let selected = selected, reachable.contains(name) {
            performMove(general: selected, to: name)
            return
        }
        guard let data = data, let city = data.cities.first(where: { $0.name == name }) else { return }
        let detail = CityDetailViewController(city: city, data: data)
        if let sheet = detail.sheetPresentationController {
            sheet.detents = [.medium(), .large()]
            sheet.prefersGrabberVisible = true
        }
        present(detail, animated: true)
    }

    private func performMove(general: GeneralState, to city: String) {
        let outcome = GameEngine.shared.move(generalSeq: general.seq, to: city)
        print("[sango2] performMove \(general.name) -> \(city): \(outcome)")
        switch outcome {
        case .moved(let path):
            animateTravel(path: path, general: general)
        case .captured(let city, let defender):
            selectedGeneral = nil
            showAlert(title: "攻下 \(city)",
                      message: "\(general.name) 攻破了 \(defender) 的守軍，\(city) 易主。")
        case .repelled(let city, _):
            showAlert(title: "攻擊失敗",
                      message: "\(city) 的守軍挡住了 \(general.name) 的進攻。")
        case .rejected(let reason):
            showAlert(title: "無法移動", message: reason)
        }
    }

    // MARK: - Movement animation

    private func animateTravel(path: [String], general: GeneralState) {
        var points: [CGPoint] = []
        if let first = path.first,
           let city = data?.cities.first(where: { $0.name == first }) {
            points.append(CGPoint(x: city.x, y: city.y))
        }
        for index in 0..<max(0, path.count - 1) {
            for point in roadPoints(from: path[index], to: path[index + 1]) {
                points.append(CGPoint(x: point[0], y: point[1]))
            }
        }
        guard let start = points.first else {
            refresh()
            return
        }
        let token = UIImageView(image: Resource.image(general.portraitPath))
        token.frame = CGRect(x: start.x - 14, y: start.y - 14, width: 28, height: 28)
        token.contentMode = .scaleAspectFit
        token.backgroundColor = UIColor.black.withAlphaComponent(0.6)
        token.layer.cornerRadius = 14
        token.clipsToBounds = true
        token.layer.borderWidth = 2
        token.layer.borderColor = (GameEngine.shared.color(for: general.faction) ?? .white).cgColor
        canvas.addSubview(token)
        animateAlong(points: points, index: 1, token: token) { [weak self] in
            token.removeFromSuperview()
            self?.refresh()
        }
    }

    private func animateAlong(points: [CGPoint], index: Int, token: UIView, done: @escaping () -> Void) {
        guard index < points.count else {
            done()
            return
        }
        let target = points[index]
        UIView.animate(withDuration: 0.25, delay: 0, options: [.curveLinear], animations: {
            token.center = target
        }, completion: { _ in
            self.animateAlong(points: points, index: index + 1, token: token, done: done)
        })
    }

    private func roadPoints(from a: String, to b: String) -> [[Int]] {
        guard let roads = data?.roads else { return [] }
        for road in roads {
            if road.from == a && road.to == b { return road.points }
            if road.from == b && road.to == a { return Array(road.points.reversed()) }
        }
        return []
    }

    // MARK: - Buttons

    @objc private func endTurnTapped() {
        selectedGeneral = nil
        GameEngine.shared.endTurn()
        refresh()
    }

    @objc private func logTapped() {
        guard let state = GameEngine.shared.state else { return }
        let lines = state.log.prefix(14).joined(separator: "\n")
        showAlert(title: "戰報", message: lines)
    }

    @objc private func restartTapped() {
        let alert = UIAlertController(title: "換一個勢力？", message: "目前進度會被清除。",
                                      preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "取消", style: .cancel))
        alert.addAction(UIAlertAction(title: "重新開始", style: .destructive) { [weak self] _ in
            GameEngine.shared.deleteSave()
            GameEngine.shared.onChange = nil
            NotificationCenter.default.post(name: .gameRestartRequested, object: nil)
        })
        present(alert, animated: true)
    }

    private func showAlert(title: String, message: String) {
        let alert = UIAlertController(title: title, message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "好", style: .default))
        present(alert, animated: true)
    }

    // MARK: - UIScrollViewDelegate

    func viewForZooming(in scrollView: UIScrollView) -> UIView? {
        canvas
    }

    func scrollViewDidZoom(_ scrollView: UIScrollView) {
        // The CAShapeLayers are drawn in canvas coordinates; keep them glued
        // to the canvas bounds while zooming.
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        roadLayer.frame = canvas.bounds
        markerLayer.frame = canvas.bounds
        highlightLayer.frame = canvas.bounds
        CATransaction.commit()
        updateTouchTargets()
    }
}
