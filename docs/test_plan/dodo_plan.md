# DOD-O test planı (onaylandı, 9 Aralık 2026)

> Onaydan sonra kararlar değiştirilmez. Veri ancak onaydan sonra indirilir. Puanlama 55 kaydın hepsi indikten sonra, bir kez yapılır. Sonuç ne çıkarsa raporlanır.

**Veri:** Dreem Open Datasets, DOD-O (Guillot et al., 2020; Zenodo 15900394, `dodo.zip`; MIT lisansı). Uyku apnesi şüphesiyle gelen 55 hasta, her gece **5 uzman** tarafından ayrı ayrı puanlanmış. Bu veriye projede şimdiye kadar hiç bakılmadı.

## Neden önemli?
- v3, DOD-O'ya bakılmadan donduruldu (`rules-v3-2026-12-09`). Bu, v3'ün tek temiz onay testi.
- **Testin niteliği:** DOD-H ile aynı cihaz ve aynı ekipten geliyor, kişiler farklı ve hasta. DOD-H geliştirmede kullanıldı. Bu yüzden "aynı cihaz, yeni hasta grubu" testi, "yeni hastane" testi değil.

## Kararlar

| Karar | Seçim ve gerekçe |
|---|---|
| Ana analiz | **v3** (`rules-v3-2026-12-09`), değiştirilmeden |
| İkincil (betimsel) | v2.1, aynı gecelerde, karşılaştırma için. Geçme/kalma kararı yalnızca v3 için verilir |
| EEG kanalı | **C3_M2** (DOD-H ile aynı). Dosyada yoksa C4_M1 kullanılır |
| EOG | **EOG1-EOG2** (yatay türetim, DOD-H ile aynı) |
| Birim | DOD-H'deki gibi değerler **µV** kabul edilir. Kalite kontrolünün birim denetimi bunu güvenceye alır |
| Lights-off | **Beş uzmanın da puanladığı ilk epoch** (DOD kuralı; blind adım uzman dosyalarından yalnızca bu indeksi okur, evreleri okumaz) |
| Pencere sonu | v3 kuralı: son tahmin edilen uyku + 30 dk |
| Yaş, cinsiyet | Dosyalarda yok. v2 evre modeli bunlar olmadan çalışır (DOD-H'deki gibi) |
| Referans | **Beş uzmanın uzlaşısı.** Çoğunluk oyu; eşitlikte diğerleriyle en iyi uyuşan uzmanın puanı (Guillot et al., 2020) |
| Kalite kontrolünden geçemeyen gece | Rapor verilmez, analizden çıkar. Sayısı ve nedenleri raporlanır |

## Kriterler (proposal Bölüm 3'teki eşikler, değiştirilmeden)
- **C1 (TST, SE):** |sapma| ≤ 10 dk (TST), ≤ 2 puan (SE); hata SD'si < kişi içi SD.
- **C3 (altı metrik):** %90 aralığın kapsamı %80–95 arasında. Wilson %95 güven aralığı da raporlanır.
- **C4 (reliable etiketli metrikler, TST ve SE):** Gecelerin ≥ %85'inde hata ≤ kişi içi SD.

## Betimsel analizler (geçme/kalma eşiği yok)
- **İnsan karşılaştırması:** Her uzman, diğer dördünün uzlaşısına karşı aynı pencerede ölçülür (TST, SE hatası, epoch uyumu). Modelin hata SD'si bunun yanında raporlanır.
- **Zor gece göstergesi:** İşaretlenen gece sayısı; işaretli ve diğer gecelerde TST ve REM mutlak hatası; uzman anlaşmazlığı (uzman entropisi, 5 uzman arasında TST SD'si).
- **Hastaneye özgü kalibrasyon:** DOD-H'deki prosedür (`docs/rules/site_calibration.md`, k = 5 yerel gece, 500 bölünme), v3 için ek sonuç olarak. Ana sonuç kalibrasyonsuzdur.

## Komutlar
```
.venv\Scripts\python.exe -I -u src\download_dod_resume.py dodo          # onaydan sonra
.venv\Scripts\python.exe -I src\dod_run.py blind --set dodo --eeg C3_M2 --eog EOG1-EOG2
.venv\Scripts\python.exe -I src\dod_run.py score --set dodo --eeg C3_M2 --eog EOG1-EOG2   # bir kez
```

## Bilinen durumlar
- DOD-O uzman puanları, DOD-H puanlarını almak için klonlanan repoda (`data/raw/dod/dreem-learning-evaluation/scorers/dodo`) duruyor. Klasör açılmadı ve puanlamaya kadar açılmayacak.

**Onay:** Erin Su Öz (koordinatör), 9 Aralık 2026. Taslak değiştirilmeden kabul edildi. Veri bu onaydan sonra indirildi.

## Ek 1 (9 Aralık 2026, ikinci çalıştırmadan önce yazıldı): ilk puanlama geçersiz, hizalama hatası

**Ne oldu?** İlk puanlamada (`results/dodo/run1_INVALID_alignment/`, etiket `dodo-blind-2026-12-09`) modelin uzlaşıyla epoch uyumu 0,41 çıktı. DOD-H'de aynı model 0,83, uzmanlar kendi aralarında 0,80 almıştı.

**Neden?** Veri okuma hatası. Model hatası değil.
- Uzman hipnogramları kaydın tamamını kapsıyor. h5 sinyali ise beş uzmanın da puanladığı ilk epoch'tan başlıyor. Bu, Dreem'in kendi değerlendirme kodundaki `index_min`.
- Bu, 55 kaydın hepsinde iki ayrı yoldan doğrulandı. Birincisi uzunluk: h5 epoch sayısı = `index_max − index_min`. İkincisi içerik: h5'in kendi `hypnogram` alanı, uzlaşının `index_min`'den başlayan kısmıyla ortanca %96, en az %85 uyuşuyor.
- Kod lights-off'u uzman koordinatında buldu (`index_min`) ve sinyale **ikinci kez** kaydırma olarak uyguladı. 51 gecede tahmin ile uzman puanı 24–335 epoch (12 dk–2,8 saat) kaydı. Güncel uyum kontrolü (en iyi gecikme) gece başına tam olarak bu kaymayı buluyor.
- DOD-H'de `index_min` her kayıtta 0 olduğu için bu hata görünmedi. Ancak DOD-H'de 2 gecede (`5bf0f969`, `b5d5785d`) h5 sinyali uzman puanlarından 60 epoch sonra başlıyor. Önceki DOD-H puanlamasında bu 2 gece 30 dk kaymış olarak değerlendirildi.

**Düzeltme (kurallar, model, eşikler değişmez):**
- **Kör adım:** h5 epoch sayısı `index_max − index_min`'e eşitse sinyal `index_min`'den başlar, lights-off sinyalin 0. epoch'udur. Değilse eskisi gibi. Bu karar yalnızca puanlanmış/puanlanmamış örüntüsünü ve dosya uzunluğunu kullanır, evrelere bakmaz.
- **Puanlama adımı:** Uzman koordinatındaki sinyal başlangıcı, h5'in kendi hipnogramının uzlaşıyla en iyi eşleştiği kayma olarak bulunur. Arama `0 ≤ kayma ≤ uzman uzunluğu − h5 uzunluğu` aralığıyla sınırlıdır. Referans, pencere bu kayma kadar ötelenerek okunur.
- **Raporlama hatası:** C3 güven aralığı, rapor verilmeyen gece varken yanlış hesaplanıyordu ([%0, %10]). Bu da düzeltildi.

**Karar (Erin Su Öz, koordinatör):** İlk puanlama geçersiz sayılır. Kör adım ve puanlama düzeltilmiş hizalamayla **bir kez daha** çalıştırılır. Raporda iki çalıştırma da bu açıklamayla birlikte yer alır. DOD-H puanlaması da düzeltilmiş hizalamayla yeniden hesaplanır (keşifsel) ve eski sayıların yanında raporlanır. v3'ün donmuş aralıkları DOD-H'nin bu 2 gecesini hatalı haliyle içeriyor; bu bir kısıt olarak not edilir, v3 değiştirilmez.
