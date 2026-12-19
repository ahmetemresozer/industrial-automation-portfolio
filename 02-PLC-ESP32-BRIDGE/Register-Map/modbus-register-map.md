# Modbus RTU Protokol Dokümanı — ESP32 Sensör Düğümü

Sürüm: 0.2 · Proje: 02 PLC & ESP32 Communication Bridge

## 1. Fiziksel katman

| Parametre | Değer |
|---|---|
| Arayüz | RS485, yarı çift yönlü, 2 tel (A/B) + GND |
| Haberleşme | Modbus RTU, master-slave |
| Baud hızı | 9600 (ileride 19200 denenebilir) |
| Çerçeve | 8 veri biti, parity yok, 1 stop bit (8N1) |
| Slave adresleri | 1 = ESP32 #1, 2 = ESP32 #2 |
| Hat sonlandırma | 120 Ω, hattın iki ucuna birer adet |
| Yön kontrolü | MAX485 DE/RE pinleri birleştirilip tek GPIO ile sürülür |

Uyarı: Kullanılan MAX485 modülü 5 V ile çalışır. RO çıkışı ESP32 RX girişine 1 kΩ + 2,2 kΩ gerilim bölücü ile bağlanır.

## 2. Adresleme

Aşağıdaki adresler **protokol (0 tabanlı)** adreslerdir. PLC/SCADA yazılımlarında eski gösterim farklı olabilir (ör. 30001 = Input Register 0, 40001 = Holding Register 0).

## 3. Input Register'lar (salt okunur, FC 04)

| Adres | Ad | Tip | Ölçek | Birim | Açıklama |
|---|---|---|---|---|---|
| 0 | TEMPERATURE | int16 | ×10 | °C | 254 = 25,4 °C. Geçerli aralık -55,0 ... 125,0 |
| 1 | MOTOR_CURRENT | uint16 | ×1 | mA | INA219 ölçümü (Proje 03) |
| 2 | VIBRATION_RMS | uint16 | ×1 | mg | MPU6050 ivme RMS (Proje 03). Hız (mm/s) değil, ivmedir |
| 3 | SENSOR_STATUS | uint16 | bit | - | bit0: sıcaklık geçerli, bit1: akım geçerli, bit2: titreşim geçerli |
| 4 | ERROR_CODE | uint16 | - | - | Son hata kodu (Bölüm 6) |
| 5 | UPTIME_HI | uint16 | - | s | Çalışma süresi, üst 16 bit |
| 6 | UPTIME_LO | uint16 | - | s | Çalışma süresi, alt 16 bit |
| 7 | HEARTBEAT | uint16 | +1 | - | Her saniye artar, 65535'ten sonra 0'a döner. Master takılma tespiti için |

## 4. Holding Register'lar (okunur/yazılır, FC 03, 06, 16)

| Adres | Ad | Tip | Aralık | Varsayılan | Açıklama |
|---|---|---|---|---|---|
| 0 | OPERATING_MODE | uint16 | 0..2 | 0 | 0 = durdur, 1 = çalış, 2 = test |
| 1 | TEMP_ALARM_SP | int16 (×10) | 0..1000 | 600 | Sıcaklık alarm eşiği (600 = 60,0 °C) |
| 2 | SAMPLE_PERIOD_MS | uint16 | 100..10000 | 1000 | Örnekleme periyodu |
| 3 | MOTOR_PWM_PERCENT | uint16 | 0..100 | 0 | Motor sürücü PWM oranı (Proje 03) |

**Hedef davranış (protokol):** Aralık dışı değer yazılırsa slave değeri kabul etmez ve 03 (Illegal Data Value) istisnası döner.

**Gerçekleşen davranış (firmware v1/v2):** Kullanılan kütüphane yazma isteğini kabul eder; firmware saniyede bir aralık dışı değeri varsayılana geri alır (HR0→0, HR1→600, HR2→1000). Yani istisna 03 dönmez. Bkz. proje README, "Bilinen sınırlamalar". Ayrıca şu an yalnızca HR0..HR2 tanımlıdır; HR3 (PWM) Proje 03 ile eklenecektir.

## 5. Coil ve Discrete Input

| Tür | Adres | Ad | Fonksiyon | Açıklama |
|---|---|---|---|---|
| Coil (FC 01/05/15) | 0 | LED1 (K1) | oku/yaz | Çıkış LED'i |
| Coil | 1 | LED2 (K2) | oku/yaz | Çıkış LED'i |
| Coil | 2 | LED3 (K3) | oku/yaz | Çıkış LED'i |
| Discrete Input (FC 02) | 0 | BTN_START | oku | Start butonu |
| Discrete Input | 1 | BTN_STOP | oku | Stop butonu |
| Discrete Input | 2 | SW_FAULT | oku | Arıza anahtarı (termik röle simülasyonu) |

## 6. Hata kodları

### 6.1 Slave tarafı (ERROR_CODE register'ı, Input Register 4)

| Kod | Anlamı |
|---|---|
| 0 | Hata yok |
| 1 | DS18B20 bulunamadı |
| 2 | DS18B20 okuma hatası (bağlantı kopuk: -127 °C, hatalı okuma: 85 °C) |
| 3 | Değer aralık dışı |
| 4 | I2C hatası (INA219/MPU6050) |

### 6.2 Modbus istisna yanıtları

Slave, hata durumunda fonksiyon kodunun en üst bitini 1 yaparak (FC | 0x80) ve bir istisna kodu ile yanıt verir.

| Kod | Ad | Ne zaman |
|---|---|---|
| 01 | Illegal Function | Desteklenmeyen fonksiyon kodu |
| 02 | Illegal Data Address | Tanımsız adres veya adres+adet sınırı aşıyor (**not:** kütüphane yalnızca başlangıç adresini denetler; IR7'nin ötesine uzanan okuma hata yerine 0 döner) |
| 03 | Illegal Data Value | Adet veya değer geçersiz |
| 04 | Slave Device Failure | Slave iç hatası |

### 6.3 Master tarafı hatalar

| Durum | Tespit | Aksiyon |
|---|---|---|
| Timeout | Zaman aşımı içinde yanıt yok | Yeniden dene (en fazla 2 kez), sonra hatayı kaydet |
| CRC hatası | Alınan CRC hesaplananla uyuşmuyor | Çerçeveyi at, yeniden dene |
| İstisna yanıtı | FC üst biti 1 | İstisna kodunu kaydet, yeniden deneme yapma |
| Aralık dışı değer | Okunan değer fiziksel sınırların dışında | Geçersiz say, uyarı kaydı üret |
| Heartbeat durdu | HEARTBEAT değişmiyor | Slave takıldı olarak işaretle |

## 7. CRC-16/MODBUS

- Polinom: 0xA001 (0x8005'in ters çevrilmişi), başlangıç değeri: 0xFFFF
- Kapsam: CRC hariç tüm çerçeve (adres + fonksiyon + veri)
- Gönderim sırası: **önce düşük bayt, sonra yüksek bayt**

```python
def crc16(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc
```

## 8. Zamanlama

Çerçeveler arasında sessizlik süresi ile ayrılır. 9600 baud, 8N1'de bir karakter 11 bittir:

- 1 karakter ≈ 1,146 ms
- 1,5 karakter ≈ 1,72 ms (çerçeve içi azami boşluk)
- 3,5 karakter ≈ 4,01 ms (çerçeve sonu)

19200 baud ve üzerinde sabit değerler kullanılır: 750 µs (1,5 karakter) ve 1,75 ms (3,5 karakter).

Önerilen master ayarları: yanıt zaman aşımı 200 ms, yeniden deneme 2, sorgular arası en az 10 ms.

## 9. Örnek çerçeveler (adres 1)

Tüm CRC değerleri yukarıdaki algoritma ile hesaplanmıştır.

| Açıklama | Çerçeve (hex) |
|---|---|
| FC 04 istek: Input Register 0, 1 adet | 01 04 00 00 00 01 31 CA |
| FC 04 yanıt: sıcaklık 25,4 °C (0x00FE) | 01 04 02 00 FE 38 B0 |
| FC 03 istek: Holding Register 0, 1 adet | 01 03 00 00 00 01 84 0A |
| FC 06 istek: Holding Register 1 = 600 (60,0 °C) | 01 06 00 01 02 58 D8 90 |
| FC 05 istek: Coil 0 = AÇIK | 01 05 00 00 FF 00 8C 3A |
| FC 04 istisna: Illegal Data Address | 01 84 02 C2 C1 |

## 10. Test senaryoları (doldurulacak)

| # | Senaryo | Beklenen | Sonuç |
|---|---|---|---|
| 1 | Normal okuma (FC 04, adres 0) | Sıcaklık değeri döner | |
| 2 | Holding yazma (geçerli) | Değer kabul edilir | |
| 3 | Holding yazma (aralık dışı) | İstisna 03 | |
| 4 | Tanımsız adres okuma | İstisna 02 | |
| 5 | Desteklenmeyen fonksiyon | İstisna 01 | |
| 6 | Kablo çekilir | Master timeout | |
| 7 | Yanlış baud hızı | CRC hatası / yanıt yok | |
| 8 | Sensör bağlantısı koparılır | ERROR_CODE = 2 | |
| 9 | 120 Ω sonlandırma çıkarılır | Hatalı çerçeve oranı ölçülür | |
| 10 | İki slave (adres 1 ve 2) | Her biri kendi adresine yanıt verir | |
