/*
  Proje 02 - ESP32 Modbus RTU slave (DS18B20 sicaklik dugumu)
  SURUM v2: sensor adresi bir kez bulunup saklanir (getTempC(adres)); 1-Wire hatti her turda taranmaz.

  Register haritasi: Register-Map/modbus-register-map.md
  Kutuphaneler (Library Manager): OneWire, DallasTemperature, modbus-esp8266
  Not: Bu surumde yalniz sicaklik gercek, akim ve titresim register'lari 0 olarak yer tutuyor.
*/
#include <OneWire.h>
#include <DallasTemperature.h>
#include <ModbusRTU.h>

// ---------- Pinler ----------
const int ONE_WIRE_PIN    = 4;    // DS18B20 DATA
const int RS485_RX_PIN    = 16;   // MAX485 RO  (gerilim bolucu uzerinden)
const int RS485_TX_PIN    = 17;   // MAX485 DI
const int RS485_DE_RE_PIN = 18;   // MAX485 DE ve RE (birbirine bagli)
const int LED_PIN         = 2;    // kart ustu LED (Coil 0 ile kontrol edilir)

// ---------- Modbus ----------
const uint8_t  SLAVE_ID = 1;
const uint32_t BAUD     = 9600;

// Input register adresleri (salt okunur)
const uint16_t IR_TEMPERATURE   = 0;  // C x10
const uint16_t IR_CURRENT       = 1;  // mA (Proje 03'te gelecek, simdilik 0)
const uint16_t IR_VIBRATION     = 2;  // mg (Proje 03'te gelecek, simdilik 0)
const uint16_t IR_SENSOR_STATUS = 3;  // bit0: sicaklik gecerli
const uint16_t IR_ERROR_CODE    = 4;  // 0 yok, 1 sensor bulunamadi, 2 okuma hatasi
const uint16_t IR_UPTIME_HI     = 5;
const uint16_t IR_UPTIME_LO     = 6;
const uint16_t IR_HEARTBEAT     = 7;

// Holding register adresleri (okunur/yazilir)
const uint16_t HR_MODE           = 0;  // 0..2
const uint16_t HR_TEMP_ALARM_SP  = 1;  // 0..1000 (x10)
const uint16_t HR_SAMPLE_MS      = 2;  // 100..10000

// Coil adresleri
const uint16_t COIL_LED = 0;

ModbusRTU mb;
OneWire oneWire(ONE_WIRE_PIN);
DallasTemperature sensors(&oneWire);

const unsigned long CONVERSION_MS = 800;   // DS18B20 12 bit donusum suresi
uint16_t heartbeat = 0;
unsigned long lastBeatMs = 0;
unsigned long lastRequestMs = 0;
bool waitingConversion = false;

void setError(uint16_t code) {
  mb.Ireg(IR_ERROR_CODE, code);
  mb.Ireg(IR_SENSOR_STATUS, code == 0 ? 1 : 0);
}

// v2: sensor adresi bir kez bulunup saklanir. getTempCByIndex() her cagrida
// 1-Wire hattini yeniden tarar (yavas, kesmeleri kapatir); getTempC(adres) taramaz.
DeviceAddress sensorAddr;
bool haveAddress = false;

void readTemperature() {
  if (!haveAddress) haveAddress = sensors.getAddress(sensorAddr, 0);   // kablo takilinca tekrar bulur
  float t = haveAddress ? sensors.getTempC(sensorAddr) : DEVICE_DISCONNECTED_C;
  if (t == DEVICE_DISCONNECTED_C || t == 85.0) {   // -127: baglanti yok, 85: acilis degeri
    haveAddress = false;                            // bir sonraki turda adresi yeniden ara
    setError(2);
    Serial.println("HATA: sicaklik okunamadi");
    return;
  }
  int16_t scaled = (int16_t)lroundf(t * 10.0f);    // 25.4 C -> 254
  mb.Ireg(IR_TEMPERATURE, (uint16_t)scaled);       // negatifler iki'nin tumleyeni olarak saklanir
  setError(0);
  Serial.printf("Sicaklik: %.1f C  (register: %d)\n", t, scaled);
}

// Gecici koruma: aralik disi yazilan degerleri varsayilana dondurur.
// (Ileride istisna kodu 03 donecek sekilde gelistirecegiz.)
void sanitizeHoldingRegisters() {
  if (mb.Hreg(HR_MODE) > 2) mb.Hreg(HR_MODE, 0);
  if (mb.Hreg(HR_TEMP_ALARM_SP) > 1000) mb.Hreg(HR_TEMP_ALARM_SP, 600);
  uint16_t s = mb.Hreg(HR_SAMPLE_MS);
  if (s < 100 || s > 10000) mb.Hreg(HR_SAMPLE_MS, 1000);
}

void setup() {
  Serial.begin(115200);              // USB uzerinden hata ayiklama
  pinMode(LED_PIN, OUTPUT);

  sensors.begin();
  sensors.setWaitForConversion(false);   // bekleme yok: Modbus istekleri kacmasin

  Serial2.begin(BAUD, SERIAL_8N1, RS485_RX_PIN, RS485_TX_PIN);
  mb.begin(&Serial2, RS485_DE_RE_PIN);
  mb.setBaudrate(BAUD);
  mb.slave(SLAVE_ID);

  for (uint16_t a = 0; a <= 7; a++) mb.addIreg(a, 0);
  mb.addHreg(HR_MODE, 0);
  mb.addHreg(HR_TEMP_ALARM_SP, 600);
  mb.addHreg(HR_SAMPLE_MS, 1000);
  mb.addCoil(COIL_LED, false);

  haveAddress = sensors.getAddress(sensorAddr, 0);
  if (!haveAddress) {
    setError(1);
    Serial.println("UYARI: DS18B20 bulunamadi");
  }
  Serial.println("Modbus slave hazir (adres 1, 9600 8N1)");
}

void loop() {
  mb.task();                                        // Modbus istegi varsa isler
  digitalWrite(LED_PIN, mb.Coil(COIL_LED) ? HIGH : LOW);

  unsigned long now = millis();

  if (now - lastBeatMs >= 1000) {                   // saniyede bir
    lastBeatMs = now;
    heartbeat++;
    mb.Ireg(IR_HEARTBEAT, heartbeat);
    uint32_t up = now / 1000;
    mb.Ireg(IR_UPTIME_HI, (uint16_t)(up >> 16));
    mb.Ireg(IR_UPTIME_LO, (uint16_t)(up & 0xFFFF));
    sanitizeHoldingRegisters();
  }

  uint16_t sampleMs = mb.Hreg(HR_SAMPLE_MS);
  if (!waitingConversion && now - lastRequestMs >= sampleMs) {
    sensors.requestTemperatures();                  // beklemeden baslatir
    lastRequestMs = now;
    waitingConversion = true;
  } else if (waitingConversion && now - lastRequestMs >= CONVERSION_MS) {
    readTemperature();
    waitingConversion = false;
  }

  yield();
}
