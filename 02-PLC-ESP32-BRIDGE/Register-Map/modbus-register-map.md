# Modbus adres tablosu

RS485 · Modbus RTU · slave adresi 1 · 9600 baud, 8N1. CRC kontrolünü kütüphane yapar.

## Input register'lar (yalnız okunur, fonksiyon 04)
| Adres | Ne | Açıklama |
|---|---|---|
| 0 | Sıcaklık | °C × 10 (254 = 25,4 °C) |
| 1 | Akım | Henüz yok, 0 döner |
| 2 | Titreşim | Henüz yok, 0 döner |
| 3 | Sensör durumu | 1 = sıcaklık geçerli, 0 = değil |
| 4 | Hata kodu | 0 = yok, 1 = açılışta sensör bulunamadı, 2 = okuma hatası |
| 5, 6 | Çalışma süresi | Saniye (üst ve alt 16 bit) |
| 7 | Sayaç | Her saniye 1 artar |

## Holding register'lar (okunur ve yazılır, fonksiyon 03 ve 06)
| Adres | Ne | Aralık | Varsayılan | Açıklama |
|---|---|---|---|---|
| 0 | Çalışma modu | 0–2 | 0 | Değer saklanır, henüz bir işe bağlı değil |
| 1 | Sıcaklık alarm eşiği | 0–1000 (°C × 10) | 600 | Değer saklanır, henüz alarm üretmiyor |
| 2 | Okuma aralığı (ms) | 100–10000 | 1000 | Sensörün ne sıklıkla okunacağı (dönüşüm en az 800 ms sürer) |

Aralık dışı değer yazılırsa ESP32 bir saniye içinde varsayılana geri alır. Modbus hata cevabı (03) dönmez.

## Coil (fonksiyon 01 ve 05)
| Adres | Ne |
|---|---|
| 0 | ESP32 üzerindeki LED |

## Modbus hata cevapları (denediklerim)
| Kod | Ne zaman |
|---|---|
| 01 | Desteklenmeyen fonksiyon istenince |
| 02 | Olmayan bir adresten okumaya başlanınca |
