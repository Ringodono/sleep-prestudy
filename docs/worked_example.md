# Worked example (güncel, 9 Aralık 2026, v3 varsayılan)

**Kaynak:** `examples/subject8_placebo_vs_temazepam.json`. Yeniden üretmek için:
```
python -m sleeprc --age 66 --sex M compare ST7082J0-PSG.edf ST7081J0-PSG.edf --lights-off-a 23:20 --lights-off-b 23:53
```
**Kullanılacak yerler:** C6 kullanılabilirlik testi (Meva) ve final raporu. Bu belgenin 8 Aralık (v2.1) sürümündeki aralıklar ve proposal'daki eski sayılar (6 sa 05 dk) artık kullanılmaz.

**v2.1'den farkı:** Gösterilen değerler aynı. İki gece de hastane kaydı olduğu için iki kural setinde de pencere kaydın sonunda bitiyor. Değişen iki şey var: %90 aralıklar (v3 genişlikleri) ve zor gece eşiği (0,6109 → 0,6051). Bu katılımcı v3'ün eğitim verisinde yok; pencere bulucu ve evre modeli ilaç çalışmasının kişilerini hiç görmedi.

## Senaryo
Bir araştırmacı aynı katılımcının iki hastane PSG gecesini EDF olarak yüklüyor: biri plasebo, biri uyku ilacı (temazepam) sonrası. Katılımcı, Sleep-EDF telemetri çalışmasındaki 8 numaralı kişi (66 yaş, erkek).

## Ekranda görünenler

**Plasebo gecesi** (pencere 476 dk)

| Metrik | Değer | %90 aralık | Etiket (ekrandaki metin) |
|---|---|---|---|
| Toplam uyku süresi (TST) | 5 sa 50 dk | 5 sa 09 dk – 6 sa 30 dk | reliable: error range ±40.6 min is smaller than typical night-to-night change ±53.4 min |
| Uyku verimi (SE) | %73,5 | %65,2 – %81,8 | reliable: error range ±8.3 points is smaller than typical night-to-night change ±9.9 points |
| REM payı | %12,0 | %3,9 – %20,1 | interpret with caution: error range ±8.1 points is larger than typical night-to-night change ±6.0 points |
| N3 payı | %22,9 | %11,9 – %33,9 | interpret with caution: error range ±11.0 points is larger than typical night-to-night change ±4.8 points |
| SOL, WASO | 22 dk, 92 dk | | not eligible: natural night-to-night variation in this metric is as large as the metric itself |

**Zor gece uyarısı:** Plasebo gecesinde çıkıyor (ortalama entropi 0,611, eşik 0,605). Ekrandaki metin: "Hard night: the stage probabilities are unusually uncertain on this night. On the five-scorer test set, nights like this were also the ones where expert scorers disagreed most; interpret the stage-based metrics (REM, N3) with extra care." İlaç gecesinde uyarı yok (entropi 0,505).

**İlaç gecesi** (pencere 483 dk): TST 6 sa 29 dk (5 sa 48 dk – 7 sa 10 dk), SE %80,5, REM %8,4, N3 %21,8. Etiketler plasebo gecesiyle aynı.

**Karşılaştırma ekranı** (ilaç gecesi eksi plasebo gecesi):
- Ekrandaki metin: "Individual change interpretation has not been validated for this metric."
- **Neden:** Dondurulmuş C5 kuralı en az 5 anlamlı değişim istiyor. 22 kişilik ilaç çalışmasında TST'de yalnızca 3, SE'de 1 tane var.
- **Bireysel değişimin yerine gösterilen:** 22 kişilik pilot gruptan referans sonuç, ortalama TST değişimi **+22,8 dk (%95 GA +6,3 ile +39,3)**, ardından "This is a group average, not this participant's change." (v3 ile yeniden türetilen değer +22,0 dk; ekrandaki değer v2'den taşınan donmuş değer.)

## Hesaplanan ama kullanıcıya gösterilmeyenler
Uzman değerleri, aracın penceresinde hesaplandı.

| Plasebo gecesi | Araç | Uzman | Aralığın içinde mi? |
|---|---|---|---|
| TST | 5 sa 50 dk | 6 sa 28 dk | evet, sınırda (fark 39 dk, yarı genişlik 41 dk) |
| SE | %73,5 | %83,5 | **hayır** |
| REM | %12,0 | %14,3 | evet |
| N3 | %22,9 | %5,8 | **hayır**, büyük fark |

- **Okunuşu:** Zor gece uyarısının çıktığı gecede araç uykuyu az, N3'ü çok tahmin ediyor. N3'ün "dikkatli yorumla" etiketi ve zor gece uyarısı bu gece için doğru davranış. İlaç gecesinde dört metriğin hepsi aralığın içinde.
- **Bu kişinin değişimi:** TST'de araç +39 dk, uzmanlar +13 dk. Bireysel yorumun gösterilmemesinin doğru karar olduğunu bu örnek gösteriyor.
- **Grup değişimi (pilot, v2 tahmini):** araç +22,8 dk, uzmanlar +14,6 dk (−2,7 ile +31,9).

## C6 için doğru cevaplar (Meva)
1. **TST ve SE için:** "Güvenilir": hata aralığı, kişinin geceden geceye doğal değişiminden küçük.
2. **REM ve N3 için:** "Dikkatli yorumla": hata aralığı doğal değişimden büyük. Bu gece zor bir gece olduğu için ekstra dikkat gerekiyor.
3. **Kişisel değişim neden gösterilmiyor:** Araç, bu metrikte kişisel değişimi doğru yakalayıp yakalamadığını henüz yeterli örnekle test edemedi. Gösterilen sayı bu kişinin değil, 22 kişilik grubun ortalaması.

## Proposal'dan farklar (final raporunda belirtilecek)
- **Stager:** v1 yerine v2 stager kullanılıyor; gecelik düzeltme yok. Karar dış testlerden sonra verildi (`docs/rules/v21_default.md`).
- **Analiz penceresi:** Ürün, lights-off'tan son tahmin edilen uykudan 30 dk sonrasına kadar olan pencereyi kullanıyor. Pencere bulucu v3'te tüm kayıtla eğitildi (`docs/rules/v3_default.md`). Pilotta pencere uzmanın son uyku epoch'unda bitiyordu; bu bir sızmaydı ve düzeltildi (`docs/rules/protokol_v3.md`).
- **Aralıklar:** Üç geliştirme veri setinden (Sleep-EDF, UCDDB, DOD-H) eşit ağırlıkla hesaplandı.
- **Yeni özellikler:** zor gece göstergesi ve kalite kontrolü.
- **Kohort referansı:** v2'den taşındı (pilot pencereleri, v2 tahmini). v3 için yeniden türetilmedi.
