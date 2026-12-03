import UIKit

/// Root container: the strategic map, the general roster and the notes.
///
/// On a cold start the player first gets the faction picker; as soon as a
/// game is running the map takes over.
final class RootViewController: UITabBarController {

    private let mapController = MapViewController()

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .black

        let map = UINavigationController(rootViewController: mapController)
        map.tabBarItem = UITabBarItem(title: "地圖", image: UIImage(systemName: "map"), tag: 0)

        let gallery = UINavigationController(rootViewController: GeneralsViewController())
        gallery.tabBarItem = UITabBarItem(title: "武將", image: UIImage(systemName: "person.2"), tag: 1)

        let info = UINavigationController(rootViewController: InfoViewController())
        info.tabBarItem = UITabBarItem(title: "資訊", image: UIImage(systemName: "info.circle"), tag: 2)

        NotificationCenter.default.addObserver(self,
                                               selector: #selector(gameRestarted),
                                               name: .gameRestartRequested,
                                               object: nil)

        if GameEngine.shared.hasGame {
            viewControllers = [map, gallery, info]
        } else if ProcessInfo.processInfo.environment["SANGO2_AUTOSTART"] != nil {
            // CI takes a screenshot of the map without a human in the loop:
            // the environment variable starts the scenario right away and
            // selects a general, so the screenshot shows the map with the
            // reachable cities highlighted.
            startAutomatically()
        } else {
            showSetup()
        }
    }

    deinit {
        NotificationCenter.default.removeObserver(self)
    }

    /// Start the first playable faction and show the map.
    private func startAutomatically() {
        let factions = GameEngine.shared.playableFactions()
        guard let faction = factions.first else {
            showSetup()
            return
        }
        GameEngine.shared.newGame(playerFaction: faction.faction.name)
        if let general = GameEngine.shared.playerGenerals().first {
            GameEngine.shared.selectedGeneral = general
        }
        showMap()
    }

    @objc private func gameRestarted() {
        showSetup()
    }

    private func showSetup() {
        let setup = SetupViewController()
        setup.onStart = { [weak self] in
            self?.showMap()
        }
        let navigation = UINavigationController(rootViewController: setup)
        viewControllers = [navigation]
        selectedIndex = 0
    }

    private func showMap() {
        let map = UINavigationController(rootViewController: mapController)
        map.tabBarItem = UITabBarItem(title: "地圖", image: UIImage(systemName: "map"), tag: 0)

        let gallery = UINavigationController(rootViewController: GeneralsViewController())
        gallery.tabBarItem = UITabBarItem(title: "武將", image: UIImage(systemName: "person.2"), tag: 1)

        let info = UINavigationController(rootViewController: InfoViewController())
        info.tabBarItem = UITabBarItem(title: "資訊", image: UIImage(systemName: "info.circle"), tag: 2)

        viewControllers = [map, gallery, info]
        selectedIndex = 0
    }
}
