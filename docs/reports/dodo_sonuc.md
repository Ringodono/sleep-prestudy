# DOD-O onay testi sonuçları (9 Aralık 2026)

**Ne test edildi?** v3 (`rules-v3-2026-12-09`), DOD-O'ya bakılmadan donduruldu. Plan: `docs/test_plan/dodo_plan.md` (onay etiketi `plan-dodo-approved-2026-12-09`). Veri: 55 apneli hasta, her gece 5 uzman. Ham çıktı: `results/dodo/C3_M2_EOG1mEOG2/score.txt`, `results/dodo_site_calibration.txt`.

**İki çalıştırma.** İlk puanlama bir veri hizalama hatası yüzünden geçersiz (`results/dodo/run1_INVALID_alignment/`, plan Ek 1). Hata v3'ün kendisinde değil, değerlendirme kodundaydı. Aşağıdaki sonuçlar, düzeltilmiş hizalamayla yapılan ikinci çalıştırmadan (etiket `dodo-blind2-2026-12-09`). v3'ün kuralları ve modeli iki çalıştırmada da aynı.

## Ana sonuç: v3, 55 gece (hepsi kalite kontrolünden geçti)

| Metrik | Sapma | Hata SD | Kişi içi SD | C1 | Kapsam [%95 GA] | C3 (%80–95) | C4 (≥%85) |
|---|---|---|---|---|---|---|---|
| TST | +17,5 dk | 32,4 | 53,4 | **kaldı** (sapma > 10) | %78 [66, 87] | **kaldı** | %84, **kaldı** |
| SE | +3,6 puan | 6,9 | 9,9 | **kaldı** (sapma > 2) | %78 [66, 87] | **kaldı** | %82, **kaldı** |
| SOL | −3,8 dk | 10,8 | 22,4 | | %96 [88, 99] | kaldı (fazla geniş) | |
| WASO | −8,5 dk | 29,8 | 93,9 | | %78 [66, 87] | kaldı | |
| REM | +2,6 puan | 4,2 | 6,0 | | %89 [78, 95] | **geçti** | |
| N3 | −2,1 puan | 4,7 | 4,8 | | %95 [85, 98] | **geçti** | |

## Uzmanlarla karşılaştırma (betimsel)
- **Epoch uyumu:** model ile 5 uzmanın uzlaşısı **0,839**. Bir uzman ile diğer dördünün uzlaşısı 0,806.
- **Hata SD'si (model / uzman):** TST 32,4 / 33,0 dk; SE 6,9 / 7,2; REM 4,2 / 3,9; N3 4,7 / 12,0.
- **Sonuç:** Modelin gece gece dağılımı tek bir uzmanınkiyle aynı düzeyde. Farkı yaratan, sabit bir yöndeki sapma: model apneli hastalarda uykuyu fazla tahmin ediyor (TST +17,5 dk, SE +3,6 puan).

## Zor gece göstergesi (betimsel)
- 55 gecenin 18'i işaretlendi.
- **TST mutlak hatası:** işaretli gecelerde 42,8 dk, diğerlerinde 16,3 dk (p = 0,004).
- **REM mutlak hatası:** işaretli gecelerde 6,1, diğerlerinde 2,5 (p < 0,001).
- **Uzmanlar da işaretli gecelerde daha çok ayrışıyor:** uzman entropisi 0,34'e karşı 0,24 (p = 0,001), 5 uzman arasında TST SD'si 27,5'e karşı 10,0 dk (p < 0,001).
- **Yorum:** DOD-H'de keşfedilen ilişki, temiz test setinde doğrulandı.

## Hastaneye özgü kalibrasyon (plandaki ek analiz; k = 5 yerel gece, 500 bölünme)
- Sapma ortadan kalkıyor: TST −0,3 dk, SE −0,1 puan. TST ve SE kapsamı %81.
- Ancak 5 gecelik kalibrasyon kararsız. TST'de C1 bölünmelerin %49'unda, C3 %84'ünde, C4 %70'inde geçiyor. SE'de C1 %46, C4 %36.

## İkincil analiz: v2.1 (betimsel, geçme/kalma kararı yok)
- Aynı evre modeli olduğu için sapma ve SD neredeyse aynı (TST +18,2 / 30,5).
- v2.1'in aralıkları daha geniş (TST ±51,3 dk). Bu yüzden TST'de C3 ve C4 geçiyor. Bu bir model farkı değil, aralık genişliği farkı.

## Değerlendirme
- **v3 onay testini TST ve SE için geçemedi.** Temel neden, apneli hasta grubunda sistematik olarak uykunun fazla tahmin edilmesi. Hata dağılımı uzmanlar arası farkla aynı düzeyde.
- **v3'ün aralıkları bu grup için biraz dar kaldı.** Kapsam %78; hedef en az %80.
- **Bu sonuç bir sonraki adımı gösteriyor:** yeni bir hasta grubunda sabit kaymayı düzeltmek gerekiyor. Hastaneye özgü kalibrasyon bunu yapıyor, ama 5 gece kararlı bir düzeltme için az. Bu, ileride test edilecek bir hipotez.

## Kaç yerel gece gerekiyor? (keşifsel, `results/v3_calibration_k.txt`)
Dondurulmuş kalibrasyon prosedürü k = 3–20 yerel geceyle denendi. Her k için 1000 kişi bazlı bölünme kullanıldı.

| DOD-O | k = 3 | 5 | 10 | 15 | 20 |
|---|---|---|---|---|---|
| TST'de C1'in geçtiği bölünme | %42 | %51 | %62 | %66 | %75 |
| Kayma tahmininin hatası (dk) | 14,2 | 10,8 | 7,4 | 6,0 | 4,5 |
| TST'de C4'ün geçtiği bölünme | %58 | %68 | %72 | %82 | %81 |
| SE'de C4'ün geçtiği bölünme | %27 | %40 | %39 | %58 | %52 |

- **Gürültülü grupta 5 gece az.** DOD-O gibi bir grupta yaklaşık 15–20 yerel gece gerekiyor; 5 geceyle tahmin edilen kayma ortalama 11 dk şaşıyor.
- **Düşük gürültülü gruplarda aralık fazla geniş kalıyor.** İlaç çalışmasında ve DOD-H'de kalibrasyondan sonra sapma gidiyor (C1 %78–97), ama aralıklar fazla geniş kalıyor ve C3 "çok geniş" tarafından kalıyor (güvenli yön). Kalibrasyonun ileride aralık genişliğini de yerel olarak tahmin etmesi gerekir.

## Hata modu: fazla uyku nereden geliyor? (keşifsel, `results/v3_error_modes.txt`)
Analiz epoch düzeyinde yapıldı ve en olası hipnogram (argmax) üzerinden yürütüldü. Karşılaştırma için aynı analiz diğer üç sette de çalıştırıldı.

| | Sleep-EDF | UCDDB | DOD-H | **DOD-O** |
|---|---|---|---|---|
| Yanlış uyku, dk/gece (uzman uyanık, model uyku) | 12,9 | 15,6 | 8,2 | **18,7** |
| Kaçan uyku, dk/gece (uzman uyku, model uyanık) | 26,0 | 23,0 | 7,7 | 8,6 |
| Yanlış uykunun WASO içindeki payı | %69 | %87 | %81 | **%93** |
| Yanlış uyku ile uzman WASO'su arasındaki ilişki (Spearman ρ) | 0,49 | 0,71 | 0,46 | **0,79** |
| Model bu epoch'lara ne diyor (N1 / N2 / REM) | %42 / %41 / %15 | %45 / %42 / %13 | %57 / %34 / %8 | %43 / %33 / **%23** |
| Yanlış uyku epoch'larında 5 uzmanın 5'i de "uyanık" diyor | | | %14 | **%30** |

- **Kaynak gece içindeki uyanıklıklar.** Yanlış uykunun %93'ü uyku başladıktan sonraki uyanıklıklarda (WASO). Kişi ne kadar çok uyanıksa model o kadar çok yanlış uyku buluyor (ρ = 0,79). Yanlış uykunun %38'i 1 dakikadan kısa, %43'ü 5 dakikadan uzun uyanıklıklarda.
- **Bunlar gerçek hatalar.** DOD-H'deki hataların çoğu uzmanların da ayrıştığı epoch'larda. DOD-O'da ise yanlış uyku epoch'larının %30'unda beş uzmanın beşi de "uyanık" diyor.
- **Dengeyi bozan şey.** Sleep-EDF ve UCDDB'de yanlış uyku ile kaçan uyku birbirini büyük ölçüde götürüyor. DOD-O'da kaçan uyku az (8,6 dk) olduğu için yanlış uyku doğrudan sapmaya dönüşüyor.
- **Tahmin yöntemi de katkı veriyor.** Raporlanan TST olasılıkların toplamı (soft). En olası hipnogramdan hesaplanan TST'den DOD-O'da 7,3 dk, Sleep-EDF'te 9,0 dk, UCDDB'de 8,1 dk daha yüksek. DOD-O'daki +17,5 dk'nın yaklaşık 7 dk'sı bu seçimden geliyor. Yöntem v2.1'de dış testlerden sonra seçilmişti; değiştirmek artık yalnızca keşifsel olabilir.
- **Olası mekanizma (Atakan için hipotez).** Apneli hastalarda uyanıklıklar sık, kısa ve solunum olaylarına bağlı. Uzun uyanıklıklar da çoğunlukla sessiz yatarak geçiyor. Yalnızca EEG ve EOG ile bunlar N1'e ya da REM'e benziyor. Uzmanlar ise çene EMG'sine ve solunum kanallarına da bakıyor.

## Kısıtlar
- DOD-O, DOD-H ile aynı cihaz ve aynı ekipten geliyor. Bu test "aynı cihaz, yeni hasta grubu" testi, "yeni hastane" testi değil.
- v3'ün aralıkları, DOD-H'nin hizalaması kaymış 2 gecesini hatalı haliyle içeriyor.
- İlk çalıştırma geçersiz sayıldı. Hizalama düzeltmesi, sonuçlara bakarak değil, dosyanın kendi hipnogramıyla doğrulandı. Gerekçe ve karar plan Ek 1'de.
