# Görev: orantılı sapma analizi (Esma)

**Verilen:** 8 Aralık 2026, Erin (koordinatör) · **Güncellendi:** 9 Aralık 2026 (v3'e geçildi, veri dosyası değişti) · **Teslim:** 11 Aralık Perşembe akşamı · **Sonucu koyacağın yer:** `docs/test_plan/oransal_sapma_sonuc.md` (grafikler aynı klasöre)

> **9 Aralık güncellemesi:** Analiz **v3** (yeni varsayılan ürün, `docs/rules/v3_default.md`) için yapılır. Eski dosya `results/per_night_v2.csv` **kullanılmamalı**: Sleep-EDF satırları sızmalı pencereyle üretilmişti (`docs/rules/protokol_v3.md`, S1) ve DOD-H'de 2 gecede hizalama hatası vardı (`docs/test_plan/dodo_plan.md`, Ek 1). Yeni dosya: `results/per_night_v3.csv`.

## Soru
Aracın hatası gecenin kendisine bağlı mı? Örneğin az uyuyan kişilerde TST hatası daha mı büyük, ya da yönü mü değişiyor?

Bağlıysa, şu an kullandığımız "metrik başına tek genişlikli aralık" bazı gecelerde gereğinden dar, bazılarında gereğinden geniş kalır. Bu, ölçüm sistemi analizinin (IE) tam olarak cevaplaması gereken bir soru.

## Veri
**Dosya:** `results/per_night_v3.csv` (`src/export_per_night_v3.py` ile üretildi). Excel'de açılabilir; her satır bir gece ve bir metrik.

| Sütun | Anlamı |
|---|---|
| `dataset` | `sleepedf` (153 gece, 78 kişi), `ucddb` (25), `dod` (DOD-H, 25); puanlamadan sonra `dodo` (DOD-O, 54) eklenecek |
| `person`, `night` | Kişi ve gece. Sleep-EDF'te çoğu kişinin 2 gecesi var; diğer setlerde her kişi tek gece (`night` = 1) |
| `metric` | TST, SE, SOL, WASO, REM, N3 |
| `variant` | `v3` = şu anki ürün (tüm geceyle eğitilmiş pencere bulucu, düzeltme yok); `v2.1` = aynı model, eski pencere kuralı |
| `expert` | Uzmanın değeri, aracın penceresinde (DOD'de 5 uzmanın uzlaşısı) |
| `estimate` | Aracın değeri |
| `error` | estimate − expert |
| `half_width` | O variant'ın donmuş %90 aralığının yarı genişliği |

Sleep-EDF değerleri kişi bazlı çapraz doğrulamadan (test kişisi modeli hiç görmedi). UCDDB ve DOD-H daha önce görüldü, sonuçları keşifsel. DOD-O tek temiz test seti; satırları gelince ayrıca raporla.

**Öncelik:** TST ve SE, iki variant da, veri setleri ayrı ayrı. Sleep-EDF'te aynı kişinin iki gecesi bağımsız değil; regresyonda bunu kısıt olarak not etmen yeterli.

## Yöntem: regresyon tabanlı Bland–Altman (Bland ve Altman, 1999)
1. **Orantılı sapma:** x = (expert + estimate) / 2, y = error. y'yi x'e doğrusal regresyonla bağla. Eğim 0'dan anlamlı derecede farklıysa (eğimin %95 güven aralığı 0'ı içermiyorsa) orantılı sapma var demektir.
2. **Değişen yayılım:** 1. adımdaki regresyonun artıklarının mutlak değerini (|artık|) x'e regresyonla bağla. Eğim anlamlıysa hata yayılımı gecenin uzunluğuyla değişiyor demektir.
3. **Grafik:** Her veri seti için Bland–Altman grafiği. Klasik sabit sınırları çiz; 1. ve 2. adımda anlamlı bir şey çıktıysa regresyon tabanlı sınırları da çiz.
4. **Aralık kontrolü:** Gecelerin kaçında |error| ≤ half_width? Bunu x'in alt yarısı ve üst yarısı için ayrı ayrı hesapla. Örneğin kısa uyku gecelerinde kapsam düşüyor mu?

Araç serbest: Excel (doğrusal regresyon: Veri Çözümleme eklentisi) ya da Python. Yardım gerekirse Erin'e yaz.

## Teslim edilecekler
- **Tablo:** Metrik × veri seti × variant için eğim, eğimin %95 güven aralığı ve yorum. Yorum üçünden biri: "orantılı sapma yok", "orantılı sapma var" ya da "yayılım değişiyor".
- **Grafikler:** TST ve SE için 3 veri seti × 2 variant = 12 grafik (ya da tek bir sayfada küçük çoklu grafik).
- **Öneri (2–3 cümle):** Tek genişlikli aralık yeterli mi, yoksa genişlik gecenin uzunluğuna göre mi değişmeli?

## Arka plan: neden şimdi önemli?
- v3'ün aralıkları metrik başına tek genişlikli (örneğin TST ±40,6 dk) ve üç veri setinden eşit ağırlıkla hesaplandı. Senin analizin bu genişliğin gecenin uzunluğuna göre değişmesi gerekip gerekmediğini söyleyecek.
- Sleep-EDF'te pencere bazı gecelerde hâlâ fazla uzuyor ve TST hatası büyüyor (`results/v3_window.txt`). Bu geceler grafikte uç değer olarak görünebilir; varsa ayrıca belirt.
- Düzeltmeli/düzeltmesiz v2 sorusu kapandı: düzeltme dış testlerde sapma ürettiği için ürün düzeltmesiz (`docs/rules/v21_default.md`).
- DOD'de 5 uzman aynı gecenin TST'si için kendi aralarında ortalama yaklaşık 49 dk ayrışıyor (en yüksek ile en düşük değer arası; `results/dod_human_uncertainty.txt`).

**Kaynak:** Bland, J. M., and Altman, D. G. (1999). Measuring agreement in method comparison studies. *Statistical Methods in Medical Research*, 8(2), 135–160.
