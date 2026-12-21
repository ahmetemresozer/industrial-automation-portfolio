| # | Senaryo | Beklenen | Sonuc | Durum | Not |
|---|---|---|---|---|---|
| 1 | Normal okuma (IR 0-7) | OK, sicaklik -55..125 | OK, 25.3 C | GECTI |  |
| 2 | Holding yazma (gecerli, HR1=700) | yazilan deger geri okunur | OK, HR1=700 | GECTI |  |
| 3 | Holding yazma (aralik disi, HR1=5000) | deger kabul edilmez (varsayilan 600'e doner) | HR1=600 | GECTI | (mevcut yazilim istisna 03 yerine degeri sessizce geri alir) |
| 4 | Tanimsiz adres (IR 100) | MODBUS ISTISNASI 02 | MODBUS ISTISNASI 02 | GECTI |  |
| 5 | Adet sinirini asan okuma (IR 0, 20 adet) | MODBUS ISTISNASI 02 | OK | KALDI |  |
| 6 | Desteklenmeyen fonksiyon (FC 07) | MODBUS ISTISNASI 01 | MODBUS ISTISNASI 01 | GECTI |  |
| 7 | Coil 0 yaz/oku (LED) | acik sonra kapali okunur | acik=True, kapali=True | GECTI |  |
| 8 | Yanlis slave adresi (5) | yanit gelmez (timeout) | YANIT YOK / HATA (ModbusIOException) | GECTI | (503 ms bekledi) |
| 9 | Yanlis baud hizi (master 19200, slave 9600) | gecerli yanit gelmez | YANIT YOK / HATA (ModbusIOException) | GECTI |  |
| 10 | 500 ardisik okuma (8 register) | hata yok | 477/500 basarili, gecikme min/ort/maks = 49/54/73 ms | KALDI | (basarisiz okuma numaralari: [4, 28, 37, 61, 85, 109, 134, 158, 167, 191, 215, 239, 263, 287, 296, 320, 344, 384, 408, 432]; aralarindaki fark: [24, 9, 24, 24, 24, 25, 24, 9, 24, 24, 24, 24, 24, 9, 24, 24, 40, 24, 24, 24]) |
