# 01 — SIPS-01 Smart Industrial Process Station

## Amaç
S7-1200 (PLCSIM) üzerinde tank dolumu, ısıtma, konveyör, alarm ve arıza yönetimi olan bir proses istasyonu. PLC kontrol sistemi ile PLC içinde çalışan proses modeli birlikte geliştirilir.

## Durum
- [ ] Tasarım (tag listesi, durum makinesi, blok yapısı)
- [ ] FC_01_Scaling
- [ ] FB_02 Tank, FB_03 Sıcaklık simülasyonu
- [ ] FB_04 Pompa, FB_05 Konveyör
- [ ] FB_01 Durum makinesi (SCL CASE)
- [ ] FB_07 Alarm, FB_08 Fault
- [ ] FC_02 Interlock, FC_03 Manuel/Otomatik
- [ ] FB_09 Üretim sayacı
- [ ] WinCC ekranları (ana, alarm, trend)
- [ ] 20+ test senaryosu
- [ ] Demo videosu

## Sistem mimarisi
HMI (WinCC) ↔ S7-1200 (PLCSIM) ↔ proses modeli (tank, sıcaklık, pompa, konveyör) ↔ izleme (Python/CSV)

## Durum makinesi
IDLE(0) → INIT(10) → FILLING(20) → HEATING(30) → CONVEYING(40) → COMPLETED(50) → IDLE. Herhangi bir durumdan kritik arızada FAULT(90). Reset yalnızca arıza giderildikten sonra kabul edilir.

## Kullanılan yazılım
TIA Portal (sürüm: ...), S7-PLCSIM, WinCC (sürüm: ...)

## Gerçek donanım ve simülasyon
- Simülasyon: PLC programı, tank/sıcaklık modeli (PLC içi model, gerçek proses değil), HMI.
- Gerçek donanım (opsiyonel): konveyör maketi, IR sensör, butonlar.

## Test senaryoları
`Test-Cases/` klasörüne bakın.

## Bilinen sınırlamalar
- Proses değerleri simülasyon modelinin ürettiği değerlerdir.
- E-Stop yazılımsal simülasyondur.
