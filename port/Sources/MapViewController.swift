import UIKit

/// A marker on the map.
///
/// The strategic map is 1280×960 points, so on a phone it is displayed at
/// roughly 0.3× — a 22 point city marker would only be 7 screen points
/// across.  The button therefore does *not* handle the tap itself: the
/// canvas looks for the marker nearest to the touch (`mapTapped`), which
/// gives every marker a finger-sized target without the targets of two
/// neighbouring markers fighting over the same tap.
///
/// The button exists so that the accessibility tree names every city and
/// every general (the UI test finds them that way).
final class MapButton: UIButton {
}

/// What a tap on the map hit.
private enum MapTarget {
    case city(String)
    case general(String)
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
final class MapViewController: UIViewController, UIScrollViewDelegate, UIGestureRecognizerDelegate {

    private let scrollView = UIScrollView()
    private let canvas = UIView()
    private let mapImageView = UIImageView()
    private let caption = UILabel()
    private let eventLabel = UILabel()
    private let statusLabel = UILabel()
    /// The three buttons of the bottom bar (right column in landscape).
    private let bar = UIStackView()

    private var data = GameData.shared
    private let roadLayer = CAShapeLayer()
    private let markerLayer = CAShapeLayer()
    private let highlightLayer = CAShapeLayer()

    private var cityButtons: [String: MapButton] = [:]
    private var cityDots: [String: CAShapeLayer] = [:]
    private var garrisonLabels: [String: UILabel] = [:]
    private var generalTokens: [String: MapButton] = [:]
    private var events: [String] = []

    private var selectedGeneral: GeneralState? {
        get { return GameEngine.shared.selectedGeneral }
        set { GameEngine.shared.selectedGeneral = newValue }
    }
    private var reachable: Set<String> = []
    private var lastLayoutSize: CGSize = .zero

    // The phone is played in landscape, so the screen has two layouts: in
    // landscape the buttons move to the right edge and the map gets the
    // whole height, in portrait they stay at the bottom.
    private var portraitConstraints: [NSLayoutConstraint] = []
    private var landscapeConstraints: [NSLayoutConstraint] = []
    private var isLandscapeLayout: Bool?
    /// Set when a new game starts: the map then jumps to the capital.
    private var needsFocusReset = false
    private var lastFocusedFaction: String?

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

        // The last thing that happened on the map.  The UI test reads it to
        // see what a tap did.
        eventLabel.font = .systemFont(ofSize: 12, weight: .medium)
        eventLabel.textColor = UIColor(red: 0.55, green: 0.9, blue: 0.65, alpha: 1)
        eventLabel.backgroundColor = UIColor.black.withAlphaComponent(0.45)
        eventLabel.textAlignment = .center
        eventLabel.numberOfLines = 1
        eventLabel.lineBreakMode = .byTruncatingTail
        eventLabel.accessibilityIdentifier = "event"
        eventLabel.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(eventLabel)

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

        portraitConstraints = [
            caption.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 8),
            caption.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -8),
            caption.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor, constant: -4),

            bar.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 12),
            bar.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -12),
            bar.bottomAnchor.constraint(equalTo: caption.topAnchor, constant: -6),
            bar.heightAnchor.constraint(equalToConstant: 38),

            eventLabel.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 8),
            eventLabel.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -8),
            eventLabel.bottomAnchor.constraint(equalTo: bar.topAnchor, constant: -4),
            eventLabel.heightAnchor.constraint(equalToConstant: 18),

            statusLabel.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor, constant: 8),
            statusLabel.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            statusLabel.heightAnchor.constraint(equalToConstant: 28),
            statusLabel.widthAnchor.constraint(greaterThanOrEqualToConstant: 180),

            scrollView.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            scrollView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            scrollView.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            scrollView.bottomAnchor.constraint(equalTo: bar.topAnchor, constant: -4),
        ]

        // Landscape: the controls sit in a column on the right edge, so the
        // map keeps the full height of the screen and only loses the width
        // of that column.
        landscapeConstraints = [
            caption.leadingAnchor.constraint(equalTo: view.safeAreaLayoutGuide.leadingAnchor, constant: 12),
            caption.trailingAnchor.constraint(equalTo: bar.leadingAnchor, constant: -10),
            caption.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor, constant: -6),

            bar.trailingAnchor.constraint(equalTo: view.safeAreaLayoutGuide.trailingAnchor, constant: -10),
            bar.centerYAnchor.constraint(equalTo: view.centerYAnchor),
            bar.widthAnchor.constraint(equalToConstant: 96),

            eventLabel.leadingAnchor.constraint(equalTo: view.safeAreaLayoutGuide.leadingAnchor, constant: 12),
            eventLabel.trailingAnchor.constraint(equalTo: bar.leadingAnchor, constant: -10),
            eventLabel.topAnchor.constraint(equalTo: statusLabel.bottomAnchor, constant: 4),
            eventLabel.heightAnchor.constraint(equalToConstant: 18),

            statusLabel.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor, constant: 6),
            statusLabel.leadingAnchor.constraint(equalTo: view.safeAreaLayoutGuide.leadingAnchor, constant: 12),
            statusLabel.trailingAnchor.constraint(equalTo: bar.leadingAnchor, constant: -10),
            statusLabel.heightAnchor.constraint(equalToConstant: 26),

            scrollView.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            scrollView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            scrollView.trailingAnchor.constraint(equalTo: bar.leadingAnchor, constant: -8),
            scrollView.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor),
        ]

        applyLayout(landscape: UIScreen.main.bounds.width > UIScreen.main.bounds.height)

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
        applyLayout(landscape: size.width > size.height)
        resetZoom()
    }

    override func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        // A game that has just been started shows the capital.
        if needsFocusReset {
            view.layoutIfNeeded()
            resetZoom()
        }
    }

    override func viewWillTransition(to size: CGSize,
                                     with coordinator: UIViewControllerTransitionCoordinator) {
        super.viewWillTransition(to: size, with: coordinator)
        coordinator.animate(alongsideTransition: { _ in
            self.applyLayout(landscape: size.width > size.height)
            self.view.layoutIfNeeded()
            self.resetZoom()
        }, completion: nil)
    }

    /// Switch between the portrait and the landscape layout.
    ///
    /// The app is played in landscape, so the portrait layout is only a
    /// fallback (a split screen on an iPad, for example).
    private func applyLayout(landscape: Bool) {
        if let current = isLandscapeLayout {
            guard current != landscape else { return }
            NSLayoutConstraint.deactivate(current ? portraitConstraints : landscapeConstraints)
        }
        isLandscapeLayout = landscape
        bar.axis = landscape ? .vertical : .horizontal
        bar.distribution = landscape ? .fillEqually : .fillProportionally
        caption.numberOfLines = landscape ? 2 : 0
        caption.font = .systemFont(ofSize: landscape ? 10 : 11)
        NSLayoutConstraint.activate(landscape ? landscapeConstraints : portraitConstraints)
        view.setNeedsLayout()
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

        // Every tap on the map is handled here, not by the marker buttons:
        // the canvas picks the marker nearest to the touch.
        let tap = UITapGestureRecognizer(target: self, action: #selector(mapTapped(_:)))
        tap.delegate = self
        canvas.addGestureRecognizer(tap)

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
        // The canvas handles the tap, so the button must not swallow it.
        button.isUserInteractionEnabled = false
        canvas.addSubview(button)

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
        let fit = min(scrollView.bounds.width / size.width, scrollView.bounds.height / size.height)
        scrollView.minimumZoomScale = fit
        scrollView.maximumZoomScale = max(fit * 8, 4)

        if isLandscapeLayout == true {
            // Landscape: the map is shown at the full width of the screen and
            // the player scrolls vertically.  Pinching out still shows the
            // whole map (that is the minimum zoom).
            let scale = max(scrollView.bounds.width / size.width, fit)
            scrollView.zoomScale = scale
            scrollView.layoutIfNeeded()
            scrollView.contentOffset = offsetCentering(on: focusPoint(), scale: scale)
        } else {
            // Portrait: the whole map fits on the screen.
            scrollView.zoomScale = fit
            scrollView.layoutIfNeeded()
            let scaled = CGSize(width: size.width * fit, height: size.height * fit)
            scrollView.contentOffset = CGPoint(
                x: max(0, (scrollView.bounds.width - scaled.width) / 2),
                y: max(0, (scrollView.bounds.height - scaled.height) / 2))
        }
        needsFocusReset = false
    }

    /// The map point the view is centred on: the player's capital.
    private func focusPoint() -> CGPoint {
        guard let state = GameEngine.shared.state,
              let city = data?.cities.first(where: { city in
                  guard let cityState = GameEngine.shared.cityState(city.name) else { return false }
                  return cityState.isOwned && cityState.king == state.playerFaction
              }) else {
            return CGPoint(x: canvas.bounds.midX, y: canvas.bounds.midY)
        }
        return CGPoint(x: CGFloat(city.x), y: CGFloat(city.y))
    }

    /// The scroll offset that puts a map point in the middle of the view.
    private func offsetCentering(on point: CGPoint, scale: CGFloat) -> CGPoint {
        let scaled = CGSize(width: canvas.bounds.width * scale, height: canvas.bounds.height * scale)
        let maxX = max(0, scaled.width - scrollView.bounds.width)
        let maxY = max(0, scaled.height - scrollView.bounds.height)
        let x = max(0, min(maxX, point.x * scale - scrollView.bounds.width / 2))
        let y = max(0, min(maxY, point.y * scale - scrollView.bounds.height / 2))
        return CGPoint(x: x, y: y)
    }


    // MARK: - Refresh

    /// Redraw everything that depends on the game state.
    private func refresh() {
        guard let state = GameEngine.shared.state else {
            statusLabel.text = "尚未開始遊戲"
            return
        }

        // A new game starts on the capital: the map jumps there once the
        // screen is on screen.
        if state.playerFaction != lastFocusedFaction {
            lastFocusedFaction = state.playerFaction
            needsFocusReset = true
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
            // The canvas handles the tap, so the portrait must not swallow it.
            token.isUserInteractionEnabled = false
            canvas.addSubview(token)
            generalTokens[general.seq] = token
        }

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

    /// A tap on the map.
    ///
    /// The markers are only a few points across at the default zoom and they
    /// are close together, so the tap is not given to the button under the
    /// finger: the marker *nearest* to the touch wins.  That way a tap on a
    /// city icon always selects that city, even though a general portrait or
    /// a neighbouring city is only a few points away.
    @objc private func mapTapped(_ recognizer: UITapGestureRecognizer) {
        let point = recognizer.location(in: canvas)
        guard let target = nearestMarker(to: point) else {
            note("點擊了地圖空白處")
            return
        }
        switch target {
        case .city(let name):
            cityTapped(name)
        case .general(let seq):
            generalTapped(seq)
        }
    }

    /// The marker closest to a point on the map.
    private func nearestMarker(to point: CGPoint) -> MapTarget? {
        // The reach is measured on the screen: a marker that is more than
        // 24 screen points away is not hit by accident.
        let zoom = max(scrollView.zoomScale, 0.01)
        let reach = 24 / zoom

        var best: (distance: CGFloat, target: MapTarget)?
        func consider(_ distance: CGFloat, _ target: MapTarget) {
            guard distance <= reach else { return }
            if best == nil || distance < best!.distance {
                best = (distance, target)
            }
        }

        for (name, button) in cityButtons {
            let center = CGPoint(x: button.frame.midX, y: button.frame.midY)
            consider(center.distance(to: point), .city(name))
        }
        for (seq, token) in generalTokens {
            let center = CGPoint(x: token.frame.midX, y: token.frame.midY)
            consider(center.distance(to: point), .general(seq))
        }
        return best?.target
    }

    /// Remember what happened, so the player (and the UI test) can see it.
    private func note(_ text: String) {
        events.append(text)
        if events.count > 8 { events.removeFirst() }
        eventLabel.text = text
        eventLabel.accessibilityValue = events.joined(separator: " ｜ ")
        print("[sango2] \(text)")
    }

    private func generalTapped(_ seq: String) {
        guard let general = GameEngine.shared.general(seq: seq) else { return }
        guard general.faction == GameEngine.shared.state?.playerFaction else {
            note("敵方將領 \(general.name)")
            showAlert(title: general.name, message: "敵方將領。\n武 \(general.str)　智 \(general.intelligence)　體 \(general.hp)")
            return
        }
        if selectedGeneral?.seq == seq {
            selectedGeneral = nil
            note("取消選擇 \(general.name)")
        } else {
            selectedGeneral = general
            note("選擇 \(general.name)（\(general.city)，移動力 \(general.moves)）")
        }
        refresh()
    }

    private func cityTapped(_ name: String) {
        let selected = selectedGeneral
        if let selected = selected, reachable.contains(name) {
            note("\(selected.name) → \(name)")
            performMove(general: selected, to: name)
            return
        }
        note("查看 \(name)")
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
        switch outcome {
        case .moved(let path):
            note("\(general.name) 抵達 \(city)")
            animateTravel(path: path, general: general)
        case .captured(let city, let defender):
            selectedGeneral = nil
            note("\(general.name) 攻下 \(city)")
            showAlert(title: "攻下 \(city)",
                      message: "\(general.name) 攻破了 \(defender) 的守軍，\(city) 易主。")
        case .repelled(let city, _):
            note("\(general.name) 攻擊 \(city) 失敗")
            showAlert(title: "攻擊失敗",
                      message: "\(city) 的守軍挡住了 \(general.name) 的進攻。")
        case .rejected(let reason):
            note("無法移動：\(reason)")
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
    }

    // MARK: - UIGestureRecognizerDelegate

    /// The map can be scrolled and tapped at the same time.
    func gestureRecognizer(_ gestureRecognizer: UIGestureRecognizer,
                           shouldRecognizeSimultaneouslyWith other: UIGestureRecognizer) -> Bool {
        return true
    }
}

private extension CGPoint {
    /// Distance between two points.
    func distance(to other: CGPoint) -> CGFloat {
        let dx = x - other.x
        let dy = y - other.y
        return (dx * dx + dy * dy).squareRoot()
    }
}
