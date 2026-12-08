# Worked example (güncel, 8 Aralık 2026, v2 varsayılan)

**Kaynak:** `examples/subject8_placebo_vs_temazepam.json`. Yeniden üretmek için:
```
python -m sleeprc --age 66 --sex M compare ST7082J0-PSG.edf ST7081J0-PSG.edf --lights-off-a 23:20 --lights-off-b 23:53
```
**Kullanılacak yerler:** C6 kullanılabilirlik testi (Meva) ve final raporu. Proposal'daki eski sayılar (6 sa 05 dk, v1, düzeltilmemiş tahmin) artık kullanılmaz.

## Senaryo
Bir araştırmacı aynı katılımcının iki hastane PSG gecesini EDF olarak yüklüyor: biri plasebo, biri uyku ilacı (temazepam) sonrası. Katılımcı, Sleep-EDF telemetri çalışmasındaki 8 numaralı kişi (66 yaş, erkek).

## Ekranda görünenler

**Plasebo gecesi**

| Metrik | Değer | %90 aralık | Etiket (ekrandaki metin) |
|---|---|---|---|
| Toplam uyku süresi (TST) | 6 sa 03 dk | 5 sa 18 dk – 6 sa 47 dk | reliable: error range ±45 min is smaller than typical night-to-night change ±53 min |
| Uyku verimi (SE) | %74,8 | %67,2 – %82,4 | reliable: error range ±7.6 points is smaller than typical night-to-night change ±9.9 points |
| REM payı | %15,6 | %7,8 – %23,4 | interpret with caution: error range ±7.8 points is larger than typical night-to-night change ±6.0 points |
| N3 payı | %19,2 | %11,5 – %26,9 | interpret with caution |
| SOL, WASO | 19 dk, 82 dk | | not eligible: bu metriklerin geceden geceye doğal değişimi metriğin kendisi kadar büyük |

**Karşılaştırma ekranı** (ilaç gecesi eksi plasebo gecesi):
- Ekrandaki metin: "Individual change interpretation has not been validated for this metric."
- **Neden:** Dondurulmuş C5 kuralı en az 5 anlamlı değişim istiyor. 22 kişilik ilaç çalışmasında TST'de yalnızca 3, SE'de yalnızca 1 tane var.
- **Bireysel değişimin yerine gösterilen:** 22 kişilik pilot gruptan bir referans sonuç, "reference result from the 22-participant pilot cohort" etiketiyle: ortalama TST değişimi **+22,8 dk (95% GA +6,3 ile +39,3)**.

## Hesaplanan ama kullanıcıya gösterilmeyenler
- **Plasebo gecesinin uzman değerleri:** TST 6 sa 28 dk; aralığın içinde. REM %14,3; o da aralığın içinde.
- **Bu kişinin değişimi:** araç +40 dk, uzmanlar +13 dk. Araç bu kişide değişimi abartıyor. Bireysel yorumun gösterilmemesinin doğru bir karar olduğunu tam da bu örnek gösteriyor.
- **Grup değişimi:** araç +22,8 dk, uzmanlar +14,6 dk (−2,7 ile +31,9). Araç grup etkisini de biraz abartıyor; bu, dış testlerde gördüğümüz "uykuyu fazla bulma" eğilimiyle tutarlı.

## C6 için doğru cevaplar (Meva)
1. **TST ve SE için:** "Güvenilir": hata aralığı, kişinin geceden geceye doğal değişiminden küçük.
2. **REM ve N3 için:** "Dikkatli yorumla": hata aralığı doğal değişimden büyük.
3. **Kişisel değişim neden gösterilmiyor:** Araç, bu metrikte kişisel değişimi doğru yakalayıp yakalamadığını henüz yeterli örnekle test edemedi. Gösterilen sayı bu kişinin değil, 22 kişilik grubun ortalaması.

## Proposal'dan farklar (final raporunda belirtilecek)
- **Stager:** v1 yerine v2. Karar her iki dış testten sonra verildi; v2 her ölçüde daha iyiydi (`docs/reports/sonuclar_2026-12-08.pdf`).
- **Gösterilen değer:** Düzeltilmiş tahmin. Proposal'daki 6 sa 05 dk düzeltilmemiş tahmindi. Aralıklar düzeltilmiş tahmin üzerinden kalibre edildiği için doğru olan bu.
- **Analiz penceresi:** Ürün, son tahmin edilen uykudan 30 dk sonrasına kadar olan pencereyi kullanıyor. Pilotta pencere uzmanın son uyku epoch'unda bitiyordu. Bu yüzden sayılar deneydekilerden birkaç dakika farklı olabilir.
