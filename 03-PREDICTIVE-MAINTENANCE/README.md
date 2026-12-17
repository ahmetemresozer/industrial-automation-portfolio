# 03 — Predictive Maintenance & Condition Monitoring

## Amaç
Küçük bir DC motorun akım, sıcaklık ve titreşim verisini kaydedip motorun durumunu (Normal / Uyarı / Arıza) değerlendiren bir izleme sistemi.

## Durum
- [ ] Veri üretici (sentetik veri, pipeline geliştirmek için)
- [ ] CSV logger
- [ ] Veri işleme (hareketli ortalama, standart sapma, pencere özellikleri)
- [ ] Eşik tabanlı tespit
- [ ] Isolation Forest
- [ ] Durum sınıflandırması
- [ ] Dashboard (Streamlit)
- [ ] Gerçek motor verisi (ESP32 + INA219 + MPU6050 + DS18B20)
- [ ] Karşılaştırma raporu

## Mimari
Sensörler → ESP32 → seri/Modbus → Python → CSV → işleme → anomali tespiti → sınıflandırma → dashboard

## Gerçek donanım ve simülasyon
- Gerçek: motor, akım (INA219), titreşim (MPU6050), sıcaklık (DS18B20). Aşırı yük, dengesizlik ve sıkışma gerçekten oluşturulur.
- Simülasyon/sentetik: pipeline geliştirme verisi, soğutma arızası.

## Bilinen sınırlamalar
- MPU6050 ile profesyonel rulman teşhisi yapılamaz; yalnızca titreşim eğilimi izlenir.
- Sentetik veri gerçek ölçüm olarak sunulmaz.
- Eşikler bu küçük motorun gerçek ölçümlerine göre belirlenir (mA mertebesinde).
