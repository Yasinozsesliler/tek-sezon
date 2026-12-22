# Tek Sezon'u Google Play'e çıkarma rehberi

Teknik hazırlık bitti:
- Android projesi (`android/`), paket adı `com.ozsstudio.teksezon`. Test derlemesi başarılı.
- Google Play satın alma (Play Billing): iOS ile aynı ürün kimlikleri.
- AdMob Android: uygulama `ca-app-pub-6387108639379747~1217175758`, geçiş ve ödüllü reklam birimleri.
- Puan isteme (Play In-App Review), gol videosu kaydet/paylaş.
- Türkçe ve İngilizce mağaza metinleri, 7 telefon ekran görüntüsü, 512×512 simge, 1024×500 öne çıkan grafik (`fastlane/play/`).

Yanında 🤖 olan adımları, anahtarlar eklendikten sonra Claude çalıştırabilir.

---

## 0. Önemli kural: 14 gün kapalı test

OZS Studio kişisel bir geliştirici hesabı. Google bu hesaplarda her yeni uygulama için şunu şart koşuyor:
- Uygulama, **en az 12 test kullanıcısıyla 14 gün boyunca kapalı testte** kalmalı.
- Bu süre dolmadan "Üretim" başvurusu yapılamıyor.

Plan: **Dahili test → Kapalı test (12 kişi, 14 gün) → Üretim.**
Refmania'nın kapalı test listesini (e-posta listesi) Tek Sezon için de kullanabilirsin.

## 1. Uygulamayı oluştur

Play Console → **Uygulama oluştur**:
- Uygulama adı: `Tek Sezon: Futbolcu Kariyeri`
- Varsayılan dil: **Türkçe – tr-TR**
- Uygulama veya oyun: **Oyun**
- Ücretsiz veya ücretli: **Ücretsiz**
- Beyanları onayla → **Uygulama oluştur**

## 2. İmza anahtarını GitHub'a ekle

Claude'un gönderdiği `tek-sezon-android-anahtar.zip` içindeki **OKU-BENI.txt** dosyasına bak.
GitHub → `Yasinozsesliler/tek-sezon` → **Settings → Secrets and variables → Actions → New repository secret**:

| Name | Değer |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | `ANDROID_KEYSTORE_BASE64.txt` dosyasının tamamı |
| `ANDROID_KEYSTORE_PASSWORD` | `ANDROID_KEYSTORE_PASSWORD.txt` dosyasının içeriği |

Zip'i güvenli bir yerde sakla.

## 3. Otomatik yükleme izni (servis hesabı)

Refmania için kurduğun `play-upload` servis hesabını kullanabilirsin:
1. Play Console → **Kullanıcılar ve izinler** → servis hesabının e-postası → **Uygulama izinleri → Tek Sezon**'u ekle.
   İzinler: "Test kanallarında yayınla", "Üretimde yayınla", "Mağaza girişini yönet", "Uygulama içi ürünleri yönet".
2. GitHub → `tek-sezon` Secrets → `PLAY_SERVICE_ACCOUNT_JSON` → servis hesabının JSON anahtarının **tüm içeriği**.
   JSON dosyası elinde yoksa: Google Cloud → IAM → Hizmet hesapları → `play-upload` → **Anahtarlar → Yeni anahtar → JSON**.

## 4. İlk derlemeyi elle yükle (yalnızca bir kez) 🤖

Google, yeni bir uygulamanın **ilk** derlemesinin Play Console'dan elle yüklenmesini istiyor.
1. 🤖 GitHub → **Actions → Android release (Google Play) → Run workflow**, `version: 1.2.1`.
2. Bitince depo → **Releases** → `android-v1.2.1-…` → `.aab` dosyasını indir.
3. Play Console → **Test et ve yayınla → Test → Dahili test → Yeni sürüm oluştur**.
4. "Google Play Uygulama İmzalama" sorulursa **"Google tarafından oluşturulan anahtarı kullan"**.
5. `.aab` dosyasını yükle → sürüm notu → **Kaydet ve yayınla**.
6. **Test kullanıcıları** sekmesinde kendini ekle, katılım bağlantısıyla telefonuna kur.

## 5. Uygulama içi ürünler 🤖

İlk derleme yüklendikten sonra 🤖 **Actions → Google Play in-app products → sync** çalışır ve şu 4 ürünü oluşturup etkinleştirir
(iOS ile aynı kimlikler, fiyatlar `scripts/asc_iap.py`'den okunur):

| Ürün kimliği | Ad | Fiyat |
|---|---|---|
| `tek_sezon_premium` | Tek Sezon Premium | 2,99 USD |
| `tek_sezon_pass_s1` | Sezon 1 Pass | 2,99 USD |
| `tek_sezon_pass_s1_plus` | Sezon 1 Pass+ | 5,99 USD |
| `tek_sezon_bundle_s1` | Başlangıç Paketi | 4,99 USD |

Satın almayı ücretsiz denemek için: Play Console → **Ayarlar → Lisans testi** → kendi Gmail adresini ekle.

## 6. Mağaza sayfası 🤖

Servis hesabı eklendiyse iş akışı `listing: true` ile metinleri ve görselleri yükler.
Dosyaları yeniden üretmek için: `python3 scripts/play-feature.py && python3 scripts/play-store.py`

Mağaza ayarları (elle):
- Kategori: **Oyun → Spor**
- E-posta: `yasinozsesliler@icloud.com`
- Web sitesi: `https://ozsstudio.vercel.app/tek-sezon/support.html`

## 7. Uygulama içeriği beyanları (Play Console → Politika → Uygulama içeriği)

| Bölüm | Cevap |
|---|---|
| Gizlilik politikası | `https://ozsstudio.vercel.app/tek-sezon/privacy.html` |
| Uygulama erişimi | Tüm işlevler özel erişim gerekmeden kullanılabilir |
| Reklamlar | **Evet, uygulamam reklam içeriyor** (AdMob; Unity Ads arabuluculuğu) |
| İçerik derecelendirmesi | Kategori: **Oyun**. Şiddet, cinsellik, küfür, uyuşturucu: Hayır. Kumar: Hayır. Kullanıcılar etkileşim kuruyor mu: Hayır (oyundaki sosyal medya kurgusal). Dijital ürün satın alma: **Evet**. Konum paylaşımı: Hayır. |
| Hedef kitle | **13–15, 16–17, 18 ve üzeri** |
| Haber uygulaması | Hayır |
| Reklam kimliği | **Evet**, reklam için kullanılıyor |
| Veri güvenliği | Aşağıda |

**Veri güvenliği** (reklam SDK'sı nedeniyle; oyunun kendisi sunucuya veri göndermez):
- Veri toplanıyor mu: **Evet**. Aktarımda şifreleniyor: **Evet**. Silme isteği: oyun verileri yalnızca cihazda, uygulama silinince gider.
- **Konum → Yaklaşık konum**: toplanıyor ve paylaşılıyor, amaç: Reklam veya pazarlama, Analiz.
- **Uygulama etkinliği → Uygulama etkileşimleri**: toplanıyor ve paylaşılıyor, amaç: Reklam, Analiz.
- **Uygulama bilgileri ve performans → Kilitlenme günlükleri, Teşhis**: toplanıyor ve paylaşılıyor, amaç: Analiz, Reklam.
- **Cihaz veya diğer kimlikler**: toplanıyor ve paylaşılıyor, amaç: Reklam, Analiz, Sahtekarlığı önleme.
- Hepsi için: kullanıcıya bağlı değil, işleme isteğe bağlı değil (reklam için gerekli).
- Satın almaları Google Play işler; ödeme bilgisi toplanmıyor.

## 8. Kapalı test (12 kişi, 14 gün) → Üretim

1. **Test → Kapalı test → Kanal oluştur** (ör. "Beta"), en az 12 test kullanıcısı ekle.
2. 🤖 İş akışını `track: alpha` ile çalıştır, ya da dahili testteki sürümü kapalı teste yükselt.
3. Test edenler uygulamayı kurmalı ve **14 gün** katılımcı kalmalı.
4. 14 gün dolunca **Kontrol paneli → Üretim erişimi için başvur**.
5. Onaydan sonra 🤖 `track: production`, `status: completed` ile yayınla.

## Unity Ads (Android)

AdMob Android'de tek başına çalışıyor. Unity Ads arabuluculuğu için Unity Dashboard'da Tek Sezon projesinin
Android Game ID'si ve Android reklam yerleşimleri (geçiş, ödüllü) AdMob'daki Android arabuluculuk gruplarına bağlanmalı.
Unity'ye giriş yapınca Claude bunu kurabilir. Gradle'da Unity adaptörü zaten ekli.
