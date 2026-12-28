/* Tek Sezon — yerel köprü (Capacitor). Oyun window.TS_NATIVE üzerinden eklentilere ulaşır.
   Tarayıcıda hiçbir şey yapmaz. scripts/build-web.mjs bunu www/native.js olarak paketler. */
import { Capacitor, registerPlugin } from "@capacitor/core";
import { Preferences } from "@capacitor/preferences";
import { Haptics } from "@capacitor/haptics";
import { SplashScreen } from "@capacitor/splash-screen";
import { StatusBar, Style } from "@capacitor/status-bar";
import { App } from "@capacitor/app";
import { NativePurchases } from "@capgo/native-purchases";
import { AdMob } from "@capacitor-community/admob";
import { Filesystem } from "@capacitor/filesystem";
import { Share } from "@capacitor/share";
import { Purchases, PURCHASES_ARE_COMPLETED_BY_TYPE, STOREKIT_VERSION } from "@revenuecat/purchases-capacitor";
import { FirebaseAnalytics } from "@capacitor-firebase/analytics";
import { LocalNotifications } from "@capacitor/local-notifications";

const isNative = Capacitor.isNativePlatform();
if (isNative) {
  /* Puan isteme: yerel eklenti ios/App/App/InAppReviewPlugin.swift (StoreKit). */
  const InAppReview = registerPlugin("InAppReview");
  window.TS_NATIVE = { Haptics, Preferences, NativePurchases, AdMob, InAppReview, Filesystem, Share, LocalNotifications, platform: Capacitor.getPlatform() };
  /* Satın almalar: StoreKit 2 / Google Play Billing (@capgo/native-purchases). Reklamlar: AdMob + Unity Ads (uyumlulaştırma). */

  /* RevenueCat: yalnızca gözlemci (iOS ve Android). Satın almayı oyun kendisi yapar ve tamamlar; RevenueCat
     satışları, iadeleri ve geliri raporlar. Hiçbir ürünü tüketmez ya da onaylamaz. Hata ve zaman aşımı sessizce yutulur. */
  const RC_KEYS = { ios: "appl_SEggzaKVhIwmWdvOhExhsGwKGbq", android: "goog_LQiLNiQOBxFocdEAqlnFFNRQrPP" }; // açık SDK anahtarları (gizli değildir)
  const plat = Capacitor.getPlatform();
  let rcReady = false;
  const rcQuick = (p) => Promise.race([p, new Promise((r) => setTimeout(r, 4000))]).catch(() => undefined);
  if (RC_KEYS[plat]) {
    Purchases.configure({
      apiKey: RC_KEYS[plat],
      purchasesAreCompletedBy: plat === "ios"
        ? { type: PURCHASES_ARE_COMPLETED_BY_TYPE.MY_APP, storeKitVersion: STOREKIT_VERSION.STOREKIT_2 }
        : { type: PURCHASES_ARE_COMPLETED_BY_TYPE.MY_APP },
    }).then(() => { rcReady = true; setTimeout(() => window.TS_RC.sync(), 3000); }).catch(() => {});
  }
  window.TS_RC = {
    /* Bir satın alma tamamlandığında: iOS işlemi bildirir, Android Play'deki satın almaları eşitler. */
    record: (id) => (!rcReady ? undefined : plat === "ios" ? rcQuick(Purchases.recordPurchase({ productID: id })) : rcQuick(Purchases.syncPurchases())),
    /* Açılışta ve geri yüklemede: geçmiş satın almaları RevenueCat'e eşitler. */
    sync: () => (rcReady ? rcQuick(Purchases.syncPurchases()) : undefined),
  };

  /* Firebase Analytics: oyun window.TS_FB üzerinden olay gönderir; hatalar sessizce yutulur. */
  window.TS_FB = {
    ev: (name, params) => { try { FirebaseAnalytics.logEvent({ name, params: params || {} }).catch(() => {}); } catch (e) {} },
    up: (key, value) => { try { FirebaseAnalytics.setUserProperty({ key, value: String(value) }).catch(() => {}); } catch (e) {} },
    sc: (name) => { try { FirebaseAnalytics.setCurrentScreen({ screenName: String(name) }).catch(() => {}); } catch (e) {} },
  };

  /* Kayıt yedeği: localStorage'a yazılan oyun kayıtları Preferences'a da yazılır (iOS depolamayı temizlerse geri gelir). */
  const KEYS = /^(teksezon_|ts_)/;
  const ls = window.localStorage;
  const set0 = ls.setItem.bind(ls), rem0 = ls.removeItem.bind(ls);
  try {
    Storage.prototype.setItem = function (k, v) {
      set0.call(this, k, v);
      if (this === ls && KEYS.test(k)) Preferences.set({ key: k, value: String(v) }).catch(() => {});
    };
    Storage.prototype.removeItem = function (k) {
      rem0.call(this, k);
      if (this === ls && KEYS.test(k)) Preferences.remove({ key: k }).catch(() => {});
    };
  } catch (e) {}
  (async () => {
    try {
      const { keys } = await Preferences.keys();
      let restored = false;
      for (const k of keys) {
        if (!KEYS.test(k) || ls.getItem(k) != null) continue;
        const { value } = await Preferences.get({ key: k });
        if (value != null) { set0(k, value); restored = true; }
      }
      if (restored && !sessionStorage.getItem("ts_restored")) { sessionStorage.setItem("ts_restored", "1"); location.reload(); return; }
    } catch (e) {}
  })();

  StatusBar.setStyle({ style: Style.Dark }).catch(() => {});
  window.addEventListener("load", () => setTimeout(() => SplashScreen.hide().catch(() => {}), 250));
  /* Android geri tuşu: açık pencereyi kapat */
  App.addListener("backButton", () => {
    const x = document.querySelector(".phoneWrap .ph-x, .pof .pof-x, #fadX, .nmv button");
    if (x) x.click();
  }).catch(() => {});
}
