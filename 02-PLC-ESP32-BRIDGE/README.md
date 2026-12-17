# 02 — PLC & ESP32 Communication Bridge

## Amaç
ESP32'yi bağımsız bir sensör kontrolcüsü olarak tasarlamak ve RS485 üzerinden Modbus RTU ile bir master'a (şimdilik Python, ileride PLC) bağlamak.

## Durum
- [ ] Protokol dokümanı (`Register-Map/modbus-register-map.md`)
- [ ] ESP32: DS18B20 okuma
- [ ] ESP32: Modbus RTU slave (adres 1)
- [ ] Python master (pymodbus): okuma/yazma, CRC, timeout, retry
- [ ] Hata senaryoları testi (timeout, CRC, geçersiz adres, aralık dışı değer)
- [ ] İkinci slave (adres 2)
- [ ] Bağlantı diyagramı
- [ ] Demo videosu

## Mimari
```
DS18B20 → ESP32 → MAX485 → RS485 hattı (A/B) → USB-RS485 → Python master
```

## Kullanılan yazılım ve donanım
ESP32 DevKit V1, MAX485 modülü (5 V), USB-RS485 dönüştürücü, DS18B20, Arduino IDE/PlatformIO, Python (pymodbus, pyserial).

## Gerçek donanım ve simülasyon
Tamamı gerçek donanım. PLC tarafı şimdilik Python master ile temsil edilir; gerçek PLC bağlantısı (CM 1241 RS485) sonraki aşamadır.

## Bilinen sınırlamalar
- Gerçek bir PLC ile test edilmedi.
