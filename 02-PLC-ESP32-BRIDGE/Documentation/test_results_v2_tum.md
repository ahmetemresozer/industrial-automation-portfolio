| # | Senaryo | Beklenen | Sonuc | Durum | Not |
|---|---|---|---|---|---|
| 1 | Normal okuma (IR 0-7) | OK, sicaklik -55..125 | OK, 24.9 C | GECTI |  |
| 2 | Holding yazma (gecerli, HR1=700) | yazilan deger geri okunur | OK, HR1=700 | GECTI |  |
| 3 | Holding yazma (aralik disi, HR1=5000) | deger kabul edilmez (varsayilan 600'e doner) | HR1=600 | GECTI | (mevcut yazilim istisna 03 yerine degeri sessizce geri alir) |
| 4 | Tanimsiz adres (IR 100) | MODBUS ISTISNASI 02 | MODBUS ISTISNASI 02 | GECTI |  |
| 5 | Adet sinirini asan okuma (IR 0, 20 adet) | MODBUS ISTISNASI 02 | OK | KALDI |  |
| 6 | Desteklenmeyen fonksiyon (FC 07) | MODBUS ISTISNASI 01 | MODBUS ISTISNASI 01 | GECTI |  |
| 7 | Coil 0 yaz/oku (LED) | acik sonra kapali okunur | acik=True, kapali=True | GECTI |  |
| 8 | Yanlis slave adresi (5) | yanit gelmez (timeout) | YANIT YOK / HATA (ModbusIOException) | GECTI | (504 ms bekledi) |
| 9 | Yanlis baud hizi (master 19200, slave 9600) | gecerli yanit gelmez | YANIT YOK / HATA (ModbusIOException) | GECTI |  |
| 10 | 100 ardisik okuma (8 register) | hata yok | 100/100 basarili, gecikme min/ort/maks = 49/54/58 ms | GECTI |  |
| 11 | A kablosu cekildi | timeout (yanit yok) | YANIT YOK / HATA (ModbusIOException) | GECTI | (503 ms) |
| 12 | Kablo geri takildi | haberlesme kendiliginden toparlanir | OK | GECTI |  |
| 13 | DS18B20 koparildi | ERROR_CODE=2, SENSOR_STATUS bit0=0 | ERROR_CODE=2, STATUS=0 | GECTI |  |
| 14 | DS18B20 geri takildi | ERROR_CODE=0 | ERROR_CODE=0 | GECTI |  |
