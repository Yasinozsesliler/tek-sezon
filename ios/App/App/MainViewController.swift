import UIKit
import Capacitor

/// Web görünümünün lastik gibi esnemesini (bounce) kapatır; menüler yerinde sabit kalır.
class MainViewController: CAPBridgeViewController {
    override func viewDidLoad() {
        super.viewDidLoad()
        if let sv = webView?.scrollView {
            sv.bounces = false
            sv.alwaysBounceVertical = false
            sv.alwaysBounceHorizontal = false
            sv.contentInsetAdjustmentBehavior = .never
        }
    }
}
