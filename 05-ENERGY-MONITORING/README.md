# 05 — Industrial Energy & Production Monitoring

## Amaç
Üretim hattı performansını izlemek: üretim sayacı, duruşlar, enerji tüketimi ve OEE.

## Durum
- [ ] Veri modeli (çevrim, üretim, hatalı ürün, duruş nedeni/süresi, enerji)
- [ ] OEE hesabı (A × P × Q)
- [ ] Duruş analizi (Pareto)
- [ ] Enerji modeli (kWh)
- [ ] Günlük rapor (otomatik)
- [ ] Dashboard

## OEE
- Kullanılabilirlik A = çalışma süresi / planlı üretim süresi
- Performans P = (ideal çevrim süresi × toplam adet) / çalışma süresi
- Kalite Q = sağlam adet / toplam adet
- OEE = A × P × Q

## Gerçek donanım ve simülasyon
- Gerçek: motor ("hat"), INA219 (akım/güç), IR sensör (ürün sayacı), butonlar (hatalı ürün, duruş nedeni).
- Simülasyon: üretim hızı ve vardiya verisi.

## Bilinen sınırlamalar
- Enerji ölçümü 12 V düşük gerilim sistemindedir; şebeke enerjisi ölçülmez.
