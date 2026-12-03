import UIKit

@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?

    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?
    ) -> Bool {
        // The UI test starts every run with a clean slate ("-sango2.reset YES"),
        // otherwise the game would restore the save of the previous run and
        // skip the start screen.
        if UserDefaults.standard.bool(forKey: "sango2.reset") {
            GameEngine.shared.deleteSave()
        }
        let window = UIWindow(frame: UIScreen.main.bounds)
        window.rootViewController = RootViewController()
        window.makeKeyAndVisible()
        self.window = window
        return true
    }
}
