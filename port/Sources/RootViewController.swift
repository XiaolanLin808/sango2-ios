import UIKit

/// Tab container: the strategic map, the sprite gallery and the port notes.
final class RootViewController: UITabBarController {
    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .black

        let map = UINavigationController(rootViewController: MapViewController())
        map.tabBarItem = UITabBarItem(title: "地圖", image: UIImage(systemName: "map"), tag: 0)

        let gallery = UINavigationController(rootViewController: GalleryViewController())
        gallery.tabBarItem = UITabBarItem(title: "武將", image: UIImage(systemName: "person.2"), tag: 1)

        let info = UINavigationController(rootViewController: InfoViewController())
        info.tabBarItem = UITabBarItem(title: "資訊", image: UIImage(systemName: "info.circle"), tag: 2)

        viewControllers = [map, gallery, info]
    }
}
