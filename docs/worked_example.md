# Worked example (güncel, 8 Aralık 2026, v2.1 varsayılan)

**Kaynak:** `examples/subject8_placebo_vs_temazepam.json`. Yeniden üretmek için:
```
python -m sleeprc --age 66 --sex M compare ST7082J0-PSG.edf ST7081J0-PSG.edf --lights-off-a 23:20 --lights-off-b 23:53
```
**Kullanılacak yerler:** C6 kullanılabilirlik testi (Meva) ve final raporu. Proposal'daki eski sayılar (6 sa 05 dk) ve bu belgenin önceki v2 sürümündeki sayılar (6 sa 03 dk) artık kullanılmaz.

## Senaryo
Bir araştırmacı aynı katılımcının iki hastane PSG gecesini EDF olarak yüklüyor: biri plasebo, biri uyku ilacı (temazepam) sonrası. Katılımcı, Sleep-EDF telemetri çalışmasındaki 8 numaralı kişi (66 yaş, erkek).

## Ekranda görünenler

**Plasebo gecesi**

| Metrik | Değer | %90 aralık | Etiket (ekrandaki metin) |
|---|---|---|---|
| Toplam uyku süresi (TST) | 5 sa 50 dk | 4 sa 58 dk – 6 sa 41 dk | reliable: error range ±51 min is smaller than typical night-to-night change ±53 min |
| Uyku verimi (SE) | %73,5 | %65,4 – %81,6 | reliable: error range ±8.1 points is smaller than typical night-to-night change ±9.9 points |
| REM payı | %12,0 | %4,5 – %19,5 | interpret with caution: error range ±7.5 points is larger than typical night-to-night change ±6.0 points |
| N3 payı | %22,9 | %14,2 – %31,6 | interpret with caution: error range ±8.7 points is larger than typical night-to-night change ±4.8 points |
| SOL, WASO | 22 dk, 92 dk | | not eligible: bu metriklerin geceden geceye doğal değişimi metriğin kendisi kadar büyük |

**Zor gece uyarısı:** Bu gece eşiğin tam sınırında ve uyarı çıkıyor (ortalama entropi 0,6111, eşik 0,6109). Ekrandaki metin: "Hard night: the stage probabilities are unusually uncertain on this night… interpret the stage-based metrics (REM, N3) with extra care." İlaç gecesinde uyarı yok.

**Karşılaştırma ekranı** (ilaç gecesi eksi plasebo gecesi):
- Ekrandaki metin: "Individual change interpretation has not been validated for this metric."
- **Neden:** Dondurulmuş C5 kuralı en az 5 anlamlı değişim istiyor. 22 kişilik ilaç çalışmasında TST'de yalnızca 3, SE'de 1 tane var.
- **Bireysel değişimin yerine gösterilen:** 22 kişilik pilot gruptan referans sonuç, ortalama TST değişimi **+22,8 dk (95% GA +6,3 ile +39,3)**.

## Hesaplanan ama kullanıcıya gösterilmeyenler
- **Plasebo gecesinin uzman değerleri:** TST 6 sa 28 dk ve REM %14,3; ikisi de aralığın içinde.
- **Bu kişinin değişimi:** araç +39 dk, uzmanlar +13 dk. Bireysel yorumun gösterilmemesinin doğru karar olduğunu bu örnek gösteriyor.
- **Grup değişimi:** araç +22,8 dk, uzmanlar +14,6 dk (−2,7 ile +31,9).

## C6 için doğru cevaplar (Meva)
1. **TST ve SE için:** "Güvenilir": hata aralığı, kişinin geceden geceye doğal değişiminden küçük.
2. **REM ve N3 için:** "Dikkatli yorumla": hata aralığı doğal değişimden büyük. Bu gece zor bir gece olduğu için ekstra dikkat gerekiyor.
3. **Kişisel değişim neden gösterilmiyor:** Araç, bu metrikte kişisel değişimi doğru yakalayıp yakalamadığını henüz yeterli örnekle test edemedi. Gösterilen sayı bu kişinin değil, 22 kişilik grubun ortalaması.

## Proposal'dan farklar (final raporunda belirtilecek)
- **Stager:** v1 yerine v2 stager kullanılıyor; gecelik düzeltme yok (v2.1, `docs/rules/v21_default.md`). İki karar da dış testlerden sonra verildi.
- **Yeni özellikler:** zor gece göstergesi ve kalite kontrolü.
- **Analiz penceresi:** Ürün, son tahmin edilen uykudan 30 dk sonrasına kadar olan pencereyi kullanıyor. Pilotta pencere uzmanın son uyku epoch'unda bitiyordu. Bu yüzden sayılar deney tablolarından birkaç dakika farklı olabilir.
