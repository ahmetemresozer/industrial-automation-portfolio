# 02 — ESP32 ile Modbus RTU haberleşmesi

ESP32'ye bir sıcaklık sensörü bağladım ve sıcaklığı RS485 hattı üzerinden Modbus RTU ile bilgisayardan okudum. Bilgisayar tarafında (master) Python ve pymodbus kullandım. PLC ile henüz denemedim.

![Bağlantı şeması](Documentation/Diagrams/baglanti-semasi.png)

## Video
Sensör torbanın altındayken Python ile okunan sıcaklık düşüyor; sonda ESP32'deki LED yanıyor.

https://github.com/user-attachments/assets/9f01a96c-2ad3-4c36-b3d4-75d80eec2050

## Fotoğraflar
**Devrenin genel görünümü**

![Devrenin genel görünümü](Documentation/Photos/01-devre.jpg)

**Bağlantıların yakın çekimi**

![Bağlantıların yakın çekimi](Documentation/Photos/02-baglanti.jpg)

**Python ile okuma çıktısı**

![read_test.py çıktısı](Documentation/Photos/03-test.png)

## Parçalar
- ESP32 DevKit V1
- DS18B20 sıcaklık sensörü (DATA → GPIO4, 4,7 kΩ pull-up)
- MAX485 modülü (5 V)
- USB-RS485 dönüştürücü
- 1 kΩ + 2,2 kΩ gerilim bölücü: MAX485'in 5 V çıkışını ESP32 girişi için yaklaşık 3,4 V'a düşürür

## Bağlantılar
**DS18B20 sensörü**

| Sensör ucu | Nereye | Not |
|---|---|---|
| VDD | ESP32 3V3 | |
| DATA | ESP32 GPIO4 (kartta D4) | DATA ile 3V3 arasında 4,7 kΩ |
| GND | ESP32 GND | |

**MAX485 modülü**

| MAX485 ucu | Nereye | Not |
|---|---|---|
| VCC | ESP32 VIN (5 V) | |
| GND | ESP32 GND | |
| DI | ESP32 GPIO17 (kartta TX2) | ESP32'nin gönderdiği veri |
| RO | 1 kΩ üzerinden ESP32 GPIO16 (kartta RX2) | GPIO16 ile GND arasında 2,2 kΩ |
| DE ve RE | ESP32 GPIO18 (kartta D18) | İki uç birleştirildi; gönderme/alma yönünü seçer |
| A | USB-RS485 A | |
| B | USB-RS485 B | |

**Bilgisayar:** ESP32 USB kablosuyla (kod yükleme ve güç), USB-RS485 dönüştürücü ayrı bir USB portuna (COM5) takılı.

## Ne yapıyor?
- ESP32 adresi 1 olan bir Modbus slave. Hız 9600 baud.
- Python sıcaklığı, hata kodunu ve her saniye artan bir sayacı okur.
- Python ESP32 üzerindeki LED'i açıp kapatabilir.
- Sensör bağlantısı koparsa hata kodu 2 olur.

Adres tablosu: [Register-Map/modbus-register-map.md](Register-Map/modbus-register-map.md)

## Testler
`Modbus/error_tests.py` ile 14 durum denedim: normal okuma, yazma, yanlış adres, yanlış hız, kablonun çıkarılması, sensörün çıkarılması gibi.

Son tam testte **14 durumun 13'ü geçti.** Geçmeyen: tanımlı 8 register yerine 20 register okuyunca hata yerine yanıt geldi (fazlası 0). Kullandığım kütüphanede yalnızca başlangıç adresinin kontrol edildiği sonucuna vardım. Bunu düzeltmedim.

## Karşılaştığım sorun: bazı okumalar cevapsız kalıyordu
İlk sürümde 500 okumanın 22–23 tanesi cevapsız kaldı. İlk sürüm sıcaklığı her okuduğunda sensörü hatta yeniden arıyordu. İkinci sürümde sensör adresini bir kez bulup sakladım.

| Sürüm | 1. deneme | 2. deneme |
|---|---|---|
| v1 | 478/500 | 477/500 |
| v2 | 500/500 | 500/500 |

Tahminim, arama sürerken ESP32'nin gelen Modbus mesajını kaçırdığı yönünde. Bunu ayrıca ölçüp kanıtlamadım; kesin olan, bu değişiklikten sonra testlerde cevapsız okuma görmemem.

## Hız denemesi (21 cm kablo, 1000 okuma)
| Baud | Başarılı | Ortalama cevap süresi |
|---|---|---|
| 9600 | 1000/1000 | 54 ms |
| 115200 | 1000/1000 | 22 ms |

## Sonlandırma direnci
Güç kapalıyken multimetreyle A–B arasını ölçtüm:
- MAX485 modülü tek başına: 120 Ω
- USB-RS485 dönüştürücü tek başına: 120 Ω
- İkisi bağlıyken: 60 Ω (iki 120 Ω paralel)

Yani iki uçta da direnç zaten var. Bu yüzden ayrıca direnç takmadım.

## Eksikler
- Gerçek PLC ile denenmedi.
- İkinci slave yapılmadı (ikinci MAX485 modülüm yok).
- Yalnızca kısa kabloyla denendi.
- Aralık dışı bir değer yazılınca Modbus hata cevabı dönmüyor; ESP32 değeri varsayılana geri alıyor.

## Çalıştırma
1. `ESP32/modbus_slave_v2/` içindeki kodu Arduino IDE ile yükleyin (kütüphaneler: OneWire, DallasTemperature, modbus-esp8266).
2. `pip install pymodbus pyserial`
3. `Modbus` klasöründe: `python read_test.py COM5` (COM numarası bilgisayara göre değişir).

## Ayrıntılar
- Yapılanların sırası: [Documentation/Gelistirme-Gunlugu.md](Documentation/Gelistirme-Gunlugu.md)
- Ham test sonuçları: `Documentation/` klasörü

Bu projede anlatım, kod ve belgelerde bir yapay zekâ asistanından (Claude) yardım aldım. Devreyi kurmayı, yüklemeyi, ölçüm ve testleri kendim yaptım.
