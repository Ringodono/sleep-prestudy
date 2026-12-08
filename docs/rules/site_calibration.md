# Hastaneye özgü kalibrasyon (8 Aralık 2026, DOD-H puanlamasından önce donduruldu)

**Etiket:** `site-cal-2026-12-08` · **Kod:** `sleeprc/site.py`, `src/site_calibration.py` · **Onay:** Erin Su Öz (koordinatör)

## Neden gerekti?
- UCDDB'de (ikinci hastane) model uykuyu her gece sistematik olarak fazla buldu: TST'de +20–26 dk.
- Hata yayılımı ise küçüktü (TST hata SD'si 25–31 dk, kişi içi SD 53 dk). Yani sorun gürültü değil, hastaneye özgü sabit bir kayma.
- Daha iyi bir model bu kaymayı gidermez. Bu yüzden yeni bir model (v3) yerine bir kullanım prosedürü eklendi.

## Prosedür (dondurulmuş)
1. **Yerel puanlama:** Yeni laboratuvar, kendi uzmanlarının puanladığı **k = 5** geceyi verir.
2. **Kayma hesabı:** Her metrik için kayma = bu gecelerde (tahmin − uzman) farkının ortalaması.
3. **Düzeltme:** Sonraki raporlarda tahmin = tahmin − kayma.
4. **Aralık:** Yarı genişlik = dondurulmuş yarı genişlik × √(1 + 1/k). Kayma da 5 geceden tahmin edildiği için aralık biraz büyütülür.
5. **Etiket:** Dondurulmuş etiket kuralı, yeni yarı genişlikle uygulanır.
6. **Değişmeyenler:** Stager, düzeltme modeli ve değişim kuralı aynı kalır.

## Değerlendirme
500 rastgele bölünmede k gece kalibrasyona, kalan geceler teste ayrılır. Test gecelerinde C1, C3 ve C4 uygulanır; her kriterin geçtiği bölünme oranı raporlanır.

### UCDDB (keşifsel, çünkü UCDDB sonucu daha önce görüldü): `results/ucddb_site_calibration.txt`

| v2, k = 5 | Kalibrasyonsuz | Kalibrasyonlu |
|---|---|---|
| TST bias | +20,4 dk | −0,1 dk |
| TST kapsam | %76 | %93 |
| N3 kapsam | %40 | %89 |
| C4 TST / SE | %88 / %88 (tek koşu) | bölünmelerin %99 / %82'sinde geçti |
| C1 TST | kaldı | bölünmelerin %56'sında geçti |

- **v1'de etki daha zayıf:** TST kapsamı %86, ama REM kapsamı %65'te kalıyor.
- **C1'in sınırı:** 5 geceden hesaplanan kaymanın belirsizliği yaklaşık ±11 dk. Bu, C1'in 10 dk'lık bias toleransından büyük. 10 yerel geceyle C1'in geçme oranı %64'e çıkıyor.

### DOD-H (temiz test)
- Aynı prosedür k = 5 ile, v1 ve v2 için uygulanacak.
- Asıl plandaki (`docs/test_plan/dod_plan.md`) kalibrasyonsuz sonuçlara ek olarak raporlanacak.
- Prosedür, DOD'nin hiçbir sonucuna bakılmadan donduruldu.
