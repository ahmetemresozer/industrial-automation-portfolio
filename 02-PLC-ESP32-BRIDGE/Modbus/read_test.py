"""
Proje 02 - Modbus RTU master: ilk baglanti testi

Kullanim (CMD):
    python read_test.py COM5

COM5 yerine USB-RS485 modulunun COM numarasini yaz.
ESP32'nin register haritasi: ../Register-Map/modbus-register-map.md
"""
import inspect
import sys
import time

from pymodbus.client import ModbusSerialClient

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM5"
SLAVE_ID = 1
IR_NAMES = ["TEMPERATURE", "CURRENT", "VIBRATION", "SENSOR_STATUS",
            "ERROR_CODE", "UPTIME_HI", "UPTIME_LO", "HEARTBEAT"]


def call(fn, *args, **kwargs):
    """pymodbus surumune gore 'device_id' (yeni) veya 'slave' (eski) parametresini kullanir."""
    params = inspect.signature(fn).parameters
    key = "device_id" if "device_id" in params else "slave"
    return fn(*args, **kwargs, **{key: SLAVE_ID})


def to_signed(value):
    """16 bitlik isaretsiz sayiyi isaretli sayiya cevirir (negatif sicaklik icin)."""
    return value - 0x10000 if value >= 0x8000 else value


def main():
    client = ModbusSerialClient(port=PORT, baudrate=9600, bytesize=8,
                                parity="N", stopbits=1, timeout=1)
    if not client.connect():
        print(f"HATA: {PORT} acilamadi. COM numarasini ve kabloyu kontrol et.")
        return 1
    try:
        for i in range(10):
            rr = call(client.read_input_registers, 0, count=8)
            if rr.isError():
                print("HATA:", rr)
            else:
                r = rr.registers
                print(f"[{i}] Sicaklik: {to_signed(r[0]) / 10:.1f} C | "
                      f"hata kodu: {r[4]} | heartbeat: {r[7]}")
            time.sleep(1)

        print("LED test: coil 0 aciliyor...")
        call(client.write_coil, 0, True)
        time.sleep(1.5)
        call(client.write_coil, 0, False)
        print("Bitti.")
    finally:
        client.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())