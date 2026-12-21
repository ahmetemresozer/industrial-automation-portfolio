# Proje 02 — Geliştirme Günlüğü

Bu belge, projenin sıfırdan bugüne nasıl geliştirildiğini sırasıyla anlatır: ne yapıldı, neden yapıldı, ne ölçüldü, nerede hata yapıldı ve nasıl düzeltildi. Kısa özet için `../README.md` dosyasına bakın.

**Çalışma yöntemi (dürüstlük notu).** Geliştirme sürecinde bir yapay zekâ asistanından (Claude, Anthropic) öğrenme ve kod desteği alındı: adım adım anlatım, test betiklerinin taslakları, ölçüm sonuçlarının yorumlanması. Devrenin kurulması, bağlantıların yapılması, firmware'in yüklenmesi, tüm ölçümlerin ve testlerin çalıştırılması ve sonuçların repoya eklenmesi yazar tarafından gerçek donanımda yapılmıştır. Betikler yazar tarafından çalıştırılmış, hatalar ve düzeltmeler aşağıda kayıtlıdır.

---

## 1. Hedef
ESP32'yi bağımsız bir sıcaklık düğümü yapıp RS485 üzerinden Modbus RTU ile bir master'a bağlamak. Master şimdilik bilgisayardaki Python programı; hedef, aynı protokolle bir Siemens S7-1200 PLC (CM 1241 RS485). Proje yalnızca "çalışsın" diye değil, **ölçülebilir ve tekrarlanabilir** olsun diye kuruldu: protokol belgelendi, hata senaryoları test edildi, bulunan sorunlar kayda geçirildi.

## 2. Aşama 1 — Geliştirme ortamı
- Git ve GitHub deposu (`industrial-automation-portfolio`), her projenin kendi klasörü ve README'si.
- Python 3.12, VS Code, proje başına sanal ortam (`.venv`, `.gitignore` ile repo dışı).
- Python paketleri: `pymodbus`, `pyserial`.
- Arduino IDE 2.3.11; kart "ESP32 Dev Module"; kütüphaneler `OneWire`, `DallasTemperature`, `modbus-esp8266`.
- **İlk sorun:** İlk yüklemede "Failed to connect to ESP32: No serial data received" hatası alındı ve port COM1 seçiliydi. Cihaz Aygıt Yöneticisi'nde "Diğer aygıtlar" altında "CP2102 USB to UART Bridge Controller" olarak görünüyordu: **sürücü yüklü değildi.** CP210x sürücüsü yüklenince doğru COM portu belirdi ve yükleme başarılı oldu (kart üzerindeki mavi LED yanıp sönmeye başladı).

## 3. Aşama 2 — Protokolün önce tasarlanması
Kod yazmadan önce `Register-Map/modbus-register-map.md` yazıldı: fiziksel katman (RS485, 9600 8N1), adres tabloları (Input/Holding Register, Coil), ölçekleme (sıcaklık °C × 10, işaretli), hata kodları ve Modbus istisna kodları. Böylece firmware ve test betikleri aynı belgeye göre yazıldı. Sonradan bu belgenin bazı maddeleri gerçeklenen davranışla uyuşmadığı için güncellendi (bkz. Bölüm 8).

## 4. Aşama 3 — Sensörün çalıştırılması (DS18B20)
- Bağlantı: veri ucu GPIO4, veri ile 3V3 arasında 4,7 kΩ yukarı çekme direnci.
- İlk deneme: Serial Monitor'de `HATA: sensor okunamadi (-127)`. Bu değer DallasTemperature kütüphanesinin "sensör bulunamadı/bağlantı yok" göstergesi. Kablo bağlantısında bir hata olduğu bulundu ve düzeltildi.
- Doğrulama: sensör ucu elle ısıtılınca değer yükseldi, bırakılınca düştü. Yani gerçek ölçüm, sabit/uydurma bir değer değil.
- Tasarım kararı: sensör okuması **bloklamasız** yapıldı (`setWaitForConversion(false)`): dönüşüm isteği gönderilir, sonuç 800 ms sonra okunur. Amaç, 12 bit dönüşüm süresince Modbus isteklerinin cevapsız kalmaması.

## 5. Aşama 4 — RS485 donanımı
| Bağlantı | Neden |
|---|---|
| MAX485 modülü **5 V** ile beslenir (VIN) | Modül 5 V çalışıyor |
| RO (alıcı çıkışı) → **1 kΩ** → GPIO16; GPIO16 ile GND arasında **2,2 kΩ** | 5 V'luk RO çıkışını ESP32'nin 3,3 V girişine uygun hâle getiren gerilim bölücü (≈ 3,4 V). Doğrudan bağlamak GPIO'ya zarar verebilir |
| DI → GPIO17 (TX2), RO → GPIO16 (RX2) | ESP32'nin ikinci UART'ı (Serial2) |
| DE ve RE birleştirilip → GPIO18 | Yarı çift yönlü hatta tek pinle gönder/al yönü seçilir |
| A/B → USB-RS485 dönüştürücü (COM5), GND ortak | Bilgisayar tarafı |

Dönüştürücünün sürücüsü yüklendi, aygıt COM5 olarak göründü.

### Firmware tasarımı (`ESP32/modbus_slave_v1`, `v2`)
- Slave adresi 1, 9600 baud, 8N1; Input Register 0–7, Holding Register 0–2, Coil 0 (LED).
- Hata kodları: 1 = sensör açılışta bulunamadı, 2 = okuma hatası (−127 °C veya 85 °C açılış değeri).
- Heartbeat ve çalışma süresi her saniye güncellenir (master takılma tespiti için).
- **Bilinçli geçici çözüm:** Holding Register'lara aralık dışı değer yazılırsa kütüphane bunu kabul ediyor. Firmware bu değerleri saniyede bir varsayılana geri alıyor (`sanitizeHoldingRegisters`). Bu, protokol belgesindeki istisna 03 davranışı değildir; bilinen sınırlama olarak kayıtlıdır.

## 6. Aşama 5 — Python master
- `Modbus/read_test.py`: Input Register 0–7'yi on kez okur, LED coil'ini açıp kapatır.
- pymodbus 3.x'te slave kimliği parametresi `device_id`, eski sürümlerde `slave`; ayrıca `count` yalnızca anahtar sözcükle verilebiliyor. Betikler `inspect.signature` ile doğru parametreyi seçiyor.
- Geliştirme sırasında Python tarafını denemek için bilgisayarda sanal (pty) bir slave simülatörü kullanıldı. **Simülatör çıktıları sonuç olarak yayımlanmadı;** README'deki tüm ölçümler gerçek donanımdandır.

## 7. Aşama 6 — Hata senaryosu testleri (`Modbus/error_tests.py`)
14 senaryo: 1–10 otomatik, 11–14 elle (kablo sök/tak). Her koşu `Documentation/test_results_<etiket>.csv|md` dosyalarına yazılır.

| # | Senaryo | Beklenen |
|---|---|---|
| 1 | Normal okuma | Geçerli sıcaklık |
| 2 | Geçerli holding yazma ve geri okuma | Yazılan değer okunur |
| 3 | Aralık dışı holding yazma | Değer kabul edilmez |
| 4 | Tanımsız adres (IR 100) | İstisna 02 |
| 5 | Okuma aralığı tanımlı register'ları aşıyor | İstisna 02 |
| 6 | Desteklenmeyen fonksiyon (FC 07) | İstisna 01 |
| 7 | Coil yaz/oku | Açık/kapalı doğru okunur |
| 8 | Yanlış slave adresi | Yanıt yok (timeout) |
| 9 | Yanlış baud (master 19200, slave 9600) | Geçerli yanıt yok |
| 10 | Ardışık okumalar | Hata yok |
| 11–14 | A kablosu çek/tak, sensör kablosu çek/tak | Timeout, toparlanma, ERROR_CODE 2 → 0 |

**İlk gerçek koşu: 14 testten 12'si geçti.** Başarısızlar: test 5 ve test 10 (aşağıda).

## 8. Aşama 7 — Bulunan sorunlar ve çözümleme

### 8.1 Test 5: tanımsız register'lar sıfır dönüyor
IR0'dan 20 register okununca istisna yerine yanıt geldi: `[248, 0, 0, 1, 0, 0, 1432, 1432, 0, …, 0]`. Yalnızca IR0–7 tanımlı; kütüphane **sadece başlangıç adresini** denetliyor. Modbus standardından bir sapma. Düzeltilmedi, **belgelendi**.

### 8.2 Test 10: aralıklı okuma hatası
- İlk gözlem: 100 okumada 97 başarılı (3 hata).
- Örnekleme periyodu 10 saniyeye çıkarılınca: 300 okumada 1 hata. Bu, sorunun sensör döngüsüyle ilgili olabileceğini düşündürdü ama istatistik olarak zayıftı (hipotez, kanıt değil).
- Hipotez: `getTempCByIndex(0)` her çağrıda 1-Wire hattını tarar (~20 ms) ve OneWire kütüphanesi bu sırada kesmeleri kapatır; ESP32 gelen Modbus çerçevesini kaçırabilir.
- **Adil karşılaştırma:** aynı koşulda (periyot 1000 ms, 500 okuma) v1 ve v2 ikişer kez ölçüldü:

| Sürüm | Koşu 1 | Koşu 2 |
|---|---|---|
| v1 | 478/500 | 477/500 |
| v2 (sensör adresi önbellekli) | 500/500 | 500/500 |

v1'de 1000 okumada 45 hata (%4,5), v2'de 0.

- **Zaman deseni ve bir tahmin düzeltmesi.** Başta hataların ≈ 18–19 okumada bir geleceğini tahmin etmiştik. Gerçek aralıklar 24, 9 ve 40 okuma çıktı. Başarısız bir okumanın 500 ms zaman aşımı kadar sürdüğü hesaba katılmamıştı. Düzeltilmiş hesapla bu aralıklar ≈ 1,0 s, 2,0 s ve 3,0 s eder: **hatalar saniyenin tam katlarında oluşuyor**, yani ESP32'nin 1 saniyelik sensör döngüsüne kilitli. Bu, nedenin elektriksel gürültü değil ESP32 içindeki periyodik iş olduğunu güçlü biçimde destekliyor. (Kesin mekanizma — kesmelerin kapanması mı, tarama süresi mi — mantık analizörü/osiloskopla ayrıca izole edilmedi.)

### 8.3 Test 2'deki tek seferlik başarısızlık ve test hatası
v2 koşularının birinde test 2 "HR1=600" okuyarak kaldı. Testin yazma isteğinin sonucunu hiç denetlemediği görüldü; en olası açıklama yazma isteğinin kaybolmasıydı. Test düzeltildi: yazma sonucu ayrıca denetlenip nota yazılıyor. Sonraki koşularda (v2 tam koşu, v2 kontrol, v2 son) sorun görülmedi.

### 8.4 Elle testler (v2 ile)
A kablosu çekilince yaklaşık 500 ms sonra timeout; takılınca haberleşme kendiliğinden toparlandı; DS18B20 koparılınca `ERROR_CODE=2`, `SENSOR_STATUS=0`; geri takılınca `ERROR_CODE=0`. Hepsi geçti. Bu, v2'deki "sensör adresini sakla" değişikliğinin kablo kopmasını hâlâ yakaladığını gösterir (kopunca adres yeniden aranır).

## 9. Aşama 8 — Hat kalitesi ve sonlandırma

### 9.1 Hız karşılaştırması
`Modbus/link_quality.py` ile 21 cm hatta, 1000 okuma/koşu:

| Baud | Başarılı / 1000 | Gecikme min / ort / maks |
|---|---|---|
| 9600 | 1000 | 49 / 54 / 58 ms |
| 115200 | 1000 | 14 / 22 / 24 ms |

Gecikme çözümlemesi: bir istek-yanıt yaklaşık 29 bayt (bayt başına 10 bit). Kabloda geçen süre 9600'de ≈ 33 ms, 115200'de ≈ 3 ms. Ölçülenden çıkarılınca iki hızda da ≈ 20 ms kalıyor: bu sabit pay hızdan bağımsız, USB-RS485 dönüştürücü + USB + işletim sistemi/Python gecikmesi. 12 kat hız artışı gecikmeyi %60 azalttı ama asıl darboğaz artık master tarafında.

### 9.2 Hat sonlandırmasının multimetreyle belirlenmesi
**Soru:** Hatta sonlandırma direnci var mı? Başlangıçta "yok" varsayılmıştı ve ilk iki ölçüm satırı yanlışlıkla "sonlandırma: yok" diye kaydedilmişti. Varsayımı doğrulamak için multimetre kullanıldı.

**Yöntem (adım adım):**
1. Her iki USB de çıkarıldı: devrede güç yok. (Güç varken direnç ölçülmez; hem yanlış değer verir hem cihaza zarar verebilir.)
2. Multimetre Ω konumuna alındı. Siyah prob COM girişinde, kırmızı prob VΩ girişinde. Probların uçları birbirine değdirilip ≈ 0 Ω görülerek, ayrılınca `OL` görülerek multimetrenin çalıştığı doğrulandı.
3. **Hat bağlıyken** (iki modül birbirine A-A, B-B bağlı) MAX485'in A–B uçları arasında ölçüldü: **≈ 60 Ω**. Dönüştürücünün A–B uçları arasında da aynı değer okundu (aynı hattı ölçtüğü için beklenen sonuç).
4. Okumanın tek başına neyi gösterdiği belirsizdi: iki modülün her biri 60 Ω olsaydı hat 30 Ω görünürdü; bağlıyken 60 Ω görülmesi bununla çelişiyor. Bu yüzden modüller birbirinden **ayrılarak** (her iki A ve B bağlantısı çözülerek) yeniden ölçüldü.
5. **Ayrıyken:** MAX485 modülünde A–B ≈ **120 Ω**, USB-RS485 dönüştürücüde A–B ≈ **120 Ω**.
6. Modüller görsel olarak incelendi: "121" işaretli bir parça görülmedi ve jumper/anahtar bildirilmedi. Dirençleri devre dışı bırakmanın kolay bir yolu (jumper) bulunamadı.

**Yorum:** İki paralel 120 Ω = 60 Ω; ölçümler birbiriyle tutarlı. Her iki modülde fabrikadan dahili 120 Ω sonlandırma var, hat zaten iki ucundan sonlandırılmış. Elde 120 Ω direnç olmasına rağmen **ek direnç takılmadı**: üçüncü bir 120 Ω paralel bağlansa yük ≈ 40 Ω'a düşerdi, bu RS485 sürücüsü için gereksiz bir yüktür.

**Sonuç:** Önceki ölçümlerin "sonlandırma yok" etiketi yanlıştı; `Documentation/link_quality.csv` ve README düzeltildi. Sonlandırmanın etkisini ölçmek için dirençleri çıkarmak lehimli SMD parçaları sökmeyi gerektirdiğinden, modüle zarar riski nedeniyle yapılmadı. **Sonlandırmasız hat, uzun hat ve polarizasyon dirençleri denenmedi.**

## 10. Hatalar ve dersler
| Ne oldu | Neden | Nasıl çözüldü / ders |
|---|---|---|
| ESP32'ye yüklenmiyor (COM1) | CP210x sürücüsü yoktu | Sürücü yüklendi; "Diğer aygıtlar" altındaki bilinmeyen aygıt işarettir |
| Sensör −127 | Kablo bağlantı hatası | Bağlantı düzeltildi; elle ısıtma ile doğrulandı |
| Test 10'da %3–5 hata | 1-Wire taraması ile Modbus çerçevesinin çakışması (güçlü kanıtlı yorum) | v2: sensör adresi önbelleğe alındı; aynı koşulda v1/v2 karşılaştırması |
| Hata aralığı tahmini tutmadı (18–19 yerine 24/9/40) | Zaman aşımının (500 ms) okuma süresine etkisi unutulmuştu | Hesap düzeltildi; hatanın saniye katlarında oluştuğu görüldü |
| Test 2 bir kez başarısız göründü | Testte yazma sonucu denetlenmiyordu | Test düzeltildi |
| "Sonlandırma yok" varsayımı | Modüllerde dahili 120 Ω olduğu bilinmiyordu | Multimetre ile ölçüldü; kayıtlar düzeltildi |
| Test sonucu "Başarılı" gibi görünen test 3 | Kütüphane istisna 03 üretmiyor, değeri firmware geri alıyor | Not düşüldü, protokol belgesinde hedef/gerçekleşen davranış ayrıldı |

## 11. Yeniden üretme
1. `ESP32/modbus_slave_v2/modbus_slave_v2.ino` dosyasını (BAUD = 9600) yükleyin.
2. `Modbus` klasöründe sanal ortam kurup `pip install pymodbus pyserial` çalıştırın.
3. `python error_tests.py COM5 --skip-manual --reads 500 --tag v2` komutuyla otomatik testleri koşun.
4. `python link_quality.py COM5 --baud 9600 --reads 1000 --cable "21 cm" --term "dahili 120 ohm"` ile hat kalitesini ölçün.

## 12. Dosya haritası
| Yol | İçerik |
|---|---|
| `README.md` | Proje özeti, sonuçlar, sınırlamalar |
| `Register-Map/modbus-register-map.md` | Protokol belgesi |
| `ESP32/modbus_slave_v1/`, `v2/` | Firmware sürümleri (tek fark: sensör okuma yöntemi) |
| `Modbus/read_test.py` | Hızlı okuma testi |
| `Modbus/error_tests.py` | 14 senaryolu test paketi |
| `Modbus/link_quality.py` | Baud/kablo/sonlandırma ölçümü |
| `Documentation/test_results_*.csv|md` | Test koşularının ham sonuçları |
| `Documentation/link_quality.csv` | Hat kalitesi ölçümleri |
| `Documentation/Gelistirme-Gunlugu.md` | Bu belge |
