# Görev: orantılı sapma analizi (Esma)

**Verilen:** 8 Aralık 2026, Erin (koordinatör) · **Teslim:** 11 Aralık Perşembe akşamı · **Sonucu koyacağın yer:** `docs/test_plan/oransal_sapma_sonuc.md` (grafikler aynı klasöre)

## Soru
Aracın hatası gecenin kendisine bağlı mı? Örneğin az uyuyan kişilerde TST hatası daha mı büyük, ya da yönü mü değişiyor?

Bağlıysa, şu an kullandığımız "metrik başına tek genişlikli aralık" bazı gecelerde gereğinden dar, bazılarında gereğinden geniş kalır. Bu, ölçüm sistemi analizinin (IE) tam olarak cevaplaması gereken bir soru.

## Veri
**Dosya:** `results/per_night_v2.csv`. Excel'de açılabilir; her satır bir gece ve bir metrik.

| Sütun | Anlamı |
|---|---|
| `dataset` | `sleepedf` (153 gece), `ucddb` (25), `dod` (25) |
| `metric` | TST, SE, SOL, WASO, REM, N3 |
| `variant` | `correction` = şu anki ürün (v2 + düzeltme); `none` = düzeltmesiz v2 |
| `expert` | Uzmanın değeri (DOD'de 5 uzmanın uzlaşısı) |
| `estimate` | Aracın değeri |
| `error` | estimate − expert |
| `half_width` | Aracın %90 aralığının yarı genişliği |

**Öncelik:** TST ve SE, iki variant da, üç veri seti ayrı ayrı.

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
- Dış testlerde düzeltmesiz v2'nin sapması neredeyse sıfır çıktı (TST +1 dk). Düzeltmeli ürünün sapması ise +14 ile +20 dk arasındaydı (`results/no_correction.txt`). Hangi variantın varsayılan olacağına karar vermemize senin analizin de yardım edecek.
- DOD'de 5 uzman aynı gecenin TST'si için kendi aralarında ortalama yaklaşık 49 dk ayrışıyor (en yüksek ile en düşük değer arası; `results/dod_human_uncertainty.txt`).

**Kaynak:** Bland, J. M., and Altman, D. G. (1999). Measuring agreement in method comparison studies. *Statistical Methods in Medical Research*, 8(2), 135–160.
