# v3: varsayılan kural seti (9 Aralık 2026)

**Etiket:** `rules-v3-2026-12-09` · **Kod:** `sleeprc/rules_v3.py`, `models/lgbm_eeg_eog_window_v3.txt` (`scripts/freeze_v3.py` ile üretildi) · **Karar:** Erin Su Öz (koordinatör) · **Durum:** DOD-O indirilmeden donduruldu; DOD-O tek seferlik onay testi.

## Ne değişti?

| | v2.1 | **v3 (varsayılan)** |
|---|---|---|
| Pencere bulucu | Sadece pilot pencereleriyle eğitilmiş v1 | **Tüm kayıtla eğitilmiş** (gündüz uyanıklık dahil), aynı ayarlar |
| Pencere kuralı | lights-off → son tahmin edilen uyku + 30 dk | aynı |
| Evre modeli | v2 (normalize model + YASA, 0,5) | aynı |
| Gecelik düzeltme | yok | yok |
| %90 yarı genişlik | 153 Sleep-EDF gecesi (sızmalı pencere) | **Sleep-EDF + UCDDB + DOD-H, eşit ağırlık**, dış döngü hataları, ürün penceresi |
| TST / SE / SOL / WASO / REM / N3 | 51,3 / 8,1 / 17,0 / 47,9 / 7,5 / 8,7 | 40,6 / 8,3 / 24,0 / 37,4 / 8,1 / 11,0 |
| Değişim eşiği | pilot pencereleri | 75 sağlıklı çift, ürün penceresi (TST 102,8 dk) |
| Zor gece eşiği | 0,6109 | 0,6051 (aynı kural: Sleep-EDF'in 80. yüzdeliği, ürün penceresi) |
| Etiketler | TST, SE reliable; REM, N3 caution; SOL, WASO not eligible | aynı |

## Neden?
- **Sızma denetimi (S1–S3).** v2.1'in Sleep-EDF sayıları, uzmanın son uyku epoch'una göre belirlenen pencereyle ölçülmüştü. Ürün penceresiyle ölçülünce pencere sonu 38 gecede 3 saatten fazla kayıyordu (`results/v3_baseline.txt`).
- **Pencere bulucu (adım 3a).** İç içe seçim, 14 aday arasından 10 dış katmanın 9'unda tüm kayıtla eğitilmiş bulucuyu seçti. Sleep-EDF dış döngü: pencere sonu sapması 97 → 47 dk, TST MAE 30,1 → 27,9 dk, WASO sapma/SD +49/101 → +30/76 dk (`results/v3_window.txt`).
- **Evre modeli (adım 3b).** Üç veri setinde iç içe seçim, 15 aday arasından çok merkezli eğitimi hiç seçmedi. Seçilen aday dış döngüde v2.1'i geçmedi (0,374 / 0,371). Evre modeli bu yüzden değişmedi (`results/v3_stager.txt`).
- **Aralıklar.** Yalnızca Sleep-EDF'ten hesaplanan aralıklar DOD-H'de %100 kapsıyordu, yani C3'ün %95 üst sınırını aşıyordu. Üç setin eşit ağırlıkla kullanılması hastane kayıtlarını daha iyi temsil ediyor.

## Aynı veride tutarlılık kontrolü (test değil)
v3 yarı genişliklerinin, türetildikleri dış döngü hatalarındaki kapsamı:

| | TST | SE | SOL | WASO | REM | N3 |
|---|---|---|---|---|---|---|
| Sleep-EDF | %81 | %87 | %96 | %78 | %90 | %93 |
| UCDDB | %92 | %88 | %84 | %96 | %88 | %76 |
| DOD-H | %100 | %100 | %96 | %96 | %92 | %100 |

## Kısıtlar
- UCDDB ve DOD-H daha önce görüldü. Bu setlerdeki sayılar keşifsel.
- Hastane kayıtları ışıklar açılınca bitiyor, bu yüzden pencere kuralı UCDDB ve DOD-H'de etkisiz. Kazanç uzun (ev) kayıtlarında.
- Kalan büyük hata: 17 Sleep-EDF gecesinde pencere hâlâ 3 saatten fazla kayıyor. Bunlar evre modelinin gündüz yanlış "uyku" tahminleri.
- C5 (bireysel değişim) ve kohort referansı v2'den taşındı. **9 Aralık'ta v3 ile yeniden türetildi** (`results/v3_telemetry.txt`). Kohort referansı neredeyse aynı çıktı (TST +22,0 [6,3, 37,6], taşınan değer +22,8 [6,3, 39,3]; diğer metriklerde fark en fazla 0,4). C5 yine doğrulanamadı, çünkü anlamlı değişim çok az. Bu yüzden `rules_v3` değiştirilmedi.
- İlaç çalışmasının tek gecelerinde v3 uykuyu az buluyor (TST −18,1 dk, SE −7,6 puan; SE kapsamı %57). DOD-O'da sapma ters yönde (+17,5 dk). Sapmanın yönü hasta grubuna göre değişiyor; kişi bazındaki değişimler ise iyi yakalanıyor (TST için r = 0,91). Bu veri daha önce görüldüğü için sonuç keşifsel.
- DOD-O, DOD-H ile aynı cihaz ve aynı ekipten geliyor, sadece kişiler farklı. Bu yüzden "aynı cihaz, yeni hasta grubu" testi.
