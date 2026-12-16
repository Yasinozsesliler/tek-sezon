# Tek Sezon — iOS'a çıkış rehberi (Mac gerekmez)

Altyapı Refmania (son-duduk) deposundakiyle aynı: GitHub Actions macOS makinesinde derler,
Apple'ın bulut imzalamasıyla imzalar ve App Store Connect'e (TestFlight) yükler.

- Paket kimliği (Bundle ID): `com.ozsstudio.teksezon`
- Uygulama adı: **Tek Sezon** · yalnızca iPhone · dikey ekran

## 1. Secret'ları ekle (bir kez, ~3 dk)

Refmania'da kullandığın **aynı 4 değer**. Depo → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**:

| Ad | Değer |
|---|---|
| `APPLE_TEAM_ID` | developer.apple.com → Membership → Team ID (10 karakter) |
| `ASC_KEY_ID` | App Store Connect API anahtarının Key ID'si |
| `ASC_ISSUER_ID` | Aynı sayfadaki Issuer ID |
| `ASC_KEY_P8_BASE64` | `AuthKey_XXXX.p8` dosyasının içeriği (olduğu gibi `-----BEGIN PRIVATE KEY-----` ile yapıştırabilirsin) |

GitHub secret'ları depolar arasında kopyalanamaz, değerleri tekrar girmen gerekiyor.

## 2. Paket kimliğini kaydet

Actions → **iOS setup (bundle ID kaydı)** → **Run workflow**. `com.ozsstudio.teksezon` Apple hesabına kaydedilir.

## 3. App Store Connect'te uygulamayı aç

appstoreconnect.apple.com → **Uygulamalar** → **+** → **Yeni Uygulama**
- Platform: iOS · Ad: `Tek Sezon: Futbolcu Kariyeri` (ad alınmışsa sonuna bir şey ekle)
- Birincil dil: Türkçe · Paket kimliği: `com.ozsstudio.teksezon` · SKU: `teksezon-ios-1`

## 4. Derle ve TestFlight'a yükle

Actions → **iOS release (TestFlight / App Store)** → **Run workflow** → sürüm `1.0.0`.
15–20 dk sonra yeşil tik; 10–30 dk sonra TestFlight'ta görünür ve iç test grubuna otomatik eklenir.

## Mağazaya çıkmadan önce yapılacaklar (sonraki adımlar)

- **Premium satın alma:** App Store Connect'te `tek_sezon_premium` (Non-Consumable) ürünü + RevenueCat projesi.
  Oyundaki `appl_REVENUECAT_IOS_KEY` gerçek anahtarla değiştirilecek.
- **AdMob:** Tek Sezon için AdMob'da iOS uygulaması + ödüllü ve geçiş reklam birimleri.
  `ios/App/App/Info.plist` içindeki `GADApplicationIdentifier` ve oyundaki test reklam kimlikleri değişecek, `testAds:false` yapılacak.
  O zamana kadar TestFlight'ta Google'ın **test reklamları** görünür.
- Gizlilik politikası + destek sayfası, mağaza metinleri ve ekran görüntüleri.

## Depo yapısı

- `web/` — oyunun kendisi (tek dosya `index.html` + görseller). Claude'daki artifact ile aynı.
- `scripts/build-web.mjs` — `web/` → `www/`: three.js ve fontları yerelleştirir (çevrimdışı çalışır), `native.js` köprüsünü ekler.
- `native/native.js` — Capacitor köprüsü: AdMob, RevenueCat, titreşim, kayıt yedeği (Preferences).
- `ios/` — Xcode projesi (Capacitor 8, Swift Package Manager).
