# Industrial Automation Portfolio

PLC, endüstriyel haberleşme, kestirimci bakım ve üretim izleme üzerine beş proje.
Hedef: otomasyon ve endüstriyel kontrol alanında staj/iş başvuruları.

> Her projenin README'sinde neyin **gerçek donanımla**, neyin **simülasyonla** yapıldığı açıkça belirtilir.

## Projeler

| # | Proje | Durum | Gerçek donanım | Simülasyon |
|---|---|---|---|---|
| 01 | [SIPS-01 Smart Industrial Process Station](01-SIPS-01) | Planlandı | Konveyör maketi, IR sensör, butonlar | PLC programı, tank, sıcaklık, HMI (PLCSIM/WinCC) |
| 02 | [PLC & ESP32 Communication Bridge](02-PLC-ESP32-BRIDGE) | Planlandı | ESP32, MAX485, RS485 hattı, USB-RS485 | PLC tarafı (PLCSIM/Python master) |
| 03 | [Predictive Maintenance](03-PREDICTIVE-MAINTENANCE) | Planlandı | Motor, MPU6050, INA219, DS18B20 | Soğutma arızası, ek arıza verileri |
| 04 | [Industrial Motor Control & Safety](04-MOTOR-CONTROL) | Planlandı | Buton/LED kumanda maketi | Kontaktör, yıldız-üçgen mantığı (PLCSIM) |
| 05 | [Energy & Production Monitoring](05-ENERGY-MONITORING) | Planlandı | Motor, INA219, IR sayaç | Üretim hızı ve vardiya verisi |

## Çalışma kuralları

- Her gün en az bir commit (çalışan özellik, test veya doküman).
- Her projede: amaç, mimari, kullanılan yazılım/donanım, şema, kod, test senaryoları, ekran kaydı, bilinen sınırlamalar.
- Sentetik veri gerçek ölçüm gibi sunulmaz.
- E-Stop ve emniyet işlevleri burada yazılımsal simülasyondur; gerçek makinede uygun donanım ve güvenlik mimarisi gerekir.

## Klasör yapısı

```
01-SIPS-01/                 TIA-Portal, PLC-Program, HMI, Documentation, Test-Cases
02-PLC-ESP32-BRIDGE/        ESP32, Modbus, Register-Map, Documentation
03-PREDICTIVE-MAINTENANCE/  Python, Dataset, Analysis, Dashboard
04-MOTOR-CONTROL/           Ladder, Schematics, Test-Cases
05-ENERGY-MONITORING/       Python, PLC, Reports
```
