# UCDDB test planı: TASLAK (Esma onaylayınca adı `ucddb_plan.md` olacak)

> Bu dosyanın adı `ucddb_plan.md` olana kadar `src/ucddb_run.py score` çalışmaz. Kararlar onaydan sonra değiştirilmez. Puanlama **tek sefer** yapılır ve sonuç ne çıkarsa raporlanır.

**Veri:** St. Vincent's University Hospital / UCD uyku apnesi veri seti (S18). 25 gece, apne şüphesi olan yetişkinler, tek hastane.

## Verilmesi gereken kararlar (öneriler kalın)

| Karar | Seçenekler | Öneri ve gerekçe |
|---|---|---|
| EEG kanalı | C3A2 / C4A1 | **C3A2**: DOD'deki C3-M2 ile aynı yerleşim, böylece iki dış test aynı kanalla yapılır |
| EOG | Lefteye − RightEye | **Lefteye-RightEye**: yatay EOG'un standart türetimi |
| Genlik ölçekleme | var / yok | **Var (`--rescale`)**: dosyalarda fiziksel kalibrasyon yok (birim "NV", aralık 0–1). Ölçekleme yapılmazsa kalite kontrolü 25 gecenin 25'ini de reddediyor. Her kanal, tipik genliği Sleep-EDF'teki tipik genliğe (EEG 13,97 µV, EOG 17,62 µV) eşit olacak şekilde ölçeklenir. Kısıt: gerçek genlik farklarını da gizler |
| Analiz penceresi | | Lights-off bilgisi yok. Kayıt başından son tahmin edilen uykudan 30 dk sonrasına kadar (ürünün dondurulmuş kuralı) |
| Yaş ve cinsiyet (v2) | | `SubjectDetails.xls` dosyasından |
| Kural setleri | | **v1 ana analiz**; v2 önceden kaydedilmiş ikinci aday (`docs/rules/v2_freeze.md`) |

## Kriterler (proposal Bölüm 3, değiştirilmeden)
- **C1:** TST için |bias| ≤ 10 dk, SE için |bias| ≤ 2 puan; ayrıca hata SD'si kişi içi SD'den küçük olmalı. UCDDB'de kişi başına tek gece olduğu için kişi içi SD olarak Sleep-EDF değeri kullanılır.
- **C3:** Her metriğin %90 aralığı gecelerin %80–95'inde uzman değerini içermeli. 25 gecede güven aralığı yaklaşık ±12 puan.
- **C4:** "Reliable" etiketli metriklerde gecelerin en az %85'inde hata kişi içi SD'nin içinde kalmalı.
- **Kalite kontrolünün reddettiği geceler** analizden çıkarılır ve sayıları raporlanır.

## Kör adımın sonucu (uzman puanları okunmadan, 8 Aralık)
- **Ölçekleme olmadan:** 25/25 gece reddedildi (birim hatası). Bu, kalite kontrolünün çalıştığını gösteriyor.
- **Ölçeklemeyle:** C3A2 ve C4A1'de 25/25 gece geçti. Gece başına süre ortanca 2,1–2,5 sn, en fazla 6,7 sn.

## Şeffaflık notu
- **Erin, ekibe söyle:** Hazırlık sırasında `SubjectDetails.xls` dosyasının sütunlarına bakarken hastanenin ölçtüğü uyku verimi değerlerinden 3 tanesi ekrana geldi (84, 81, 63). Hiçbir kural bundan etkilenmedi, çünkü hepsi önceden donduruldu. Uzman evrelerine hiç bakılmadı.
- **2 Aralık'tan önceki kullanım:** UCDDB bu tarihten önce bir kez, yalnızca EEG ile yapılan bir aktarım denemesinde kullanılmıştı (doğruluk 0,54; proposal'da yazıyor).

## Komutlar
```
.venv/bin/python src/ucddb_run.py blind --eeg C3A2 --eog Lefteye-RightEye --rescale   # yapıldı
.venv/bin/python src/ucddb_run.py score --eeg C3A2 --eog Lefteye-RightEye --rescale   # onaydan sonra, bir kez
```

**Onay:** Ad soyad / tarih: ____________________
