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

const isNative = Capacitor.isNativePlatform();
if (isNative) {
  /* Puan isteme: yerel eklenti ios/App/App/InAppReviewPlugin.swift (StoreKit). */
  const InAppReview = registerPlugin("InAppReview");
  window.TS_NATIVE = { Haptics, Preferences, NativePurchases, AdMob, InAppReview, Filesystem, Share, platform: Capacitor.getPlatform() };
  /* Satın almalar: StoreKit 2 (@capgo/native-purchases). Reklamlar: AdMob + Unity Ads (uyumlulaştırma). */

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
