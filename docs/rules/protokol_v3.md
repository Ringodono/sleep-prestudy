# v3 geliştirme protokolü ve sızma denetimi (8 Aralık 2026)

**Karar:** Erin Su Öz (koordinatör) · **Durum:** DOD-O'ya hiç bakılmadan, geliştirme başlamadan önce yazıldı.

## 1. Sızma denetimi bulguları

| # | Bulgu | Ağırlık | Yer |
|---|---|---|---|
| S1 | Sleep-EDF'te pencerenin sonu **uzmanın** son uyku epoch'u + 30 dk. Ürün modelin tahminini kullanıyor. Pencere SE, SOL ve TST'ye doğrudan giriyor. Ayrıca v2'nin gece-içi normalizasyonu (`night_norm`) ve YASA olasılıkları da bu pencereye kırpılarak hesaplanmış | Ciddi | `src/quality.py` (edf_night), `src/v2_candidates.py`, `src/yasa_probs.py` |
| S2 | v1 stager yalnızca pencere içi epoch'larla eğitildi. Ürün ise pencereyi bu modelle ~20 saatlik kaydın tamamında arıyor. Gündüz yanlış "uyku" tahmini hiç test edilmedi | Orta | `scripts/train_default.py`, `sleeprc/report.py` |
| S3 | v2.1 yarı genişliği 153 gecenin hata kuantili. %91 kapsam aynı gecelerde ölçüldü (tanım gereği ~%91 çıkar) | Orta | `scripts/freeze_v21.py` |
| S4 | v2 adayları, kanal seçimi ve zor gece eşiği aynı Sleep-EDF OOF sonuçlarına bakılarak seçildi. İç içe LOPO hiç çalıştırılmadı | Düşük | `src/v2_candidates.py` |

**Sonuç:** Sleep-EDF sayıları (S1) sızmalı pencereyle, UCDDB ve DOD-H sayıları temiz ürün penceresiyle ölçüldü. Bu yüzden ikisi doğrudan karşılaştırılamaz. Dış testlerde görülen kaymanın bir kısmı bu farktan gelebilir.

**Temiz bulunanlar:** kişi bazlı GroupKFold, telemetry ve cassette kişilerinin ayrı olması, ridge düzeltmesinin OOF olasılıklarla fit edilmesi, YASA'nın Sleep-EDF ve DOD üzerinde eğitilmemiş olması (NSRR), lights-off'un sheet'ten gelmesi, DOD-O'ya hiç dokunulmamış olması.

## 2. Kararlar

| Karar | Seçim |
|---|---|
| Geliştirme verisi | **Sleep-EDF + UCDDB + DOD-H.** UCDDB ve DOD-H zaten görüldü; bunları geliştirmede kullanmak DOD-O'ya sızma yaratmaz. Bu setlerin sayıları bundan sonra yalnızca keşifsel olarak raporlanır |
| Onay testi | **DOD-O, tek seferlik.** Her şey dondurulup etiketlendikten sonra indirilir ve puanlanır. Sonuç ne çıkarsa raporlanır |
| DOD-O'nun yorumu | DOD-H ile aynı cihaz ve aynı ekip, farklı kişiler (apneli hastalar). Rapor "aynı cihaz, yeni hasta grubu" testi olarak yazılır, "yeni hastane" testi olarak değil |
| Değerlendirme penceresi | **Ürün penceresi**, UCDDB ve DOD-H planlarındakiyle aynı: lights-off'tan tahmin edilen son uyku + 30 dk'ya kadar. Uzman metrikleri de aynı pencerede hesaplanır |
| Özellikler | Tüm kayıt için yeniden çıkarılır. Normalizasyon ve YASA ürün penceresinde yapılır |
| Model seçimi | Değerlendirme kişi (dış setlerde gece) bazlı iç içe çapraz doğrulamayla yapılır. İç döngü seçer, dış döngü ölçer |
| Kapsam | Yarı genişlik her dış katmanda yalnızca eğitim kişilerinden hesaplanır, kapsam dışarıda bırakılan kişilerde ölçülür |

## 3. DOD-O için kurallar
- İndirme komutu dosyaları açmaz. Puanlamadan önce hiçbir hipnogram ya da sinyal ekrana getirilmez.
- Önce `blind` (uzman puanları okunmadan raporlar), sonra imzalı test planıyla bir kez `score`.
- Test planı DOD-H planının yapısında yazılır ve puanlamadan önce onaylanır.
