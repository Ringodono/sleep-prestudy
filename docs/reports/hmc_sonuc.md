# HMC yeni hastane testi sonuçları (9 Aralık 2026)

**Ne test edildi?** v3 (`rules-v3-2026-12-09`), HMC'ye bakılmadan dondurulmuştu. Plan `docs/test_plan/hmc_plan.md`, onay etiketi `plan-hmc-approved-2026-12-09`; kör raporların etiketi `hmc-blind-2026-12-09`. Ham çıktı `results/hmc/score.txt`.

**Veri:** Haaglanden Medisch Centrum (Hollanda), 2018. 151 karışık uyku bozukluğu hastası, SOMNOmedics cihazı, AASM 2.4, tek puanlama. Projenin hiçbir aşamasında kullanılmadı. Bu, v3'ün ilk "yeni hastane, yeni cihaz" testi. Kanallar C3-M2 ve E1−E2, birim µV. 151 gecenin hepsi kalite kontrolünden geçti.

## Ana sonuç: v3, kalibrasyonsuz

| Metrik | Sapma | Hata SD | Kişi içi SD | C1 | Kapsam [%95 GA] | C3 (%80–95) | C4 (≥%85) |
|---|---|---|---|---|---|---|---|
| TST | −18,9 dk | 37,3 | 53,4 | **kaldı** (sapma) | %81 [75, 87] | **geçti** | %87 **geçti** |
| SE | −4,1 puan | 7,9 | 9,9 | **kaldı** (sapma) | %75 [68, 82] | **kaldı** | %82 **kaldı** |
| SOL | +3,1 dk | 10,2 | 22,4 | | %94 [89, 97] | geçti | |
| WASO | +18,6 dk | 32,0 | 93,9 | | %83 [76, 88] | geçti | |
| REM | +2,8 puan | 4,0 | 6,0 | | %90 [84, 94] | geçti | |
| N3 | −10,1 puan | 7,1 | 4,8 | | %64 [56, 71] | **kaldı** | |

## Epoch düzeyi (betimsel)
- **Uyum:** 0,738. DOD-O'da 0,839, DOD-H'de 0,870 idi.
- **Satırlar teknisyen, sütunlar model, satır yüzdesi:**

| | W | N1 | N2 | N3 | REM |
|---|---|---|---|---|---|
| W | **93,4** | 3,4 | 1,6 | 0,0 | 1,5 |
| N1 | 37,7 | **29,1** | 19,3 | 0,1 | 13,9 |
| N2 | 4,6 | 6,3 | **85,2** | 0,7 | 3,3 |
| N3 | 0,8 | 0,1 | 50,0 | **48,9** | 0,2 |
| REM | 3,5 | 2,2 | 5,5 | 0,0 | **88,8** |

- **Sapmanın kaynağı:** Teknisyenlerin N1 dediği epoch'ların %38'ine model "uyanık" diyor. Uykunun eksik bulunmasının (TST −18,9 dk) ana nedeni bu.
- **N3:** Teknisyenlerin N3'ünün yarısı N2 olarak tahmin ediliyor. Bu grupta N3 payı yüksek (epoch'ların %19'u). N3 sınırı (yavaş dalga genliği) cihaz ve hastaneye göre değişiyor; v3'ün N3'e "caution" etiketi vermesinin sebebi de bu.

## Zor gece göstergesi (betimsel)
- 151 gecenin 90'ı işaretlendi (%60). Sleep-EDF'ten türetilen eşik bu hasta grubu için düşük kalıyor.
- Yine de ayırt ediyor: TST mutlak hatası işaretli gecelerde 37,6 dk, diğerlerinde 16,4 dk (p < 0,001). REM için 4,3'e karşı 3,2 (p = 0,089).

## Önceden belirlenmiş ek analiz: yerel kalibrasyon (1000 bölünme)

| | k = 5: C1 / C3 / C4 | k = 15: C1 / C3 / C4 |
|---|---|---|
| TST | %53 / %87 / %88 | **%67 / %96 / %98** |
| SE | %50 / %76 / %41 | **%63 / %87 / %63** |

- Kalibrasyon sapmayı siliyor (TST +0,4 dk). 15 gece, 5 geceden belirgin biçimde daha kararlı. Bu, DOD-O'dan sonra keşifsel olarak öne sürülen "yaklaşık 15 gece" önerisini temiz bir veride destekliyor.

## İkincil: v2.1 (betimsel)
- Aynı evre modeli olduğu için sapma ve SD aynı. Aralıklar daha geniş olduğundan TST kapsamı %86. N3 kapsamı ise %49'a düşüyor, çünkü v2.1'in N3 aralığı daha dar.

## Değerlendirme
- **v3 yeni hastanede TST için C3 ve C4'ü geçti, C1'i sapma yüzünden kaçırdı.** SE kriterleri geçemedi.
- **Sapmanın yönü yine gruba göre değişiyor.** HMC'de −18,9 dk, ilaç çalışmasında −18 dk, DOD-O'da +17,5 dk. Hata dağılımı ise üç grupta benzer (TST SD 32–37 dk).
- **Ana pratik sonuç:** Araç yeni bir hastanede doğrudan kullanılınca mutlak TST'yi 20 dk kadar kaydırabiliyor. 15 yerel geceyle kalibre edilince TST için üç kriter de bölünmelerin çoğunda geçiyor.

## Kısıtlar
- Tek puanlama; puanlayıcı sayısı veri setinde belirtilmiyor. Uzmanlar arası karşılaştırma yapılamadı.
- Kişi bazında yaş ve cinsiyet yok; v2 evre modeli bunlar olmadan çalıştı.
- Hastane içi ve ambulatuvar kayıtlar ayrı ayrı işaretlenmediği için ayrıca analiz edilemedi.
