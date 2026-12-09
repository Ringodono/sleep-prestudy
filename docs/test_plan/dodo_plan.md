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
