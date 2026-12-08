# v2 kural seti: önceden kaydedilmiş ikinci aday (8 Aralık 2026)

**Etiket:** `rules-v2-2026-12-08` · **Kod:** `sleeprc/rules_v2.py`, `models/correction_v2.json`, `models/lgbm_eeg_eog_norm_v2.txt` · **Üreten betik:** `scripts/freeze_v2.py`

## Neden var?
- **Ana analiz v1 olarak kalır.** v1, 2 Aralık'ta dondurulan kurallar ve bizim modelimizdir (`rules.py`). Proposal'daki seçim kuralı gereği 10. hafta stager denemesinde bizim model YASA'ya karşı kazandı (`results/stager_trial.txt`).
- **v2'nin amacı:** Denemede daha iyi sonuç veren bir seçeneği doğru yöntemle test etmek. Sleep-EDF ve ilaç çalışması sonuçlarını gördükten sonra seçildiği için o verilerdeki sonuçları **keşifsel** sayılır.
- **Temiz testi UCDDB'dir.** Bu ardışık düzen o veriyi hiç görmedi. Kurallar UCDDB koşusundan önce donduruldu.

## v2 nedir?
- **Stager:** İki modelin olasılıklarının ortalaması:
  - Bizim LightGBM modelimiz, gece içi normalize edilmiş özelliklerle (her özellik o gecenin medyanı ve IQR'ı ile ölçeklenir; ham özellikler de korunur).
  - YASA 0.8.1 (yaş ve cinsiyet bilgisiyle).
- **Yöntemler v1 ile birebir aynı:** düzeltme (ridge), %90 aralık (kişi dışarıda bırakılarak hesaplanan hataların quantile'ı), değişim eşiği (1,96 × değişim hatası SD'si), etiket kuralı, C5 kapısı.
- **Kişi içi SD ve ortalamalar:** v1 ile aynı. Bunlar uzman değerleridir, stager'a bağlı değildir.

## Dondurulmuş sayılar

| Metrik | v1 yarı genişlik | **v2 yarı genişlik** | Kişi içi SD | v2 etiketi |
|---|---|---|---|---|
| TST | 48 dk | **44,8 dk** | 53,4 | reliable |
| SE | 8,7 | **7,6** | 9,9 | reliable |
| SOL | 17 dk | **13,4 dk** | 22,4 | not eligible |
| WASO | 53 dk | **47,0 dk** | 93,9 | not eligible |
| REM | 8,1 | **7,8** | 6,0 | caution |
| N3 | 7,6 | **7,7** | 4,8 | caution |

**Değişim eşikleri (v2):** TST 71,1 dk, SE 11,8 puan. İlaç çiftlerinde (C5) bireysel değişim hiçbir metrikte doğrulanmadı; v1'deki gibi anlamlı değişim sayısı yetersiz.

## Keşifsel sonuçlar (Sleep-EDF, `results/v2_candidates.txt`)

| | v1 | YASA | v2 |
|---|---|---|---|
| Doğruluk, sağlıklı geceler | 0,804 | 0,775 | 0,813 |
| Doğruluk, ilaç çalışması | 0,715 | 0,809 | 0,815 |
| TST hata SD'si | 32,7 | 35,0 | 29,8 |
| SE hata SD'si | 5,7 | 6,0 | 5,0 |

## UCDDB'de nasıl değerlendirilecek? (12. hafta, tek koşu)
- **v1 ve v2 aynı koşuda, aynı kriterlerle** değerlendirilir:
  - C1: TST ve SE için |bias| ≤ 10 dk ve ≤ 2 puan; hata SD'si kişi içi SD'den küçük.
  - C3: kapsam %80–95.
  - C4: "reliable" metriklerde gecelerin en az %85'inde hata kişi içi SD içinde.
- **Raporlanacak:** Ana sonuç v1'dir. v2 "önceden kaydedilmiş ikinci aday" olarak ayrı bir satırda verilir. v2 daha iyi çıkarsa raporda öneri olarak yer alır; sonradan v1'in yerine konmaz.
- **EEG kanalı (önceden belirlendi):** UCDDB'de Fpz-Cz yok. Esma'nın test planında, koşudan önce hangi EEG kanalının (C3-A2 ya da C4-A1) ve hangi EOG kanalının kullanılacağı yazılmalı. Bu seçim v1 ve v2 için aynı olacak.
- **Yaş ve cinsiyet** UCDDB'nin kayıt tablosundan alınır.

## Ek analiz: bireysel değişim (`results/c5_healthy_pairs.txt`)
- **Dondurulmuş C5'in sonucu:** 22 ilaç çiftinde anlamlı değişim çok az (TST 3, SE 1), bu yüzden bireysel değişim yorumu hiçbir metrikte doğrulanamıyor.
- **Ek analizin yöntemi:** 75 sağlıklı kişinin iki gecesi kullanıldı. Her kişi sırayla dışarıda bırakıldı; eşikler diğer 74 kişiden hesaplandı. Yanlış rapor sınırı, dondurulmuş "22 çiftte en fazla 2" kuralından oranlanarak çiftlerin %10'u alındı.
- **Sonuç:**
  - v1: TST'deki 31 anlamlı değişimin %58'i, SE'deki 28 anlamlı değişimin %68'i yakalandı; yanlış rapor 2–3.
  - v2: TST %55, SE %61.
- **Yorum:** Sağlıklı gecelerde bireysel değişim yorumu TST ve SE için çalışıyor. Bu, dondurulmuş C5'in yerine geçmez; raporda ek kanıt olarak verilir.
