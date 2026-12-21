# 02 — PLC & ESP32 Communication Bridge

ESP32'yi bağımsız bir **sensör düğümü** olarak tasarlayıp RS485 üzerinden **Modbus RTU** ile bir master'a bağlayan proje. Master şimdilik bir Python programı (pymodbus); hedef, aynı protokolle bir Siemens S7-1200 PLC (CM 1241 RS485) ile konuşmak. Amaç yalnızca "çalıştırmak" değil; protokolü belgelemek, hata senaryolarını **ölçerek** test etmek ve bulunan sorunları dürüstçe kayda geçirmek.

## Belgeler
- **`Documentation/Gelistirme-Gunlugu.md`** — projenin baştan sona ayrıntılı anlatımı: ne yapıldı, neden, hangi hatalar çıktı, nasıl çözüldü, hangi ölçümler alındı.
- `Register-Map/modbus-register-map.md` — protokol belgesi.
- `Documentation/test_results_*` ve `link_quality.csv` — ham ölçüm verileri.

## Durum
- [x] Protokol dokümanı (`Register-Map/modbus-register-map.md`)
- [x] ESP32: DS18B20 okuma (engellemeyen, hata kodlu)
- [x] ESP32: Modbus RTU slave (adres 1, 9600 8N1)
- [x] Python master (pymodbus): okuma/yazma, timeout, hata sınıflandırma
- [x] Hata senaryoları testi (14 senaryo, sonuçlar `Documentation/` içinde)
- [x] Aralıklı okuma hatası (%4–5) kök neden analizi ve v2 ile giderilmesi (Bulgu 1)
- [x] Hat kalitesi ölçümü (9600 ve 115200 baud) ve sonlandırma doğrulaması
- [ ] İkinci slave (adres 2, ikinci ESP32)
- [x] Bağlantı diyagramı
- [ ] Demo videosu
- [ ] Gerçek PLC ile test

## Fotoğraflar
Devrenin gerçek fotoğrafları `Documentation/Photos/` klasöründedir.

| Görsel | Açıklama |
|---|---|
| ![Genel görünüm](Documentation/Photos/01-overview.jpg) | Tüm devre: ESP32, MAX485 modülü, DS18B20, USB-RS485 dönüştürücü |
| ![Yakın çekim](Documentation/Photos/02-wiring-closeup.jpg) | MAX485 ve gerilim bölücü bağlantısı (1 kΩ + 2,2 kΩ) |
| ![Test çıktısı](Documentation/Photos/03-test-output.png) | `error_tests.py` terminal çıktısı |

## Mimari
![Bağlantı şeması](Documentation/Diagrams/baglanti-semasi.png)

*Şema, kurulan gerçek devreyi gösterir (pinler ve direnç değerleri firmware ve ölçümlerle aynıdır). Kaynak dosya: `Documentation/Diagrams/baglanti-semasi.svg`.*

Blok akışı:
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
| Hat sonlandırma | Her iki modülde **dahili 120 Ω** var (multimetreyle doğrulandı: ayrıyken her biri 120 Ω, bağlıyken hat 60 Ω). Ek direnç takılmadı |

Önemli: MAX485 modülü 5 V ile çalışır; RO çıkışı doğrudan ESP32'ye bağlanırsa giriş pini zarar görebilir, bu yüzden gerilim bölücü kullanılır.

## Yazılım
- **Firmware:** `ESP32/modbus_slave_v1/` (ilk sürüm) ve `ESP32/modbus_slave_v2/` (sensör adresi önbellekli sürüm) — Arduino IDE 2.x; her klasör kendi adındaki `.ino` ile açılır; kütüphaneler: `OneWire`, `DallasTemperature`, `modbus-esp8266` (ModbusRTU).
- **Master:** `Modbus/read_test.py` (hızlı okuma testi), `Modbus/error_tests.py` (14 senaryolu test paketi), `Modbus/link_quality.py` (baud/kablo/sonlandırma karşılaştırması; sonuçları `Documentation/link_quality.csv` dosyasına ekler).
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
4. Test paketi: `python error_tests.py COM5` (tümü) veya `python error_tests.py COM5 --skip-manual --reads 500 --tag v2_1000ms` (yalnızca otomatik testler, test 10'da 500 okuma).
   Sonuçlar `Documentation/test_results_<etiket>.csv` ve `.md` dosyalarına yazılır (etiket verilmezse `test_results.csv`).

## Test sonuçları (gerçek donanım)
İlk tam koşu (v1): **14 testten 12'si geçti.** v2 ile tam koşu (`test_results_v2_tum`): **14 testten 13'ü geçti**; kalan tek başarısızlık test 5 (Bulgu 2). Elle yapılan testler 11–14 v2'de de geçti.

İlk koşudaki ayrıntı: Elle yapılan 11–14 (A kablosu çek → ~500 ms timeout, tak → toparlanma, sensör kabloyu çek → ERROR_CODE=2, tak → 0) hepsi geçti.

| Test | Sonuç | Yorum |
|---|---|---|
| 5 — IR0'dan 20 register oku | **Başarısız** | İstisna 02 beklendi, bunun yerine OK döndü (aşağıda) |
| 10 — ardışık okuma | v1: **Başarısız** (97/100, sonra 478/500 ve 477/500); v2: **Geçti** (500/500 iki kez) | Bkz. Bulgu 1. Gecikme 49–58 ms (9600 baud'da 29 baytın tel süresi ≈ 33 ms) |

## Bulgular ve kök neden analizi

### Bulgu 1 — Aralıklı okuma hatası: sensör okuması Modbus yanıtını bozuyordu (v2 ile giderildi)

**Gözlem.** Örnekleme periyodu 1000 ms iken 500 ardışık okumada v1 yazılımı iki ayrı koşuda **%4,4 ve %4,6** hata verdi. Hatalar rastgele dağılmadı; düzenli aralıklarla geldi.

**Aynı koşulda karşılaştırmalı ölçüm** (aynı donanım, aynı PC, `error_tests.py --skip-manual --reads 500`):

| Sürüm | Koşu | Başarılı / 500 | Hata | Gecikme min / ort / maks (ms) |
|---|---|---|---|---|
| v1 (`getTempCByIndex`) | 1 | 478 | 22 | 49 / 54 / 72 |
| v1 | 2 | 477 | 23 | 49 / 54 / 73 |
| v2 (adres önbellekli) | 1 | 500 | 0 | 49 / 54 / 58 |
| v2 | 2 | 500 | 0 | 49 / 54 / 58 |

Ham sonuçlar: `Documentation/test_results_v1_1000ms*.csv|md`, `test_results_v2_1000ms*.csv|md`.

**Hatanın zaman deseni.** Hatalı okumaların sıra numaraları arasındaki fark 24, 9, 40 okuma çıkıyor. Başarılı bir okuma döngüsü yaklaşık 64 ms, başarısız bir okuma ise 500 ms'lik zaman aşımı kadar sürüyor. Bu süreler hesaba katılınca farklar şuna dönüşüyor:
- 9 okuma ≈ 8 × 0,064 + 0,5 ≈ **1,0 s**
- 24 okuma ≈ 23 × 0,064 + 0,5 ≈ **2,0 s**
- 40 okuma ≈ 39 × 0,064 + 0,5 ≈ **3,0 s**

Yani hatalar saniyenin tam katlarında oluşuyor: ESP32'nin 1 saniyelik sensör/güncelleme döngüsüne kilitli. (Bazı saniyelerde hata oluşmuyor; hata bir önceki zaman aşımına denk gelen saniyede de saklanmış olabilir.) Bu, hatanın elektriksel gürültüden değil, ESP32 içindeki periyodik bir işten kaynaklandığını gösteriyor.

**Kök neden (güçlü kanıtlı yorum, tek başına kesin kanıt değil).** `getTempCByIndex(0)` her çağrıda 1-Wire hattını yeniden tarar (~20 ms) ve OneWire kütüphanesi bu sırada kesmeleri kapatır. ESP32 o anda gelen Modbus çerçevesini kaçırır ya da çerçeve sınırını yanlış algılar. Periyot 10 saniyeye çıkarıldığında hata 1/300'e düşmüştü (v1, ön gözlem); bu da aynı yönü gösteriyordu.

**v2 değişikliği** (`ESP32/modbus_slave_v2`, v1'den tek fark): sensör adresi açılışta bir kez bulunup saklanır (`getTempC(adres)`), hat her turda taranmaz. Kablo koparsa adres yeniden aranır (test 13–14 ile doğrulandı).

**Sonuç.** v2'de 1000 örnekte 0 hata; v1'de 1000 örnekte 45 hata. Hata, sensör okuma yönteminin değiştirilmesiyle ortadan kalktı. Kesin mekanizmayı (kesmelerin kapanması mı, tarama süresi mi) ayrıca izole etmedik; osiloskop ya da mantık analizörü ile doğrulanabilir.

**Sınırlar:** her sürümden iki koşu alındı; tek sıcaklık sensörü, 9600 baud, kısa hat, sonlandırma yok. Daha uzun hat ve yüksek baud hızında davranış ölçülmedi.

### Gözlem — test 2'de tek seferlik başarısızlık
v2 koşularından birinde test 2 başarısız göründü (HR1=700 yazılıp 600 okundu). Test o sırada yazma isteğinin sonucunu denetlemiyordu; en olası açıklama yazma isteğinin kaybolmasıydı. Test düzeltildi: artık yazma sonucu ayrıca denetlenip nota yazılıyor. Diğer üç v2 koşusunda (toplam dört) başarısızlık görülmedi. Tekrar ederse ayrıca incelenecek.

### Bulgu 2 — Tanımsız register'lar hata yerine 0 döndürüyor
IR0'dan 20 register okununca yalnızca IR0–7 tanımlı olduğu halde istisna gelmedi: `[248, 0, 0, 1, 0, 0, 1432, 1432, 0, 0, …, 0]`. Kütüphane yalnızca **başlangıç adresini** denetliyor. Modbus standardına göre istisna 02 dönmeliydi; bu bir sapmadır.

### Bulgu 3 — Hat kalitesi: hız ve sonlandırma

**Ölçüm koşulu:** v2 firmware, 21 cm RS485 hattı, hat her iki ucunda dahili 120 Ω ile sonlandırılmış, 1000 okuma/koşu.

| Baud | Başarılı / 1000 | Hata | Gecikme min / ort / maks (ms) |
|---|---|---|---|
| 9600 | 1000 | %0,00 | 49 / 54 / 58 |
| 115200 | 1000 | %0,00 | 14 / 22 / 24 |

Ham veri: `Documentation/link_quality.csv`.

**Gecikmenin çözümlemesi.** Bir istek-yanıt çifti yaklaşık 29 bayt taşır (8 bit + start + stop = 10 bit/bayt). Kabloda geçen süre 9600 baud'da ≈ 33 ms, 115200 baud'da ≈ 3 ms. Ölçülen ortalamadan bu süre çıkarılınca iki hızda da yaklaşık **20 ms** kalıyor (54 − 33 ≈ 21; 22 − 3 ≈ 19). Bu sabit pay, hızdan bağımsız olarak USB-RS485 dönüştürücü, USB ve işletim sistemi/Python tarafından geliyor. Hızı 12 kat artırmak gecikmeyi %60 azalttı ama sıfıra yaklaştırmadı; asıl darboğaz artık hat değil, master tarafı.

**Sonlandırma — multimetreyle doğrulama.** Başlangıçta hatta direnç olmadığı varsayılmıştı; ilk iki ölçüm satırı yanlışlıkla "sonlandırma yok" diye kaydedilmişti (düzeltildi). Varsayımı sınamak için devre **güçsüzken** (USB'ler çıkarılı) multimetre Ω konumunda ölçüldü. Ölçüm önce probların birbirine değdirilmesiyle (≈ 0 Ω) doğrulandı.

| Ölçüm | Okunan A–B direnci |
|---|---|
| Hat bağlıyken (iki modül A-A, B-B bağlı) | ≈ 60 Ω |
| MAX485 modülü, hattan ayrılmış | ≈ 120 Ω |
| USB-RS485 dönüştürücü, hattan ayrılmış | ≈ 120 Ω |

İki paralel 120 Ω = 60 Ω; ölçümler tutarlı. Yani **iki modülün her birinde fabrikadan 120 Ω sonlandırma var**, hat zaten iki ucundan sonlandırılmış. Elde 120 Ω direnç olmasına rağmen ek direnç **takılmadı**: üçüncü bir direnç paralel yük ≈ 40 Ω yaparak sürücüyü gereksiz zorlardı. Dirençleri devre dışı bırakmak için bir jumper/anahtar bulunamadı; çıkarmak lehimli parçayı sökmeyi gerektirdiğinden sonlandırmasız karşılaştırma yapılmadı (modüle zarar riski). Tam yöntem ve gerekçeler: `Documentation/Gelistirme-Gunlugu.md`, Bölüm 9.2.

## Bilinen sınırlamalar
- Aralık dışı Holding Register yazımı istisna 03 üretmez; firmware değeri saniyede bir varsayılana geri alır (protokol dokümanında hedef/gerçek ayrı belirtildi).
- Okuma aralığı tanımsız register'lara taşarsa istisna 02 yerine 0 döner (yalnızca başlangıç adresi denetlenir).
- Hat yalnızca **21 cm** ve dahili 120 Ω ile her iki ucundan sonlandırılmış olarak ölçüldü. Sonlandırmasız hat, uzun kablo (metre mertebesi) ve polarizasyon dirençleri denenmedi; bu konfigürasyonlarda davranış bilinmiyor.
- Akım ve titreşim register'ları (IR1, IR2) şimdilik 0; Proje 03 donanımı ile dolacak.
- Gerçek bir PLC ile test edilmedi; master şu an Python.
- v1 firmware'inde sensör döngüsüyle eşzamanlı okuma hataları vardı (%4–5); v2'de 1000 örnekte gözlenmedi. Daha uzun hat ve yüksek baud hızında doğrulanmadı.

## Gerçek donanım ve simülasyon
Bu projedeki her ölçüm gerçek donanımdan alınmıştır (ESP32 + MAX485 + USB-RS485). Python tarafını sınamak için geliştirme sırasında sanal (pty) bir slave simülatörü kullanıldı; **o simülatörün çıktıları sonuç olarak yayımlanmadı.**

## Sonraki adımlar
1. İkinci ESP32 ile adres 2; tek hatta iki slave. **Bekliyor:** ikinci bir MAX485 modülü gerekiyor (elde yok). Hatta iki dahili 120 Ω'a ek olarak üçüncüsü gelirse ≈ 40 Ω yük oluşur; orta düğümde sonlandırmanın devre dışı bırakılması gerekecek.
2. Kısa demo videosu.
3. PLC (CM 1241) ile test — TIA Portal lisansı çözülünce.
