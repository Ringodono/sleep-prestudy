# Görev: C7 süre ölçümü, 8 GB RAM'li dizüstünde (Ömer)

**Verilen:** 13 Aralık 2026, Erin (koordinatör) · **Durum:** tamamlandı 13 Aralık (PASS: tipik 15,4 s, en kötü 26,5 s, 10/10 gece) · **Sonucu koyacağın yer:** `results/c7_timing_8gb.txt` (betik kendisi yazar)

## Neden
C7 kriteri: bir EDF gecesi, dosya seçildiği andan rapor ekranda görünene kadar **≤ 60 saniye** sürmeli (model yükleme dahil). Şu an elimizdeki ölçüm 32 GB RAM'li masaüstünden: tipik ~14 s, en kötü ~20 s (`results/c7_timing.txt`). Hedef kullanıcının bilgisayarı daha zayıf olabilir; final raporda "8 GB'lık bir dizüstünde kontrol açık" diye yazıyor. Bu görev o açığı kapatıyor.

## Gereken
- **8 GB RAM'li** bir dizüstü (Windows, Mac ya da Linux fark etmez). Ölçüm sırasında diğer programlar (tarayıcı sekmeleri, oyunlar) kapalı olsun, şarj kablosu takılı olsun.
- Python 3.12, ~1 GB boş disk, internet (bir kez, ~270 MB indirme).

## Adımlar
Komutlar repo klasöründe (`sleep-prestudy`) çalıştırılır.

1. Repoyu klonla (zaten varsa `git pull`):
   ```
   git clone https://github.com/Ringodono/sleep-prestudy.git
   cd sleep-prestudy
   ```
2. Sanal ortam ve kurulum:
   ```
   python -m venv .venv
   .venv\Scripts\activate          (Mac/Linux: source .venv/bin/activate)
   pip install -r requirements.txt
   pip install -e .[app]
   ```
3. 10 test gecesini indir (Sleep-EDF telemetry, SHA-256 kontrollü; veri setinin tamamı gerekmez):
   ```
   python scripts/download_c7_sample.py
   ```
4. Ölçümü çalıştır (5–10 dakika sürer, bu sırada bilgisayarı kullanma):
   ```
   python scripts/c7_timing.py --label 8gb
   ```
   Betik her geceyi ayrı bir Python sürecinde raporlar (açılış + model yükleme dahil), sonra Streamlit sayfasını 5 kez çizer. "missing ScriptRunContext" uyarıları normaldir.
5. Çıkan dosyayı gönder: `results/c7_timing_8gb.txt`
   ```
   git add results/c7_timing_8gb.txt
   git commit -m "C7 timing on 8 GB laptop"
   git push
   ```
   Push yetkin yoksa dosyayı Erin'e at.

## Teslim edilecekler
- `results/c7_timing_8gb.txt` (makine bilgisi, 10 gecenin süresi, medyan, en kötü, PASS/FAIL).
- Erin'e bir satır: dizüstü modeli ve işlemci (dosyada işlemci adı boş çıkarsa).

## Sorun çıkarsa
- `found 0 nights`: 3. adım tamamlanmamış, tekrar çalıştır.
- Bir gece hata verirse betik durur ve hatayı yazar; çıktının tamamını Erin'e gönder.
- Bir gece 60 s'yi geçerse bu da sonuçtur, olduğu gibi raporla; tekrar tekrar deneyip iyi sonucu seçme.

## Sonra (Erin)
Final raporda R7/T6 satırı ve değişiklik günlüğündeki "8 GB check remains open" notu bu sonuçla güncellenir; IE PDF'teki açık listesinden bu satır düşer.
