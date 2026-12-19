# 02 — PLC & ESP32 Communication Bridge

ESP32'yi bağımsız bir **sensör düğümü** olarak tasarlayıp RS485 üzerinden **Modbus RTU** ile bir master'a bağlayan proje. Master şimdilik bir Python programı (pymodbus); hedef, aynı protokolle bir Siemens S7-1200 PLC (CM 1241 RS485) ile konuşmak. Amaç yalnızca "çalıştırmak" değil; protokolü belgelemek, hata senaryolarını **ölçerek** test etmek ve bulunan sorunları dürüstçe kayda geçirmek.

## Durum
- [x] Protokol dokümanı (`Register-Map/modbus-register-map.md`)
- [x] ESP32: DS18B20 okuma (engellemeyen, hata kodlu)
- [x] ESP32: Modbus RTU slave (adres 1, 9600 8N1)
- [x] Python master (pymodbus): okuma/yazma, timeout, hata sınıflandırma
- [x] Hata senaryoları testi (14 senaryo, sonuçlar `Documentation/` içinde)
- [ ] Aralıklı okuma hatası (%1–3) kök neden analizi — **sürüm v2 ile ölçüm sürüyor** (aşağıda)
- [ ] Hat sonlandırma (120 Ω) deneyi
- [ ] İkinci slave (adres 2, ikinci ESP32)
- [ ] Bağlantı diyagramı
- [ ] Demo videosu
- [ ] Gerçek PLC ile test

## Mimari
```
DS18B20 ──► ESP32 DevKit V1 ──► MAX485 modülü ──► RS485 hattı (A/B) ──► USB-RS485 ──► PC (Python / pymodbus)
```

## Donanım ve bağlantılar
| Parça | Not |
|---|---|
| ESP32 DevKit V1 (CP2102) | Arduino IDE kartı: "ESP32 Dev Module". CP210x sürücüsü gerekir |
| DS18B20 | DATA → GPIO4, DATA ile 3V3 arasında 4,7 kΩ pull-up |
| MAX485 modülü (5 V) | VCC → VIN (5 V), DI → GPIO17 (TX2), RO → 1 kΩ → GPIO16 (RX2), GPIO16 ile GND arasında 2,2 kΩ (gerilim bölücü: 5 V → ~3,4 V), DE+RE birleşik → GPIO18 |
| USB-RS485 dönüştürücü (CH340) | PC'de COM5. A↔A, B↔B, GND ortak |
| Hat sonlandırma | **Henüz yok** (120 Ω deneyi planlı) |

Önemli: MAX485 modülü 5 V ile çalışır; RO çıkışı doğrudan ESP32'ye bağlanırsa giriş pini zarar görebilir, bu yüzden gerilim bölücü kullanılır.

## Yazılım
- **Firmware:** `ESP32/modbus_slave/modbus_slave.ino` — Arduino IDE 2.x; kütüphaneler: `OneWire`, `DallasTemperature`, `modbus-esp8266` (ModbusRTU).
- **Master:** `Modbus/read_test.py` (hızlı okuma testi), `Modbus/error_tests.py` (14 senaryolu test paketi).
- Python: 3.12, `pymodbus` 3.x, `pyserial`. pymodbus 3.x'te slave anahtar sözcüğü `device_id` (eski sürümlerde `slave`); betikler imzaya bakarak uygun olanı seçer.

## Register haritası (özet)
Tam belge: `Register-Map/modbus-register-map.md`.

| Tür | Adres | Anlamı |
|---|---|---|
| Input Reg | 0 | Sıcaklık, °C × 10 |
| Input Reg | 1 / 2 | Akım (mA) / titreşim (mg) — Proje 03 için ayrılmış, şimdilik 0 |
| Input Reg | 3 / 4 | Sensör durumu / hata kodu |
| Input Reg | 5, 6 | Çalışma süresi (üst/alt 16 bit, saniye) |
| Input Reg | 7 | Heartbeat (her saniye +1) |
| Holding Reg | 0 / 1 / 2 | Çalışma modu (0..2) / sıcaklık alarm eşiği (×10) / örnekleme periyodu (100..10000 ms) |
| Coil | 0 | LED |

CRC-16/MODBUS (polinom 0xA001, düşük bayt önce) kütüphane tarafından üretilir/denetlenir.

## Çalıştırma
1. Firmware'i Arduino IDE'den yükle (kart: ESP32 Dev Module, doğru COM portu).
2. Python ortamı: `cd Modbus` → `python -m venv .venv` → `.venv\Scripts\activate` → `pip install pymodbus pyserial`.
3. Hızlı okuma: `python read_test.py COM5`
4. Test paketi: `python error_tests.py COM5` (tümü) veya `python error_tests.py COM5 --skip-manual --reads 500` (yalnızca otomatik testler, test 10'da 500 okuma).
   Sonuçlar `Documentation/test_results.csv` ve `.md` dosyalarına yazılır.

## Test sonuçları (gerçek donanım)
İlk tam koşu: **14 testten 12'si geçti.** Elle yapılan 11–14 (A kablosu çek → ~500 ms timeout, tak → toparlanma, sensör kabloyu çek → ERROR_CODE=2, tak → 0) hepsi geçti.

| Test | Sonuç | Yorum |
|---|---|---|
| 5 — IR0'dan 20 register oku | **Başarısız** | İstisna 02 beklendi, bunun yerine OK döndü (aşağıda) |
| 10 — 100 ardışık okuma | **Başarısız (97/100)** | Aralıklı timeout; gecikme 49–71 ms (9600 baud'da 29 baytın tel süresi ≈ 33 ms) |

## Bulgular ve kök neden analizi

### Bulgu 1 — Aralıklı okuma hatası (%1–3)
| Koşul | Sonuç |
|---|---|
| Örnekleme periyodu 1000 ms (v1) | 97/100 |
| Örnekleme periyodu 10000 ms (v1) | 100/100, 100/100, 99/100 → 1 hata / 300 |

**Hipotez (doğrulanmadı):** `getTempCByIndex(0)` her çağrıda 1-Wire hattını tarar (~20 ms) ve OneWire kütüphanesi bu sırada kesmeleri kapatır; ESP32 o anda gelen Modbus çerçevesini kaçırır veya çerçeve sınırını yanlış algılar. Periyot uzayınca bu olay daha seyrek yaşandığı için hata azalıyor. 3/100 ile 1/300 farkı istatistik olarak zayıf olduğundan bu bir **kanıt değil, ipucudur.** Alternatif nedenler: elektriksel gürültü (sonlandırma/polarizasyon yok), USB-RS485 dönüştürücü zamanlaması.

**Doğrulama planı:** hatalı okumaların sıra numaraları arasındaki fark ≈ periyot / döngü süresi (1000 ms / ~54 ms ≈ 18–19) ise hata sensör döngüsüne bağlıdır.

**v2 düzeltmesi:** sensör adresi açılışta bir kez bulunup saklanır (`getTempC(adres)`), hat her turda taranmaz. Kablo çıkarılırsa adres yeniden aranır.

#### Ölçüm günlüğü (doldurulacak)
| Sürüm | Periyot | Okuma sayısı | Hata | Hatalı okuma numaraları | Aralarındaki fark | Ort. gecikme |
|---|---|---|---|---|---|---|
| v1 | 1000 ms | 500 | _ölçülecek_ | | | |
| v2 | 1000 ms | 500 | _ölçülecek_ | | | |

**Sonuç:** _ölçümden sonra yazılacak (hipotez doğrulandı / reddedildi)._

### Bulgu 2 — Tanımsız register'lar hata yerine 0 döndürüyor
IR0'dan 20 register okununca yalnızca IR0–7 tanımlı olduğu halde istisna gelmedi: `[248, 0, 0, 1, 0, 0, 1432, 1432, 0, 0, …, 0]`. Kütüphane yalnızca **başlangıç adresini** denetliyor. Modbus standardına göre istisna 02 dönmeliydi; bu bir sapmadır.

## Bilinen sınırlamalar
- Aralık dışı Holding Register yazımı istisna 03 üretmez; firmware değeri saniyede bir varsayılana geri alır (protokol dokümanında hedef/gerçek ayrı belirtildi).
- Okuma aralığı tanımsız register'lara taşarsa istisna 02 yerine 0 döner (yalnızca başlangıç adresi denetlenir).
- Hat sonlandırma (120 Ω) ve polarizasyon direnci yok; hat kısa olduğu için çalışıyor, uzun hatta güvenilir kabul edilemez.
- Akım ve titreşim register'ları (IR1, IR2) şimdilik 0; Proje 03 donanımı ile dolacak.
- Gerçek bir PLC ile test edilmedi; master şu an Python.
- Çok sayıda ardışık okumada %1–3 hata gözlendi; kök neden analizi sürüyor (Bulgu 1).

## Gerçek donanım ve simülasyon
Bu projedeki her ölçüm gerçek donanımdan alınmıştır (ESP32 + MAX485 + USB-RS485). Python tarafını sınamak için geliştirme sırasında sanal (pty) bir slave simülatörü kullanıldı; **o simülatörün çıktıları sonuç olarak yayımlanmadı.**

## Sonraki adımlar
1. v1/v2 karşılaştırmalı ölçüm (yukarıdaki günlük).
2. 120 Ω sonlandırma ve polarizasyon deneyi, 19200 baud denemesi.
3. İkinci ESP32 ile adres 2; tek hatta iki slave.
4. Bağlantı diyagramı ve kısa demo videosu.
5. PLC (CM 1241) ile test — TIA Portal lisansı çözülünce.
