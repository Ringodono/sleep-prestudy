# DOD-H test planı (onaylandı, 8 Aralık 2026)

> Kararlar onaydan sonra değiştirilmez. DOD, 25 kaydın hepsi indikten sonra puanlanır. Puanlama tek sefer yapılır.

**Veri:** Dreem Open Datasets, DOD-H (Guillot et al., 2020; Zenodo 15900394; MIT lisansı). 25 sağlıklı yetişkin. **Her gece 5 uzman** tarafından ayrı ayrı puanlanmış.

## Neden önemli?
- Sleep-EDF'te referans, her gece için tek bir teknisyenin puanlaması. Bu yüzden ölçtüğümüz hatanın bir kısmı puanlayıcının kendi gürültüsü.
- DOD'de 5 uzmanın uzlaşısı var. Bu sayede iki soruya cevap verebiliriz:
  - Modelin hatası, bir uzmanın diğer dört uzmanın uzlaşısından sapması kadar mı, daha büyük mü?
  - Kuralların dışarıdan bir veri setinde ikinci kez temiz testi.
- **Proposal'da yoktu.** Hocaya "ek dış test" olarak bildirilmeli.

## Kararlar (öneriler kalın)

| Karar | Öneri ve gerekçe |
|---|---|
| EEG kanalı | **C3_M2**: UCDDB'deki C3A2 ile aynı yerleşim. Fpz-Cz bu veride yok |
| EOG | **EOG1-EOG2** (yatay türetim) |
| Birim | Dosya "mV" diyor ama değerler µV (tipik epoch SD'si yaklaşık 20; 0,02 değil). Değerler **µV olarak** kullanılır. Kalite kontrolünün birim denetimi bunu ayrıca güvenceye alıyor |
| Lights-off | **Beş uzmanın da puanladığı ilk epoch** (DOD'nin kendi kuralı) |
| Pencere sonu | Son tahmin edilen uykudan 30 dk sonrası (ürün kuralı) |
| Referans | **Beş uzmanın uzlaşısı**: çoğunluk oyu; eşitlikte diğerleriyle en iyi uyuşan uzmanın puanı (Guillot et al., 2020) |
| v2 | Yaş ve cinsiyet dosyalarda yok. v2 bu bilgiler olmadan çalışır; bu bir kısıt olarak yazılır |

## Ölçülecekler
- **v1 (ana analiz) ve v2:** C1, C3 (%80–95) ve C4 (≥ %85). Eşikler UCDDB'deki ile aynı, proposal Bölüm 3'ten değiştirilmeden.
- **İnsan karşılaştırması (betimsel):**
  - Her uzman, diğer dört uzmanın uzlaşısına karşı ölçülür; aynı pencerede TST ve SE hatası ile epoch uyumu hesaplanır.
  - Modelin hata SD'si bununla yan yana raporlanır.
  - Burada geçme/kalma eşiği yok; amaç modelin hatasını uzmanların kendi aralarındaki farka göre konumlandırmak.

## Şeffaflık notu
- **Erin, ekibe söyle:** Dosya yapısına bakarken bir uzmanın tek bir kayıttaki ilk 30 dakikalık hipnogramı ekrana geldi. Hiçbir sonuç hesaplanmadı, kurallar zaten donduruldu.

## Komutlar
```
.venv/bin/python src/dod_run.py blind --eeg C3_M2 --eog EOG1-EOG2   # indirme bitince
.venv/bin/python src/dod_run.py score --eeg C3_M2 --eog EOG1-EOG2   # onaydan sonra, bir kez
```

**Onay:** Erin Su Öz, Esma Sultan Doğan'ın onayıyla, 8 Aralık 2026. Taslaktaki bütün öneriler değiştirilmeden kabul edildi.

## Ek (8 Aralık 2026, puanlamadan önce): hastaneye özgü kalibrasyon
- DOD'de ayrıca `docs/rules/site_calibration.md` prosedürü (k = 5 yerel gece, 500 bölünme) v1 ve v2 için uygulanır.
- Komut: `.venv/bin/python src/site_calibration.py dod`
- Asıl plandaki kalibrasyonsuz sonuçlar değişmez; bu ek sonuç onların yanında raporlanır.
- **Onay:** Erin Su Öz (koordinatör).
