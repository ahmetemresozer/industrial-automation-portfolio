# Proje 02 — Yapılanlar

Anlatım, kod ve belgelerde bir yapay zekâ asistanından (Claude) yardım aldım. Devreyi kurmayı, yüklemeyi, ölçüm ve testleri kendim yaptım.

## 1. Hazırlık
- GitHub deposunu açtım; Python, VS Code ve Arduino IDE kurdum.
- ESP32'ye ilk yüklemede bağlantı hatası aldım. Sebep USB sürücüsünün (CP210x) yüklü olmamasıydı. Sürücüyü yükleyince düzeldi.

## 2. Sensör
- DS18B20'yi GPIO4'e, 4,7 kΩ dirençle bağladım.
- İlk denemede -127 okudum (sensör bulunamadı demek). Kablo bağlantısı hatalıydı, düzelttim.
- Sensörü elimle ısıtınca değer yükseldi, bırakınca düştü.

## 3. RS485 bağlantısı
- MAX485'i 5 V ile besledim.
- DI → GPIO17, RO → GPIO16 (1 kΩ + 2,2 kΩ bölücüyle), DE ve RE birlikte → GPIO18.
- A ve B uçlarını USB-RS485 dönüştürücüye bağladım. Dönüştürücü bilgisayarda COM5 olarak göründü.

## 4. Testler
- Önce `read_test.py` ile sıcaklığı okuyup LED'i açtım.
- Sonra `error_tests.py` ile 14 durumu denedim. İlk tam testte 12'si geçti.

## 5. Cevapsız okumalar
- İlk testte 100 okumanın 3'ü cevapsız kaldı.
- Sensör okuma aralığını 10 saniyeye çıkarınca 300 okumada 1 hata oldu. Bu, sorunun sensör okumasıyla ilgili olabileceğini düşündürdü.
- İkinci sürümde sensör adresini bir kez bulup sakladım.
- İki sürümü aynı koşulda ikişer kez, 500'er okumayla karşılaştırdım: v1 478 ve 477, v2 500 ve 500.
- Sebebin adres araması olduğunu düşünüyorum, ayrıca kanıtlamadım.

## 6. Testteki bir eksik
Bir koşuda yazma testi başarısız oldu. Test, yazma isteğinin cevabını kontrol etmiyordu. Teste bu kontrolü ekledik. Sonraki koşularda sorun görmedim.

## 7. Hız denemesi
9600 ve 115200 baud'da 1000'er okuma yaptım, hata olmadı. Ortalama cevap süresi 54 ms'den 22 ms'ye indi. Deneyden sonra hızı 9600'e geri aldım.

## 8. Sonlandırma direnci
- Önce hatta direnç olmadığını varsaymıştık. Multimetreyle ölçünce bunun yanlış olduğunu gördüm.
- Güç kapalıyken: bağlıyken A–B 60 Ω; modülleri ayırınca her biri 120 Ω.
- Sonuç: iki modülde de 120 Ω var. Ek direnç takmadım, ilk kayıtları düzelttik.

## 9. Bağlantı şeması
Kurduğum devrenin şeması `Documentation/Diagrams/` klasöründe.
