# v2.1: varsayılan kural seti (8 Aralık 2026)

**Etiket:** `rules-v21-2026-12-08` · **Kod:** `sleeprc/rules_v21.py` (`scripts/freeze_v21.py` ile üretildi) · **Karar:** Erin Su Öz (koordinatör) · **Tür:** keşifsel (iki dış test görüldükten sonra karar verildi)

## Ne değişti?

| | v2 | **v2.1 (varsayılan)** |
|---|---|---|
| Stager | normalize edilmiş model + YASA | aynı |
| Gecelik düzeltme (ridge) | var | **yok**; `--correction` ile açılabilir |
| %90 yarı genişlik, TST / SE / REM / N3 | 44,8 / 7,6 / 7,8 / 7,7 | 51,3 / 8,1 / 7,5 / 8,7 |
| Etiketler | TST, SE reliable; REM, N3 caution; SOL, WASO not eligible | aynı |
| Değişim kuralı, C5, grup referansı | | aynı (zaten düzeltmesiz tahmine göre hesaplanmıştı) |
| Zor gece göstergesi | yok | **var** |

## Neden?
- **Kaymanın kaynağı düzeltmeydi.** Sleep-EDF'te eğitilen düzeltme, dış testlerde TST'de +14 ile +20 dk sapma üretiyordu. Düzeltmesiz v2'nin sapması UCDDB'de +0,8, DOD'de +1,0 dk; iki dış testte de C1'i geçiyor (`results/no_correction.txt`).
- **En güçlü referansla uyumlu.** DOD'deki 5 uzmanın uzlaşısı elimizdeki en güvenilir referans ve düzeltmesiz tahmin onunla uyuşuyor. Sleep-EDF ise her gece tek bir teknisyenin eski R&K kurallarıyla yaptığı puanlama; düzeltme o alışkanlığı öğreniyordu.
- **Daha az parça.** Daha az öğrenilmiş bileşen, yeni bir hastanede bozulabilecek daha az şey demek.

## Bedeli
- **C2 tasarımdan çıkarıldı.** C2 "gecelik düzeltme WASO sapmasını siler" diyordu. Sleep-EDF'te sağlanıyordu, ama dış testlerde zarar verdiği görüldü.
- **Sleep-EDF'te sapma:** düzeltmesiz TST sapması −10,4 dk (C1 Sleep-EDF'te kalıyor).
- **DOD'de aralıklar fazla geniş:** kapsam %100. Güvenli yönde, ama temkinli.

## Zor gece göstergesi
- **Kural:** Bir gecenin ortalama epoch belirsizliği (olasılıkların entropisi), Sleep-EDF gecelerinin 80. yüzdeliğini (0,6109) aşarsa raporda "zor gece" uyarısı çıkar. Uyarı REM ve N3'ün ekstra dikkatle yorumlanmasını söyler.
- **Sonuçlar** (`results/hard_night.txt`):

| Veri seti | İşaretlenen gece | TST mutlak hata, işaretli ve diğer | REM mutlak hata, işaretli ve diğer |
|---|---|---|---|
| Sleep-EDF | 31/153 | 33,4 / 20,4 dk | 5,9 / 3,0 |
| UCDDB (apne şüpheli) | 14/25 | 21,3 / 14,7 dk | 3,8 / 3,6 |
| DOD-H | 9/25 | 10,0 / 10,8 dk | 4,7 / 3,4 |

- **DOD'de:** İşaretli gecelerde uzmanlar kendi aralarında daha çok ayrışıyor. Uzman entropisi 0,33'e karşı 0,21 (p = 0,003); 5 uzman arasındaki TST SD'si 30,8'e karşı 15,3 dk (p = 0,12, anlamlı değil).
- **Yorum:** Gösterge, gecenin uzmanlar için de belirsiz olduğunu yakalıyor. v2 stager'ında Sleep-EDF hatalarını da ayırıyor (v1'de ayırmıyordu).
- **Kısıt:** İlişki DOD'de keşfedildi; eşik ise yalnızca Sleep-EDF'ten belirlendi.
