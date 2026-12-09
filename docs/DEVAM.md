# Başka bilgisayarda devam (8 Aralık 2026 itibarıyla)

## 1. Kurulum
```
git clone git@github.com:Ringodono/sleep-prestudy.git
cd sleep-prestudy
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
```
PDF üretmek için Chromium tabanlı bir tarayıcı (Brave ya da Chrome) gerekiyor. Komut örnekleri için `docs/reports/` altındaki dosyalara bak.

## 2. Veri (repoda yok)
| Ne | Nereden |
|---|---|
| `data/*.pkl`, `data/*.csv`, `data/*.npz`: hesaplanmış ara sonuçlar, 188 MB | Erin'in zip dosyasındaki `data_cache/` klasörünü `sleep-prestudy/data/` içine kopyala. Analiz betiklerinin hepsi bunlarla çalışıyor |
| `data/raw/sleep-edfx` (8 GB) | `.venv/bin/python src/download.py`. EDF'ten rapor üretmek ve Sleep-EDF'i yeniden değerlendirmek için gerekli |
| `data/raw/ucddb` (0,8 GB) | PhysioNet: `ucddb` veri seti (S18) |
| `data/raw/dod/dodh` (22 GB) | `THREADS=8 .venv/bin/python -u src/download_dod_resume.py` (bağlantı koparsa kaldığı yerden devam eder) |

Hızlı kontrol (Sleep-EDF verisi gerekiyor):
```
.venv/bin/python scripts/check_against_pilot.py 8   # beklenen: largest difference from the pilot: 0.000
```

## 3. Durum
- **Varsayılan ürün v2.1:** v2 stager'ı, gecelik düzeltme yok, zor gece göstergesi var (`docs/rules/v21_default.md`).
- **Bütün sonuçlar:** `docs/reports/sonuclar_2026-12-08.pdf` ve `results/`.
- **Dondurma etiketleri:** `rules-2026-12-02`, `rules-v2-2026-12-08`, `plans-approved-2026-12-08`, `site-cal-2026-12-08`, `default-v2-2026-12-08`, `rules-v21-2026-12-08`.

## 4. Açık işler (sızma kontrolünden)
> 8 Aralık 2026 denetimi ve v3 protokolü: `docs/rules/protokol_v3.md` (S1–S4, dev verisi = Sleep-EDF + UCDDB + DOD-H, onay = DOD-O).

**v3 sıradaki adımlar (indirmeler bitince):**
1. Sleep-EDF özelliklerini tüm kayıt için yeniden çıkar; pencere = lights-off → tahmin edilen son uyku + 30 dk (S1, S2).
2. Mevcut v2.1'in dürüst Sleep-EDF sayılarını bu pencereyle ve kişi dışarıda bırakılmış kapsamla hesapla (S3). Bu, v3 için taban çizgisi.
3. Sleep-EDF + UCDDB + DOD-H ile iç içe çapraz doğrulamalı v3 geliştirmesi (S4).
4. v3'ü dondur, DOD-O test planını onayla, sonra DOD-O'yu indir ve bir kez puanla.

**Adım 1-2 tamam (`src/v3_baseline.py`, `results/v3_baseline.txt`):** Ürün penceresinde v2.1, Sleep-EDF: TST sapma/SD +2,1/48,5 dk (pilotta −10,4/30,4), WASO +49/101 dk. Pencere sonu 38 gecede uzmanınkinden 3 saatten fazla kayıyor (gündüz yanlış "uyku", S2). Kişi dışarıda bırakılmış %90 yarı genişlik TST 69 dk (dondurulan 51,3; kapsamı %84). v3'te ilk hedef pencere sonu kuralı.

**Adım 3a, pencere sonu kuralı (`src/v3_window.py`, `results/v3_window.txt`), tamam:** İç içe seçim 10 dış katmanın 9'unda ve tüm kişilerde **full/last** seçti: pencere bulucu tüm geceyle (gündüz uyanıklık dahil) eğitilir, kural aynı (son tahmin edilen uyku + 30 dk). Sleep-EDF dış döngü: pencere sonu sapması 97 → 47 dk; TST SD 48,5 → 45,5, MAE 30,1 → 27,9; WASO sapma/SD +49/101 → +30/76, WASO kapsamı %76 → %85 (C3 geçiyor). Bedeli: 7 gece 30 dk'dan fazla erken kesiliyor (önce 1). UCDDB ve DOD-H'de kayıt ışıklar açılınca bitiyor, pencere iki kuralda da kayıt sonu; bu setler pencere kuralını test etmiyor (değişiklik yok). Kalan: 17 Sleep-EDF gecesinde hâlâ 3 saatten fazla kayma; TST'nin kişi dışarıda bırakılmış yarı genişliği 62 dk (dondurulan 51,3).

**Adım 3b, evre modeli (`src/v3_stager.py`, `results/v3_stager.txt`), tamam:** 15 aday (eğitim verisi × YASA ağırlığı), iç içe CV, üç veri seti. Çok merkezli eğitim hiçbir katmanda seçilmedi. İç seçim 10 katmanın 8'inde "sedf, YASA ağırlığı 0,25" seçti. Dış döngüde v2.1'i geçmedi: seçim ölçütü 0,374 (v2.1: 0,371). Sleep-EDF'te biraz daha iyi (TST MAE 25,9 / 27,9), UCDDB ve DOD-H'de biraz daha kötü (DOD TST SD 17,5 / 14,6). Sonuç: evre modeli v2.1 olarak kalır (Sleep-EDF, ağırlık 0,5).

**Adım 4a, dondurma, tamam:** v3 = tüm kayıtla eğitilmiş pencere bulucu + v2 evre modeli + üç setten eşit ağırlıklı aralıklar. Etiket `rules-v3-2026-12-09`, belge `docs/rules/v3_default.md`, varsayılan kural seti v3. 

**Adım 4b, DOD-O onay testi, tamam (`docs/reports/dodo_sonuc.md`):** İlk puanlama hizalama hatası yüzünden geçersiz sayıldı (plan Ek 1); düzeltilmiş ikinci çalıştırmanın sonuçları şöyle. v3 TST ve SE'de C1, C3 ve C4'ü geçemedi: sapma +17,5 dk / +3,6 puan, kapsam %78. Epoch uyumu 0,839, tek uzmanın uyumu 0,806; hata SD'si uzmanlar arası farkla aynı düzeyde. REM ve N3'te C3 geçti. Zor gece göstergesi doğrulandı. 5 gecelik kalibrasyon sapmayı siliyor ama kararsız. Aynı hizalama hatası DOD-H'de de 2 geceyi etkilemişti; DOD-H yeniden puanlandı, geçme/kalma durumları değişmedi. Esma'nın verisi: `results/per_night_v3.csv` (DOD-O dahil).

**9 Aralık akşamı:** Worked example v3 ile yeniden üretildi (`docs/worked_example.md`). Yeni sonuç raporu: `docs/reports/sonuclar_2026-12-09.pdf` (8 Aralık raporunun yerine geçer). README'ye güncel durum bölümü eklendi. Ekip ve hoca DOD-O sonucu ile hizalama hatası hakkında bilgilendirildi.

**9 Aralık gece, ek işler:**
- Hata modu analizi (`results/v3_error_modes.txt`).
- Kohort referansı ve C5'in v3 ile yeniden türetilmesi (`results/v3_telemetry.txt`); değerler aynı çıktı.
- Kalibrasyon için kaç gece gerektiği (`results/v3_calibration_k.txt`).
- Ürüne `calibrate` komutu ve `--site` seçeneği.
- Regresyon testleri (`tests/test_regressions.py`); toplam 11 test geçiyor.
- **HMC yeni hastane testi (`docs/reports/hmc_sonuc.md`):** Plan onaylandı, veri indirildi, kör adım ve tek puanlama yapıldı. TST'de C3 ve C4 geçti, C1 sapma yüzünden kaldı (−18,9 dk). k = 15 kalibrasyonla TST'de üç kriter de bölünmelerin çoğunda geçiyor. Artık temiz test seti kalmadı.

Yeniden çalıştırmak için (PowerShell, Windows'ta OpenBLAS çökmesine karşı tek iş parçacığı):
```
$env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'; $env:THREADS='2'
.\.venv\Scripts\python.exe -I -u src\v3_window.py select     # ~1-1,5 saat
$env:OMP_NUM_THREADS='1'; .\.venv\Scripts\python.exe -I -u src\v3_window.py stage   # YASA
.\.venv\Scripts\python.exe -I -u src\v3_window.py evaluate
```
DOD-H uzman puanları için `data/raw/dod/dreem-learning-evaluation` klonlandı; içindeki `scorers/dodo` klasörü DOD-O'nun puanları, **açılmayacak**.

1. **Sleep-EDF'i ürünün penceresiyle yeniden değerlendir.** Şu an pencerenin sonu uzmanın son uyku epoch'una göre belirleniyor; ürün ise modelin tahminini kullanıyor. Özellikler tüm gece için yeniden çıkarılmalı.
2. **v2.1'in Sleep-EDF kapsamını kişi dışarıda bırakılarak hesapla.** Şu anki %91 aynı gecelerde ölçüldü.
3. **v2.1'i ve zor gece göstergesini dondur, DOD-O'da tek seferde temiz test et.** DOD-O: aynı Zenodo kaydı (`dodo.zip`, 36 GB), 55 apneli hasta, her gece 5 uzman. Henüz hiç bakılmadı.

**Ekipten beklenenler:**
- Esma: orantılı sapma analizi, teslim 11 Aralık (`docs/test_plan/esma_oransal_sapma.md`).
- Meva: C6 protokolü, `docs/worked_example.md` dosyasındaki sayılarla.
- Ömer ve Esma repoya henüz eklenmedi.
