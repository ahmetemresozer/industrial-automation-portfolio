# 03 — Kestirimci bakım (sentetik veriyle)

Bir DC motorun akım, sıcaklık ve titreşim değerlerine bakıp "Normal / Uyarı / Arıza" diyen bir Python programı.

**Önemli:** Bu projedeki tüm veriler **bilgisayarda ürettiğim sentetik veridir.** Henüz gerçek bir motordan ölçüm almadım. Sonuçlar yöntemin gerçek motorda da aynı çalışacağını göstermez.

## Veri
5 senaryo, saniyede 1 örnek. Her birinde önce 10 dakika sağlıklı çalışma, sonra 10 dakika boyunca yavaşça büyüyen arıza var.

| Senaryo | Yükselen değer |
|---|---|
| Normal | Hiçbiri |
| Aşırı yük | Akım |
| Rulman / dengesizlik | Titreşim |
| Soğutma sorunu | Sıcaklık |
| Sıkışma | Akım ve titreşim |

![Sentetik veri](Analysis/overview.png)

## Yöntem 1: Eşik
1. Gürültüyü azaltmak için son 30 saniyenin ortalamasını alıyorum.
2. Sağlıklı veriden bir uyarı eşiği ve bir arıza eşiği hesaplıyorum.
3. Eşik 20 saniye boyunca aşılırsa durum değişiyor.
4. Hangi değerin yükseldiğine bakıp arıza türünü tahmin ediyorum.

![Eşik ile tespit](Analysis/threshold_detection.png)

## Yöntem 2: Isolation Forest
scikit-learn'deki hazır bir makine öğrenmesi modeli. Yalnızca sağlıklı veriyi öğreniyor, ona benzemeyen ölçümleri işaretliyor.

![Isolation Forest ile tespit](Analysis/iforest_detection.png)

## Karşılaştırma (20 farklı sentetik veri seti)
Arızanın kaç denemede yakalandığı:

| Senaryo | Eşik | Isolation Forest | İkisi birlikte |
|---|---|---|---|
| Aşırı yük | %100 | %90 | %100 |
| Rulman / dengesizlik | %100 | %90 | %100 |
| Soğutma sorunu | %100 | %55 | %100 |
| Sıkışma | %100 | %100 | %100 |
| Üç değerin hepsi az yükseliyor | %80 | %100 | %100 |

- Soğutma sorununda eşik yöntemi daha iyi.
- Üç değer birlikte az yükseldiğinde Isolation Forest daha iyi.
- **İki yöntem de bazen yanlış alarm verdi** (arıza başlamadan önce). Bazı senaryolarda oran %35'e, ikisi birlikte kullanılınca %45'e çıktı. Tek bir denemede görülen "yanlış alarm yok" sonucu yanıltıcıydı.

## Gösterge paneli
![Gösterge paneli](Analysis/dashboard.png)

## Çalıştırma
Bu klasörde:
```
pip install pandas numpy matplotlib scikit-learn streamlit
python Python\generate_data.py
python Python\plot_data.py
python Python\detect_thresholds.py
python Python\detect_iforest.py
python Python\compare_seeds.py
streamlit run Dashboard\app.py
```

## Sırada
- Gerçek motordan veri almak (ESP32, INA219, MPU6050, DS18B20).
- Eşikleri gerçek ölçümlere göre yeniden hesaplamak.

Anlatım, kod ve belgelerde bir yapay zekâ asistanından (Claude) yardım aldım.
