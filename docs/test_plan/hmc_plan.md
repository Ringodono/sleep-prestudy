# HMC test planı (onaylandı, 9 Aralık 2026)

> Onaydan sonra kararlar değiştirilmez. Veri ancak onaydan sonra indirilir. Önce kör adım (uzman puanları okunmadan raporlar), sonra imzalı planla tek seferlik puanlama. Sonuç ne çıkarsa raporlanır.

**Veri:** Haaglanden Medisch Centrum sleep staging database, sürüm 1.1 (Alvarez-Estevez ve Rijsman, 2021; PhysioNet, DOI 10.13026/t79q-fr32; CC-BY 4.0, açık erişim).
- 151 tüm gece PSG kaydı (85 erkek, 66 kadın, yaş 53,9 ± 15,4).
- 2018'de farklı uyku bozukluklarıyla PSG'ye yönlendirilmiş hastalardan rastgele seçilmiş. Hastane içi ve ambulatuvar kayıtlar karışık.
- Cihaz SOMNOmedics (SOMNOscreen). Puanlama AASM 2.4, uyku teknisyenleri tarafından yapılmış. Örnekleme 256 Hz.
- Sürüm 1.1'de bozuk sinyalli SN014, SN064 ve SN135 kayıtları veri setinden çıkarılmış.
- Bu veriye projede şimdiye kadar hiç bakılmadı. YASA'nın eğitim verisinde de yok (NSRR).

## Neden önemli?
- **"Yeni hastane, yeni cihaz" testi.** DOD-O, geliştirmede kullanılan DOD-H ile aynı cihaz ve aynı ekiptendi. HMC'nin hiçbir parçası geliştirmede kullanılmadı.
- **Hasta grubu karışık.** Hem genelleme sorusunu hem de "sapma gruba göre değişiyor" bulgusunu test eder.
- **Yerel kalibrasyon için yeterli gece var.** DOD-O'dan sonra önerilen gece sayısını (yaklaşık 15) önceden belirlenmiş bir ek analizle sınamaya izin verir.

## Kararlar

| Karar | Seçim ve gerekçe |
|---|---|
| Ana analiz | **v3** (`rules-v3-2026-12-09`), değiştirilmeden, kalibrasyonsuz |
| İkincil (betimsel) | v2.1, aynı gecelerde. Geçme/kalma kararı yalnızca v3 için |
| EEG kanalı | **C3-M2** (DOD ile aynı yerleşim). Dosyada yoksa C4-M1. Seçim EDF başlığındaki kanal adlarına göre yapılır, sinyale ya da puanlara bakılmaz |
| EOG | **E1-M2 eksi E2-M2** (yatay türetim; HMC'nin kendi algoritmasının kullandığı türetim) |
| Birim | EDF başlığındaki fiziksel birim kullanılır. Kalite kontrolünün birim denetimi (2–300 µV) yanlış birimi yakalar; yakalarsa gece rapor verilmeden çıkar. Ölçekleme yapılmaz |
| Lights-off | Kayıtlar lights-off'ta başladığı için kaydın başı (`--lights-off` verilmez; raporda bununla ilgili uyarı beklenir ve göz ardı edilir) |
| Pencere sonu | v3 kuralı: son tahmin edilen uyku + 30 dk (`--lights-on` verilmez). Kayıtlar lights-on'da bittiği için pencere en fazla kayıt sonuna kadar uzanır |
| Yaş, cinsiyet | Kişi bazında yok (yalnızca toplu bilgi var). v2 evre modeli bunlar olmadan çalışır |
| Referans | `SNxxx_sleepscoring.txt` içindeki evreler (W, N1, N2, N3, R). Tanınmayan etiketler puanlanmamış sayılır. Referans aracın penceresinde, puanlanmamış epoch'lar çıkarılarak hesaplanır |
| Kalite kontrolünden geçemeyen gece | Rapor verilmez, analizden çıkar. Sayısı ve nedenleri raporlanır |

## Kriterler (proposal Bölüm 3'teki eşikler, değiştirilmeden)
- **C1 (TST, SE):** |sapma| ≤ 10 dk (TST), ≤ 2 puan (SE); hata SD'si < kişi içi SD.
- **C3 (altı metrik):** %90 aralığın kapsamı %80–95 arasında. Wilson %95 güven aralığı da raporlanır.
- **C4 (reliable etiketli metrikler, TST ve SE):** Gecelerin ≥ %85'inde hata ≤ kişi içi SD.

## Önceden belirlenmiş ek analizler
- **Yerel kalibrasyon** (`docs/rules/site_calibration.md`, değiştirilmeden), k = 5 (dondurulmuş varsayılan) ve **k = 15** (DOD-O sonrası önerilen). Her biri 1000 rastgele bölünmeyle yapılır; C1, C3 ve C4'ün geçtiği bölünme oranı raporlanır. Ana sonuç kalibrasyonsuzdur.
- **Zor gece göstergesi (betimsel):** İşaretlenen gece sayısı; işaretli ve diğer gecelerde TST ve REM mutlak hatası (Mann-Whitney). Tek puanlayıcı olduğu için uzman anlaşmazlığı ölçülemez.
- **Epoch uyumu ve karışıklık matrisi (betimsel).**

## Komutlar (onaydan sonra)
```
.venv\Scripts\python.exe -I src\download.py hmc            # SHA-256 doğrulamalı
.venv\Scripts\python.exe -I src\hmc_run.py blind           # puanlara bakmadan raporlar
.venv\Scripts\python.exe -I src\hmc_run.py score           # bir kez; imzalı plan yoksa çalışmaz
```

## Bilinen durumlar
- Kişi bazında yaş ve cinsiyet olmadığı için raporda v2'nin "Age and sex not given" uyarısı çıkacak.
- HMC sayfasında puanlayıcı sayısı belirtilmiyor. Tek puanlama varsayılır; bu bir kısıt olarak yazılır.

**Onay:** Erin Su Öz (koordinatör), 9 Aralık 2026. Taslak değiştirilmeden kabul edildi. Veri bu onaydan sonra indirildi.
