import Foundation
import UIKit
import Capacitor
import FBSDKCoreKit

/// Meta SDK başlatma + uygulama olayları (yükleme ölçümü Meta reklamları için).
@objc(MetaEventsPlugin)
public class MetaEventsPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "MetaEventsPlugin"
    public let jsName = "MetaEvents"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "logEvent", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "logPurchase", returnType: CAPPluginReturnPromise)
    ]

    private var on: Bool {
        let id = Bundle.main.object(forInfoDictionaryKey: "FacebookAppID") as? String ?? ""
        return !id.isEmpty && !id.hasPrefix("$")
    }

    override public func load() {
        guard on else { return }
        DispatchQueue.main.async {
            ApplicationDelegate.shared.application(UIApplication.shared, didFinishLaunchingWithOptions: nil)
            AppEvents.shared.activateApp()
        }
        NotificationCenter.default.addObserver(forName: UIApplication.didBecomeActiveNotification, object: nil, queue: .main) { _ in
            AppEvents.shared.activateApp()
        }
    }

    @objc func logEvent(_ call: CAPPluginCall) {
        guard on else { call.resolve(); return }
        guard let name = call.getString("name"), !name.isEmpty else { call.reject("name gerekli"); return }
        var params: [AppEvents.ParameterName: Any] = [:]
        if let p = call.getObject("params") { for (k, v) in p { params[AppEvents.ParameterName(k)] = v } }
        let ev = AppEvents.Name(name)
        DispatchQueue.main.async {
            if let v = call.getDouble("value") { AppEvents.shared.logEvent(ev, valueToSum: v, parameters: params) }
            else { AppEvents.shared.logEvent(ev, parameters: params) }
            call.resolve()
        }
    }

    @objc func logPurchase(_ call: CAPPluginCall) {
        guard on else { call.resolve(); return }
        let amount = call.getDouble("amount") ?? 0
        let currency = call.getString("currency") ?? "USD"
        var params: [AppEvents.ParameterName: Any] = [:]
        if let id = call.getString("productId") { params[.contentID] = id }
        DispatchQueue.main.async {
            AppEvents.shared.logPurchase(amount: amount, currency: currency, parameters: params)
            call.resolve()
        }
    }
}
